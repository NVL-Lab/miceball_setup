"""Operational runtime evidence intake and known-Session journal recovery."""

from __future__ import annotations

import asyncio
import hashlib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from contextlib import ExitStack, contextmanager
from copy import deepcopy
import json
import os
from math import isfinite
from pathlib import Path
import re
import stat
from tempfile import NamedTemporaryFile
from threading import RLock
from time import time
from typing import Any
from uuid import uuid4

from lab_sync_acquisition.communication import ARTIFACT_MANIFEST_EVIDENCE_TYPE, RuntimeEvidenceMessage
from lab_sync_acquisition.local_storage import ArtifactManifest, validate_deletion_evidence
from lab_sync_acquisition.service_readiness import ServiceReadiness, apply_dependency_readiness
from lab_sync_acquisition.service_maintenance import service_operation
from lab_sync_acquisition.storage import (
    PersistentStorageManager,
)


@dataclass(frozen=True)
class RuntimeEvidenceAuditRecord:
    """Audit evidence for one received durable runtime evidence message."""

    ingest_order: int
    ingest_received_at: float
    evidence_id: str
    accepted: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """Return plain runtime evidence intake audit data."""

        return {
            "ingest_order": self.ingest_order,
            "ingest_received_at": self.ingest_received_at,
            "evidence_id": self.evidence_id,
            "accepted": self.accepted,
            "reason": self.reason,
        }


class InMemoryIngestor:
    """Receives operational evidence, with explicit known-Session recovery."""

    def __init__(
        self,
        storage_manager: PersistentStorageManager | None = None,
        *,
        session_id: str | None = None,
        recovery_journal_path: str | Path | None = None,
        component_id: str = "ingestor",
        recovery_journal_root: str | Path | None = None,
        framework_recovery_journal_path: str | Path | None = None,
        evidence_scope: str = "session",
    ) -> None:
        if evidence_scope not in {"session", "framework"}:
            raise ValueError("Unknown runtime evidence scope")
        if evidence_scope == "framework" and session_id is not None:
            raise ValueError("Framework intake must not create a Session binding")
        if evidence_scope == "session" and (session_id is None) != (recovery_journal_path is None):
            raise ValueError("Session identity and recovery journal path must be supplied together")
        if not isinstance(component_id, str) or not component_id:
            raise ValueError("Ingestor component_id must be a nonempty string")
        if session_id is not None and (not isinstance(session_id, str) or not session_id):
            raise ValueError("Recovery requires a nonempty known Session identity")
        self._storage_manager = storage_manager
        self._service_operation_lock = RLock()
        self._active_service_operations = 0
        self._evidence_scope = evidence_scope
        self._framework_ingestor = None
        self._intake_lock = RLock()
        self._recovery_journal_root = Path(recovery_journal_root) if recovery_journal_root is not None else None
        self._session_prepared = session_id is not None
        self._requires_prepared_session = session_id is not None or recovery_journal_root is not None
        self._session_id = session_id
        self._kill_handoff_required = False
        self._finalized_intake = None
        self._component_id = component_id
        self._recovery_journal_path = (
            Path(recovery_journal_path) if recovery_journal_path is not None else None
        )
        closure_root = self._recovery_journal_root
        if closure_root is None and self._recovery_journal_path is not None:
            closure_root = self._recovery_journal_path.parent
        self._closed_sessions_path = (
            closure_root / "closed_sessions" / "records.json"
            if evidence_scope == "session" and closure_root is not None else None
        )
        self._session_admission_depth = 0
        if self._closed_sessions_path is not None:
            self._initialize_closed_sessions()
        self._journal_failed = False
        self._accepted_evidence_content: dict[str, str] = {}
        self._durable_evidence_waiters = {}
        self._framework_write_records = []
        self._framework_verification_scope = None
        self._recovery_checkpoint = None
        self._application_progression = {}
        self._progression_decisions = {}
        self._progression_closed = False
        self._accepted_runtime_evidence: tuple[RuntimeEvidenceMessage, ...] = ()
        self._runtime_evidence_audit: tuple[RuntimeEvidenceAuditRecord, ...] = ()
        if evidence_scope == "framework" and self._recovery_journal_path is not None:
            self._recovery_journal_path.parent.mkdir(parents=True, exist_ok=True)
        if framework_recovery_journal_path is not None:
            self.prepare_framework_evidence(framework_recovery_journal_path)
        with self._session_admission_guard():
            if session_id is not None:
                self._require_open_session(session_id)
            self._initialize_recovery_journal()

    @service_operation(new_work=True)
    def prepare_framework_evidence(self, recovery_journal_path: str | Path) -> None:
        """Configure deployment-scoped journal-backed intake without a Session binding."""
        with self._intake_lock:
            if self._evidence_scope != "session" or self._framework_ingestor is not None:
                raise RuntimeError("Framework evidence intake is already configured")
            self._framework_ingestor = InMemoryIngestor(
                self._storage_manager, component_id=self._component_id,
                recovery_journal_path=recovery_journal_path, evidence_scope="framework",
            )
            if self._storage_manager is not None:
                self._storage_manager._framework_journal_owner = self

    def compile_framework_runtime_evidence(self) -> dict[str, tuple]:
        """Compile persistent framework messages and all their intake audit records."""
        if self._framework_ingestor is None:
            raise RuntimeError("Framework recovery journal is not configured")
        return self._framework_ingestor.compile_persistent_runtime_evidence()

    def continue_framework_evidence_archive(self):
        """Reconcile pending framework archival with the paired StorageManager."""
        if self._framework_ingestor is None or self._storage_manager is None:
            raise RuntimeError("Framework journal and paired StorageManager are required")
        with self.framework_journal_guard(checkpoint_prefix=True), self._storage_manager._preservation_lock:
            compiled = self.compile_framework_runtime_evidence()
            confirmation = self._storage_manager.continue_framework_evidence_archive(compiled)
            if compiled["runtime_evidence"] and (confirmation is None or any(
                    m.to_dict() not in confirmation["runtime_evidence"] for m in compiled["runtime_evidence"])):
                raise RuntimeError("Current framework evidence is not durably archived")
            return confirmation

    def _verify_framework_journal(self):
        """Verify live framework state from the checkpoint and its suffix."""
        intake = self._framework_ingestor
        if intake is None or intake._journal_failed:
            raise RuntimeError("Framework journal integrity is unconfirmed")
        with intake._intake_lock:
            checkpoint = intake._recovery_checkpoint
            evidence = dict(checkpoint["content"]) if checkpoint else {}
            writes = deepcopy(checkpoint["writes"]) if checkpoint else []
            with intake._recovery_journal_path.open("rb") as journal:
                before = os.fstat(journal.fileno())
                if checkpoint:
                    intake._require_checkpoint_boundary(journal, checkpoint)
                    journal.seek(checkpoint["boundary"])
                for line in journal:
                    entry = json.loads(line)
                    if "framework_archive_write" in entry:
                        record = entry["framework_archive_write"]
                        self._validate_framework_write_record(writes, record)
                        writes.append(record)
                    else:
                        message = RuntimeEvidenceMessage.from_dict(entry)
                        content = intake._evidence_content(message)
                        if evidence.setdefault(message.evidence_id, content) != content:
                            raise ValueError("Framework evidence identity conflict")
                after = os.fstat(journal.fileno())
                current = intake._recovery_journal_path.stat()
            if (writes != intake._framework_write_records
                    or list(evidence.items()) != list(intake._accepted_evidence_content.items())
                    or any(getattr(before, name) != getattr(after, name)
                           or getattr(before, name) != getattr(current, name)
                           for name in ("st_dev", "st_ino", "st_size", "st_mtime_ns"))):
                raise RuntimeError("Framework journal changed or differs from accepted state")
            scope = intake._framework_verification_scope
            if scope is not None:
                scope["stamp"] = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
                scope["valid"] = True

    def _dispose_temporary_evidence(self, command, authorization, attempt):
        """Discard an exactly identified corrupt inactive Session journal after durable loss authorization."""
        scope = command.payload["obligation"]
        identity, expected = scope.get("session_id"), scope.get("journal_sha256")
        self._validate_session_identity(identity)
        if (set(scope) != {"session_id", "journal_sha256"}
                or not isinstance(expected, str) or len(expected) != 64
                or authorization.payload["details"].get("permanent_loss_acknowledged") is not True):
            raise ValueError("Exact temporary journal identity and explicit permanent-loss acknowledgment are required")
        if self._session_id is not None or self._recovery_journal_root is None:
            raise RuntimeError("Disposal requires an inactive Ingestor and configured Session journal root")
        path = self._recovery_journal_root / f"session_{identity}.jsonl"
        with self.framework_journal_guard(), self._session_admission_guard(), self.framework_preservation_guard(self._storage_manager):
            if path.is_symlink() or path.stat().st_nlink != 1:
                raise RuntimeError("Aliased temporary evidence cannot be disposed")
            before = path.stat()
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("Temporary evidence differs from the exact authorized content")
            corrupt = False
            seen = {}
            for line in data.splitlines(keepends=True):
                if not line.endswith(b"\n"):
                    # An interrupted final append is not proof of permanent loss.
                    raise ValueError("An interrupted journal tail is not terminal-disposal proof")
                try:
                    item = json.loads(line)
                    if "ingestor_checkpoint" in item:
                        raise RuntimeError("Finality-bearing journals require existing closeout recovery")
                    record = RuntimeEvidenceMessage.from_dict(item)
                    if record.session_id != identity:
                        raise RuntimeError("Journal evidence identity is inconsistent")
                    content = self._evidence_content(record)
                    if record.evidence_id in seen and seen[record.evidence_id] != content:
                        corrupt = True
                    seen[record.evidence_id] = content
                except (ValueError, TypeError, KeyError, UnicodeError):
                    corrupt = True
            if not corrupt:
                raise ValueError("Valid recoverable evidence cannot be terminally disposed")
            # Current archival and durable acceptance cover the exact authorization
            # and attempt before the destructive action, not just publication.
            self._verify_framework_journal()
            current = path.stat()
            if any(getattr(before, k) != getattr(current, k) for k in ("st_dev", "st_ino", "st_size", "st_mtime_ns")):
                raise RuntimeError("Temporary evidence changed before disposition")
            attempt["actions"].append("temporary_evidence_disposal_attempted")
            path.unlink()
            self._sync_closed_session_directory(path.parent)
            attempt["actions"].append("temporary_evidence_disposed")
            return {"disposition": "disposed", "session_id": identity, "journal_sha256": expected,
                    "permanent_loss_acknowledged": True, "preservation_succeeded": False,
                    "known_loss": "Unrecoverable temporary journal content was intentionally discarded"}

    @staticmethod
    def _validate_framework_write_record(records, record):
        if (not isinstance(record, dict) or record.get("kind") not in {"intent", "completion"}
                or any(not isinstance(record.get(k), str) or not record[k] for k in ("write_attempt_id", "storage_id"))):
            raise ValueError("Invalid framework write proof")
        matches = [r for r in records if r["write_attempt_id"] == record["write_attempt_id"]]
        digest = lambda value: isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None
        if record["kind"] == "intent":
            fields = {"kind", "write_attempt_id", "storage_id", "storage_root", "target_month",
                      "evidence_start", "evidence_end", "base_count", "base_fingerprint",
                      "prior_fingerprint", "evidence_ids", "products", "before"}
            products = {"runtime_evidence.jsonl", "compilation_summary.json"}
            if (matches or set(record) != fields
                    or any(type(record[k]) is not int or record[k] < 0
                           for k in ("evidence_start", "evidence_end", "base_count"))
                    or record["evidence_end"] != record["evidence_start"] + record["base_count"] + len(record["evidence_ids"])
                    or not isinstance(record["storage_root"], str) or not Path(record["storage_root"]).is_absolute()
                    or re.fullmatch(r"[0-9]{4}-[0-9]{2}", record["target_month"]) is None
                    or not isinstance(record["evidence_ids"], list)
                    or any(not isinstance(identity, str) or not identity for identity in record["evidence_ids"])
                    or len(set(record["evidence_ids"])) != len(record["evidence_ids"])
                    or not digest(record["prior_fingerprint"]) or not digest(record["base_fingerprint"])
                    or set(record["products"]) != products or not all(digest(v) for v in record["products"].values())
                    or set(record["before"]) != products
                    or any(v is not None and not digest(v) for v in record["before"].values())):
                raise ValueError("Conflicting or incomplete framework write intent")
        elif (len(matches) != 1 or matches[0]["kind"] != "intent"
                or record != {"kind": "completion", "write_attempt_id": record["write_attempt_id"],
                    "storage_id": matches[0]["storage_id"], "products": matches[0]["products"]}):
            raise ValueError("Completion does not match its unique write intent")

    @contextmanager
    def framework_journal_guard(self, *, checkpoint_prefix=False):
        """Hold the existing intake locks and verify the physical framework journal."""
        if self._framework_ingestor is None:
            raise RuntimeError("Framework journal is not configured")
        intake = self._framework_ingestor
        with self._intake_lock, intake._intake_lock:
            try:
                loop = asyncio.get_running_loop()
                task = asyncio.current_task()
            except RuntimeError:
                loop = task = None
            previous = intake._framework_verification_scope
            nested = previous is not None and previous["task"] is task
            scope = previous if nested else {"task": task, "valid": False, "reused": False,
                                             "checkpoint_prefix": checkpoint_prefix}
            intake._framework_verification_scope = scope
            # An RLock does not exclude other tasks on this thread after an await.
            expiry = loop.call_soon(scope.__setitem__, "valid", False) if loop else None
            try:
                stamp = intake._recovery_journal_path.stat()
                if (scope["valid"] and not intake._journal_failed and scope["stamp"] ==
                        (stamp.st_dev, stamp.st_ino, stamp.st_size, stamp.st_mtime_ns)):
                    scope["reused"] = True
                else:
                    self._verify_framework_journal()
                yield
                # Reuse is never a final physical-content proof, even when an
                # external writer preserves file size and modification time.
                if not nested and (scope["reused"] or not scope["valid"]):
                    self._verify_framework_journal()
            finally:
                if expiry is not None:
                    expiry.cancel()
                if not nested:
                    intake._framework_verification_scope = previous

    def read_framework_write_records(self):
        """Read verified operational write proof outside evidence/audit compilation."""
        with self.framework_journal_guard():
            return deepcopy(self._framework_ingestor._framework_write_records)

    @service_operation()
    def accept_framework_write_record(self, record):
        """Durably accept one typed StorageManager intent/completion in the existing journal."""
        with self.framework_journal_guard():
            intake = self._framework_ingestor
            record = deepcopy(record)
            if record in intake._framework_write_records:
                return deepcopy(record)
            self._validate_framework_write_record(intake._framework_write_records, record)
            intake._append_runtime_evidence(json.dumps({"framework_archive_write": record}, allow_nan=False))
            intake._framework_write_records.append(record)
            self._verify_framework_journal()
            return deepcopy(record)

    async def await_durable_runtime_evidence(self, evidence: RuntimeEvidenceMessage, timeout_s: float) -> bool:
        """Boundedly observe exact journal-backed acceptance without polling or transport acknowledgments."""
        from math import isfinite
        if not isinstance(timeout_s, (int, float)) or not isfinite(timeout_s) or timeout_s < 0:
            raise ValueError("Acceptance window must be finite and nonnegative")
        if evidence.session_id is None and self._evidence_scope == "session":
            if self._framework_ingestor is None:
                raise RuntimeError("Framework recovery journal is not configured")
            return await self._framework_ingestor.await_durable_runtime_evidence(evidence, timeout_s)
        content = self._evidence_content(evidence)
        future = asyncio.get_running_loop().create_future()
        with self._intake_lock:
            if self.has_durable_runtime_evidence(evidence):
                return True
            if self._journal_failed or self._recovery_journal_path is None:
                return False
            entries = self._durable_evidence_waiters.setdefault(evidence.evidence_id, [])
            entry = (content, future)
            entries.append(entry)
        try:
            await asyncio.wait_for(future, timeout_s)
            return self.has_durable_runtime_evidence(evidence)
        except TimeoutError:
            return False
        finally:
            with self._intake_lock:
                entries.remove(entry)
                if not entries:
                    self._durable_evidence_waiters.pop(evidence.evidence_id, None)

    @staticmethod
    def _confirm_acceptance_future(future):
        if not future.done():
            future.set_result(True)

    @contextmanager
    def framework_preservation_guard(self, storage_manager: PersistentStorageManager, *, verify_journal=False):
        """Hold intake and storage steady while checking pending scientific archival."""
        intake = self._framework_ingestor
        if intake is None:
            raise RuntimeError("Framework recovery journal is not configured")
        with ExitStack() as guards:
            guards.enter_context(self.framework_journal_guard() if verify_journal else intake._intake_lock)
            confirmation = guards.enter_context(storage_manager.framework_preservation_guard())
            compiled = intake.compile_persistent_runtime_evidence()
            if (intake._journal_failed or confirmation is None or any(
                    item.to_dict() not in confirmation["runtime_evidence"] for item in compiled["runtime_evidence"])):
                raise RuntimeError("Current framework evidence is not durably archived")
            yield confirmation

    @service_operation()
    async def preserve_service_evidence(self, messages, source_id, acceptance_window_s):
        """Confirm durable acceptance for a mixed boundary and archive only persistent rows."""
        messages = tuple(RuntimeEvidenceMessage.from_dict(m) for m in messages)
        if (not messages or any(m.source_id != source_id for m in messages)
                or len({(m.session_id, m.evidence_id) for m in messages}) != len(messages)):
            raise ValueError("A unique evidence boundary for the requesting producer is required")
        storage = self._storage_manager
        intake = self._framework_ingestor
        if storage is None or intake is None:
            raise RuntimeError("Framework journal and paired StorageManager are required")
        def covered(message, archive):
            return archive is not None and any(
                PersistentStorageManager._framework_fingerprint(row)
                == PersistentStorageManager._framework_fingerprint(message.to_dict())
                for row in archive["runtime_evidence"])
        archived_framework = (storage.get_framework_preservation_confirmation()
                              if any(m.session_id is None and m.is_persistent for m in messages) else None)
        for message in messages:
            if message.evidence_type == "scientific_original_deletion":
                validate_deletion_evidence(message)
            if message.session_id is None and message.is_persistent and covered(message, archived_framework):
                continue
            if message.session_id is None or message.session_id == self._session_id:
                if not await self.await_durable_runtime_evidence(message, acceptance_window_s):
                    raise RuntimeError("Producer evidence lacks journal-backed acceptance")
            elif message.is_persistent:
                saved = storage.get_persisted_session_preservation_confirmation(message.session_id)
                if saved is None or message.to_dict() not in saved["runtime_evidence"]:
                    raise RuntimeError("Producer Session evidence lacks verified preservation")
            else:
                raise RuntimeError("Nonpersistent Session evidence requires its live acceptance scope")
        persistent = tuple(m for m in messages if m.is_persistent)
        with self._intake_lock, intake._intake_lock, storage._preservation_lock:
            if any(m.session_id is None and m.is_persistent for m in messages):
                archived_framework = storage.get_framework_preservation_confirmation()
            if any(not self.has_durable_runtime_evidence(m) and not (m.is_persistent and covered(m, archived_framework))
                   for m in messages if m.session_id is None):
                raise RuntimeError("Framework acceptance changed during boundary verification")
            if any(m.session_id is None and not covered(m, archived_framework) for m in persistent):
                if not storage._framework_evidence_write_safe():
                    raise RuntimeError("Framework archive requires authorized recovery")
                storage.write_framework_evidence_archive(self.compile_framework_runtime_evidence())
                archived_framework = storage.get_framework_preservation_confirmation()
            for message in persistent:
                saved = (archived_framework if message.session_id is None else
                         storage.get_persisted_session_preservation_confirmation(message.session_id))
                if not covered(message, saved):
                    raise RuntimeError("Scientific preservation does not cover the producer boundary")
            return {"acceptance_confirmed": True, "archival_confirmed": bool(persistent),
                    "evidence": [m.to_dict() for m in messages],
                    "archived_evidence_ids": [m.evidence_id for m in persistent],
                    "storage_participant": {"component_type": "storage_manager", "component_id": storage._component_id}}

    def _initialize_closed_sessions(self) -> None:
        """An existing directory without its ledger is uncertain, not a fresh store."""
        directory = self._closed_sessions_path.parent
        directory.parent.mkdir(parents=True, exist_ok=True)
        initialized = directory.parent / "closed_sessions.initialized"
        if initialized.exists():
            self._read_closed_sessions()
            return
        try:
            directory.mkdir()
        except FileExistsError:
            self._read_closed_sessions()
        else:
            self._write_closed_sessions([])
            with initialized.open("xb") as output:
                output.write(b"closed-sessions-v1\n")
                output.flush()
                os.fsync(output.fileno())
            self._sync_closed_session_directory(directory.parent)
            self._read_closed_sessions()

    @staticmethod
    def _validate_session_identity(session_id: str) -> None:
        if (not isinstance(session_id, str) or not session_id
                or session_id in {".", ".."}
                or any(character in session_id for character in '/\\\x00:<>"|?*')
                or session_id.endswith((".", " "))):
            raise ValueError("Session identity is not safe for deployment-local journals")

    def _read_closed_sessions(self) -> list[str]:
        if self._closed_sessions_path is None:
            return []
        try:
            initialized = self._closed_sessions_path.parent.parent / "closed_sessions.initialized"
            if initialized.read_bytes() != b"closed-sessions-v1\n":
                raise ValueError("Closed Session store identity is unconfirmed")
            data = json.loads(self._closed_sessions_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or set(data) != {"version", "sessions", "sha256"}:
                raise ValueError("Invalid closed Session records")
            sessions = data["sessions"]
            if type(data["version"]) is not int or data["version"] != 1 or not isinstance(sessions, list):
                raise ValueError("Invalid closed Session records")
            for identity in sessions:
                self._validate_session_identity(identity)
            if sessions != sorted(set(sessions)):
                raise ValueError("Conflicting closed Session records")
            content = json.dumps(sessions, ensure_ascii=True, separators=(",", ":"))
            if data["sha256"] != hashlib.sha256(content.encode("ascii")).hexdigest():
                raise ValueError("Closed Session record integrity is unconfirmed")
            return sessions
        except (OSError, ValueError, TypeError) as error:
            raise RuntimeError("Closed Session status is unconfirmed") from error

    @staticmethod
    def _sync_closed_session_directory(directory: Path) -> None:
        if os.name == "posix":
            descriptor = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)

    def _write_closed_sessions(self, sessions: list[str]) -> None:
        content = json.dumps(sessions, ensure_ascii=True, separators=(",", ":"))
        data = {"version": 1, "sessions": sessions,
                "sha256": hashlib.sha256(content.encode("ascii")).hexdigest()}
        temporary = None
        try:
            with NamedTemporaryFile(dir=self._closed_sessions_path.parent,
                                    prefix=".incomplete-", delete=False) as output:
                temporary = Path(output.name)
                output.write(json.dumps(data, sort_keys=True).encode("utf-8"))
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self._closed_sessions_path)
            temporary = None
            self._sync_closed_session_directory(self._closed_sessions_path.parent)
            # Initial publication precedes the independent initialization marker.
            if ((self._closed_sessions_path.parent.parent / "closed_sessions.initialized").exists()
                    and self._read_closed_sessions() != sessions):
                raise RuntimeError("Closed Session publication is unconfirmed")
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    @contextmanager
    def _session_admission_guard(self) -> Iterator[None]:
        """Exclude root-sharing admission and closure through their full commit."""
        with self._intake_lock:
            # Recovery calls normal intake; only this instance's owning thread
            # can reenter while its intake lock and root exclusion remain held.
            if self._closed_sessions_path is None or self._session_admission_depth:
                yield
                return
            lock = self._closed_sessions_path.parent / "publication.lock"
            try:
                handle = lock.open("xb")
            except FileExistsError as error:
                raise RuntimeError("Closed Session admission/publication is unresolved") from error
            self._session_admission_depth = 1
            try:
                yield
            finally:
                self._session_admission_depth = 0
                handle.close()
                lock.unlink()

    def _require_open_session(self, session_id: str) -> None:
        self._validate_session_identity(session_id)
        if self._framework_ingestor is not None:
            self._verify_framework_journal()
            for message in self._framework_ingestor.accepted_runtime_evidence:
                if (message.source_id == self._component_id
                        and message.evidence_type == "service_recovery_evidence"
                        and message.payload.get("operation") == "dispose_temporary_evidence"
                        and message.payload.get("obligation", {}).get("session_id") == session_id
                        and (message.payload.get("actual_outcome") == "succeeded"
                             or (message.payload.get("checkpoint") == "attempt_recorded"
                                 and self._recovery_journal_root is not None
                                 and not (self._recovery_journal_root / f"session_{session_id}.jsonl").exists()))):
                    raise RuntimeError("Session evidence was disposed or its disposition remains unresolved")

        if self._closed_sessions_path is not None and not self._session_admission_depth:
            raise RuntimeError("Session admission requires root exclusion")
        if session_id in self._read_closed_sessions():
            raise RuntimeError("Session is durably closed/released")

    def _close_session_admission(self, session_id: str) -> None:
        if self._closed_sessions_path is None:
            raise RuntimeError("Durable closed Session storage is not configured")
        with self._session_admission_guard():
            sessions = self._read_closed_sessions()
            self._write_closed_sessions(sorted(set(sessions) | {session_id}))

    def _initialize_recovery_journal(self) -> None:
        if self._recovery_journal_path is not None:
            if self._recovery_journal_path.exists():
                self._restore_runtime_evidence()
                if self._finalized_intake is not None:
                    return
                self.receive_runtime_evidence(
                    RuntimeEvidenceMessage(
                        evidence_id=uuid4().hex,
                        session_id=self._session_id,
                        evidence_type="ingestor_recovery_evidence",
                        source_id=self._component_id,
                        payload={
                            "recovered_entry_count": len(self._accepted_runtime_evidence),
                            "recovery_time": time(),
                        },
                        is_persistent=False,
                    )
                )
            else:
                with self._recovery_journal_path.open("xb") as journal:
                    journal.flush()
                    os.fsync(journal.fileno())
                self._sync_journal_directory()

    @property
    def session_id(self) -> str | None:
        """Known Session identity for journal-backed runtime evidence intake."""
        return self._session_id

    @service_operation(new_work=True)
    def prepare_session(self, session_id: str) -> ServiceReadiness:
        """Prepare known-Session intake using deployment-local journal configuration."""
        with self._session_admission_guard():
            if self._evidence_scope != "session":
                raise RuntimeError("Framework intake has no Session binding")
            if not isinstance(session_id, str) or not session_id:
                raise ValueError("Session preparation requires a real Session identity")
            self._require_open_session(session_id)
            if self._session_id == session_id:
                if self._journal_failed or self._recovery_journal_path is None:
                    raise RuntimeError("Session journal is not ready")
                self._session_prepared = True
                return self.check_ready()
            if self._session_id is not None or self._accepted_runtime_evidence:
                raise RuntimeError("Ingestor already has Session evidence/binding")
            if self._recovery_journal_root is None:
                raise ValueError("Ingestor deployment recovery journal root is not configured")
            self._recovery_journal_root.mkdir(parents=True, exist_ok=True)
            self._session_id = session_id
            self._recovery_journal_path = self._recovery_journal_root / f"session_{session_id}.jsonl"
            self._requires_prepared_session = True
            self._session_prepared = True
            try:
                self._initialize_recovery_journal()
            except Exception:
                self._session_prepared = False
                self._journal_failed = True
                raise
            return self.check_ready()

    @service_operation()
    def abort_session_initialization(self, session_id: str) -> bool:
        """Stop prepared intake without deleting accepted evidence or journal history."""
        with self._intake_lock:
            if not isinstance(session_id, str) or not session_id:
                raise ValueError("Initialization abort requires session_id")
            if self._session_id not in {None, session_id}:
                raise RuntimeError("Initialization abort does not match Ingestor Session")
            self._session_prepared = False
            if not self._accepted_runtime_evidence and not self._kill_handoff_required:
                self._session_id = None
                self._recovery_journal_path = None
            return True

    @service_operation()
    def preserve_initial_session_record(self, session_id: str, session_record: dict) -> dict:
        """Delegate initial-record preservation to the paired persistence owner."""
        with self._session_admission_guard(), self._intake_lock:
            self._require_open_session(session_id)
            if self._session_id != session_id or not self._session_prepared or self._storage_manager is None:
                raise RuntimeError("Initial preservation requires prepared intake and paired StorageManager")
            return self._storage_manager.preserve_initial_session_record(session_id, session_record)

    @service_operation(new_work=True)
    def submit_application_progression(self, session_id: str, decision: dict, requester_id: str) -> dict:
        """Durably replace one application decision; retain compact retry protection."""
        with self._intake_lock, self._session_admission_guard():
            self._require_open_session(session_id)
            if (session_id != self._session_id or not self._session_prepared
                    or self._finalized_intake is not None or self._kill_handoff_required or self._progression_closed
                    or self._recovery_journal_path is None or self._journal_failed):
                raise RuntimeError("Application progression intake is closed")
            with self.durable_runtime_evidence_history_guard(
                    session_id, self._recovery_journal_path, self._accepted_runtime_evidence) as confirmed:
                if not confirmed:
                    raise RuntimeError("Application progression journal coverage is unconfirmed")
            record = {"session_id": session_id, "requester_id": requester_id, "decision": decision}
            identity, fingerprint = self._application_progression_identity(record, session_id)
            content = json.dumps(decision, sort_keys=True, separators=(",", ":"), allow_nan=False)
            previous = self._progression_decisions.get(identity)
            if previous is not None:
                if isinstance(previous, dict) and "applicability" not in decision:
                    matches = previous["submission"] == fingerprint
                else:
                    matches = (previous["content"] if isinstance(previous, dict) else previous) == fingerprint
                if not matches:
                    raise ValueError("Application decision identity conflicts with accepted content")
                current = self._application_progression.get(decision["occurrence_id"])
                return {"session_id": session_id, "decision_id": decision["decision_id"],
                        "accepted": True, "applicable": current is not None and current["decision_id"] == decision["decision_id"]}
            if decision["outcome"] == "confirmed":
                raise ValueError("A new confirmation requires application-prepared applicability")
            self._append_runtime_evidence(json.dumps({"application_progression": record},
                sort_keys=True, allow_nan=False))
            self._progression_decisions[identity] = self._progression_proof(decision, fingerprint)
            if decision["outcome"] is None and "applicability" not in decision:
                self._application_progression.pop(decision["occurrence_id"], None)
            else:
                self._application_progression[decision["occurrence_id"]] = json.loads(content)
            return {"session_id": session_id, "decision_id": decision["decision_id"],
                    "accepted": True, "applicable": decision["outcome"] is not None}

    @service_operation()
    def read_application_progression(self, session_id: str, *, decision=None, requester_id=None) -> dict:
        """Read only applicable decisions from the current durable Session intake."""
        with self._intake_lock:
            if session_id != self._session_id or self._journal_failed or self._recovery_journal_path is None:
                raise RuntimeError("Application progression is unavailable")
            with self.durable_runtime_evidence_history_guard(
                    session_id, self._recovery_journal_path, self._accepted_runtime_evidence) as confirmed:
                if not confirmed:
                    raise RuntimeError("Application progression journal coverage is unconfirmed")
            result = {"session_id": session_id,
                      "decisions": deepcopy(list(self._application_progression.values()))}
            if decision is not None:
                # A selective retry lookup exposes no old decision contents.
                identity = json.dumps([requester_id, decision["decision_id"]], separators=(",", ":"))
                fingerprint = hashlib.sha256(json.dumps(decision, sort_keys=True, separators=(",", ":"),
                    allow_nan=False).encode()).hexdigest()
                proof = self._progression_decisions.get(identity)
                expected = proof.get("submission") if isinstance(proof, dict) else proof
                if proof is not None and fingerprint != expected:
                    raise ValueError("Application decision identity conflicts with accepted content")
                result["previously_accepted"] = proof is not None
            return result

    @staticmethod
    def _progression_proof(decision, fingerprint):
        applicability = decision.get("applicability", {})
        submission = applicability.get("submission_fingerprint")
        if submission is None:
            return fingerprint
        if not isinstance(submission, str) or len(submission) != 64 or any(c not in "0123456789abcdef" for c in submission):
            raise ValueError("Invalid application submission fingerprint")
        return {"content": fingerprint, "submission": submission}

    @service_operation()
    def freeze_application_progression(self, session_id):
        """Fence delayed application changes before coordinated Session termination."""
        with self._intake_lock, self._session_admission_guard():
            self._require_open_session(session_id)
            if session_id != self._session_id or self._recovery_journal_path is None or self._journal_failed:
                raise RuntimeError("Progression finalization requires current durable intake")
            if not self._progression_closed:
                self._append_runtime_evidence(json.dumps({"ingestor_checkpoint": {
                    "kind": "application_progression_finality", "session_id": session_id}}))
                self._progression_closed = True
            return {"session_id": session_id, "progression_closed": True}

    @staticmethod
    def _application_progression_identity(record, session_id):
        """Validate one application decision consistently at intake and recovery boundaries."""
        if (not isinstance(record, dict) or set(record) != {"session_id", "requester_id", "decision"}
                or record["session_id"] != session_id):
            raise ValueError("Application progression journal Session mismatch")
        decision = record["decision"]
        if (not isinstance(decision, dict) or set(decision) not in (
                    {"occurrence_id", "decision_id", "outcome", "input"},
                    {"occurrence_id", "decision_id", "outcome", "input", "applicability"})
                or any(not isinstance(decision[k], str) or not decision[k] for k in ("occurrence_id", "decision_id"))
                or decision["outcome"] not in ("skipped", "satisfied", "completed", "confirmed", None)
                or (decision["outcome"] == "completed" and "applicability" not in decision)
                or ("applicability" in decision and not isinstance(decision["applicability"], dict))
                or not isinstance(record["requester_id"], str) or not record["requester_id"]
                or (decision["outcome"] == "satisfied" and (
                    not isinstance(decision["input"], dict) or set(decision["input"]) != {"reference", "provenance"}
                    or not decision["input"]["reference"] or not decision["input"]["provenance"]))
                or (decision["outcome"] != "satisfied" and decision["input"] is not None)):
            raise ValueError("Invalid application progression journal decision")
        identity = json.dumps([record["requester_id"], decision["decision_id"]], separators=(",", ":"))
        fingerprint = hashlib.sha256(json.dumps(decision, sort_keys=True, separators=(",", ":"),
            allow_nan=False).encode("utf-8")).hexdigest()
        InMemoryIngestor._progression_proof(decision, fingerprint)
        return identity, fingerprint

    @staticmethod
    def _replay_application_progression(record, session_id, current, identities):
        """Reduce temporary journal decisions without retaining an operator-choice history."""
        identity, fingerprint = InMemoryIngestor._application_progression_identity(record, session_id)
        decision = record["decision"]
        if decision["outcome"] == "confirmed":
            raise ValueError("Unprepared confirmation in application progression journal")
        proof = InMemoryIngestor._progression_proof(decision, fingerprint)
        if identity in identities:
            if identities[identity] != proof:
                raise ValueError("Conflicting application progression journal decision")
            return
        identities[identity] = proof
        if decision["outcome"] is None and "applicability" not in decision:
            current.pop(decision["occurrence_id"], None)
        else:
            current[decision["occurrence_id"]] = deepcopy(decision)

    def _require_kill_handoff(self, session_id: str) -> None:
        """Retain an admitted Kill's handoff obligation independently of archive success."""
        with self._intake_lock:
            if self._session_id != session_id:
                raise RuntimeError("Kill handoff obligation does not match Ingestor Session")
            self._kill_handoff_required = True

    def admit_kill_closeout(self, session_id: str) -> None:
        """Durably retain Kill preservation obligations before participant shutdown."""
        with self._session_admission_guard():
            if self._session_id is not None:
                self._require_open_session(self._session_id)
            if self._session_id != session_id or self._finalized_intake is not None:
                raise RuntimeError("Kill admission requires the current unfinalized Session")
            if not self._kill_handoff_required:
                if self._recovery_journal_path is None:
                    raise RuntimeError("Kill admission requires a durable journal")
                self._append_runtime_evidence(json.dumps({"ingestor_checkpoint": {
                    "kind": "kill_admission", "session_id": session_id}}, sort_keys=True))
                self._kill_handoff_required = True

    def finalize_acquisition_intake(self, marker: RuntimeEvidenceMessage, receipt: dict) -> dict:
        """Freeze exact acquisition intake after owner-side complete receipt verification."""
        with self._session_admission_guard():
            if self._session_id is not None:
                self._require_open_session(self._session_id)
            if self._finalized_intake is not None:
                if self._finalized_intake["marker"] != marker.to_dict():
                    raise RuntimeError("A different completion marker cannot replace finalized intake")
                return self.finalized_acquisition_intake(marker.session_id)
            if (self._kill_handoff_required or marker.session_id != self._session_id
                    or marker.evidence_type != "acquisition_evidence_completion"
                    or receipt.get("session_id") != self._session_id
                    or receipt.get("evidence_id") != marker.evidence_id
                    or receipt.get("durable_receipt_confirmed") is not True
):
                raise RuntimeError("Finalization requires matching complete durable acquisition receipt")
            with self.durable_runtime_evidence_history_guard(self._session_id,
                    self._recovery_journal_path, self._accepted_runtime_evidence) as confirmed:
                if not confirmed or not self.has_durable_runtime_evidence(marker):
                    raise RuntimeError("Finalization journal coverage is unconfirmed")
                checkpoint = {"kind": "acquisition_finality", "session_id": self._session_id,
                    "marker": marker.to_dict(), "receipt": deepcopy(receipt),
                    "evidence_ids": list(self._accepted_evidence_content)}
                self._append_runtime_evidence(json.dumps({"ingestor_checkpoint": checkpoint},
                    sort_keys=True, allow_nan=False))
                self._finalized_intake = checkpoint
                return deepcopy(checkpoint)

    def finalized_acquisition_intake(self, session_id: str) -> dict | None:
        """Read exact journal-confirmed finality, never an in-memory flag alone."""
        with self._intake_lock:
            if session_id != self._session_id or self._finalized_intake is None:
                return None
            with self.durable_runtime_evidence_history_guard(session_id,
                    self._recovery_journal_path, self._accepted_runtime_evidence) as confirmed:
                if not confirmed:
                    raise RuntimeError("Finalized acquisition journal is unconfirmed")
                return deepcopy(self._finalized_intake)

    def preserve_session_closeout(self, session_id: str, *, mode: str, session_record: dict,
                                  controller_evidence: list[dict], uncertainties: list[dict]) -> dict:
        """Preserve owner-verified complete or explicitly partial intake with the paired storage owner."""
        storage = self._storage_manager
        if storage is None:
            raise RuntimeError("Closeout requires the configured shared-process StorageManager")
        with self._intake_lock, self.durable_runtime_evidence_history_guard(
                session_id, self._recovery_journal_path, self._accepted_runtime_evidence) as confirmed:
            if not confirmed:
                raise RuntimeError("Closeout journal coverage is unconfirmed")
            if mode not in {"normal", "kill"}:
                raise ValueError("Unknown Session closeout mode")
            if mode == "normal" and self._finalized_intake is None:
                raise RuntimeError("Normal closeout requires finalized acquisition intake")
            if mode == "kill" and (not self._kill_handoff_required or self._finalized_intake is not None):
                raise RuntimeError("Partial Kill requires its admitted preservation obligation")
            if session_record.get("accepted_session_config", {}).get("session_id") != session_id:
                raise ValueError("Closeout Session Record identity mismatch")
            compiled = self.compile_persistent_runtime_evidence()
            actual = {m.evidence_id: m.to_dict() for m in self._accepted_runtime_evidence}
            if mode == "normal" and any(actual.get(m.get("evidence_id")) != m for m in controller_evidence):
                raise RuntimeError("Required Controller evidence is not durably accepted")
            with storage.session_preservation_guard(session_id):
                current = storage.get_persisted_session_preservation_confirmation(session_id)
                if current is None:
                    record = deepcopy(session_record)
                    record["application_progression"] = deepcopy(list(self._application_progression.values()))
                    record.update(runtime_evidence=[m.to_dict() for m in compiled["runtime_evidence"]],
                                  runtime_evidence_audit=[])
                    if mode == "normal":
                        storage.write_acquisition_stage(session_id, compiled,
                            receipt=self._finalized_intake["receipt"],
                            acquisition_marker=self._finalized_intake["marker"], **record)
                    else:
                        uncertainties = deepcopy(uncertainties) + [{"evidence_id": m.get("evidence_id"),
                            "acceptance_confirmed": False, "reason": "Controller publication is unconfirmed"}
                            for m in controller_evidence if actual.get(m.get("evidence_id")) != m]
                        storage.write_kill_acquisition_stage(session_id, compiled,
                            uncertainties=uncertainties, **record)
                    storage.write_artifact_collection_handoff(session_id,
                        self.compile_artifact_collection_handoff(session_id))
                result = self.read_session_closeout(session_id)
                self._write_recovery_checkpoint({"session_id": session_id, "preservation_confirmed": True,
                    "summary": result["compilation_summary"]})
                return result

    def read_session_closeout(self, session_id: str) -> dict:
        """Reconcile exact current journal, finalized audit, archive and handoff coverage."""
        storage = self._storage_manager
        if storage is None:
            raise RuntimeError("Closeout readback requires the paired StorageManager")
        if self._session_id is None:
            return self._read_saved_closeout(session_id)
        with self._intake_lock, self.durable_runtime_evidence_history_guard(
                session_id, self._recovery_journal_path, self._accepted_runtime_evidence) as confirmed:
            if not confirmed:
                raise RuntimeError("Current closeout journal coverage is unconfirmed")
            with storage.session_preservation_guard(session_id):
                current = storage.get_persisted_session_preservation_confirmation(session_id)
                compiled = self.compile_persistent_runtime_evidence()
                origins = set((current or {}).get("compilation_summary", {}).get("runtime_evidence_origins", {}).get("ingestor", []))
                if (current is None or [m for m in current["runtime_evidence"] if m["evidence_id"] in origins]
                        != [v.to_dict() for v in compiled["runtime_evidence"]]
                        or current["session_record"].get("application_progression", []) != list(self._application_progression.values())
                        or current["artifact_collection_handoff"] != self.compile_artifact_collection_handoff(session_id)):
                    raise RuntimeError("Current closeout preservation does not cover intake")
                normal = self._finalized_intake is not None
                summary = current["compilation_summary"]
                if normal:
                    if (summary.get("stage_a_complete") is not True
                            or summary.get("acquisition_evidence_completion", {}).get("evidence_id")
                                != self._finalized_intake["marker"]["evidence_id"]
                            or summary["acquisition_evidence_completion"].get("receipt")
                                != self._finalized_intake["receipt"]):
                        raise RuntimeError("Finalized marker provenance is not preserved")
                elif not summary.get("kill_preservation", {}).get("preservation_confirmed"):
                    raise RuntimeError("Partial Kill preservation is unconfirmed")
                return deepcopy({"session_id": session_id, "storage_id": storage._component_id,
                    "preservation_confirmed": True, "acquisition_preservation_eligible": normal,
                    "finalized_intake": ({k: v for k, v in self._finalized_intake.items() if k != "evidence_ids"}
                                         if self._finalized_intake is not None else None),
                    "runtime_evidence": current["runtime_evidence"],
                    "compilation_summary": summary, "session_record": current["session_record"],
                    "artifact_collection_handoff": current["artifact_collection_handoff"]})

    def _closeout_confirmation(self, closeout: dict, expected: dict | None = None) -> dict:
        """Project verified owner readback, comparing supplied expectations locally."""
        record = closeout["session_record"]
        expected = {} if expected is None else expected
        if set(expected) - {"accepted_session_config", "final_session_status", "session_lifecycle_evidence", "controller_evidence"}:
            raise ValueError("Unknown closeout expectation")
        for name in ("accepted_session_config", "final_session_status", "session_lifecycle_evidence"):
            if name in expected and json.dumps(record.get(name), sort_keys=True, allow_nan=False) != json.dumps(expected[name], sort_keys=True, allow_nan=False):
                raise RuntimeError(f"Preserved {name} conflicts with Controller expectation")
        archived = {m["evidence_id"]: m for m in closeout["runtime_evidence"]}
        owned = expected.get("controller_evidence", [])
        covered = all(json.dumps(archived.get(m["evidence_id"]), sort_keys=True, allow_nan=False)
                      == json.dumps(m, sort_keys=True, allow_nan=False) for m in owned)
        summary = closeout["compilation_summary"]
        return {"session_id": closeout["session_id"], "storage_id": closeout["storage_id"],
                "preservation_confirmed": closeout["preservation_confirmed"],
                "acquisition_preservation_eligible": closeout["acquisition_preservation_eligible"],
                "finalized_intake": deepcopy(closeout["finalized_intake"]),
                "configuration_confirmed": "accepted_session_config" in expected,
                "terminal_confirmed": all(k in expected for k in ("final_session_status", "session_lifecycle_evidence")),
                "controller_evidence_confirmed": "controller_evidence" in expected and covered,
                "final_session_status": deepcopy(record.get("final_session_status")),
                "archive_closed": summary.get("archive_closed") is True,
                "kill_preservation": deepcopy(summary.get("kill_preservation"))}

    def _read_saved_closeout(self, session_id: str) -> dict:
        """Use permanent proof for closed intake, retaining journals when proof is absent."""
        self._validate_session_identity(session_id)
        with self._session_admission_guard():
            if session_id in self._read_closed_sessions():
                with self._storage_manager.session_preservation_guard(session_id):
                    current = self._storage_manager.get_persisted_session_preservation_confirmation(session_id)
                    if current is None:
                        raise RuntimeError("Saved preservation is unconfirmed")
                    summary = current["compilation_summary"]
                    # Existing archives without permanent receipt provenance still
                    # require their journal; never backfill or rewrite them here.
                    if (summary.get("stage_a_complete") is False
                            or "receipt" in summary.get("acquisition_evidence_completion", {})):
                        return self._read_permanent_closeout(session_id)
            return self._read_journal_closeout(session_id)

    def _read_permanent_closeout(self, session_id: str) -> dict:
        """Verify closed terminal intake solely from current permanent Session products."""
        self._validate_session_identity(session_id)
        with self._session_admission_guard():
            if session_id not in self._read_closed_sessions() or self._session_id == session_id:
                raise RuntimeError("Terminal Ingestor binding release is unconfirmed")
            storage = self._storage_manager
            if not isinstance(storage, PersistentStorageManager):
                raise RuntimeError("Paired StorageManager preservation is required")
            with storage.session_preservation_guard(session_id):
                current = storage.get_persisted_session_preservation_confirmation(session_id)
                if current is None:
                    raise RuntimeError("Permanent closeout preservation is unconfirmed")
                record = current["session_record"]
                state = (record.get("final_session_status") or {}).get("state")
                lifecycle = record.get("session_lifecycle_evidence", [])
                if (state not in {"completed", "failed", "aborted"}
                        or not lifecycle or lifecycle[-1].get("to_state") != state):
                    raise RuntimeError("Permanent terminal Session state is unconfirmed")
                summary = current["compilation_summary"]
                normal = summary.get("stage_a_complete") is True
                finality = None
                if normal:
                    provenance = summary.get("acquisition_evidence_completion", {})
                    receipt = provenance.get("receipt")
                    marker = provenance.get("marker")
                    if marker is None:
                        marker = next((m for m in current["runtime_evidence"]
                            if m["evidence_id"] == provenance.get("evidence_id")
                            and m["evidence_type"] == "acquisition_evidence_completion"), None)
                    if (not isinstance(marker, dict) or summary.get("kill_preservation") is not None
                            or not isinstance(receipt, dict)
                            or receipt.get("session_id") != session_id
                            or receipt.get("evidence_id") != marker.get("evidence_id")
                            or receipt.get("durable_receipt_confirmed") is not True):
                        raise RuntimeError("Permanent normal-finalization provenance is unconfirmed")
                    parsed = RuntimeEvidenceMessage.from_dict(marker)
                    if parsed.session_id != session_id or parsed.evidence_type != "acquisition_evidence_completion":
                        raise RuntimeError("Permanent marker identity is inconsistent")
                    finality = {"kind": "acquisition_finality", "session_id": session_id,
                        "marker": marker, "receipt": receipt}
                else:
                    kill = summary.get("kill_preservation", {})
                    if (state not in {"aborted", "failed"} or summary.get("stage_a_complete") is not False
                            or summary.get("acquisition_evidence_completion") is not None
                            or kill.get("preservation_confirmed") is not True
                            or kill.get("complete_receipt_confirmed") is not False
                            or not isinstance(kill.get("uncertainties"), list)):
                        raise RuntimeError("Permanent partial-Kill preservation is unconfirmed")
                return deepcopy({"session_id": session_id, "storage_id": storage._component_id,
                    "preservation_confirmed": True, "acquisition_preservation_eligible": normal,
                    "finalized_intake": finality, "compilation_summary": summary,
                    "runtime_evidence": current["runtime_evidence"], "session_record": record,
                    "artifact_collection_handoff": current["artifact_collection_handoff"]})

    def _read_journal_closeout(self, session_id: str) -> dict:
        """Verify a known saved scope without restoring an active Session or adding recovery intake."""
        if self._recovery_journal_root is None or not isinstance(session_id, str) or not session_id:
            raise RuntimeError("Known-Session journal configuration is required for restart readback")
        if any(c in session_id for c in '/\\\x00:') or session_id in {".", ".."}:
            raise ValueError("Invalid Session journal identity")
        with self._intake_lock, self._storage_manager.session_preservation_guard(session_id):
            current = self._storage_manager.get_persisted_session_preservation_confirmation(session_id)
            if current is None:
                raise RuntimeError("Saved preservation is unconfirmed")
            messages, finality, kill = {}, None, False
            with (self._recovery_journal_root / f"session_{session_id}.jsonl").open("rb") as journal:
                before = os.fstat(journal.fileno())
                for line in journal:
                    data = json.loads(line)
                    if "recovery_snapshot" in data:
                        if set(data) != {"recovery_snapshot"}:
                            raise ValueError("Saved recovery snapshot contains unrelated journal content")
                        envelope = data["recovery_snapshot"]
                        state = envelope["state"]
                        if (messages or finality is not None or state["scope"] != "session"
                                or state["session_id"] != session_id
                                or PersistentStorageManager._framework_fingerprint(state) != envelope["sha256"]
                                or state["qualification"].get("preservation_confirmed") is not True):
                            raise ValueError("Saved recovery snapshot is inconsistent")
                        for identity, content in state["content"]:
                            evidence = RuntimeEvidenceMessage.from_dict(json.loads(content))
                            if identity != evidence.evidence_id or evidence.session_id != session_id or identity in messages:
                                raise ValueError("Saved snapshot evidence is inconsistent")
                            messages[identity] = evidence.to_dict()
                        finality, kill = state["finality"], state["kill_required"]
                    elif "ingestor_checkpoint" in data:
                        checkpoint = data["ingestor_checkpoint"]
                        if checkpoint.get("session_id") != session_id:
                            raise ValueError("Saved checkpoint Session mismatch")
                        if checkpoint.get("kind") == "kill_admission" and finality is None:
                            kill = True
                        elif checkpoint.get("kind") == "acquisition_finality" and finality is None and not kill:
                            finality = checkpoint
                        else:
                            raise ValueError("Saved closeout checkpoint is conflicting")
                    else:
                        evidence = RuntimeEvidenceMessage.from_dict(data)
                        if finality is not None or evidence.session_id != session_id:
                            raise ValueError("Saved acquisition interval changed")
                        old = messages.setdefault(evidence.evidence_id, evidence.to_dict())
                        if old != evidence.to_dict():
                            raise ValueError("Saved evidence identity conflict")
                after = os.fstat(journal.fileno())
                if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                    raise RuntimeError("Saved journal changed during readback")
            origins = set(current["compilation_summary"].get("runtime_evidence_origins", {}).get("ingestor", []))
            if [m for m in current["runtime_evidence"] if m["evidence_id"] in origins] != [m for m in messages.values() if m["is_persistent"]]:
                raise RuntimeError("Saved journal evidence is not completely preserved")
            summary = current["compilation_summary"]
            if finality is not None:
                if (finality.get("evidence_ids") != list(messages)
                        or finality.get("marker") != messages.get(finality.get("receipt", {}).get("evidence_id"))
                        or finality.get("marker", {}).get("session_id") != session_id
                        or finality.get("marker", {}).get("evidence_type") != "acquisition_evidence_completion"
                        or finality.get("receipt", {}).get("session_id") != session_id
                        or finality.get("receipt", {}).get("durable_receipt_confirmed") is not True
                        or summary.get("stage_a_complete") is not True
                        or summary.get("acquisition_evidence_completion", {}).get("evidence_id")
                            != finality["receipt"]["evidence_id"]
                        or summary.get("acquisition_evidence_completion", {}).get("receipt")
                            != finality.get("receipt")):
                    raise RuntimeError("Saved finalized intake coverage is unconfirmed")
            elif not kill or not summary.get("kill_preservation", {}).get("preservation_confirmed"):
                raise RuntimeError("Saved partial Kill obligation is unconfirmed")
            return deepcopy({"session_id": session_id, "storage_id": self._storage_manager._component_id,
                "preservation_confirmed": True, "acquisition_preservation_eligible": finality is not None,
                "finalized_intake": ({k: v for k, v in finality.items() if k != "evidence_ids"}
                                     if finality is not None else None), "compilation_summary": summary,
                "runtime_evidence": current["runtime_evidence"], "session_record": current["session_record"],
                "artifact_collection_handoff": current["artifact_collection_handoff"]})

    @service_operation()
    def retire_recovery_journal(self, session_id: str) -> bool:
        """Retire one released terminal Session journal only after permanent verification."""
        self._validate_session_identity(session_id)
        with self._session_admission_guard():
            if self._evidence_scope != "session" or self._recovery_journal_root is None:
                raise RuntimeError("Session journal retirement requires the deployment journal root")
            storage = self._storage_manager
            if not isinstance(storage, PersistentStorageManager):
                raise RuntimeError("Journal retirement requires the paired StorageManager")
            with storage.session_preservation_guard(session_id):
                permanent = self._read_permanent_closeout(session_id)
                path = self._recovery_journal_root / f"session_{session_id}.jsonl"
                if os.path.lexists(path):
                    before = path.lstat()
                    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                            or path.resolve().parent != self._recovery_journal_root.resolve()):
                        raise RuntimeError("Retirement target is not an isolated local Session journal")
                    # Corruption or mismatching history is not ordinary retirement
                    # and must not silently become Decision 350 terminal deletion.
                    if self._read_journal_closeout(session_id) != permanent:
                        raise RuntimeError("Journal and permanent closeout proof conflict")
                    after = path.lstat()
                    if any(getattr(before, key) != getattr(after, key) for key in
                           ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_mode", "st_nlink")):
                        raise RuntimeError("Journal changed before retirement")
                    path.unlink()
                checkpoint = path.with_suffix(path.suffix + ".checkpoint.json")
                if os.path.lexists(checkpoint):
                    metadata = checkpoint.lstat()
                    if (not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1
                            or checkpoint.resolve().parent != self._recovery_journal_root.resolve()):
                        raise RuntimeError("Retirement checkpoint is not an isolated local file")
                    checkpoint.unlink()
                # A retry after unlink but failed synchronization must reverify
                # all permanent proof before confirming the already-absent file.
                self._sync_closed_session_directory(self._recovery_journal_root)
                if os.path.lexists(path):
                    raise RuntimeError("Journal retirement is unconfirmed")
                return True

    def preserve_terminal_session_record(self, session_id: str, session_record: dict) -> dict:
        """Persist Controller-owned terminal lifecycle without changing acquisition evidence."""
        with self._intake_lock:
            before = self.read_session_closeout(session_id)
            old = before["session_record"]
            lifecycle = session_record.get("lifecycle_evidence", [])
            status = session_record.get("final_session_status") or {}
            if (session_record.get("accepted_session_config") != old["accepted_session_config"]
                    or status.get("state") not in {"completed", "failed", "aborted"}
                    or not lifecycle or lifecycle[-1].get("to_state") != status["state"]
                    or lifecycle[:len(old["session_lifecycle_evidence"])] != old["session_lifecycle_evidence"]):
                raise RuntimeError("Terminal Session Record conflicts with preserved lifecycle")
            if (old.get("final_session_status") or {}).get("state") in {"completed", "failed", "aborted"}:
                if (old["final_session_status"] != status or old["session_lifecycle_evidence"] != lifecycle):
                    raise RuntimeError("Terminal Session history cannot be replaced")
                if status["state"] == "completed" and self._session_id == session_id and self._finalized_intake is not None:
                    self._write_recovery_checkpoint({"session_id": session_id, "preservation_confirmed": True,
                        "summary": before["compilation_summary"]})
                return before
            if not before["acquisition_preservation_eligible"]:
                raise RuntimeError("Partial Kill terminal history is immutable")
            record = deepcopy(session_record)
            record["application_progression"] = deepcopy(before["session_record"].get("application_progression", []))
            if self._session_id is None:
                archived = self._storage_manager.get_persisted_session_preservation_confirmation(session_id)
                origins = set(archived["compilation_summary"]["runtime_evidence_origins"]["ingestor"])
                record.update(runtime_evidence=[m for m in archived["runtime_evidence"] if m["evidence_id"] in origins],
                              runtime_evidence_audit=[])
            else:
                compiled = self.compile_persistent_runtime_evidence()
                record.update(runtime_evidence=[m.to_dict() for m in compiled["runtime_evidence"]],
                              runtime_evidence_audit=[])
            self._storage_manager.write_final_session_record(session_id, **record)
            result = self.read_session_closeout(session_id)
            if status["state"] == "completed" and self._session_id == session_id and self._finalized_intake is not None:
                self._write_recovery_checkpoint({"session_id": session_id, "preservation_confirmed": True,
                    "summary": result["compilation_summary"]})
            return result

    @service_operation()
    def release_session(
        self, session_id: str, *, storage_manager: PersistentStorageManager | None = None,
    ) -> bool:
        """Release confirmed terminal evidence, or an empty binding, without deleting its journal."""
        with self._session_admission_guard(), ExitStack() as preservation:
            if not isinstance(session_id, str) or not session_id:
                raise ValueError("Session release requires session_id")
            if self._session_id != session_id:
                raise RuntimeError("Session release does not match Ingestor Session")
            if self._journal_failed:
                raise RuntimeError("Recovery journal integrity is unresolved")
            storage = storage_manager if storage_manager is not None else self._storage_manager
            confirmation = (preservation.enter_context(storage.session_preservation_guard(session_id))
                            if isinstance(storage, PersistentStorageManager) else None)
            partial_kill = (self._kill_handoff_required or (confirmation is not None
                            and confirmation["compilation_summary"].get("kill_preservation") is not None))
            if (self._accepted_runtime_evidence or self._runtime_evidence_audit or self._progression_decisions
                    or partial_kill or confirmation is not None):
                if not isinstance(storage, PersistentStorageManager):
                    raise RuntimeError("Evidence preservation confirmation is required before release")
                # Lock order is intake -> root exclusion -> storage; retain all
                # through preservation validation, closure and binding retirement.
                if confirmation is None:
                    raise RuntimeError("Evidence preservation confirmation is unavailable")
                if self._kill_handoff_required and confirmation["compilation_summary"].get("kill_preservation") is None:
                    raise RuntimeError("Kill preservation confirmation is unavailable")
                record = confirmation["session_record"]
                state = (record.get("final_session_status") or {}).get("state")
                lifecycle = record.get("session_lifecycle_evidence", [])
                if (record.get("accepted_session_config", {}).get("session_id") != session_id
                        or state not in {"completed", "failed", "aborted"}
                        or not lifecycle or lifecycle[-1].get("to_state") != state):
                    raise RuntimeError("Terminal Session completion evidence is unconfirmed")
                compiled = self.compile_persistent_runtime_evidence()
                origins = confirmation["compilation_summary"].get("runtime_evidence_origins")
                acquisition = (confirmation["runtime_evidence"] if origins is None else
                               [item for item in confirmation["runtime_evidence"] if item["evidence_id"] in origins["ingestor"]])
                if (acquisition
                        != [item.to_dict() for item in compiled["runtime_evidence"]]
):
                    raise RuntimeError("Archive confirmation does not cover current runtime intake")
                if partial_kill or any(message.evidence_type == "acquisition_evidence_completion"
                                       for message in self._accepted_runtime_evidence):
                    if json.dumps(storage.read_artifact_collection_handoff(session_id), sort_keys=True) != json.dumps(
                            self.compile_artifact_collection_handoff(session_id), sort_keys=True):
                        raise RuntimeError("Durable artifact handoff does not cover current Session manifests")
                if self._recovery_journal_path is not None:
                    with self.durable_runtime_evidence_history_guard(
                            session_id, self._recovery_journal_path,
                            self._accepted_runtime_evidence) as confirmed:
                        if not confirmed:
                            raise RuntimeError("Session release journal coverage is unconfirmed")
                self._close_session_admission(session_id)
            self._session_prepared = False
            self._session_id = None
            self._kill_handoff_required = False
            self._finalized_intake = None
            self._recovery_checkpoint = None
            self._recovery_journal_path = None
            self._accepted_evidence_content.clear()
            self._accepted_runtime_evidence = ()
            self._application_progression = {}
            self._progression_decisions = {}
            self._progression_closed = False
            self._runtime_evidence_audit = ()
            return True

    def has_durable_runtime_evidence(self, evidence: RuntimeEvidenceMessage) -> bool:
        """Confirm exact journal-backed acceptance, not publication or final archival."""
        with self._intake_lock:
            if evidence.session_id is None and self._evidence_scope == "session":
                return (self._framework_ingestor is not None
                        and self._framework_ingestor.has_durable_runtime_evidence(evidence))
            if (self._journal_failed or self._recovery_journal_path is None
                    or evidence.session_id != self._session_id):
                return False
            return self._accepted_evidence_content.get(evidence.evidence_id) == self._evidence_content(evidence)

    @contextmanager
    def durable_runtime_evidence_history_guard(
        self, session_id: str, journal_path: str | Path,
        evidence: Iterable[RuntimeEvidenceMessage],
    ) -> Iterator[bool]:
        """Check retained Session journal coverage while preventing intake/binding changes."""
        with self._intake_lock:
            confirmed = False
            try:
                if (self._evidence_scope == "session" and self._session_id == session_id
                        and self._recovery_journal_path == Path(journal_path)
                        and not self._journal_failed and self._session_prepared):
                    required = {}
                    for item in evidence:
                        content = self._evidence_content(item)
                        if item.evidence_id in required and required[item.evidence_id] != content:
                            raise ValueError("Required evidence has conflicting content")
                        required[item.evidence_id] = content
                    remaining = dict(self._accepted_evidence_content)
                    if all(self._accepted_evidence_content.get(identity) == content
                           for identity, content in required.items()):
                        with self._recovery_journal_path.open("rb") as journal:
                            before = os.fstat(journal.fileno())
                            snapshot = self._recovery_checkpoint
                            finality_seen = deepcopy(snapshot["finality"]) if snapshot else None
                            kill_seen = snapshot["kill_required"] if snapshot else False
                            progression_closed = snapshot.get("progression_closed", False) if snapshot else False
                            progression = deepcopy(snapshot.get("application_progression", {})) if snapshot else {}
                            decisions = deepcopy(snapshot.get("progression_decisions", {})) if snapshot else {}
                            if snapshot:
                                self._require_checkpoint_boundary(journal, snapshot)
                                journal.seek(snapshot["boundary"])
                                for identity, content in snapshot["content"]:
                                    if remaining.get(identity) != content:
                                        raise ValueError("Checkpoint differs from accepted evidence")
                                    remaining.pop(identity)
                            for line in journal:
                                data = json.loads(line)
                                if "application_progression" in data:
                                    if set(data) != {"application_progression"}:
                                        raise ValueError("Invalid application progression journal envelope")
                                    if finality_seen is not None or kill_seen or progression_closed:
                                        raise ValueError("Application progression follows termination")
                                    self._replay_application_progression(data["application_progression"], session_id,
                                                                       progression, decisions)
                                    continue
                                if "ingestor_checkpoint" in data:
                                    checkpoint = data["ingestor_checkpoint"]
                                    if checkpoint.get("session_id") != session_id:
                                        raise ValueError("Journal checkpoint Session mismatch")
                                    if checkpoint.get("kind") == "application_progression_finality":
                                        progression_closed = True
                                    elif checkpoint.get("kind") == "kill_admission" and finality_seen is None:
                                        kill_seen = True
                                    elif checkpoint.get("kind") == "acquisition_finality" and finality_seen is None and not kill_seen:
                                        finality_seen = checkpoint
                                    else:
                                        raise ValueError("Conflicting journal checkpoint")
                                    continue
                                if finality_seen is not None:
                                    raise ValueError("Acquisition evidence follows finalized intake")
                                item = RuntimeEvidenceMessage.from_dict(data)
                                content = self._evidence_content(item)
                                if self._accepted_evidence_content.get(item.evidence_id) != content:
                                    raise ValueError("Journal history differs from accepted evidence")
                                remaining.pop(item.evidence_id, None)
                            after = os.fstat(journal.fileno())
                            current = self._recovery_journal_path.stat()
                            attributes = ("st_dev", "st_ino", "st_size", "st_mtime_ns")
                            confirmed = (not remaining and finality_seen == self._finalized_intake
                                and progression == self._application_progression and decisions == self._progression_decisions
                                and progression_closed == self._progression_closed
                                and (not kill_seen or self._kill_handoff_required) and all(
                                getattr(before, name) == getattr(after, name) == getattr(current, name)
                                for name in attributes))
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                confirmed = False
            # The caller commits only a readback result here, never an async operation.
            yield confirmed

    @property
    def recovery_journal_path(self) -> Path | None:
        """Explicit caller-supplied recovery journal location, not a permanent archive."""

        return self._recovery_journal_path

    def _sync_journal_directory(self) -> None:
        if os.name == "posix":
            descriptor = os.open(self._recovery_journal_path.parent, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)

    def _evidence_content(self, evidence: RuntimeEvidenceMessage) -> str:
        identities = (
            evidence.evidence_id, evidence.evidence_type, evidence.source_id
        )
        if not all(isinstance(value, str) and value for value in identities):
            raise ValueError("Runtime evidence requires nonempty string identities")
        if self._session_id is not None and evidence.session_id != self._session_id:
            raise ValueError("Runtime evidence Session does not match recovery journal")
        if self._evidence_scope == "framework" and evidence.session_id is not None:
            raise ValueError("Framework evidence must have session_id=None")
        if self._evidence_scope == "session" and not isinstance(evidence.session_id, str):
            raise ValueError("Session evidence requires session_id")
        return json.dumps(evidence.to_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False)

    def _append_runtime_evidence(self, content: str) -> None:
        if self._framework_verification_scope is not None:
            self._framework_verification_scope["valid"] = False
        if self._journal_failed:
            raise RuntimeError("Recovery journal append previously failed; restart Ingestor before further intake")
        if self._recovery_journal_path is None:
            return
        data = (content + "\n").encode("utf-8")
        try:
            with self._recovery_journal_path.open("ab") as journal:
                if journal.write(data) != len(data):
                    raise OSError("Incomplete recovery journal append")
                journal.flush()
                os.fsync(journal.fileno())
        except Exception:
            # A failed write may leave an uncertain tail; only startup reconstruction
            # may establish its integrity before further acceptance.
            self._journal_failed = True
            raise

    def _require_checkpoint_boundary(self, journal, checkpoint):
        """Bind a recovery snapshot to this exact journal and complete boundary."""
        info = os.fstat(journal.fileno())
        for parent in self._recovery_journal_path.absolute().parents:
            metadata = parent.lstat()
            if (not stat.S_ISDIR(metadata.st_mode)
                    or getattr(metadata, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
                raise ValueError("Aliased recovery journal ancestry")
        if ([info.st_dev, info.st_ino] != checkpoint["journal_identity"]
                or info.st_nlink != 1 or info.st_size < checkpoint["boundary"]
                or str(self._recovery_journal_path.absolute()) != checkpoint["journal_path"]):
            raise ValueError("Recovery checkpoint journal identity or boundary changed")
        if checkpoint["boundary"]:
            journal.seek(max(0, checkpoint["boundary"] - 4096))
            tail = journal.read(min(4096, checkpoint["boundary"]))
            if hashlib.sha256(tail).hexdigest() != checkpoint["boundary_sha256"]:
                raise ValueError("Recovery checkpoint boundary content changed")
            journal.seek(checkpoint["boundary"] - 1)
            if journal.read(1) != b"\n":
                raise ValueError("Recovery checkpoint does not end at a complete journal record")

    def _load_recovery_checkpoint(self):
        """Load a current snapshot, including the journal-replacement crash boundary."""
        path = self._recovery_journal_path.with_suffix(self._recovery_journal_path.suffix + ".checkpoint.json")
        candidates = []
        if path.exists():
            try:
                info = path.lstat()
                if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                        or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
                    raise ValueError("Aliased recovery checkpoint")
                candidates.append(PersistentStorageManager._read_preservation_json(path.read_bytes()))
            except (OSError, ValueError):
                pass
        with self._recovery_journal_path.open("rb") as journal:
            first = journal.readline()
        embedded = None
        try:
            entry = json.loads(first)
            embedded = entry.get("recovery_snapshot") if set(entry) == {"recovery_snapshot"} else None
            if embedded is not None:
                candidates.append(embedded)
        except (ValueError, AttributeError):
            pass
        for envelope in candidates:
            try:
                data = deepcopy(envelope["state"])
                if (set(envelope) != {"state", "sha256"}
                        or PersistentStorageManager._framework_fingerprint(data) != envelope["sha256"]
                        or data["version"] != 2 or data["scope"] != self._evidence_scope
                        or data["session_id"] != self._session_id or data["component_id"] != self._component_id):
                    raise ValueError("Invalid recovery snapshot")
                with self._recovery_journal_path.open("rb") as journal:
                    if envelope is embedded:
                        info = os.fstat(journal.fileno())
                        data.update(journal_identity=[info.st_dev, info.st_ino], boundary=len(first),
                            boundary_sha256=hashlib.sha256(first[-4096:]).hexdigest())
                    self._require_checkpoint_boundary(journal, data)
                restored = {}
                for identity, serialized in data["content"]:
                    message = RuntimeEvidenceMessage.from_dict(json.loads(serialized))
                    if (identity in restored or identity != message.evidence_id
                            or serialized != self._evidence_content(message)):
                        raise ValueError("Snapshot evidence is inconsistent")
                    restored[identity] = (serialized, message)
                records = []
                for record in data["writes"]:
                    self._validate_framework_write_record(records, record)
                    records.append(record)
                qualification = data["qualification"]
                if self._evidence_scope == "framework":
                    completion = qualification["completion"]
                    if (qualification["kind"] != "framework_archive"
                            or set(completion) != {"kind", "write_attempt_id", "storage_id", "products"}
                            or completion["kind"] != "completion"
                            or not isinstance(completion["write_attempt_id"], str) or not completion["write_attempt_id"]
                            or qualification["storage_id"] != completion["storage_id"]
                            or not isinstance(qualification["storage_root"], str)
                            or not isinstance(qualification["target_month"], str)
                            or re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", qualification["target_month"]) is None
                            or set(completion["products"]) != {"runtime_evidence.jsonl", "compilation_summary.json"}
                            or any(not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None
                                   for value in completion["products"].values())
                            or set(qualification["product_identities"]) != set(completion["products"])
                            or any(len(identity) != 4 or any(type(n) is not int for n in identity)
                                   for identity in qualification["product_identities"].values())
                            or not isinstance(qualification["archive_fingerprint"], str)
                            or re.fullmatch(r"[0-9a-f]{64}", qualification["archive_fingerprint"]) is None):
                        raise ValueError("Snapshot lacks qualifying durable archival completion")
                elif (qualification.get("session_id") != self._session_id
                      or not (qualification.get("preservation_confirmed") is True
                              and isinstance(qualification.get("summary"), dict))):
                    raise ValueError("Snapshot lacks confirmed Session preservation")
                if self._evidence_scope == "session" and data["finality"] is not None:
                    self._validate_recovery_finality(data["finality"], dict(data["content"]))
                if self._evidence_scope == "framework" and (data["finality"] is not None or data["kill_required"]):
                    raise ValueError("Framework snapshot contains Session finality")
                self._recovery_checkpoint = data
                return data, restored, []
            except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
                continue
        self._recovery_checkpoint = None
        return None

    def _validate_recovery_finality(self, checkpoint, content):
        """Reconcile finalized intake with the exact accepted marker and receipt."""
        marker = RuntimeEvidenceMessage.from_dict(checkpoint["marker"])
        receipt = checkpoint["receipt"]
        if (checkpoint["session_id"] != self._session_id or checkpoint["kind"] != "acquisition_finality"
                or checkpoint["evidence_ids"] != list(content)
                or content.get(marker.evidence_id) != self._evidence_content(marker)
                or marker.evidence_type != "acquisition_evidence_completion"
                or receipt.get("session_id") != self._session_id
                or receipt.get("evidence_id") != marker.evidence_id
                or receipt.get("durable_receipt_confirmed") is not True):
            raise ValueError("Finalized journal coverage is inconsistent")

    def _write_recovery_checkpoint(self, qualification):
        """Publish a snapshot before replacing the journal with a self-contained copy."""
        if self._recovery_journal_path is None or self._journal_failed:
            return
        with self._intake_lock:
            journal_path = self._recovery_journal_path
            path = journal_path.with_suffix(journal_path.suffix + ".checkpoint.json")
            info = journal_path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("Aliased recovery journal")
            state = {"version": 2, "scope": self._evidence_scope, "session_id": self._session_id,
                "component_id": self._component_id, "journal_path": str(journal_path.absolute()),
                "journal_identity": [info.st_dev, info.st_ino], "boundary": info.st_size,
                "content": list(self._accepted_evidence_content.items()), "audit": [],
                "writes": deepcopy(self._framework_write_records), "finality": deepcopy(self._finalized_intake),
                "kill_required": self._kill_handoff_required, "qualification": qualification}
            state.update(application_progression=deepcopy(self._application_progression),
                         progression_decisions=deepcopy(self._progression_decisions), progression_closed=self._progression_closed)
            with journal_path.open("rb") as journal:
                journal.seek(max(0, info.st_size - 4096))
                state["boundary_sha256"] = hashlib.sha256(journal.read(min(4096, info.st_size))).hexdigest()
                self._require_checkpoint_boundary(journal, state)
            if os.path.lexists(path):
                metadata = path.lstat()
                if (not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1
                        or getattr(metadata, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
                    raise ValueError("Aliased recovery checkpoint")
            envelope = {"state": state, "sha256": PersistentStorageManager._framework_fingerprint(state)}
            temporary = None
            try:
                with NamedTemporaryFile(dir=path.parent, prefix=".incomplete-checkpoint-", delete=False) as output:
                    temporary = Path(output.name)
                    output.write(json.dumps(envelope, separators=(",", ":"), allow_nan=False).encode("utf-8"))
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(temporary, path)
                temporary = None
                self._sync_journal_directory()
                # Either old journal + published snapshot or the self-contained new
                # journal can recover; no two-file atomic replacement is assumed.
                with NamedTemporaryFile(dir=path.parent, prefix=".incomplete-checkpoint-", delete=False) as output:
                    temporary = Path(output.name)
                    line = (json.dumps({"recovery_snapshot": envelope}, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
                    output.write(line)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(temporary, journal_path)
                temporary = None
                self._sync_journal_directory()
                info = journal_path.stat()
                state.update(journal_identity=[info.st_dev, info.st_ino], boundary=len(line),
                    boundary_sha256=hashlib.sha256(line[-4096:]).hexdigest())
                self._recovery_checkpoint = state
                self._runtime_evidence_audit = ()
            except BaseException:
                self._journal_failed = True
                raise
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)

    def _checkpoint_framework_recovery(self, partitions):
        """Retire completed archive state while retaining current maintenance obligations."""
        intake = self._framework_ingestor
        with self.framework_journal_guard():
            records = intake._framework_write_records
            completed = {r["write_attempt_id"] for r in records if r["kind"] == "completion"}
            if any(r["kind"] == "intent" and r["write_attempt_id"] not in completed for r in records):
                return
            completion = next((r for r in reversed(records) if r["kind"] == "completion"), None)
            if completion is None:
                confirmed = self._storage_manager.get_framework_preservation_confirmation(checkpoint_prefix=True)
                if confirmed is None or "checkpoint_coverage" not in confirmed:
                    return
                qualification = confirmed["checkpoint_coverage"]
            else:
                intent = next(r for r in records if r["kind"] == "intent"
                              and r["write_attempt_id"] == completion["write_attempt_id"])
                directory = self._storage_manager._storage_root / "framework/evidence" / intent["target_month"]
                qualification = {"kind": "framework_archive", "completion": deepcopy(completion),
                    "storage_id": intent["storage_id"], "storage_root": intent["storage_root"],
                    "target_month": intent["target_month"],
                    "archive_fingerprint": self._storage_manager._framework_archive_confirmation,
                    "product_identities": {name: [getattr((directory / name).stat(), key) for key in
                        ("st_dev", "st_ino", "st_size", "st_mtime_ns")] for name in intent["products"]}}
            interface = getattr(self, "_maintenance", None)
            storage_interface = getattr(self._storage_manager, "_maintenance", None)
            interfaces = tuple(owner for owner in (interface, storage_interface) if owner is not None)
            required = tuple(message for owner in interfaces for message in owner.required_evidence())
            keep = {(m.session_id, m.evidence_id) for m in required}
            owned = {self._component_id, intake._component_id, *(owner.participant.component_id for owner in interfaces)}
            if interface is None:
                # Startup continuation precedes maintenance reconstruction. Only
                # that owner can retire its dependency/authorization state.
                if intake._recovery_checkpoint is not None:
                    keep.update((None, identity) for identity, _ in intake._recovery_checkpoint["content"])
                keep.update((m.session_id, m.evidence_id) for m in intake._accepted_runtime_evidence
                            if not m.is_persistent and m.source_id in owned
                            and m.evidence_type != "ingestor_recovery_evidence")
            released = {participant.component_id for participant, confirmation in
                        (interface._dependent_confirmations.items() if interface is not None else ())
                        if confirmation is not None and participant not in interface._dependent_conflicts}
            # Unknown or still-active producers may retain operational proof that
            # their owner has not yet released. Archival alone cannot retire it.
            keep.update((m.session_id, m.evidence_id) for m in intake._accepted_runtime_evidence
                        if not m.is_persistent and m.source_id not in owned | released)
            retained = tuple(m for m in intake._accepted_runtime_evidence if (m.session_id, m.evidence_id) in keep)
            identities = {m.evidence_id for m in retained}
            missing = {m.evidence_id: m for m in required if m.is_persistent and m.evidence_id not in identities}
            if missing:
                archive = self._storage_manager.get_framework_preservation_confirmation()
                if archive is None or any(not any(
                        PersistentStorageManager._framework_fingerprint(m.to_dict())
                        == PersistentStorageManager._framework_fingerprint(row)
                        for row in archive["runtime_evidence"]) for m in missing.values()):
                    return
                retained += tuple(missing.values())
            old_messages, old_content, old_writes = (intake._accepted_runtime_evidence,
                intake._accepted_evidence_content, intake._framework_write_records)
            intake._accepted_runtime_evidence = retained
            intake._accepted_evidence_content = {m.evidence_id: intake._evidence_content(m) for m in retained}
            intake._framework_write_records = []
            try:
                intake._write_recovery_checkpoint(qualification)
                for owner in interfaces:
                    owner._evidence = [m for m in owner._evidence if (m.session_id, m.evidence_id) in keep]
            except BaseException:
                intake._accepted_runtime_evidence, intake._accepted_evidence_content, intake._framework_write_records = (
                    old_messages, old_content, old_writes)
                raise

    def _restore_runtime_evidence(self) -> None:
        loaded = self._load_recovery_checkpoint()
        recovery, restored, checkpoint_audit = loaded if loaded else (None, {}, [])
        framework_audit = checkpoint_audit if self._evidence_scope == "framework" else []
        writes = deepcopy(recovery["writes"]) if recovery else []
        finality = deepcopy(recovery["finality"]) if recovery else None
        kill_required = recovery["kill_required"] if recovery else False
        progression = deepcopy(recovery.get("application_progression", {})) if recovery else {}
        decisions = deepcopy(recovery.get("progression_decisions", {})) if recovery else {}
        progression_closed = recovery.get("progression_closed", False) if recovery else False
        with self._recovery_journal_path.open("r+b") as journal:
            if recovery:
                self._require_checkpoint_boundary(journal, recovery)
                journal.seek(recovery["boundary"])
            while True:
                offset = journal.tell()
                line = journal.readline()
                if not line:
                    break
                terminated = line.endswith(b"\n")
                try:
                    text = line.decode("utf-8")
                    data = json.loads(text)
                except (UnicodeDecodeError, json.JSONDecodeError) as error:
                    truncated = False
                    if isinstance(error, UnicodeDecodeError) and error.reason == "unexpected end of data":
                        prefix = line[:error.start].decode("utf-8")
                        try:
                            json.loads(prefix)
                        except json.JSONDecodeError as prefix_error:
                            truncated = self._is_interrupted_json(prefix, prefix_error)
                    if isinstance(error, json.JSONDecodeError):
                        truncated = self._is_interrupted_json(text, error)
                    if terminated or not truncated:
                        raise ValueError("Recovery journal contains corrupt completed evidence") from error
                    # Remove only an interrupted, unaccepted final append so new
                    # evidence cannot be concatenated onto its incomplete bytes.
                    journal.truncate(offset)
                    journal.flush()
                    os.fsync(journal.fileno())
                    break
                if self._evidence_scope == "framework" and "framework_archive_write" in data:
                    if set(data) != {"framework_archive_write"}:
                        raise ValueError("Operational write proof cannot contain compiled evidence")
                    record = data["framework_archive_write"]
                    self._validate_framework_write_record(writes, record)
                    writes.append(record)
                    if not terminated:
                        journal.write(b"\n"); journal.flush(); os.fsync(journal.fileno())
                    continue
                if self._evidence_scope == "session" and "ingestor_checkpoint" in data:
                    checkpoint = data["ingestor_checkpoint"]
                    if not isinstance(checkpoint, dict) or checkpoint.get("session_id") != self._session_id:
                        raise ValueError("Invalid Session journal checkpoint")
                    if checkpoint.get("kind") == "application_progression_finality":
                        progression_closed = True
                    elif checkpoint.get("kind") == "kill_admission" and finality is None:
                        kill_required = True
                    elif checkpoint.get("kind") == "acquisition_finality" and finality is None and not kill_required:
                        self._validate_recovery_finality(checkpoint, {key: value[0] for key, value in restored.items()})
                        finality = checkpoint
                    else:
                        raise ValueError("Conflicting Session journal checkpoint")
                    if not terminated:
                        journal.write(b"\n")
                        journal.flush()
                        os.fsync(journal.fileno())
                    continue
                if self._evidence_scope == "session" and "application_progression" in data:
                    if set(data) != {"application_progression"}:
                        raise ValueError("Invalid application progression journal envelope")
                    if finality is not None or kill_required or progression_closed:
                        raise ValueError("Application progression follows termination")
                    self._replay_application_progression(data["application_progression"], self._session_id,
                                                       progression, decisions)
                    if not terminated:
                        journal.write(b"\n"); journal.flush(); os.fsync(journal.fileno())
                    continue
                if finality is not None:
                    raise ValueError("Journal evidence follows finalized acquisition intake")
                evidence = RuntimeEvidenceMessage.from_dict(data)
                content = self._evidence_content(evidence)
                previous = restored.get(evidence.evidence_id)
                if previous is not None and previous[0] != content:
                    raise ValueError("Recovery journal contains conflicting evidence_id content")
                restored.setdefault(evidence.evidence_id, (content, evidence))
                if not terminated:
                    journal.write(b"\n")
                    journal.flush()
                    os.fsync(journal.fileno())
            # Do not expose any staged state unless the entire journal is valid.
            journal.flush()
            os.fsync(journal.fileno())
        self._framework_write_records = writes
        self._accepted_runtime_evidence = tuple(item[1] for item in restored.values())
        self._accepted_evidence_content = {key: value[0] for key, value in restored.items()}
        self._finalized_intake = finality
        self._kill_handoff_required = kill_required
        self._application_progression = progression
        self._progression_decisions = decisions
        self._progression_closed = progression_closed
        self._runtime_evidence_audit = ()

    @staticmethod
    def _is_interrupted_json(text: str, error: json.JSONDecodeError) -> bool:
        if error.pos >= len(text.rstrip()) or error.msg.startswith("Unterminated string"):
            return True
        tail = text[error.pos:]
        if error.msg == "Expecting value":
            return any(token.startswith(tail) for token in ("true", "false", "null")) or tail == "-"
        if error.msg == "Invalid \\uXXXX escape":
            return re.fullmatch(r"u[0-9a-fA-F]{0,4}", tail) is not None
        if error.msg == "Expecting ',' delimiter":
            # The decoder consumed a numeric prefix only if it immediately
            # follows a value delimiter; suffixes after completed values are corrupt.
            number = re.search(
                r"(?:^|[\[,:]\s*)(-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?)$",
                text[:error.pos],
            )
            if number is None:
                return False
            return (tail == "." and "." not in number.group(1)) or re.fullmatch(
                r"[eE][+-]?", tail
            ) is not None
        return False


    @property
    def accepted_runtime_evidence(self) -> tuple[RuntimeEvidenceMessage, ...]:
        """Accepted durable runtime evidence in intake order."""

        return self._accepted_runtime_evidence

    @property
    def runtime_evidence_audit(self) -> tuple[RuntimeEvidenceAuditRecord, ...]:
        """Audit records for durable runtime evidence intake."""

        return self._runtime_evidence_audit

    def compile_persistent_runtime_evidence(
        self,
    ) -> dict[str, tuple[RuntimeEvidenceMessage | RuntimeEvidenceAuditRecord, ...]]:
        """Return accepted persistent runtime evidence and intake audit records."""

        with self._intake_lock:
            return {
                "runtime_evidence": tuple(
                    RuntimeEvidenceMessage.from_dict(deepcopy(evidence.to_dict()))
                    for evidence in self._accepted_runtime_evidence
                    if evidence.is_persistent
                ),
            }

    def compile_artifact_collection_handoff(self, session_id: str) -> dict[str, Any]:
        """Select complete manifests for one Session without collecting artifact bytes."""
        selected: dict[str, ArtifactManifest] = {}
        for message in self._accepted_runtime_evidence:
            if message.session_id != session_id or message.evidence_type != ARTIFACT_MANIFEST_EVIDENCE_TYPE:
                continue
            manifest = ArtifactManifest.from_dict(message.payload)
            if manifest.session_id != session_id:
                raise ValueError("ArtifactManifest Session does not match runtime evidence")
            previous = selected.get(manifest.artifact_manifest_id)
            if previous is None or manifest.lifecycle_state == "finalized":
                selected[manifest.artifact_manifest_id] = manifest
        return {
            "session_id": session_id,
            "artifacts": [
                {"artifact_manifest": manifest.to_dict(),
                 "missing_finalization_evidence": manifest.lifecycle_state != "finalized"}
                for manifest in selected.values()
            ],
        }

    @service_operation()
    def receive_runtime_evidence(
        self,
        evidence: RuntimeEvidenceMessage,
    ) -> RuntimeEvidenceAuditRecord:
        """Journal new evidence before acceptance when configured; deduplicate intake."""

        with self._intake_lock, ExitStack() as admission:
            if evidence.evidence_type == "scientific_original_deletion":
                validate_deletion_evidence(evidence)
            if evidence.session_id is None and self._evidence_scope == "session":
                if self._framework_ingestor is None:
                    raise RuntimeError("Framework recovery journal is not configured")
                return self._framework_ingestor.receive_runtime_evidence(evidence)
            admission.enter_context(self._session_admission_guard())
            if self._evidence_scope == "session" and evidence.session_id:
                self._require_open_session(evidence.session_id)
            if self._finalized_intake is not None:
                return RuntimeEvidenceAuditRecord(0, time(), evidence.evidence_id, False, "acquisition_intake_finalized")
            if self._evidence_scope == "session" and self._requires_prepared_session and not self._session_prepared:
                raise RuntimeError("Session evidence intake is not prepared or has been aborted/released")

            accepted = bool(
                evidence.evidence_id and (evidence.session_id or self._evidence_scope == "framework")
                and evidence.evidence_type and evidence.source_id
            )
            duplicate = False
            if accepted:
                content = self._evidence_content(evidence)
                previous = self._accepted_evidence_content.get(evidence.evidence_id)
                if previous is not None and previous != content:
                    raise ValueError("Conflicting runtime evidence content for evidence_id")
                duplicate = previous is not None
                if not duplicate:
                    self._append_runtime_evidence(content)
                    evidence = RuntimeEvidenceMessage.from_dict(json.loads(content))
            audit = RuntimeEvidenceAuditRecord(
                ingest_order=len(self._accepted_runtime_evidence) + 1,
                ingest_received_at=time(),
                evidence_id=evidence.evidence_id,
                accepted=accepted,
                reason=("already_accepted" if duplicate else "accepted") if accepted else "missing_required_identity",
            )
            if accepted and not duplicate:
                self._accepted_runtime_evidence += (evidence,)
                self._accepted_evidence_content[evidence.evidence_id] = content
            if accepted and self._recovery_journal_path is not None and not self._journal_failed:
                for expected, future in self._durable_evidence_waiters.get(evidence.evidence_id, ()):
                    if expected == content:
                        future.get_loop().call_soon_threadsafe(self._confirm_acceptance_future, future)
            return audit

    def maintenance_blockers(self, ingestor, storage_manager) -> list[str]:
        """Report unpreserved Session intake; operational dependencies are explicitly configured."""
        with self._intake_lock:
            if self._journal_failed:
                return ["Recovery journal integrity is unresolved"]
            if self._framework_ingestor is not None and self._framework_ingestor._journal_failed:
                return ["Framework recovery journal integrity is unresolved"]
            if not (self._accepted_runtime_evidence or self._runtime_evidence_audit or self._progression_decisions):
                return []
            with storage_manager.session_preservation_guard(self._session_id) as confirmation:
                if confirmation is None:
                    return ["Session evidence archival is unconfirmed"]
                compiled = self.compile_persistent_runtime_evidence()
                origins = confirmation["compilation_summary"].get("runtime_evidence_origins")
                acquisition = (confirmation["runtime_evidence"] if origins is None else
                               [item for item in confirmation["runtime_evidence"] if item["evidence_id"] in origins["ingestor"]])
                if (acquisition
                        != [item.to_dict() for item in compiled["runtime_evidence"]]
                        or confirmation["session_record"].get("application_progression", []) != list(self._application_progression.values())
):
                    return ["Session intake is not completely preserved"]
            return []

    def maintenance_diagnostics(self, ingestor, storage_manager) -> dict:
        """Report retained intake/journal obligations without reconstructing or clearing them."""
        with self._intake_lock:
            interface = getattr(self, "_maintenance", None)
            blockers = self.maintenance_blockers(ingestor, storage_manager)
            return {
                "session_intake": {"session_id": self._session_id, "evidence_scope": self._evidence_scope,
                    "accepted_evidence_count": len(self._accepted_runtime_evidence),
                    "runtime_audit_count": len(self._runtime_evidence_audit),
                    "administrative_outcome": (interface._administrative_outcome({"session_id": self._session_id})
                                                if interface and self._session_id else None)},
                "journal_integrity_unconfirmed": self._journal_failed,
                "framework_journal_integrity_unconfirmed": bool(self._framework_ingestor
                                                               and self._framework_ingestor._journal_failed),
                "framework_journal_recovery": {
                    "journal_path": (str(self._framework_ingestor._recovery_journal_path)
                                     if self._framework_ingestor else None),
                    "assessment": "potentially_recoverable" if self._framework_ingestor
                        and self._framework_ingestor._journal_failed else None,
                    "recovered": False if self._framework_ingestor and self._framework_ingestor._journal_failed else None},
                "known_session_recovery": {"session_id": self._session_id,
                    "journal_path": str(self._recovery_journal_path) if self._recovery_journal_path else None,
                    "assessment": ("potentially_recoverable" if self._recovery_journal_path is not None
                                   else "administrator_intervention") if self._journal_failed else None,
                    "recovered": False if self._journal_failed else None},
                "restricted_intake": (("service readiness and Session intake" if self._journal_failed
                    or self._framework_ingestor and self._framework_ingestor._journal_failed else "Session binding release")
                    if blockers else None),
                "blocking_conditions": blockers,
            }

    async def _close_maintenance_resources(self, force: bool) -> None:
        # Journal handles are opened and closed inside individual intake operations.
        pass

    def check_ready(self) -> ServiceReadiness:
        """Report readiness, rejecting new intake after uncertain journal writes."""

        journal_failed = self._journal_failed or (
            self._framework_ingestor is not None and self._framework_ingestor._journal_failed)
        terminated = getattr(getattr(self, "_maintenance", None), "terminated", False)
        return apply_dependency_readiness(self, ServiceReadiness(
            component_id=self._component_id,
            component_type="ingestor",
            required=True,
            ready=not journal_failed and not terminated,
            reason="service_terminated" if terminated else "recovery_journal_failed" if journal_failed else "ready",
        ))


    @service_operation()
    def compile_durable_session_evidence(self, session_id: str) -> dict[str, Any]:
        """Return current journal-verified operational compilation, not archival confirmation."""
        with self._intake_lock:
            if not isinstance(session_id, str) or not session_id or session_id != self._session_id:
                raise ValueError("Compilation requires the current Ingestor Session")
            if self._recovery_journal_path is None:
                raise RuntimeError("Compilation requires a durable recovery journal")
            with self.durable_runtime_evidence_history_guard(
                    session_id, self._recovery_journal_path, self._accepted_runtime_evidence) as confirmed:
                if not confirmed:
                    raise RuntimeError("Current journal coverage is unconfirmed")
                compiled = self.compile_persistent_runtime_evidence()
                return deepcopy({"session_id": session_id, "journal_coverage_confirmed": True,
                    **{name: [item.to_dict() for item in values] for name, values in compiled.items()},
                    "artifact_collection_handoff": self.compile_artifact_collection_handoff(session_id)})
