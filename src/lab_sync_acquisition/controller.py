"""Sequential single-session Controller v1 orchestration."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, replace
from functools import wraps
from pathlib import Path
from threading import RLock
from typing import Any, Iterable, TYPE_CHECKING
from collections.abc import Mapping
from uuid import uuid4

from lab_sync_acquisition.acquisition_health import HealthInterpretationEvidence
from lab_sync_acquisition.acquisition_node import AcquisitionNode
from lab_sync_acquisition.closed_loop import experiment_closed_loop_grants
from lab_sync_acquisition.communication import (
    GroupCommandOutcome,
    RuntimeEvidenceMessage,
    RuntimeCommandResultMessage,
    RuntimeParticipant,
    build_runtime_subject,
)
from lab_sync_acquisition.device_adapter import DeviceReadiness
from lab_sync_acquisition.device import DeviceDeclaration
from lab_sync_acquisition.experiment_runtime import (
    ActiveExperimentRuntimeContext,
    ExperimentRuntimeHealthMapping,
)
from lab_sync_acquisition.ingestor import InMemoryIngestor
from lab_sync_acquisition.service_readiness import ServiceReadiness, apply_dependency_readiness
from lab_sync_acquisition.local_storage import validate_storage_capacity, validate_deletion_operation
from lab_sync_acquisition.session import (
    ExpectedParticipant,
    Session,
    SessionConfig,
    SessionState,
    ScientificOutputSelection,
    ExperimentConfiguration,
)
from lab_sync_acquisition.storage import PersistentStorageManager, _to_plain_data
from lab_sync_acquisition.synchronization import SynchronizationManager

if TYPE_CHECKING:
    from lab_sync_acquisition.nats_communication import NatsControllerCommunication, NatsIngestorCommunication


_command_origin = ContextVar("controller_command_origin", default=None)


class _HealthAdmissionClosed(RuntimeError):
    """A new health input was rejected, not accepted for later processing."""


def _session_command(method):
    """Keep nested asynchronous command reporting attached to its original binding."""
    @wraps(method)
    async def command(controller, *args, **kwargs):
        before = (controller._session, controller._session.current_state if controller._session else None,
                  controller._active_experiment_id)
        origin = _command_origin.get()
        token = _command_origin.set(origin if origin is not None and origin[0] is controller
                                    else (controller, controller._session))
        try:
            return await method(controller, *args, **kwargs)
        finally:
            _command_origin.reset(token)
            after = (controller._session, controller._session.current_state if controller._session else None,
                     controller._active_experiment_id)
            if before != after:
                controller._notify_gui_change("state")
    return command


@dataclass(frozen=True)
class ControllerCommandResult:
    """Result of one sequential Controller command."""

    command: str
    succeeded: bool
    details: Any = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return plain command-result evidence."""

        return {
            "command": self.command,
            "succeeded": self.succeeded,
            "details": self.details,
            "error": self.error,
        }


@dataclass(frozen=True)
class ControllerActionDecision:
    """Evidence-only Controller decision for one health interpretation."""

    originating_observation_id: str
    session_id: str
    experiment_id: str
    live_source_id: str
    acquisition_health_policy: str
    interpretation_label: str
    controller_decision: str
    decision_time_s: float | None
    details: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return plain Controller action-decision evidence."""

        return {
            "originating_observation_id": self.originating_observation_id,
            "session_id": self.session_id,
            "experiment_id": self.experiment_id,
            "live_source_id": self.live_source_id,
            "acquisition_health_policy": self.acquisition_health_policy,
            "interpretation_label": self.interpretation_label,
            "controller_decision": self.controller_decision,
            "decision_time_s": self.decision_time_s,
            "details": self.details,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ControllerActionDecision:
        """Reconstruct Controller decision evidence from plain data."""

        return cls(
            originating_observation_id=data["originating_observation_id"],
            session_id=data["session_id"],
            experiment_id=data["experiment_id"],
            live_source_id=data["live_source_id"],
            acquisition_health_policy=data["acquisition_health_policy"],
            interpretation_label=data["interpretation_label"],
            controller_decision=data["controller_decision"],
            decision_time_s=data["decision_time_s"],
            details=(
                dict(data["details"])
                if data.get("details") is not None
                else None
            ),
        )


from lab_sync_acquisition.service_maintenance import service_operation


class Controller:
    """Owns one Session's local or brokered orchestration, not participant startup."""

    _requires_controller_claim = True

    def __init__(
        self,
        acquisition_node: AcquisitionNode | None = None,
        ingestor: InMemoryIngestor | None = None,
        storage_manager: PersistentStorageManager | None = None,
        session_record_path: str | Path | None = None,
        synchronization_manager: SynchronizationManager | None = None,
        *,
        component_id: str = "controller",
    ) -> None:
        if not isinstance(component_id, str) or not component_id:
            raise ValueError("Controller component_id must be a nonempty string")
        self._acquisition_node = acquisition_node
        self._service_operation_lock = RLock()
        self._active_service_operations = 0
        self._ingestor = ingestor
        self._storage_manager = storage_manager
        self._session_record_path = (
            Path(session_record_path) if session_record_path is not None else None
        )
        self._synchronization_manager = synchronization_manager
        self._component_id = component_id
        self._session: Session | None = None
        self._active_experiment_id: str | None = None
        self._active_experiment_runtime_health_mapping: tuple[
            ExperimentRuntimeHealthMapping, ...
        ] = ()
        self._last_result: ControllerCommandResult | None = None
        self._command_results: list[ControllerCommandResult] = []
        self._controller_action_decisions: list[ControllerActionDecision] = []
        self._controller_action_decision_evidence: list[RuntimeEvidenceMessage] = []
        self._artifact_collection_in_progress = False
        self._launch_communication: NatsControllerCommunication | None = None
        self._reserved_participants: tuple[RuntimeParticipant, ...] = ()
        self._launch_result_window_s: float | None = None
        self._launch_subscriptions = ()
        self._runtime_cleanup_confirmed = False
        self._finalization_confirmation = None
        self._last_released_session: dict[str, Any] | None = None
        self._framework_shutdown_active = False
        self._framework_shutdown_task = None
        self._framework_shutdown_attempt_id: str | None = None
        self._framework_shutdown_attempts: dict[str, dict[str, Any]] = {}
        self._reconciliation_evidence: list[RuntimeEvidenceMessage] = []
        self._acquisition_publication_active = False
        self._acquisition_marker_session: Session | None = None
        self._acquisition_marker: RuntimeEvidenceMessage | None = None
        self._acquisition_marker_confirmed = False
        self._acquisition_archival_active = False
        self._normal_stop_task: asyncio.Task[Any] | None = None
        self._normal_stop_failure_session: Session | None = None
        self._runtime_cleanup_progress: dict[str, Any] | None = None
        self._kill_closeout_session: Session | None = None
        self._experiment_operation_lock = asyncio.Lock()
        self._distributed_closeout = None
        self._experiment_expiry_evidence: dict[tuple[str, str, str], RuntimeEvidenceMessage] = {}
        self._gui_change_observer = None
        self._experiment_deadlines: dict[tuple[str, str, str], dict[str, Any]] = {}

    @service_operation()
    @_session_command
    async def kill_session(
        self, *, communication: NatsControllerCommunication, result_window_s: float,
        operator_authorized: bool, reason: str | None = None,
        storage_participant: RuntimeParticipant | None = None,
        expected_session_id: str | None = None,
    ) -> ControllerCommandResult:
        """Explicit forced closeout through the launched owners, never Normal Stop."""
        return await self._close_session_remote(communication, storage_participant,
            result_window_s, reason, kill=True, operator_authorized=operator_authorized,
            expected_session_id=expected_session_id)

    @service_operation()
    @_session_command
    async def normal_stop_session(
        self, *, communication: NatsControllerCommunication,
        receiving: NatsIngestorCommunication | None = None, result_window_s: float,
        reason: str | None = None, storage_participant: RuntimeParticipant | None = None,
        expected_session_id: str | None = None,
    ) -> ControllerCommandResult:
        """Confirm launched cleanup, Stage A and handoff through NATS owner commands."""
        return await self._close_session_remote(communication, storage_participant,
            result_window_s, reason, kill=False, operator_authorized=False, expected_session_id=expected_session_id)

    async def _closeout_owner_request(self, session, participant, operation, payload, window):
        if operation == "read_session_closeout":
            payload = {**payload, "expected": {
                "accepted_session_config": _to_plain_data(session.configuration),
                "final_session_status": deepcopy(session.final_status),
                "session_lifecycle_evidence": _to_plain_data(session.transition_history),
                "controller_evidence": list(self._controller_owned_session_evidence_snapshot(session.session_id).values())}}
        if operation == "preserve_session_acquisition" and payload.get("mode") == "normal":
            # Reserve the other half of this response window for receipt verification and handling.
            payload = {**payload, "acceptance_window_s": window / 2}
        result = await self._launch_communication.request_persistence_command(participant,
            operation, session.session_id, payload, window,
            command_id=json.dumps([session.session_id, operation], separators=(",", ":")))
        if self._session is not session:
            raise RuntimeError("Controller Session changed during closeout")
        if result is None or result.success is not True:
            raise RuntimeError(f"{operation} unconfirmed: {result.reason if result else 'missing response'}")
        if result.payload.get("session_id") != session.session_id:
            raise RuntimeError("Closeout result Session identity mismatch")
        return result.payload

    def _require_producer_confirmations(self, session, expected=None):
        """Consume current scoped producer proof, retaining one active closeout snapshot."""
        if self._session is not session:
            raise RuntimeError("Controller Session binding changed during closeout")
        participants = tuple(p for p in session.configuration.expected_runtime_participants
                             if p.component_type in {"acquisition_node", "synchronization_manager"})
        current = tuple((p, self._launch_communication.session_acquisition_completion(p, session.session_id))
                        for p in participants)
        if (not participants or any(result is None for _, result in current)
                or (expected is not None and current != expected)):
            self._runtime_cleanup_confirmed = False
            raise RuntimeError("Current producer confirmation is unconfirmed or superseded")
        return current

    def _require_runtime_cleanup(self, session):
        """Derive cleanup eligibility at its consumer, never from a cached aggregate alone."""
        try:
            if self._session is not session:
                raise RuntimeError("Controller Session changed during cleanup verification")
            confirmations = None
            if self._launch_communication is not None:
                confirmations = self._require_producer_confirmations(session)
            else:
                if not self._runtime_cleanup_confirmed:
                    raise RuntimeError("Session runtime cleanup is unconfirmed")
                if self._acquisition_node is not None:
                    status = self._acquisition_node.status()
                    if status["is_running"] or not status["cleanup_confirmed"]:
                        raise RuntimeError("AcquisitionNode cleanup is unconfirmed")
                if self._synchronization_manager is not None and self._synchronization_manager.is_running:
                    raise RuntimeError("Session Time is still running")
        except Exception:
            self._runtime_cleanup_confirmed = False
            raise
        self._runtime_cleanup_confirmed = True
        return confirmations

    def _refresh_kill_cleanup(self, session, outcomes):
        """Refresh health/Kill cleanup claims without overstating current owner proof."""
        for item in outcomes:
            if item["cleanup_confirmed"]:
                participant = RuntimeParticipant.from_dict(item["participant"])
                current = self._launch_communication.session_acquisition_completion(participant, session.session_id)
                if current is None or current.to_dict() != item.get("result"):
                    item["cleanup_confirmed"] = False
                    item["error"] = "Scoped cleanup confirmation is unconfirmed or superseded"
        try:
            self._require_runtime_cleanup(session)
        except RuntimeError:
            pass  # Partial Kill/health reporting retains explicit unconfirmed obligations.

    def _require_remote_preservation(self, session, result, storage, *, normal):
        if (result.get("session_id") != session.session_id
                or result.get("storage_id") != storage.component_id
                or result.get("preservation_confirmed") is not True
                or (normal and result.get("acquisition_preservation_eligible") is not True)
                or result.get("configuration_confirmed") is not True):
            raise RuntimeError("Authoritative Session preservation is unconfirmed")
        if normal:
            finality = result.get("finalized_intake")
            if (not isinstance(finality, dict) or self._acquisition_marker is None
                    or finality.get("marker") != self._acquisition_marker.to_dict()
                    or finality.get("receipt", {}).get("durable_receipt_confirmed") is not True):
                raise RuntimeError("This closeout's finalized acquisition boundary is unconfirmed")

    async def _close_session_remote(self, communication, storage, window, reason, *, kill, operator_authorized,
                                    expected_session_id=None):
        """Coordinate existing participant owners and durable preservation without borrowing their locks."""
        from math import isfinite
        session = self._require_session(expected_session_id=expected_session_id)
        name = "kill_session" if kill else "normal_stop_session"
        admitted = False
        try:
            self._require_launched_workflow()
            if (communication is not self._launch_communication or not isinstance(storage, RuntimeParticipant)
                    or storage.component_type != "storage_manager"
                    or type(window) not in {int, float} or not isfinite(window) or window <= 0):
                raise ValueError("Remote closeout requires launched NATS, explicit StorageManager and a positive result window")
            if kill and operator_authorized is not True:
                raise ValueError("Kill Session requires explicit operator authorization")
            allowed = {SessionState.RUNNING, SessionState.STOPPING, SessionState.ABORTED if kill else SessionState.COMPLETED}
            if not kill and self._normal_stop_failure_session is session:
                allowed.add(SessionState.FAILED)
            if session.current_state not in allowed:
                raise RuntimeError("Session lifecycle does not permit this closeout")
            participants = session.configuration.expected_runtime_participants
            ingestors = [p for p in participants if p.component_type == "ingestor"]
            if len(ingestors) != 1:
                raise ValueError("One explicit receiving owner is required")
            intake = ingestors[0]
            with self._service_operation_lock:
                if (self._experiment_operation_lock.locked() or self._normal_stop_task is not None or self._acquisition_archival_active
                        or self._acquisition_publication_active or self._artifact_collection_in_progress):
                    raise RuntimeError("Session closeout is already in progress")
                attempt = self._distributed_closeout
                if attempt is not None:
                    if attempt["session_id"] != session.session_id or attempt["storage"] != storage.to_dict():
                        raise RuntimeError("Closeout owner identity cannot change during retry")
                    if attempt["kill"] != kill and not (kill and session.current_state == SessionState.STOPPING):
                        raise RuntimeError("An incompatible closeout is already admitted")
                else:
                    if not kill:
                        self._admit_session_closeout(session, "normal_stop")
                    attempt = {"session_id": session.session_id, "storage": storage.to_dict(),
                        "ingestor": intake.to_dict(), "kill": kill, "participants": []}
                    self._distributed_closeout = attempt
                self._normal_stop_task = asyncio.current_task()
                admitted = True
                self._acquisition_marker_session = session
            await self._closeout_owner_request(session, intake, "freeze_application_progression", {}, window)
            if kill:
                await self._closeout_owner_request(session, intake, "admit_session_kill",
                    {"operator_authorized": True}, window)
                attempt["kill"] = True
                self._kill_closeout_session = session
                if session.current_state == SessionState.RUNNING:
                    if self._active_experiment_id is not None:
                        session.record_experiment_lifecycle(self._active_experiment_id, "experiment_abort", None,
                            {"reason": reason, "timing_uncertain": True})
                        self._active_experiment_id = None
                        self._active_experiment_runtime_health_mapping = ()
                    session.stop(reason)
                if session.current_state == SessionState.STOPPING:
                    session.abort(reason)
                self._refresh_kill_cleanup(session, attempt["participants"])
                for participant in tuple(self._reserved_participants) + tuple(
                        p for p in participants if p.component_type == "synchronization_manager"):
                    previous = next((item for item in attempt["participants"]
                        if item["participant"] == participant.to_dict() and item["cleanup_confirmed"]), None)
                    if previous is not None:
                        continue
                    outcome = {"participant": participant.to_dict(), "cleanup_confirmed": False}
                    try:
                        result = await self._request_cleanup_stop(session, participant, window,
                            initial_command_id=json.dumps([session.session_id, "kill_stop", participant.component_id]))
                        outcome["cleanup_confirmed"] = result is not None and result.success is True
                        outcome["result"] = result.to_dict() if result else None
                    except Exception as error:
                        outcome["error"] = f"{type(error).__name__}: {error}"
                    if self._session is not session:
                        raise RuntimeError("Controller Session changed during Kill")
                    attempt["participants"].append(outcome)
                self._refresh_kill_cleanup(session, attempt["participants"])
            else:
                await self._resume_normal_stop_runtime(session, reason)
                if (session.current_state == SessionState.STOPPING or
                        self._normal_stop_failure_session is session):
                    published = await self.publish_acquisition_evidence_completion(
                        communication=communication, result_window_s=window)
                    if not published.succeeded:
                        raise RuntimeError(published.error)
            confirmations = self._require_runtime_cleanup(session) if not kill else None
            if session.current_state == SessionState.COMPLETED:
                preserved = await self._closeout_owner_request(session, intake, "read_session_closeout", {}, window)
            else:
                uncertainties = ([{"reason": "Complete acquisition receipt is unconfirmed"},
                    *deepcopy(attempt["participants"]),
                    *[{"participant": p.to_dict(), "reservation_release_confirmed": False}
                      for p in self._reserved_participants]] if kill else [])
                preserved = await self._closeout_owner_request(session, intake, "preserve_session_acquisition", {
                    "mode": "kill" if kill else "normal",
                    "marker": self._acquisition_marker.to_dict() if self._acquisition_marker is not None and not kill else None,
                    "session_record": _to_plain_data(self._session_record_evidence()),
                    "controller_evidence": list(self._controller_owned_session_evidence_snapshot(session.session_id).values()),
                    "uncertainties": uncertainties}, window)
            self._require_remote_preservation(session, preserved, storage, normal=not kill)
            if confirmations is not None:
                self._require_producer_confirmations(session, confirmations)
            if kill:
                self._refresh_kill_cleanup(session, attempt["participants"])
            if not kill and session.current_state == SessionState.STOPPING:
                if not self._runtime_cleanup_confirmed or self._active_experiment_id is not None:
                    raise RuntimeError("Normal Stop cleanup is unconfirmed")
                session.complete()
            preserved = await self._closeout_owner_request(session, intake, "preserve_session_terminal_record",
                {"session_record": _to_plain_data(self._session_record_evidence())}, window)
            self._require_remote_preservation(session, preserved, storage, normal=not kill)
            if confirmations is not None:
                self._require_producer_confirmations(session, confirmations)
            if kill:
                self._refresh_kill_cleanup(session, attempt["participants"])
            self._finalization_confirmation = {"session_id": session.session_id, "remote": True}
            return self._record_successful_command(name, {**preserved,
                "session_state": session.current_state.value,
                **({"participants": deepcopy(attempt["participants"])} if kill else {}),
                "participant_cleanup_confirmed": self._runtime_cleanup_confirmed})
        except asyncio.CancelledError:
            # Durable owner admission/finality survives cancellation; no release is inferred.
            raise
        except Exception as error:
            return self._record_failed_command(name, error,
                {"session_id": session.session_id, "preservation_confirmed": False, "outcome_unconfirmed": True})
        finally:
            if admitted:
                with self._service_operation_lock:
                    if self._normal_stop_task is asyncio.current_task():
                        self._normal_stop_task = None


    @service_operation()
    @_session_command
    async def archive_acquisition_evidence(
        self, *, communication: NatsIngestorCommunication,
    ) -> ControllerCommandResult:
        """Coordinate verified Stage A persistence without completing or releasing the Session."""
        session = self._require_session()
        admitted = False
        try:
            self._require_in_process_workflow()
            with self._service_operation_lock:
                if self._normal_stop_task is not None and self._normal_stop_task is not asyncio.current_task():
                    raise RuntimeError("Normal Stop is in progress")
                if self._acquisition_archival_active or self._acquisition_publication_active or self._artifact_collection_in_progress:
                    raise RuntimeError("Acquisition publication or persistence is already in progress")
                if ((session.current_state != SessionState.STOPPING
                        and not (session.current_state == SessionState.FAILED and self._normal_stop_failure_session is session))
                        or not self._runtime_cleanup_confirmed
                        or self._acquisition_marker_session is not session or not self._acquisition_marker_confirmed):
                    raise RuntimeError("Confirmed cleanup and the closing Session's published marker are required")
                if self._ingestor is None or communication._ingestor is not self._ingestor or self._storage_manager is None:
                    raise RuntimeError("Matching Ingestor receiving and StorageManager references are required")
                marker = self._acquisition_marker
                self._acquisition_archival_active = admitted = True
            receipt = await communication.verify_acquisition_evidence_receipt(marker)
            if receipt.get("durable_receipt_confirmed") is not True:
                raise RuntimeError(f"Acquisition receipt is unconfirmed: {receipt.get('reason')}")
            intake = self._ingestor
            with intake.durable_runtime_evidence_history_guard(
                    session.session_id, intake.recovery_journal_path, intake.accepted_runtime_evidence) as confirmed:
                if not confirmed:
                    raise RuntimeError("Current acquisition journal coverage is unconfirmed")
                # Match existing closeout lock order: intake, storage, then admission.
                with self._storage_manager.session_preservation_guard(session.session_id), self._service_operation_lock:
                    if self._session is not session or intake.session_id != session.session_id:
                        raise RuntimeError("Session binding changed during Stage A verification")
                    compiled = intake.compile_persistent_runtime_evidence()
                    required = self._controller_owned_session_evidence_snapshot(session.session_id)
                    actual = {message.evidence_id: message.to_dict() for message in compiled["runtime_evidence"]}
                    if any(json.dumps(actual.get(identity), sort_keys=True) != json.dumps(contents, sort_keys=True)
                           for identity, contents in required.items()):
                        raise RuntimeError("Required Controller-owned evidence is missing from acquisition compilation")
                    ingest_state = self._session_ingest_state()
                    paths = self._storage_manager.write_acquisition_stage(
                        session.session_id, compiled, receipt=receipt, **self._session_record_evidence())
                    confirmation = self._storage_manager.get_acquisition_stage_preservation_confirmation(session.session_id)
                    if (confirmation is None or ingest_state != self._session_ingest_state()
                            or required != self._controller_owned_session_evidence_snapshot(session.session_id)
                            or json.dumps(confirmation["runtime_evidence"], sort_keys=True) != json.dumps(
                                [item.to_dict() for item in compiled["runtime_evidence"]], sort_keys=True)):
                        raise RuntimeError("Current complete Stage A preservation is unconfirmed")
                    return self._record_successful_command("archive_acquisition_evidence", {
                        "session_id": session.session_id, "stage_a_complete": True, "archive_closed": False,
                        "receipt": receipt, "paths": {name: str(path) for name, path in paths.items()},
                    })
        except Exception as error:
            if self._session is not session:
                return ControllerCommandResult("archive_acquisition_evidence", False,
                    {"session_id": session.session_id}, f"{type(error).__name__}: {error}")
            return self._record_failed_command("archive_acquisition_evidence", error)
        finally:
            if admitted:
                with self._service_operation_lock:
                    self._acquisition_archival_active = False

    @service_operation()
    def preserve_artifact_collection_handoff(self) -> ControllerCommandResult:
        """Preserve the protected closeout handoff after Stage A, without advancing lifecycle."""
        session = self._require_session()
        try:
            self._require_in_process_workflow()
            intake = self._ingestor
            if intake is None or self._storage_manager is None:
                raise RuntimeError("Handoff preservation requires Ingestor and StorageManager")
            with intake.durable_runtime_evidence_history_guard(
                    session.session_id, intake.recovery_journal_path, intake.accepted_runtime_evidence) as confirmed:
                if not confirmed:
                    raise RuntimeError("Current artifact evidence journal coverage is unconfirmed")
                with self._storage_manager.session_preservation_guard(session.session_id), self._service_operation_lock:
                    if self._normal_stop_task is not None and self._normal_stop_task is not asyncio.current_task():
                        raise RuntimeError("Normal Stop is in progress")
                    if (self._session is not session or intake.session_id != session.session_id
                            or (session.current_state != SessionState.STOPPING
                                and not (session.current_state == SessionState.FAILED and self._normal_stop_failure_session is session))
                            or not self._runtime_cleanup_confirmed
                            or self._acquisition_archival_active or self._artifact_collection_in_progress):
                        raise RuntimeError("Handoff requires the closing Session and completed acquisition persistence")
                    archived = self._storage_manager.get_acquisition_stage_preservation_confirmation(session.session_id)
                    compiled = intake.compile_persistent_runtime_evidence()
                    if archived is None or json.dumps(archived["runtime_evidence"], sort_keys=True) != json.dumps(
                            [item.to_dict() for item in compiled["runtime_evidence"]], sort_keys=True):
                        raise RuntimeError("Current Stage A coverage must be confirmed before handoff preservation")
                    handoff = intake.compile_artifact_collection_handoff(session.session_id)
                    path = self._storage_manager.write_artifact_collection_handoff(session.session_id, handoff)
                    if json.dumps(self._storage_manager.read_artifact_collection_handoff(session.session_id), sort_keys=True) != json.dumps(handoff, sort_keys=True):
                        raise RuntimeError("Current artifact handoff preservation is unconfirmed")
                    return self._record_successful_command("preserve_artifact_collection_handoff", {
                        "session_id": session.session_id, "artifact_collection_handoff_path": str(path),
                        "handoff_preservation_confirmed": True,
                    })
        except Exception as error:
            if self._session is not session:
                return ControllerCommandResult("preserve_artifact_collection_handoff", False,
                    {"session_id": session.session_id}, f"{type(error).__name__}: {error}")
            return self._record_failed_command("preserve_artifact_collection_handoff", error)

    @service_operation()
    @_session_command
    async def publish_acquisition_evidence_completion(
        self, *, communication: NatsControllerCommunication, result_window_s: float,
    ) -> ControllerCommandResult:
        """Publish the Session boundary after owner confirmations, without completing the Session."""
        session = self._require_session()
        admitted = False
        try:
            self._require_launched_workflow()
            with self._service_operation_lock:
                if self._normal_stop_task is not None and self._normal_stop_task is not asyncio.current_task():
                    raise RuntimeError("Normal Stop is in progress")
                if self._acquisition_publication_active:
                    raise RuntimeError("Acquisition publication completion is already in progress")
                if ((session.current_state != SessionState.STOPPING
                        and not (session.current_state == SessionState.FAILED and self._normal_stop_failure_session is session))
                        or not self._runtime_cleanup_confirmed):
                    raise RuntimeError("Confirmed acquisition cleanup and a stopping Session are required")
                if (communication._boundary.component_id != self._component_id
                        or communication._boundary.component_type != "controller"):
                    raise ValueError("Controller publication identity mismatch")
                self._acquisition_publication_active = admitted = True
            participants = session.configuration.expected_runtime_participants
            nodes = tuple(p for p in participants if p.component_type == "acquisition_node")
            synchronization = [p for p in participants if p.component_type == "synchronization_manager"]
            if len(synchronization) != 1:
                raise RuntimeError("One authoritative Session synchronization participant is required")
            if self._acquisition_marker_session is session and self._acquisition_marker_confirmed:
                if any(communication.session_acquisition_completion(p, session.session_id) is None
                       for p in (*nodes, synchronization[0])):
                    self._acquisition_marker_confirmed = False
                    raise RuntimeError("Published marker producer confirmation is unconfirmed")
                return self._record_successful_command("publish_acquisition_evidence_completion",
                    {"marker": self._acquisition_marker.to_dict(), "publication_confirmed": True})
            for participant in nodes:
                if communication.session_acquisition_completion(participant, session.session_id) is None:
                    raise RuntimeError(f"Acquisition publication unconfirmed: {participant.component_id}")
            result = await self._request_cleanup_stop(session, synchronization[0], result_window_s)
            if result is None or result.status != "succeeded" or result.success is not True:
                raise RuntimeError("Synchronization evidence publication is unconfirmed")
            if not await communication.confirm_session_health_processing(session.session_id, self):
                raise RuntimeError("Controller Session health processing is unconfirmed")
            with self._service_operation_lock:
                if self._session is not session:
                    raise RuntimeError("Controller Session binding changed during publication")
                # The same lock orders acceptance and cutoff. Retained decisions
                # remain executable on retry; no new evidence can race the marker.
                self._session_closeout_progress(session)["health_admission_closed"] = True
                self._require_health_accounting(session)
                messages = list(self.controller_action_decision_evidence)
                messages.extend(m for m in communication.unpublished_session_evidence(session.session_id)
                                if self._acquisition_marker is None
                                or m.evidence_id != self._acquisition_marker.evidence_id)
                for recorded in self._command_results:
                    if isinstance(recorded.details, Mapping):
                        rejection = recorded.details.get("rejection_evidence")
                        if isinstance(rejection, dict):
                            messages.append(RuntimeEvidenceMessage.from_dict(rejection))
                unique = {}
                for message in messages:
                    if message.session_id != session.session_id or message.source_id != self._component_id:
                        continue
                    prior = unique.get(message.evidence_id)
                    if prior is not None and json.dumps(prior.to_dict(), sort_keys=True) != json.dumps(message.to_dict(), sort_keys=True):
                        raise RuntimeError("Conflicting Controller publication evidence identity")
                    unique[message.evidence_id] = message
                messages = tuple(unique.values())
                if self._acquisition_marker_session is not session:
                    self._acquisition_marker = None
                    self._acquisition_marker_session = session
                    self._acquisition_marker_confirmed = False
            for message in messages:
                await communication.publish_evidence(message)
            with self._service_operation_lock:
                if self._session is not session:
                    raise RuntimeError("Controller Session binding changed during publication")
                required = self._controller_owned_session_evidence_snapshot(session.session_id, persistent_only=False)
                self._require_health_accounting(session)
                producer_confirmations = tuple((p, communication.session_acquisition_completion(p, session.session_id))
                                               for p in (*nodes, synchronization[0]))
                if any(confirmation is None for _, confirmation in producer_confirmations):
                    raise RuntimeError("Producer publication confirmation changed before the marker")
                required.pop(getattr(self._acquisition_marker, "evidence_id", None), None)
                if any(unique.get(identity) is None or unique[identity].to_dict() != contents
                       for identity, contents in required.items()):
                    raise RuntimeError("Controller evidence changed during publication; retry before the marker")
                if self._acquisition_marker is None:
                    self._acquisition_marker = RuntimeEvidenceMessage(uuid4().hex,
                        session.session_id, "acquisition_evidence_completion", self._component_id, {}, False)
                marker = self._acquisition_marker
            await communication.publish_evidence(marker)
            with self._service_operation_lock:
                if self._session is not session:
                    raise RuntimeError("Controller Session binding changed during publication")
                if (self._acquisition_marker is not marker or any(
                        communication.session_acquisition_completion(p, session.session_id) != confirmation
                        for p, confirmation in producer_confirmations)):
                    self._acquisition_marker_confirmed = False
                    raise RuntimeError("Producer confirmation changed during marker publication; retained marker requires retry")
                self._acquisition_marker_confirmed = True
                return self._record_successful_command("publish_acquisition_evidence_completion",
                    {"marker": self._acquisition_marker.to_dict(), "publication_confirmed": True})
        except Exception as error:
            return self._record_failed_command("publish_acquisition_evidence_completion", error)
        finally:
            if admitted:
                with self._service_operation_lock:
                    self._acquisition_publication_active = False

    def check_ready(self) -> ServiceReadiness:
        """Report service readiness independently of Session lifecycle and reservations."""
        terminated = getattr(getattr(self, "_maintenance", None), "terminated", False)
        authority = getattr(getattr(self, "_maintenance", None), "controller_authority_confirmed", False)
        return apply_dependency_readiness(self, ServiceReadiness(
            self._component_id, "controller", True, authority and not terminated,
            "service_terminated" if terminated else "ready" if authority else "controller_claim_unconfirmed"))

    @_session_command
    async def shutdown_framework(
        self, participants: Iterable[RuntimeParticipant], *,
        communication: NatsControllerCommunication, stop_attempt_id: str,
        administrator_id: str, result_window_s: float,
        authorize_kill: Callable[[RuntimeParticipant, RuntimeCommandResultMessage], Awaitable[bool]] | None = None,
    ) -> ControllerCommandResult:
        """Progressively retire an explicit deployment scope, preserving pre-retirement evidence.

        authorize_kill receives each participant's actual blocked result separately.
        Only exactly True authorizes its kill; None means decline. All distributed
        requests and authorization callbacks use the explicit bounded window.
        """
        from math import isfinite
        from time import time

        attempt = None
        subscription = None
        admitted = False
        archival_boundary_crossed = False
        cleanup_sequence_started = False
        maintenance = getattr(self, "_maintenance", None)
        try:
            if any(not isinstance(v, str) or not v for v in (stop_attempt_id, administrator_id)):
                raise ValueError("Framework attempt and administrator identities are required")
            if not isinstance(result_window_s, (int, float)) or not isfinite(result_window_s) or result_window_s <= 0:
                raise ValueError("Framework result window must be finite and positive")
            participants = tuple(participants)
            supported = {"acquisition_node", "synchronization_manager", "ingestor", "storage_manager", "controller"}
            if any(not isinstance(p, RuntimeParticipant) or p.component_type not in supported
                   or not isinstance(p.component_id, str) or not p.component_id for p in participants):
                raise ValueError("Invalid framework shutdown participant")
            for participant in participants:
                build_runtime_subject(None, "command", participant.component_type,
                                      participant.component_id, "check_stop_readiness")
            if len(set(participants)) != len(participants):
                raise ValueError("Framework participant identities must be unique")
            infrastructure = {}
            for kind in ("synchronization_manager", "ingestor", "storage_manager", "controller"):
                matches = [p for p in participants if p.component_type == kind]
                if len(matches) != 1:
                    raise ValueError(f"Framework shutdown requires one explicit {kind}")
                infrastructure[kind] = matches[0]
            if (maintenance is None or maintenance.participant != infrastructure["controller"]
                    or infrastructure["controller"].component_id != self._component_id
                    or maintenance.ingestor is not self._ingestor or maintenance.storage_manager is not self._storage_manager):
                raise ValueError("Controller maintenance and evidence dependencies must match the explicit scope")
            if maintenance._framework_communication is not None:
                if (maintenance._framework_ingestor != infrastructure["ingestor"]
                        or maintenance._framework_storage != infrastructure["storage_manager"]):
                    raise ValueError("Remote evidence dependencies must match shutdown scope")
            else:
                for kind, service in (("ingestor", self._ingestor), ("storage_manager", self._storage_manager)):
                    interface = getattr(service, "_maintenance", None)
                    if interface is None or interface.participant != infrastructure[kind]:
                        raise ValueError(f"Configured {kind} evidence dependency must match shutdown scope")
            if authorize_kill is not None and not callable(authorize_kill):
                raise ValueError("Kill authorization must be an explicit callable")
            with self._service_operation_lock:
                # Coordination retires this Controller last, so it cannot count
                # itself as an active service operation through that retirement.
                if not maintenance.controller_authority_confirmed:
                    raise RuntimeError("Controller shutdown requires its confirmed claim")
                if self._framework_shutdown_active or maintenance.terminated or maintenance._attempt is not None:
                    raise RuntimeError("Controller shutdown is overlapping or operational admission is closed")
                if stop_attempt_id in self._framework_shutdown_attempts:
                    raise ValueError("Framework stop attempt identity cannot be reused")
                self._framework_shutdown_active = True
                self._framework_shutdown_task = asyncio.current_task()
                self._framework_shutdown_attempt_id = stop_attempt_id
                admitted = True
            participant_attempt_ids = {p: uuid4().hex for p in participants}
            attempt = {"stop_attempt_id": stop_attempt_id, "administrator_id": administrator_id,
                       "requester_id": self._component_id, "session_id": None, "started_at": time(),
                       "scope": [p.to_dict() for p in participants], "survey": [], "commands": [],
                       "results": [], "authorizations": [], "actions": [], "failures": [],
                       "retired": [], "not_retired": [p.to_dict() for p in participants], "outcome": None,
                       "participant_attempts": [{"participant": p.to_dict(), "stop_attempt_id": identity}
                                                for p, identity in participant_attempt_ids.items()]}
            self._framework_shutdown_attempts[stop_attempt_id] = attempt
            if communication.check_ready().ready is not True:
                raise ConnectionError("Controller NATS communication is not ready")
            subscription = await asyncio.wait_for(communication.subscribe_command_results(None), result_window_s)

            async def request(participant, operation, *, authorized=False):
                with self._service_operation_lock:
                    if (not maintenance.controller_authority_confirmed
                            or (maintenance._closeout_started and not self._coordinated_maintenance_matches())):
                        raise RuntimeError("Controller shutdown command admission is closed")
                command_id = uuid4().hex
                payload = {"stop_attempt_id": participant_attempt_ids[participant],
                           "framework_stop_attempt_id": stop_attempt_id,
                           "administrator_id": administrator_id, "authorized": authorized}
                attempt["commands"].append({"command_id": command_id, "command_type": operation,
                                            "participant": participant.to_dict(), "payload": deepcopy(payload),
                                            "requested_at": time()})
                try:
                    result = await asyncio.wait_for(communication.request_command(
                        participant, operation, None, payload, result_window_s, command_id=command_id), result_window_s)
                except TimeoutError:
                    result = None
                except BaseException as error:
                    attempt["results"].append({"command_id": command_id, "result": None,
                                               "reason": f"{type(error).__name__}: {error}"})
                    raise
                if result is not None:
                    if (result.command_id != command_id or result.session_id is not None
                            or result.source_id != participant.component_id or result.target_id != self._component_id
                            or result.status not in {"succeeded", "failed"}
                            or type(result.success) is not bool or result.success != (result.status == "succeeded")):
                        result = None
                attempt["results"].append({"command_id": command_id,
                                           "result": result.to_dict() if result is not None else None,
                                           "reason": None if result is not None else "Final command result missing or invalid"})
                return result

            async def preserve(checkpoint):
                attempt["remaining_obligations"] = deepcopy(attempt["not_retired"])
                await maintenance._preserve(attempt, checkpoint)

            def correlated(result, participant):
                if result is None or not isinstance(result.payload, dict):
                    return False
                record = result.payload.get("attempt")
                return (isinstance(record, dict) and record.get("target") == participant.to_dict()
                        and record.get("stop_attempt_id") == participant_attempt_ids[participant]
                        and record.get("framework_stop_attempt_id") == stop_attempt_id)

            async def turn(participant, operation):
                result = await request(participant, operation)
                if (operation == "stop" and correlated(result, participant)
                        and result.payload.get("outcome") == "blocked" and not result.success):
                    decision = False
                    if authorize_kill is not None:
                        # A fresh decision is requested for this exact blocked participant attempt.
                        decision = await asyncio.wait_for(authorize_kill(participant,
                            RuntimeCommandResultMessage.from_dict(deepcopy(result.to_dict()))), result_window_s)
                    attempt["authorizations"].append({"participant": participant.to_dict(),
                        "stop_attempt_id": participant_attempt_ids[participant],
                        "blocked_command_id": result.command_id, "administrator_id": administrator_id,
                        "authorized": decision is True, "recorded_at": time(),
                        "blockers": deepcopy(result.payload["attempt"].get("blockers", []))})
                    if not archival_boundary_crossed:
                        await preserve("authorization_recorded")
                    result = await request(participant, "kill" if decision is True else "cancel", authorized=decision is True)
                    if decision is not True:
                        raise RuntimeError(f"Administrator declined forced termination: {participant.component_id}")
                if not correlated(result, participant):
                    raise RuntimeError(f"Maintenance result unconfirmed: {participant.component_id}")
                if operation == "prepare_stop":
                    if (not result.success or result.payload.get("prepared") is not True
                            or result.payload.get("termination_confirmed") is not False
                            or result.payload.get("outcome") is not None):
                        raise RuntimeError(f"Preparation unconfirmed: {participant.component_id}")
                    attempt["actions"].append({"participant": participant.to_dict(), "action": "preparation_confirmed"})
                else:
                    if (not result.success or result.payload.get("outcome") != "completed"
                            or result.payload.get("termination_confirmed") is not True):
                        raise RuntimeError(f"Operational retirement unconfirmed: {participant.component_id}")
                    attempt["retired"].append(participant.to_dict())
                    attempt["not_retired"].remove(participant.to_dict())
                    attempt["actions"].append({"participant": participant.to_dict(), "action": "retirement_confirmed"})
                if not archival_boundary_crossed:
                    await preserve("participant_result_confirmed")

            for participant in participants:
                try:
                    result = await request(participant, "check_stop_readiness")
                except Exception as error:
                    result = None
                    attempt["survey"].append({"participant": participant.to_dict(), "confirmed": False,
                                             "ready": None, "reason": str(error)})
                    continue
                report = result.payload if result is not None and isinstance(result.payload, dict) else {}
                confirmed = (result is not None and result.success and report.get("confirmed") is True
                             and report.get("participant") == participant.to_dict()
                             and type(report.get("ready")) is bool and isinstance(report.get("blockers"), list))
                attempt["survey"].append({"participant": participant.to_dict(), "confirmed": confirmed,
                    "ready": report.get("ready") if confirmed else None,
                    "blockers": deepcopy(report.get("blockers", [])) if confirmed else [],
                    "reason": None if confirmed else "Readiness response missing, invalid, or unconfirmed"})
            await preserve("initial_survey")
            cleanup_sequence_started = True
            for participant in participants:
                if participant.component_type == "acquisition_node":
                    await turn(participant, "stop")
            await turn(infrastructure["synchronization_manager"], "stop")
            await turn(infrastructure["storage_manager"], "prepare_stop")
            await turn(infrastructure["controller"], "prepare_stop")
            await preserve("final_archival_checkpoint")
            if maintenance._framework_communication is None:
                with self._ingestor.framework_preservation_guard(self._storage_manager):
                    pass
            await maintenance.release_ingestor_dependency(stop_attempt_id)
            # Ingestor's own W036 stop preserves its cleanup and last readiness.
            # After dispatch, even a missing result cannot prove its intake is live.
            archival_boundary_crossed = True
            await turn(infrastructure["ingestor"], "stop")
            await turn(infrastructure["storage_manager"], "stop")
            await turn(infrastructure["controller"], "stop")
            attempt["outcome"] = "completed"
            attempt["finished_at"] = time()
            return self._record_successful_command("shutdown_framework", deepcopy(attempt))
        except asyncio.CancelledError:
            if attempt is not None:
                attempt["outcome"] = "failed"
                attempt["failures"].append("Framework coordination cancelled; outstanding confirmations retained")
                attempt["finished_at"] = time()
                if not archival_boundary_crossed:
                    try:
                        await maintenance._preserve(attempt, "coordination_cancelled")
                    except Exception as error:
                        attempt["failures"].append(f"Preservation unconfirmed: {error}")
                self._record_failed_command("shutdown_framework", RuntimeError(attempt["failures"][0]), deepcopy(attempt))
            raise
        except Exception as error:
            if attempt is not None:
                attempt["outcome"] = "failed" if cleanup_sequence_started else "blocked"
                attempt["failures"].append(str(error))
                attempt["finished_at"] = time()
                if not archival_boundary_crossed:
                    try:
                        await maintenance._preserve(attempt, "coordination_failed")
                    except Exception as preservation_error:
                        attempt["failures"].append(f"Preservation unconfirmed: {preservation_error}")
            return self._record_failed_command("shutdown_framework", error, deepcopy(attempt))
        finally:
            try:
                if subscription is not None:
                    try:
                        await asyncio.wait_for(subscription.unsubscribe(), result_window_s)
                    except Exception:
                        pass
            finally:
                if admitted:
                    with self._service_operation_lock:
                        self._framework_shutdown_active = False
                        self._framework_shutdown_task = None
                        self._framework_shutdown_attempt_id = None

    @service_operation(new_work=True)
    @_session_command
    async def get_node_inventory(self, participant, *, communication, result_window_s):
        """Read fresh installed-device and adjustable-parameter definitions without a Session."""
        from math import isfinite
        if (not isinstance(participant, RuntimeParticipant) or participant.component_type != "acquisition_node"
                or type(result_window_s) not in {int, float} or not isfinite(result_window_s) or result_window_s <= 0):
            raise ValueError("Explicit AcquisitionNode and positive inventory result window are required")
        nonce = uuid4().hex
        subscription = await communication.subscribe_command_results(None, new_only=True,
            participant=participant, command_type="get_inventory",
            result_filter=lambda result: result.payload.get("request_nonce") == nonce)
        try:
            result = await asyncio.wait_for(communication.request_command(participant, "get_inventory", None,
                {"request_nonce": nonce}, result_window_s), result_window_s)
            if (result is None or result.success is not True or result.status != "succeeded"
                    or result.payload.get("request_nonce") != nonce
                    or result.session_id is not None or result.source_id != participant.component_id):
                raise RuntimeError("AcquisitionNode inventory is unconfirmed")
            inventory = deepcopy(result.payload)
            declarations = [DeviceDeclaration.from_dict(data) for data in inventory["devices"]]
            identities = [d.device_id for d in declarations]
            definitions = inventory["session_parameter_definitions"]
            if (len(set(identities)) != len(identities) or not isinstance(definitions, dict)
                    or not set(definitions).issubset(identities)
                    or any(not isinstance(value, dict) for value in definitions.values())):
                raise ValueError("Invalid installed-device parameter inventory")
            for fields in definitions.values():
                if any(not isinstance(name, str) or not isinstance(definition, dict)
                       or definition.get('type') not in ('integer', 'number', 'boolean', 'string')
                       or definition.get('adjustment_scope', 'experimenter') not in ('experimenter', 'administrator')
                       for name, definition in fields.items()):
                    raise ValueError('Invalid adapter parameter definition')
            if "configured_parameters" in inventory:
                from lab_sync_acquisition.device_adapter import validate_device_parameter_values
                configured = inventory["configured_parameters"]
                if (not isinstance(configured, dict) or set(configured) != {"scope", "session_id", "values"}
                        or configured["scope"] not in {"installation", "session"}
                        or (configured["scope"] == "installation" and configured["session_id"] is not None)
                        or (configured["scope"] == "session" and
                            (self._session is None or configured["session_id"] != self._session.session_id))
                        or not isinstance(configured["values"], dict)
                        or not set(configured["values"]).issubset(definitions)):
                    raise ValueError("Invalid configured-device parameter scope")
                for identity, values in configured["values"].items():
                    if not isinstance(values, dict) or any(not isinstance(name, str) for name in values):
                        raise ValueError("Invalid configured-device parameter values")
                    validate_device_parameter_values(values, definitions[identity])
            if 'administrative_configuration' in inventory:
                from lab_sync_acquisition.device_adapter import validate_administrative_readback
                validate_administrative_readback(inventory['administrative_configuration'], definitions)
            inventory.pop("request_nonce", None)
            return inventory
        finally:
            await subscription.unsubscribe()

    @service_operation(new_work=True)
    @_session_command
    async def update_device_configuration(self, participant, device_id, parameters, *, expected_revision,
                                          administrator_id, authorized, communication, result_window_s):
        """Convey an explicit administrative save to the configured node, without local file access."""
        from lab_sync_acquisition.device_adapter import validate_administrative_readback, validate_device_parameter_values
        if authorized is not True or not isinstance(administrator_id, str) or not administrator_id.strip():
            raise PermissionError('Explicit administrator authorization is required')
        inventory = await self.get_node_inventory(participant, communication=communication, result_window_s=result_window_s)
        definitions = inventory['session_parameter_definitions']
        if not isinstance(device_id, str) or device_id not in definitions or not isinstance(parameters, dict) or not parameters:
            raise ValueError('Installed device and nonempty administrative values are required')
        validate_device_parameter_values(parameters, definitions[device_id])
        if any(definitions[device_id][name].get('adjustment_scope', 'experimenter') != 'administrator' for name in parameters):
            raise ValueError('Only administrator parameters may be saved')
        current = inventory.get('administrative_configuration')
        if not current or not current['available'] or current['revision'] != expected_revision:
            return self._record_failed_command('update_device_configuration', ValueError('Saved configuration unavailable or revision changed; refresh and review'))
        result = await communication.request_runtime_command(participant, 'update_device_configuration', None,
            {'device_id': device_id, 'parameters': deepcopy(parameters), 'expected_revision': expected_revision,
             'administrator_id': administrator_id, 'authorized': authorized}, result_window_s)
        if result is None:
            return self._record_failed_command('update_device_configuration', RuntimeError('Configuration save is unconfirmed'), {'outcome': 'unconfirmed'})
        payload = result.payload
        if payload.get('outcome') == 'unconfirmed':
            return self._record_failed_command('update_device_configuration', RuntimeError('Configuration publication unconfirmed; read saved configuration'), {'outcome': 'unconfirmed'})
        if not result.success or result.status != 'succeeded':
            return self._record_failed_command('update_device_configuration', RuntimeError(result.reason or 'Node refused configuration update'))
        try:
            report = payload['administrative_configuration']
            validate_administrative_readback(report, definitions)
            expected_saved = deepcopy(current['saved'])
            expected_saved.setdefault(device_id, {}).update(parameters)
            if (payload.get('outcome') != 'succeeded' or report['available'] is not True
                    or report['saved'] != expected_saved or report['loaded'] != current['loaded']):
                raise ValueError('Saved values do not confirm the requested update')
        except (ValueError, TypeError, KeyError):
            return self._record_failed_command('update_device_configuration', RuntimeError('Invalid save confirmation; read saved configuration'), {'outcome': 'unconfirmed'})
        return self._record_successful_command('update_device_configuration', {'node_id': participant.component_id,
            'device_id': device_id, 'administrative_configuration': deepcopy(report)})

    @service_operation(new_work=True)
    async def launch_session(
        self,
        selections: Mapping[str, Iterable[DeviceDeclaration]],
        *,
        communication: NatsControllerCommunication,
        participants: Iterable[RuntimeParticipant],
        config_parameters: dict[str, Any],
        result_window_s: float,
        scientific_outputs: Iterable[ScientificOutputSelection] = (),
    ) -> ControllerCommandResult:
        """Serialize new launch admission with prior resource cleanup and transitions."""
        if self._experiment_operation_lock.locked():
            return self._record_failed_command("launch_session", RuntimeError("A runtime transition is in progress"))
        async with self._experiment_operation_lock:
            if self._session is None and self._runtime_cleanup_progress is not None:
                progress = self._runtime_cleanup_progress
                if progress.get("owner") != "launch":
                    return self._record_failed_command("launch_session", RuntimeError("Unresolved Session cleanup remains"))
                rollback = await self._rollback_initialization(progress, progress["communication"], result_window_s)
                if not all(item["confirmed"] for item in rollback):
                    return self._record_failed_command("launch_session", RuntimeError("Previous launch resources remain unresolved"),
                        {"session_id": progress["session_id"], "rollback": rollback})
                try:
                    await self._finish_launch_subscriptions(progress)
                except Exception as error:
                    return self._record_failed_command("launch_session", error,
                        {"session_id": progress["session_id"], "rollback": rollback})
                self._runtime_cleanup_progress = None
            return await self._launch_session(selections, communication=communication, participants=participants,
                config_parameters=config_parameters, result_window_s=result_window_s, scientific_outputs=scientific_outputs)

    async def _launch_session(self, selections, *, communication, participants, config_parameters,
                              result_window_s, scientific_outputs):
        """Resolve/reserve resources and confirm distributed preparation before initialization."""
        session_id = uuid4().hex
        acquired = []
        subscriptions = []
        rollback = []
        unconfirmed_reservations = []
        initialization_outcomes = []
        progress = None
        try:
            if self._session is not None:
                raise RuntimeError("Controller already owns a Session")
            if any(owner is not None for owner in (
                    self._acquisition_node, self._ingestor, self._storage_manager,
                    self._synchronization_manager)):
                raise ValueError("Direct service collaborators are for in-process development; "
                                 "launch_session requires an independent Controller")
            if result_window_s < 0:
                raise ValueError("result_window_s must be nonnegative")
            if communication.check_ready().ready is not True:
                raise ConnectionError("Controller NATS communication is not ready")
            if config_parameters.get("local_storage_roots") is not None:
                raise ValueError("Distributed launch cannot select node-local storage roots")
            participants = tuple(participants)
            scientific_outputs = tuple(scientific_outputs)
            mandatory = []
            for component_type in ("ingestor", "synchronization_manager"):
                matches = [p for p in participants if p.component_type == component_type]
                if len(matches) != 1:
                    raise ValueError(f"Launch requires one configured {component_type}")
                mandatory.extend(matches)
            nodes = {p.component_id: p for p in participants if p.component_type == "acquisition_node"}
            progress = self._session_closeout_progress(session_id)
            progress.update(owner="launch", communication=communication, subscriptions=subscriptions)

            async def request(participant, operation, payload=None, session_scoped=True):
                return await communication.request_runtime_command(
                    participant, operation, session_id if session_scoped else None,
                    payload or {}, result_window_s,
                )

            async def subscribe(awaitable):
                task = asyncio.create_task(awaitable)
                try:
                    subscription = await asyncio.shield(task)
                except asyncio.CancelledError:
                    subscriptions.append(await communication._join_runtime_request_step(task, propagate_cancellation=False))
                    raise
                subscriptions.append(subscription)

            def confirmed(result):
                return result is not None and result.success is True and result.status == "succeeded"

            # Keep the established Session result consumers for supported callers;
            # startup proof itself comes only from each isolated scoped requester.
            await subscribe(communication.subscribe_command_results(None))
            await subscribe(communication.subscribe_command_results(session_id))
            for participant in mandatory:
                result = await request(participant, "check_readiness", session_scoped=False)
                report = result.payload.get("service_readiness") if confirmed(result) else None
                if (
                    not isinstance(report, dict)
                    or report.get("ready") is not True
                    or report.get("required") is not True
                    or report.get("component_id") != participant.component_id
                    or report.get("component_type") != participant.component_type
                ):
                    raise RuntimeError(f"Mandatory {participant.component_type} readiness is unready or unknown")
            resolved = {}
            device_reports = []
            for node_id, requested in selections.items():
                requested = tuple(d for d in requested if d.enabled)
                if not requested:
                    continue
                critical = any(d.required for d in requested)
                participant = nodes.get(node_id)
                if participant is None:
                    if critical:
                        raise RuntimeError(f"Required node is not configured: {node_id}")
                    continue
                inventory_result = await request(participant, "get_inventory", session_scoped=False)
                readiness_result = await request(participant, "check_readiness", session_scoped=False)
                inventory = {}
                report = readiness_result.payload.get("acquisition_node_readiness") if confirmed(readiness_result) else None
                try:
                    if (
                        not confirmed(inventory_result)
                        or not isinstance(report, dict)
                        or report.get("node_id") != node_id
                        or type(report.get("ready")) is not bool
                        or "reserved_for_session_id" not in report
                    ):
                        raise ValueError("Missing or invalid current node report")
                    inventory = {d.device_id: d for d in (DeviceDeclaration.from_dict(data) for data in inventory_result.payload["devices"])}
                    remote_source = inventory_result.payload.get("synchronization_source_id")
                    configured_sync = mandatory[1].component_id
                    distributed = config_parameters.get("synchronization_configuration") is not None
                    if (remote_source is not None and (not distributed or remote_source != configured_sync)):
                        raise ValueError("Remote node requires matching configured synchronization authority")
                    if distributed and remote_source != configured_sync:
                        raise ValueError("Distributed synchronization cannot use a node-local clock owner")
                    if report["ready"] is not True or report.get("reserved_for_session_id") not in {None, session_id}:
                        raise ValueError("Node is not ready or available")
                    reports = {r["device_id"]: r for r in report["device_readiness"]}
                    services = report["service_readiness"]
                    if not isinstance(services, list) or any(
                        type(s.get("required")) is not bool
                        or type(s.get("ready")) is not bool
                        or (s["required"] and not s["ready"])
                        for s in services
                    ):
                        raise ValueError("Invalid node service readiness")
                    if any(d.enabled and (d.device_id not in reports or type(reports[d.device_id].get("ready")) is not bool) for d in inventory.values()):
                        raise ValueError("Incomplete or invalid device readiness")
                except (KeyError, TypeError, ValueError) as error:
                    if critical:
                        raise RuntimeError(f"Required node readiness is unknown/unavailable: {node_id}") from error
                    continue
                selected = []
                for selection in requested:
                    declaration = inventory.get(selection.device_id)
                    ready = declaration is not None and declaration.enabled and reports.get(selection.device_id, {}).get("ready") is True
                    if not ready:
                        if selection.required:
                            raise RuntimeError(f"Required device is unavailable: {selection.device_id}")
                        continue
                    selected.append(replace(declaration, required=selection.required))
                if not selected:
                    continue
                publication_error = None
                step = self._cleanup_step(session_id, participant)
                step["reservation_requested"] = True
                try:
                    reservation = await request(participant, "reserve")
                except Exception as error:
                    reservation = None
                    publication_error = str(error)
                if not confirmed(reservation) or reservation.payload.get("confirmed") is not True:
                    if reservation is not None and reservation.success is False:
                        progress["participants"].pop((participant.component_type, participant.component_id))
                    else:
                        # No initialization was requested: owner-keyed release is safe,
                        # but missing or invalid affirmative proof cannot discard ownership.
                        release_confirmed = False
                        try:
                            release = await request(participant, "release_reservation")
                            release_confirmed = confirmed(release) and release.payload.get("confirmed") is True
                            step["released"] = release_confirmed
                        except Exception:
                            pass
                        unconfirmed_reservations.append({"participant": participant.to_dict(),
                                                        "release_confirmed": release_confirmed,
                                                        "error": publication_error})
                        if not release_confirmed:
                            raise RuntimeError(f"Reservation cleanup is unconfirmed: {node_id}")
                    if any(d.required for d in selected):
                        raise RuntimeError(f"Required node reservation unconfirmed/rejected: {node_id}")
                    continue
                acquired.append(participant)
                resolved[node_id] = tuple(selected)
                device_reports.extend(DeviceReadiness(d.device_id, True, reports[d.device_id].get("reason", "ready"),
                    reports[d.device_id].get("capabilities_available", ())) for d in selected)
            parameters = dict(config_parameters)
            parameters.pop("session_id", None)
            parameters.pop("selected_devices", None)
            parameters.pop("expected_runtime_participants", None)
            if parameters.get("storage_location") is None:
                parameters["storage_location"] = "default"
            parameters["storage_configuration"] = {**(parameters.get("storage_configuration") or {}),
                "artifact_destination_binding_required": True}
            config = SessionConfig(**parameters, session_id=session_id,
                selected_devices=[d for devices in resolved.values() for d in devices],
                expected_runtime_participants=tuple((*mandatory, *acquired)))
            storage_owners = [p for p in participants if p.component_type == "storage_manager"]
            if not storage_owners:
                owner = getattr(getattr(self, "_maintenance", None), "_framework_storage", None)
                storage_owners = [owner] if owner is not None else []
            if len(storage_owners) != 1:
                raise ValueError("Session destination admission requires one configured StorageManager")
            admission = await communication.request_persistence_command(storage_owners[0],
                "admit_session_artifact_destination", session_id,
                {"destination_id": config.storage_location}, result_window_s,
                command_id=json.dumps([session_id, "admit_session_artifact_destination"], separators=(",", ":")))
            binding = admission.payload.get("binding") if confirmed(admission) else None
            if (not isinstance(binding, dict) or admission.payload.get("admitted") is not True
                    or admission.payload.get("session_id") != session_id
                    or admission.payload.get("storage_id") != storage_owners[0].component_id
                    or binding.get("session_id") != session_id
                    or binding.get("storage_id") != storage_owners[0].component_id
                    or binding.get("destination_id") != config.storage_location
                    or not isinstance(binding.get("root"), str) or not binding["root"]
                    or binding.get("legacy") is not False):
                raise RuntimeError("Session scientific destination admission is unconfirmed")
            self._session = Session(session_id, config)
            preparation_reports = []
            for participant in (*mandatory, *acquired):
                # Record the cleanup obligation before publication: a missing result
                # cannot prove participant preparation never started.
                self._cleanup_step(self._session, participant)["initialization_requested"] = True
                payload = {}
                if participant.component_type == "synchronization_manager" and config.synchronization_configuration is not None:
                    payload = {"synchronization_configuration": config.synchronization_configuration}
                if participant.component_type == "acquisition_node":
                    payload = {"selected_devices": [d.to_dict() for d in resolved[participant.component_id]],
                               "device_configurations": {d.device_id: (config.device_configurations or {}).get(d.device_id)
                                   for d in resolved[participant.component_id]},
                               "scientific_outputs": [s.to_dict() for s in scientific_outputs
                                   if s.source_node_id == participant.component_id and s.source_device_id in {d.device_id for d in resolved[participant.component_id]}]}
                result = await request(participant, "initialize_session", payload)
                preparation = result.payload.get("preparation") if confirmed(result) else None
                prepared = isinstance(preparation, dict) and preparation.get("ready") is True and preparation.get("component_id") == participant.component_id and preparation.get("component_type") == participant.component_type
                outcome = "succeeded" if prepared else ("failed" if result is not None and result.status == "failed" and result.success is False else "unconfirmed")
                initialization_outcomes.append({"participant": participant.to_dict(), "outcome": outcome,
                                                "reason": result.reason if result is not None else "No confirmed initialization result"})
                if not prepared:
                    raise RuntimeError(f"Participant initialization {outcome}: {participant.component_id}; {initialization_outcomes[-1]['reason']}")
                preparation_reports.append(ServiceReadiness(participant.component_id, participant.component_type, True, True, "session_prepared"))
            self._session.initialize(device_reports, preparation_reports)
            preservation = await communication.request_persistence_command(
                mandatory[0], "preserve_initial_session_record", session_id,
                {"session_record": _to_plain_data(self._session_record_evidence())}, result_window_s,
                command_id=json.dumps([session_id, "preserve_initial_session_record"], separators=(",", ":")))
            if (preservation is None or preservation.success is not True or preservation.status != "succeeded"
                    or preservation.payload.get("session_id") != session_id
                    or preservation.payload.get("initial_record_preserved") is not True
                    or not isinstance(preservation.payload.get("storage_id"), str)
                    or not preservation.payload["storage_id"]
                    or any(p.component_type == "storage_manager" and p.component_id != preservation.payload["storage_id"]
                           for p in participants)
                    or preservation.payload.get("configuration_confirmed") is not True):
                raise RuntimeError("Complete accepted Session configuration preservation is unconfirmed")
            self._launch_communication = communication
            self._reserved_participants = tuple(acquired)
            await subscribe(communication.subscribe_experiment_expiry_evidence(session_id, self))
            self._launch_result_window_s = result_window_s
            await subscribe(communication.subscribe_health_interpretation_evidence(
                session_id, self, self.execute_launched_controller_action_decision))
            self._launch_subscriptions = tuple(subscriptions)
            self._runtime_cleanup_progress = None
            return self._record_successful_command("launch_session", {"session_id": session_id,
                "session_state": self._session.current_state.value, "configuration": config.to_dict(),
                "unconfirmed_reservations": unconfirmed_reservations, "initialization": initialization_outcomes})
        except (Exception, asyncio.CancelledError) as error:
            try:
                if progress is not None:
                    rollback = await self._rollback_initialization(progress, communication, result_window_s)
                    await self._finish_launch_subscriptions(progress)
                    if all(item["confirmed"] for item in rollback):
                        self._runtime_cleanup_progress = None
            except Exception as cleanup_error:
                rollback.append({"operation": "unsubscribe_command_results", "confirmed": False,
                                 "error": str(cleanup_error)})
            finally:
                if self._session is not None and self._session.session_id == session_id:
                    self._session = None
                    self._launch_communication = None
                    self._reserved_participants = ()
                    self._launch_result_window_s = None
                    self._launch_subscriptions = ()
            if isinstance(error, asyncio.CancelledError):
                raise
            result = ControllerCommandResult("launch_session", False,
                {"session_id": session_id, "rollback": rollback,
                 "unconfirmed_reservations": unconfirmed_reservations,
                 "initialization": initialization_outcomes}, str(error))
            self._command_results.append(result)
            self._last_result = result
            return result

    @service_operation(new_work=True)
    @_session_command
    async def start_launched_session(self, *, expected_session_id: str | None = None) -> ControllerCommandResult:
        """Start reserved distributed acquisition through existing runtime commands."""
        if self._experiment_operation_lock.locked():
            return self._record_failed_command("start_session", RuntimeError("A runtime transition is in progress"))
        async with self._experiment_operation_lock:
            return await self._start_launched_session(expected_session_id)

    async def _start_launched_session(self, expected_session_id=None) -> ControllerCommandResult:
        session = self._require_session(expected_session_id=expected_session_id)
        if self._launch_communication is None:
            return self._record_failed_command("start_session",
                RuntimeError("A launched Session communication binding is required"))
        if session.current_state != SessionState.INITIALIZED:
            return self._record_failed_command("start_session", RuntimeError("Session must be initialized before start"))
        self._runtime_cleanup_confirmed = False
        try:
            if session.configuration.synchronization_configuration is not None:
                await self._request_launched_runtime(self._synchronization_participant(), "start_runtime",
                    {"node_ids": [p.component_id for p in self._reserved_participants]})
            for participant in self._reserved_participants:
                result = await self._request_launched_runtime(participant, "start_runtime", {})
                if result is None or result.success is not True:
                    raise RuntimeError(f"Runtime start unconfirmed/failed: {participant.component_id}")
            session.start()
            return self._record_successful_command("start_session", {"session_state": session.current_state.value})
        except (Exception, asyncio.CancelledError) as error:
            for participant in session.configuration.expected_runtime_participants:
                step = self._cleanup_step(session, participant)
                step["initialization_requested"] = True
                step["reservation_requested"] = participant in self._reserved_participants
            self._mark_session_failed(str(error))
            rollback = await self._rollback_initialization(self._runtime_cleanup_progress,
                self._launch_communication, self._launch_result_window_s)
            self._runtime_cleanup_confirmed = bool(rollback) and all(item["confirmed"] for item in rollback)
            if isinstance(error, asyncio.CancelledError):
                raise
            return self._record_failed_command("start_session", error, {"rollback": rollback})

    @service_operation()
    @_session_command
    async def stop_launched_session(self, reason: str | None = None) -> ControllerCommandResult:
        """Stop/finalize every reserved node before releasing it, independently of global collection."""
        if self._experiment_operation_lock.locked():
            return self._record_failed_command("stop_session", RuntimeError("Experiment operation is in progress"))
        async with self._experiment_operation_lock:
            return await self._stop_launched_session(reason)

    async def _stop_launched_session(self, reason: str | None, *, failure=None) -> ControllerCommandResult:
        session = self._require_session()
        if self._launch_communication is None:
            return self._record_failed_command("stop_session",
                RuntimeError("A launched Session communication binding is required"))
        if failure is not None and self._normal_stop_owns_cleanup(session):
            return await self._account_accepted_decision(session, failure)
        if self._normal_stop_task is not None and self._normal_stop_task is not asyncio.current_task():
            return self._record_failed_command("stop_session", RuntimeError("Normal Stop is in progress"))
        try:
            self._admit_session_closeout(session, "fatal" if failure is not None else "normal_stop")
        except RuntimeError as error:
            return self._record_failed_command("stop_session", error)
        self._runtime_cleanup_confirmed = False
        outcomes = []
        participants = self._reserved_participants
        if failure is not None:
            participants = (*participants, self._synchronization_participant())
        for participant in participants:
            # Allocate before dispatch. A lost result, including cancellation in
            # unsubscribe, retries the owner's cached operation with a fresh nonce.
            node = self._cleanup_step(session, participant)
            try:
                request = self._request_cleanup_stop(session, participant, self._launch_result_window_s)
                result = (await asyncio.wait_for(request, self._launch_result_window_s)
                          if failure is not None else await request)
                if self._session is not session:
                    raise RuntimeError("Controller Session changed during Normal Stop")
                if result is None or result.success is not True:
                    raise RuntimeError("Node stop/local finalization unconfirmed")
                node["stop_command_id"] = result.command_id
                if failure is None:
                    await self._request_cleanup_release(session, participant, self._launch_result_window_s)
                outcomes.append({"participant": participant.to_dict(), "released": failure is None,
                    "cleanup_confirmed": True, "result": result.to_dict()})
            except Exception as error:
                outcomes.append({"participant": participant.to_dict(), "released": False,
                                 "cleanup_confirmed": False, "error": str(error)})
        if failure is not None:
            accounted = await self._account_accepted_decision(session, failure)
            self._refresh_kill_cleanup(session, outcomes)
            details = {**accounted.details, "participant_outcomes": outcomes,
                       "cleanup_confirmed": self._runtime_cleanup_confirmed}
            if not self._runtime_cleanup_confirmed:
                return self._record_failed_command("execute_controller_action_decision",
                    RuntimeError("Remote cleanup is unconfirmed"), details)
            return self._record_successful_command("execute_controller_action_decision", details)
        if any(not o["released"] for o in outcomes):
            execution_unconfirmed = (self._active_experiment_id is not None
                and self._experiment_activation_outcome(self._active_experiment_id) == "unconfirmed")
            if not execution_unconfirmed:
                self._mark_session_failed("Distributed runtime cleanup unconfirmed")
                self._normal_stop_failure_session = session
            return self._record_failed_command("stop_session", RuntimeError("Distributed runtime cleanup unconfirmed"),
                {"session_id": session.session_id, "nodes": outcomes,
                 **({"outcome": "unconfirmed"} if execution_unconfirmed else {})})
        if self._active_experiment_id is not None:
            # Nodes already finalized their files; record the Controller-owned Experiment end only.
            end_time = self._current_session_time_s()
            if session.configuration.synchronization_configuration is not None:
                try:
                    result = await self._request_launched_runtime(self._synchronization_participant(), "read_session_time", {})
                except Exception as error:
                    return self._record_failed_command("stop_session", error,
                        {"session_id": session.session_id, "nodes": outcomes, "experiment_end_unconfirmed": True})
                end_time = result.payload["session_time_s"]
            if self._active_experiment_id is not None:
                evidence = self._resolve_experiment_end(self._active_experiment_id,
                    cleanup_confirmed=True, end_time=end_time)
                if evidence is None:
                    return self._record_failed_command("stop_session",
                        RuntimeError("An accepted fatal decision must resolve this Experiment"),
                        {"session_id": session.session_id, "outcome": "unconfirmed"})
        if session.current_state == SessionState.RUNNING:
            session.stop(reason)
        if any(self._launch_communication.session_acquisition_completion(p, session.session_id) is None
               for p in self._reserved_participants):
            return self._record_failed_command("stop_session", RuntimeError("Node Stop confirmation invalidated"),
                {"session_id": session.session_id, "nodes": outcomes})
        self._runtime_cleanup_confirmed = True
        return self._record_successful_command("stop_session", {"session_id": session.session_id,
            "session_state": session.current_state.value, "nodes": outcomes})

    async def _rollback_initialization(self, progress, communication, window):
        """Resume only original-attempt resource cleanup, never initialization."""
        sid = progress["session_id"]
        outcomes = []

        async def request(participant, step, operation):
            identity = step.setdefault(operation + "_command_id", uuid4().hex)
            result = await communication.request_runtime_command(participant, operation, sid, {}, window,
                                                                 command_id=identity)
            if result is not None and result.success is False:
                step.pop(operation + "_command_id", None)
            if result is not None and result.success is True and result.payload.get("confirmed") is True:
                return
            # A current empty report alone cannot exclude an earlier queued
            # acquisition. Require an owner resolution of the original cleanup
            # command before reconciling an already-cleared node binding.
            if (participant.component_type == "acquisition_node" and result is not None
                    and result.success is False and await available(participant)):
                step["released"] = True
                step["initialization_aborted"] = True
                return
            raise RuntimeError(f"{operation} is unconfirmed")

        async def available(participant):
            result = await communication.request_runtime_command(participant, "check_readiness", None, {}, window)
            if result is None or result.success is not True:
                return False
            payload = result.payload
            diagnostics = payload.get("service_diagnostics", {})
            if participant.component_type == "acquisition_node":
                report = payload.get("acquisition_node_readiness", {})
                owned = diagnostics.get("participation", {})
                return (report.get("node_id") == participant.component_id
                        and "reserved_for_session_id" in report and report["reserved_for_session_id"] is None
                        and "session_id" in owned and owned["session_id"] is None
                        and owned.get("is_running") is False)
            if participant.component_type == "ingestor":
                intake = diagnostics.get("session_intake", {})
                return "session_id" in intake and intake["session_id"] is None
            return ("prepared_session_id" in diagnostics and diagnostics["prepared_session_id"] is None
                    and diagnostics.get("active_mappings") == []
                    and "clock_stop_outcome" in diagnostics
                    and diagnostics["clock_stop_outcome"] in {None, "completed"})

        for key, step in progress["participants"].items():
            participant = RuntimeParticipant(*key)
            node = participant.component_type == "acquisition_node"
            try:
                if step.get("initialization_requested") and not step.get("initialization_aborted"):
                    await request(participant, step, "abort_session_initialization")
                    step["initialization_aborted"] = True
                    outcomes.append({"participant": participant.to_dict(), "operation": "abort_session_initialization", "confirmed": True})
                if node and step.get("reservation_requested") and not step["released"]:
                    await request(participant, step, "release_reservation")
                    step["released"] = True
                    outcomes.append({"participant": participant.to_dict(), "operation": "release_reservation", "confirmed": True})
                if not await available(participant):
                    raise RuntimeError("Participant resource availability is unconfirmed")
                outcomes.append({"participant": participant.to_dict(), "operation": "resource_availability", "confirmed": True})
            except Exception as error:
                outcomes.append({"participant": participant.to_dict(), "operation": "abort_session_initialization"
                    if step.get("initialization_requested") and not step.get("initialization_aborted")
                    else "release_reservation" if node and not step["released"] else "resource_availability",
                    "confirmed": False, "reason": "cleanup_unconfirmed", "error": str(error)})
        return outcomes

    async def _finish_launch_subscriptions(self, progress):
        """Retain unresolved failed-launch subscription handles through retry."""
        from lab_sync_acquisition.nats_communication import _unsubscribe_session_subscription
        for subscription in tuple(progress["subscriptions"]):
            await _unsubscribe_session_subscription(subscription)
            progress["subscriptions"].remove(subscription)

    def _cleanup_step(self, session, participant, initial_command_id=None):
        """Own each Session participant's cleanup identity independently of a coroutine."""
        progress = self._session_closeout_progress(session)
        return progress["participants"].setdefault((participant.component_type, participant.component_id),
            {"stop_command_id": initial_command_id or uuid4().hex,
             "release_command_id": uuid4().hex, "released": False})

    def _session_closeout_progress(self, session):
        """Retain admission and completed work in the existing Session cleanup progress."""
        session_id = session if isinstance(session, str) else session.session_id
        if (isinstance(session, str) and self._session is not None or
                not isinstance(session, str) and self._session is not session):
            raise RuntimeError("Controller Session changed during cleanup")
        if self._runtime_cleanup_progress is None:
            self._runtime_cleanup_progress = {"session_id": session_id, "participants": {}}
        progress = self._runtime_cleanup_progress
        if progress["session_id"] != session_id:
            raise RuntimeError("Cleanup progress belongs to another Session")
        return progress

    def _admit_session_closeout(self, session, owner):
        """Select the physical closeout owner once, not when health evidence arrives."""
        with self._service_operation_lock:
            progress = self._session_closeout_progress(session)
            previous = progress.get("owner")
            if previous is not None and previous != owner:
                raise RuntimeError(f"Session closeout is owned by {previous}")
            progress["owner"] = owner

    async def _request_cleanup_stop(self, session, participant, window, *, initial_command_id=None):
        """Reuse uncertain/successful owner work; a confirmed failure permits a new explicit attempt."""
        step = self._cleanup_step(session, participant, initial_command_id)
        communication = self._launch_communication
        completed = communication.session_acquisition_completion(participant, session.session_id)
        if completed is not None:
            step["stop_command_id"] = completed.command_id
            return completed
        resolution = communication.runtime_stop_resolution(participant, session.session_id)
        if (resolution is not None and resolution.command_id == step["stop_command_id"]
                and resolution.status == "failed" and resolution.success is False):
            step["stop_command_id"] = uuid4().hex
        return await communication.request_runtime_command(participant, "stop_runtime", session.session_id,
            {}, window, command_id=step["stop_command_id"])

    async def _resume_normal_stop_runtime(self, session, reason):
        """Resume unfinished work, without confusing invalid proof with unfinished cleanup."""
        if session.current_state == SessionState.COMPLETED:
            return
        progress = self._runtime_cleanup_progress
        steps = progress["participants"] if progress is not None and progress["session_id"] == session.session_id else {}
        released = bool(self._reserved_participants) and all(
            steps.get((p.component_type, p.component_id), {}).get("released", False)
            for p in self._reserved_participants)
        if released and self._active_experiment_id is None and session.current_state != SessionState.RUNNING:
            if any(self._launch_communication.session_acquisition_completion(p, session.session_id) is None
                   for p in self._reserved_participants):
                raise RuntimeError("Completed node cleanup proof is unconfirmed")
            # This phase confirms nodes only; synchronization and full producer
            # proof are still required by marker publication and final consumers.
            self._runtime_cleanup_confirmed = True
            return
        stopped = await self.stop_launched_session(reason)
        if not stopped.succeeded:
            raise RuntimeError(stopped.error)

    async def _request_cleanup_release(self, session, participant, window, payload=None):
        """Share confirmed/uncertain release progress across every Session closeout path."""
        step = self._cleanup_step(session, participant)
        if step["released"]:
            return
        if step.pop("release_failed", False):
            step["release_command_id"] = uuid4().hex
            step.pop("release_payload", None)
        parameters = step.setdefault("release_payload", deepcopy(payload or {}))
        node = participant.component_type == "acquisition_node"
        operation = "release_reservation" if node else "release_session"
        result = await self._launch_communication.request_runtime_command(participant, operation,
            session.session_id, parameters, window, command_id=step["release_command_id"])
        if self._session is not session:
            raise RuntimeError("Controller Session changed during participant release")
        if result is None or result.success is not True or result.payload.get("confirmed" if node else "released") is not True:
            step["release_failed"] = result is not None and result.status == "failed" and result.success is False
            raise RuntimeError("Participant release is unconfirmed")
        step["released"] = True

    def _synchronization_participant(self) -> RuntimeParticipant:
        participants = [p for p in self._require_session().configuration.expected_runtime_participants
                        if p.component_type == "synchronization_manager"]
        if len(participants) != 1:
            raise RuntimeError("Exactly one authoritative synchronization participant is required")
        return participants[0]

    async def _request_launched_runtime(self, participant, operation, payload):
        session = self._require_session()
        if self._launch_communication is None:
            raise RuntimeError("A launched Session communication binding is required")
        result = await self._launch_communication.request_runtime_command(participant, operation,
            session.session_id, payload, self._launch_result_window_s)
        if self._session is not session:
            raise RuntimeError("Session binding changed during runtime request")
        if operation in {"read_application_progression", "activate_experiment_runtime"}:
            # These operations distinguish owner rejection from unavailable knowledge.
            return result
        if result is None or result.success is not True:
            raise RuntimeError(f"{operation} unconfirmed: {result.reason if result else 'missing response'}")
        if participant.component_type == "synchronization_manager" and operation in {
                "start_runtime", "read_session_time", "assess_synchronization", "resynchronize"}:
            from math import isfinite
            value = result.payload.get("session_time_s")
            if type(value) not in (int, float) or not isfinite(value):
                raise ValueError("Authoritative Session Time readback is malformed")
            if operation == "assess_synchronization" and "retire_measurements_started_at_s" in payload:
                if result.payload.get("measurements_retired") is not True:
                    raise ValueError("Measurement retirement is unconfirmed")
            elif operation != "read_session_time":
                qualities = result.payload.get("qualities")
                expected = set(payload["node_ids"])
                if (not isinstance(qualities, list) or len(qualities) != len(expected)
                        or {q.get("acquisition_node_id") for q in qualities} != expected
                        or any(q.get("session_id") != session.session_id or q.get("acceptable") is not True
                               for q in qualities)):
                    raise ValueError("Incomplete or invalid synchronization readiness readback")
                if "measurement_duration_s" in payload:
                    bounds = result.payload.get("measurement_end_session_time_s")
                    if (not isinstance(bounds, dict) or set(bounds) != expected
                            or any(type(end) not in (int, float) or not isfinite(end) or end <= value
                                   for end in bounds.values())):
                        raise ValueError("Bounded synchronization measurement admission is unconfirmed")
        return result

    def _ingestor_participant(self):
        participants = [p for p in self._require_session().configuration.expected_runtime_participants
                        if p.component_type == "ingestor"]
        if len(participants) != 1:
            raise RuntimeError("Exactly one authoritative Ingestor participant is required")
        return participants[0]

    @service_operation(new_work=True)
    @_session_command
    async def start_launched_experiment(self, experiment_id: str, *,
            scientific_outputs: Iterable[ScientificOutputSelection] = (),
            runtime_health_mapping: Mapping[str, Iterable[ExperimentRuntimeHealthMapping]] | None = None,
            details: dict[str, Any] | None = None,
            configuration: ExperimentConfiguration | None = None,
            storage_participant: RuntimeParticipant | None = None,
            expected_session_id: str | None = None) -> ControllerCommandResult:
        """Prepare, synchronize and activate Experiment runtime exclusively through NATS."""
        async with self._experiment_operation_lock:
            session = self._require_session(expected_session_id=expected_session_id)
            prepared = []
            canonical_started = False
            activation_rejected = False
            start_time = None
            try:
                self._require_launched_workflow()
                if not isinstance(configuration, ExperimentConfiguration):
                    raise ValueError("An explicit ExperimentConfiguration is required")
                configuration = ExperimentConfiguration.from_dict(configuration.to_dict())
                if (self._normal_stop_owns_cleanup(session) or self._normal_stop_task is not None or self._acquisition_marker_session is session
                        or session.current_state != SessionState.RUNNING
                        or self._active_experiment_id is not None):
                    raise RuntimeError("Experiment requires a running Session without an active Experiment")
                session.check_experiment_can_start(experiment_id)
                outputs = tuple(scientific_outputs)
                details = deepcopy(details)
                descriptor = next((d for d in session.experiment_descriptors if d.experiment_id == experiment_id), None)
                if descriptor is not None:
                    if descriptor.details != details:
                        raise ValueError("Experiment details conflict with existing descriptor")
                    if descriptor.configuration != configuration:
                        raise ValueError("Experiment configuration conflicts with existing descriptor")
                    if outputs and outputs != descriptor.scientific_outputs:
                        raise ValueError("Scientific outputs conflict with the Experiment descriptor")
                    outputs = descriptor.scientific_outputs
                selected = configuration.participating_devices
                if not selected:
                    raise ValueError("An Experiment requires explicit participating data-acquisition devices")
                reserved = {p.component_id: p for p in self._reserved_participants}
                accepted_ids = {d.device_id for d in session.configuration.selected_devices}
                if (set(selected) - set(reserved)
                        or any(identity not in accepted_ids for ids in selected.values() for identity in ids)):
                    raise ValueError("Experiment participation must use Session-selected devices on reserved nodes")
                if not any(d.scientific_products and any(d.device_id in ids for ids in selected.values())
                           for d in session.configuration.selected_devices):
                    raise ValueError("An Experiment requires a participating device with declared scientific products")
                nodes = {node: reserved[node] for node in selected}
                health_by_node = {node_id: tuple(values) for node_id, values in (runtime_health_mapping or {}).items()}
                if any(node_id not in nodes for node_id in health_by_node):
                    raise ValueError("Health context references an unreserved AcquisitionNode")
                health = tuple(item for values in health_by_node.values() for item in values)
                if any(not isinstance(item, ExperimentRuntimeHealthMapping) for item in health):
                    raise TypeError("Health context must use ExperimentRuntimeHealthMapping")
                if any(output.source_device_id not in selected.get(output.source_node_id, ()) for output in outputs):
                    raise ValueError("Scientific output references a nonparticipating device")
                if (set(configuration.recording_budgets or {}) - set(reserved)
                        or set(configuration.device_configurations or {}) - set(nodes)
                        or any(set(devices) - set(selected.get(node, ()))
                               for node, devices in (configuration.device_configurations or {}).items())):
                    raise ValueError("Experiment configuration references a nonparticipating device or unreserved node")
                capacity_reports = []
                for node_id, participant in nodes.items():
                    capacity = await self._request_launched_runtime(participant, "check_experiment_capacity",
                        {"scientific_outputs": [o.to_dict() for o in outputs if o.source_node_id == node_id],
                         "configuration": configuration.to_dict()})
                    capacity_reports.append(capacity.payload["capacity"])
                if storage_participant is None:
                    storage_participant = getattr(getattr(self, "_maintenance", None), "_framework_storage", None)
                if not isinstance(storage_participant, RuntimeParticipant) or storage_participant.component_type != "storage_manager":
                    raise ValueError("An explicitly configured preservation StorageManager is required")
                capacity = await self._request_launched_runtime(storage_participant, "check_experiment_capacity",
                    {"required_bytes": configuration.preservation_budget_bytes,
                     "recording_estimates": [r.get("estimate", {"valid": False}) for r in capacity_reports]})
                capacity_reports.append(capacity.payload["capacity"])
                validate_storage_capacity(capacity_reports)
                session.record_service_readiness((ServiceReadiness(self._component_id,
                    "experiment_storage_capacity", True, True, str(capacity_reports)),))
                closed_loop_parameters = {}
                for node_id, participant in nodes.items():
                    prepared.append(participant)
                    result = await self._request_launched_runtime(participant, "prepare_experiment_scientific_outputs",
                        {"experiment_id": experiment_id, "scientific_outputs":
                         [output.to_dict() for output in outputs if output.source_node_id == node_id],
                         "configuration": configuration.to_dict()})
                    if result.payload.get("preparation", {}).get("ready") is not True:
                        raise RuntimeError("Experiment output preparation is unconfirmed")
                    closed_loop_parameters[node_id] = result.payload.get("closed_loop_device_configurations", {})
                assessment = await self._request_launched_runtime(self._synchronization_participant(),
                    "assess_synchronization", {"node_ids": list(nodes),
                                              "measurement_duration_s": configuration.duration_s})
                start_time = assessment.payload["session_time_s"]
                authorized_mappings = {q["acquisition_node_id"]: q.get("mapping")
                                       for q in assessment.payload["qualities"]}
                if session.current_state != SessionState.RUNNING:
                    raise RuntimeError("Session ended during Experiment preparation")
                session.ensure_experiment_descriptor(experiment_id, details, (), scientific_outputs=outputs,
                                                     configuration=configuration)
                evidence = session.record_experiment_lifecycle(experiment_id, "experiment_start", start_time, details)
                self._active_experiment_id = experiment_id
                self._active_experiment_runtime_health_mapping = health
                canonical_started = True
                for node_id in nodes:
                    mapping = authorized_mappings[node_id]
                    deadline = start_time + configuration.duration_s
                    self._remember_experiment_deadline(node_id, experiment_id, {
                        "experiment_id": experiment_id, "duration_s": configuration.duration_s,
                        "experiment_start_session_time_s": start_time, "session_deadline_s": deadline,
                        "local_deadline_s": mapping["local_time_anchor_s"] + (
                            deadline - mapping["session_time_anchor_s"]) / mapping["scale"],
                        "mapping": mapping})
                closed_loop_grants = experiment_closed_loop_grants(configuration, nodes,
                    device_configurations=closed_loop_parameters)
                # Acquisition context cannot precede the Controller-owned canonical start.
                for participant in nodes.values():
                    activation = await self._request_launched_runtime(participant, "activate_experiment_runtime",
                        {"context": ActiveExperimentRuntimeContext(experiment_id, start_time, configuration.duration_s).to_dict(),
                         "authorized_mapping": authorized_mappings[participant.component_id],
                         "closed_loop_grants": list(closed_loop_grants),
                         "health_mapping": [item.to_dict() for item in health_by_node.get(participant.component_id, ())]})
                    if activation is None:
                        raise RuntimeError("Experiment activation confirmation is unavailable")
                    if activation.success is not True:
                        activation_rejected = True
                        raise RuntimeError(f"Experiment activation rejected: {activation.reason}")
                    if (activation.payload.get("deadline", {}).get("mapping") is None
                            or activation.payload["deadline"]["mapping"] != authorized_mappings.get(participant.component_id)):
                        raise ValueError("Experiment activation conflicts with authorized synchronization mapping")
                    self._remember_experiment_deadline(participant.component_id, experiment_id,
                        activation.payload.get("deadline"))
                if session.current_state != SessionState.RUNNING:
                    raise RuntimeError("Session ended during Experiment preparation")
                self._reconcile_expiry_if_complete(experiment_id)
                return self._record_successful_command("start_experiment", evidence.to_dict())
            except BaseException as error:
                unconfirmed = canonical_started and not activation_rejected and not isinstance(error, asyncio.CancelledError)
                feedback = {"session_id": session.session_id, "experiment_id": experiment_id,
                            **({"outcome": "unconfirmed"} if unconfirmed else
                               {"outcome": "rejected"} if activation_rejected else {})}
                if not unconfirmed and not isinstance(error, asyncio.CancelledError):
                    rejection = RuntimeEvidenceMessage(uuid4().hex, session.session_id,
                        "experiment_start_rejected", self._component_id,
                        {"experiment_id": experiment_id, "reason": str(error),
                         "session_time_s": None, "timing_unconfirmed": True}, False)
                    feedback["rejection_evidence"] = rejection.to_dict()
                # Retain scoped uncertainty before cleanup yields to evidence callbacks.
                outcome = self._record_failed_command("start_experiment", error, feedback)
                cleanup_confirmed = True
                for participant in prepared:
                    try:
                        cleanup = await self._request_launched_runtime(participant, "finalize_experiment_scientific_outputs",
                                                                      {"experiment_id": experiment_id})
                        if (cleanup.payload.get("confirmed") is not True
                                or cleanup.payload.get("experiment_id") != experiment_id):
                            raise RuntimeError("Experiment cleanup confirmation is invalid")
                        if start_time is not None:
                            await self._retire_experiment_measurements(participant.component_id, start_time)
                    except Exception as cleanup_error:
                        cleanup_confirmed = False
                        self._record_failed_command("finalize_experiment_cleanup", cleanup_error)
                if canonical_started and self._session is session and self._active_experiment_id == experiment_id:
                    self._resolve_experiment_end(experiment_id, cleanup_confirmed=cleanup_confirmed,
                        event_type=("experiment_stop" if unconfirmed else
                                    "experiment_abort" if isinstance(error, asyncio.CancelledError) else "experiment_fail"),
                        details={"reason": str(error), "end_time_unconfirmed": True})
                if isinstance(error, asyncio.CancelledError):
                    raise
                session.record_service_readiness((ServiceReadiness(self._component_id,
                    "experiment_preparation", True, False, str(error)),))
                return outcome

    def _remember_experiment_deadline(self, node_id, experiment_id, deadline):
        from math import isfinite
        session = self._require_session()
        descriptor = next(d for d in session.experiment_descriptors if d.experiment_id == experiment_id)
        start = next(e for e in session.experiment_lifecycle_evidence
                     if e.experiment_id == experiment_id and e.event_type == "experiment_start")
        if (not isinstance(deadline, dict) or deadline.get("experiment_id") != experiment_id
                or deadline.get("duration_s") != descriptor.configuration.duration_s
                or deadline.get("experiment_start_session_time_s") != start.session_time_s
                or deadline.get("session_deadline_s") != start.session_time_s + descriptor.configuration.duration_s
                or type(deadline.get("local_deadline_s")) not in (int, float)
                or not isfinite(deadline["local_deadline_s"])):
            raise ValueError("Incomplete Experiment activation deadline")
        mapping = deadline.get("mapping")
        if self._launch_communication is None:
            if (mapping != {"source": "co_located_synchronization_manager"}
                    or deadline["local_deadline_s"] != self._synchronization_manager.local_deadline_for_session_time(
                        deadline["session_deadline_s"])):
                raise ValueError("Conflicting local Experiment deadline")
        elif (not isinstance(mapping, dict) or mapping.get("session_id") != session.session_id
                or mapping.get("acquisition_node_id") != node_id
                or any(type(mapping.get(k)) not in (int, float) or not isfinite(mapping[k])
                       for k in ("local_time_anchor_s", "session_time_anchor_s", "scale", "created_session_time_s"))
                or mapping["scale"] <= 0
                or deadline["local_deadline_s"] != mapping["local_time_anchor_s"] + (
                    deadline["session_deadline_s"] - mapping["session_time_anchor_s"]) / mapping["scale"]):
            raise ValueError("Incomplete or inconsistent Experiment deadline mapping")
        key = (session.session_id, experiment_id, node_id)
        if key in self._experiment_deadlines and self._experiment_deadlines[key] != deadline:
            raise ValueError("Conflicting Experiment activation deadline")
        self._experiment_deadlines[key] = deepcopy(deadline)

    def _experiment_nodes(self, session, experiment_id):
        """Resolve execution owners from the accepted Experiment, not the Session reservation scope."""
        descriptor = next((d for d in session.experiment_descriptors if d.experiment_id == experiment_id), None)
        if descriptor is None or descriptor.configuration is None or not descriptor.configuration.participating_devices:
            raise RuntimeError("Experiment participation is not established")
        return tuple(p for p in self._reserved_participants
                     if p.component_id in descriptor.configuration.participating_devices)

    @service_operation()
    def accept_experiment_expiry(self, message: RuntimeEvidenceMessage) -> bool:
        """Reconcile exact node expiry proof without transferring canonical lifecycle authority."""
        from math import isfinite
        session = self._require_session()
        if message.session_id != session.session_id or message.evidence_type != "experiment_duration_expired":
            raise ValueError("Expiry evidence has mismatched Session/type")
        payload = message.payload
        experiment_id = payload.get("experiment_id")
        descriptor = next((d for d in session.experiment_descriptors if d.experiment_id == experiment_id), None)
        start = next((e for e in session.experiment_lifecycle_evidence
                      if e.experiment_id == experiment_id and e.event_type == "experiment_start"), None)
        nodes = ({p.component_id for p in self._experiment_nodes(session, experiment_id)} if self._launch_communication is not None
                 else {self._acquisition_node.node_id})
        deadline = self._experiment_deadlines.get((session.session_id, experiment_id, message.source_id))
        finalized = payload.get("finalization_confirmed") is True
        failed_finalization = (payload.get("finalization_confirmed") is False
                               and isinstance(payload.get("error"), str) and bool(payload["error"]))
        if (descriptor is None or descriptor.configuration is None or start is None or message.source_id not in nodes
                or deadline is None or any(payload.get(k) != value for k, value in deadline.items())
                or message.is_persistent is not True or not (finalized or failed_finalization)
                or payload.get("duration_s") != descriptor.configuration.duration_s
                or payload.get("experiment_start_session_time_s") != start.session_time_s
                or payload.get("session_deadline_s") != start.session_time_s + descriptor.configuration.duration_s
                or any(type(payload.get(k)) not in (int, float) or not isfinite(payload[k])
                       for k in ("local_deadline_s", "finalized_local_time_s", "duration_s",
                                 "experiment_start_session_time_s", "session_deadline_s"))
                or payload["finalized_local_time_s"] < payload["local_deadline_s"]
                or not isinstance(payload.get("mapping"), dict)
                or not isinstance(payload.get("artifact_manifest_ids"), list)
                or any(not isinstance(value, str) or not value for value in payload["artifact_manifest_ids"])
                or len(set(payload["artifact_manifest_ids"])) != len(payload["artifact_manifest_ids"])
                or len(payload["artifact_manifest_ids"]) > sum(
                    output.source_node_id == message.source_id for output in descriptor.scientific_outputs)
                or finalized and len(payload["artifact_manifest_ids"]) != sum(
                    output.source_node_id == message.source_id for output in descriptor.scientific_outputs)):
            raise ValueError("Incomplete, stale or conflicting Experiment expiry proof")
        key = (session.session_id, experiment_id, message.source_id)
        previous = self._experiment_expiry_evidence.get(key)
        if previous is not None and previous.to_dict() != message.to_dict():
            raise ValueError("Conflicting node expiry evidence")
        if failed_finalization:
            # A scoped negative owner report is processed, not successful expiry
            # proof. Confirmed scientific failure uses the health-action path;
            # the independent Ingestor interest preserves this original report.
            return False
        self._experiment_expiry_evidence[key] = deepcopy(message)
        if self._experiment_operation_lock.locked():
            return False
        return self._reconcile_expiry_if_complete(experiment_id)

    def _reconcile_expiry_if_complete(self, experiment_id):
        session = self._require_session()
        if (self._normal_stop_owns_cleanup(session) or session.current_state != SessionState.RUNNING
                or self._active_experiment_id != experiment_id):
            return False
        return self._resolve_experiment_end(experiment_id, cleanup_confirmed=False) is not None

    def _experiment_expiry_proofs(self, experiment_id):
        """Return only complete, previously validated positive participant proof coverage."""
        session = self._require_session()
        nodes = ({p.component_id for p in self._experiment_nodes(session, experiment_id)} if self._launch_communication is not None
                 else {self._acquisition_node.node_id})
        proofs = tuple(self._experiment_expiry_evidence.get((session.session_id, experiment_id, node)) for node in nodes)
        return proofs if proofs and all(p is not None for p in proofs) else ()

    def _resolve_experiment_end(self, experiment_id, *, cleanup_confirmed,
                                event_type="experiment_stop", end_time=None, details=None):
        """Resolve proof or confirmed cleanup without treating uncertain execution as success."""
        session = self._require_session()
        if self._active_experiment_id != experiment_id:
            return None
        activation_outcome = self._experiment_activation_outcome(experiment_id)
        fatal = next((m for m in self._controller_action_decision_evidence
                      if m.session_id == session.session_id
                      and (m.payload.get("experiment_id") == experiment_id
                           and m.payload.get("controller_decision") == "experiment_fail"
                           or m.payload.get("experiment_id") in {None, experiment_id}
                           and m.payload.get("controller_decision") == "session_fail")), None)
        if (event_type == "experiment_stop" and fatal is not None
                and (not self._normal_stop_owns_cleanup(session)
                     or activation_outcome == "unconfirmed")):
            # Accepted failure can be waiting for this lock or owned by Normal Stop.
            # Complete cleanup may account the canonical end, never supersede it.
            if not cleanup_confirmed:
                return None
            event_type, details = "experiment_fail", deepcopy(fatal.payload)
        proofs = self._experiment_expiry_proofs(experiment_id)
        if event_type == "experiment_stop" and proofs:
            end_time = proofs[0].payload["session_deadline_s"]
            details = {"reason": "configured_duration_expired",
                       "expiry_evidence_ids": [p.evidence_id for p in proofs]}
        elif not cleanup_confirmed:
            return None
        elif event_type == "experiment_stop" and activation_outcome in {"unconfirmed", "rejected"}:
            unconfirmed = activation_outcome == "unconfirmed"
            event_type = "experiment_fail"
            details = {**(details or {}), "reason": (
                "Framework could not establish the Experiment execution outcome" if unconfirmed
                else "Experiment activation was rejected by its execution owner"),
                "execution_unconfirmed": unconfirmed, "cleanup_confirmed": True}
        evidence = session.record_experiment_lifecycle(experiment_id, event_type, end_time, details)
        self._active_experiment_id = None
        self._active_experiment_runtime_health_mapping = ()
        self._notify_gui_change("state")
        return evidence

    def _experiment_activation_outcome(self, experiment_id):
        """Read unresolved activation classification from existing scoped command diagnostics."""
        session = self._require_session()
        return next((r.details.get("outcome") for r in reversed(self._command_results)
                     if r.command == "start_experiment" and not r.succeeded and isinstance(r.details, Mapping)
                     and r.details.get("session_id") == session.session_id
                     and r.details.get("experiment_id") == experiment_id), None)

    @service_operation()
    @_session_command
    async def reconcile_launched_experiment_expiry(self, experiment_id: str, *,
                                                  expected_session_id: str | None = None) -> bool:
        """Read current owner proof after missed publication; absent proof never ends an Experiment."""
        session = self._require_session(expected_session_id=expected_session_id)
        self._require_launched_workflow()
        for participant in self._experiment_nodes(session, experiment_id):
            if (session.session_id, experiment_id, participant.component_id) in self._experiment_expiry_evidence:
                continue
            result = await self._request_launched_runtime(participant, "read_experiment_expiry",
                                                          {"experiment_id": experiment_id})
            if self._session is not session:
                raise RuntimeError("Session binding changed during expiry readback")
            message = result.payload.get("expiry_evidence")
            if message is None:
                return False
            self.accept_experiment_expiry(RuntimeEvidenceMessage.from_dict(message))
        self._reconcile_expiry_if_complete(experiment_id)
        return bool(self._experiment_expiry_proofs(experiment_id))

    @service_operation()
    @_session_command
    async def stop_launched_experiment(self, experiment_id: str,
                                       details: dict[str, Any] | None = None, *,
                                       expected_session_id: str | None = None) -> ControllerCommandResult:
        """Confirm node finalization/publication before recording canonical Experiment stop."""
        async with self._experiment_operation_lock:
            return await self._end_launched_experiment(experiment_id, details, "experiment_stop", expected_session_id)

    async def _end_launched_experiment(self, experiment_id, details, event_type, expected_session_id=None):
        name = "stop_experiment" if event_type == "experiment_stop" else "execute_controller_action_decision"
        try:
            session = self._require_session(expected_session_id=expected_session_id)
            self._require_launched_workflow()
            if (self._normal_stop_owns_cleanup(session) or self._normal_stop_task is not None or self._acquisition_marker_session is session
                    or session.current_state != SessionState.RUNNING
                    or self._active_experiment_id != experiment_id):
                raise RuntimeError("Requested Experiment is not active in this running Session")
            evidence = None
            if event_type == "experiment_fail" and (details or {}).get("acquisition_health_policy") == "decision_458":
                interpretation = (details.get("details") or {}).get("interpretation", {})
                observation = interpretation.get("payload", interpretation)
                if observation.get("observation_type") in {
                        "scientific_collection_failed", "scientific_recording_failed"}:
                    # Only confirmed scientific failure bypasses finalization for
                    # canonical accounting; a configured policy may share the name.
                    evidence = session.record_experiment_lifecycle(experiment_id, event_type, None,
                        {**details, "timing_unconfirmed": True})
                    self._active_experiment_id = None
                    self._active_experiment_runtime_health_mapping = ()
                    self._notify_gui_change("state")
            await self._finalize_launched_experiment_outputs(session, experiment_id)
            if evidence is None and event_type == "experiment_stop" and self._reconcile_expiry_if_complete(experiment_id):
                evidence = session.experiment_lifecycle_evidence[-1]
            if evidence is None:
                clock = await asyncio.wait_for(self._request_launched_runtime(
                    self._synchronization_participant(), "read_session_time", {}), self._launch_result_window_s)
            if session.current_state != SessionState.RUNNING:
                raise RuntimeError("Session ended during Experiment finalization")
            if evidence is None:
                evidence = self._resolve_experiment_end(experiment_id, cleanup_confirmed=True,
                    event_type=event_type, end_time=clock.payload["session_time_s"], details=details)
                if evidence is None:
                    raise RuntimeError("An accepted fatal decision must resolve this Experiment")
            self._active_experiment_id = None
            self._active_experiment_runtime_health_mapping = ()
            return self._record_successful_command(name, evidence.to_dict())
        except Exception as error:
            return self._record_failed_command(name, error, {"outcome": "unconfirmed", "outcome_unconfirmed": True})

    async def _finalize_launched_experiment_outputs(self, session, experiment_id):
        """Resume/verify each reserved scientific owner's Experiment finalization."""
        if self._session is not session:
            raise RuntimeError("Session binding changed before Experiment finalization")
        failures = []
        for participant in self._experiment_nodes(session, experiment_id):
            if self._session is not session:
                raise RuntimeError("Session binding changed during Experiment finalization")
            try:
                result = await asyncio.wait_for(self._request_launched_runtime(
                    participant, "finalize_experiment_scientific_outputs", {"experiment_id": experiment_id}),
                    self._launch_result_window_s)
                if result.payload.get("confirmed") is not True or result.payload.get("experiment_id") != experiment_id:
                    raise RuntimeError("Experiment finalization result identity is unconfirmed")
                start = next(e for e in session.experiment_lifecycle_evidence
                             if e.experiment_id == experiment_id and e.event_type == "experiment_start")
                await self._retire_experiment_measurements(participant.component_id, start.session_time_s)
            except Exception as error:
                failures.append(error)
        if self._session is not session:
            raise RuntimeError("Session binding changed during Experiment finalization")
        if failures:
            raise ExceptionGroup("Experiment finalization is unconfirmed", failures)

    async def _retire_experiment_measurements(self, node_id, start_time):
        """Shorten confirmed cessation; lost shortening leaves only the already bounded interval."""
        try:
            await asyncio.wait_for(self._request_launched_runtime(self._synchronization_participant(),
                "assess_synchronization", {"node_ids": [node_id],
                                          "retire_measurements_started_at_s": start_time}),
                self._launch_result_window_s)
        except Exception as error:
            self._record_failed_command("assess_synchronization", error)

    @property
    def controller_action_decisions(self) -> tuple[ControllerActionDecision, ...]:
        """Recorded health-derived decisions in presentation order."""

        return tuple(self._controller_action_decisions)

    @property
    def controller_action_decision_evidence(self) -> tuple[RuntimeEvidenceMessage, ...]:
        """Persistent decision messages available for existing caller-managed publication."""

        return tuple(self._controller_action_decision_evidence)

    @property
    def expected_runtime_participants(self) -> tuple[RuntimeParticipant, ...]:
        """Expected runtime identities from the accepted SessionConfig."""

        return self._require_session().configuration.expected_runtime_participants

    @service_operation()
    def process_health_interpretation(
        self,
        evidence: HealthInterpretationEvidence | RuntimeEvidenceMessage,
    ) -> ControllerActionDecision:
        """Retain exact interpretation provenance; transport replay requires its envelope."""

        session = self._require_session()
        original = deepcopy(evidence.to_dict())
        identity = None
        if isinstance(evidence, RuntimeEvidenceMessage):
            if (evidence.session_id != session.session_id
                    or evidence.evidence_type != "health_interpretation"
                    or (self._launch_communication is not None and evidence.source_id not in {
                        p.component_id for p in self._reserved_participants})):
                raise ValueError("Health interpretation does not match this Session's participants")
            identity = f"health-decision-{evidence.evidence_id}"
            evidence = HealthInterpretationEvidence.from_dict(evidence.payload)
        decision_by_interpretation = {
            "informational": "record_only",
            "uninterpreted": "record_only",
            "warning": "record_warning",
            "recoverable_failure": "record_recoverable_failure",
            "experiment_failure": "experiment_fail",
            "session_failure": "session_fail",
        }
        consequence = decision_by_interpretation[evidence.interpretation_label]
        historical_failure = False
        if (evidence.acquisition_health_policy == "decision_458"
                and evidence.observation_type in {"scientific_collection_failed", "scientific_recording_failed"}):
            descriptor = next((d for d in session.experiment_descriptors
                               if d.experiment_id == evidence.experiment_id), None)
            node_id = original.get("source_id")
            participants = (descriptor.configuration.participating_devices or {}) if descriptor and descriptor.configuration else {}
            actual = participants.get(node_id, ()) if node_id is not None else tuple(
                identity for devices in participants.values() for identity in devices)
            device = next((d for d in session.configuration.selected_devices if d.device_id == evidence.live_source_id), None)
            if (device is None or evidence.live_source_id not in actual
                    or evidence.expected_participant_id != evidence.live_source_id
                    or evidence.required is not device.required
                    or evidence.interpretation_label != ("experiment_failure" if device.required else "warning")):
                raise ValueError("Confirmed scientific failure conflicts with accepted Experiment participation")
            previous = next((m for m in self._controller_action_decision_evidence
                             if identity is not None and m.evidence_id == identity), None)
            historical_failure = (bool(previous.payload.get("details", {}).get("historical_scientific_failure"))
                                  if previous is not None else self._active_experiment_id != evidence.experiment_id)
            if historical_failure:
                consequence = "record_only"
        decision = ControllerActionDecision(
            originating_observation_id=evidence.originating_observation_id,
            session_id=session.session_id,
            experiment_id=evidence.experiment_id,
            live_source_id=evidence.live_source_id,
            acquisition_health_policy=evidence.acquisition_health_policy,
            interpretation_label=evidence.interpretation_label,
            controller_decision=consequence,
            decision_time_s=None,
            details={
                "expected_participant_id": evidence.expected_participant_id,
                "required": evidence.required,
                "interpretation": original,
                **({"historical_scientific_failure": True} if historical_failure else {}),
            },
        )
        message = self._accept_action_payload(session, decision.to_dict(), identity=identity, decision=decision)
        return ControllerActionDecision.from_dict(message.payload)

    @service_operation()
    def process_timing_quality_interpretation(self, message: RuntimeEvidenceMessage) -> dict[str, Any]:
        """Record a policy-derived timing decision without autonomously executing it."""
        session = self._require_session()
        if (message.session_id != session.session_id or message.evidence_type != "timing_quality_interpretation"
                or message.source_id not in {p.component_id for p in self._reserved_participants}):
            raise ValueError("Timing interpretation does not match this Session's participants")
        decisions = {"informational": "record_only", "warning": "record_warning",
            "recoverable_failure": "record_recoverable_failure", "experiment_failure": "experiment_fail",
            "session_failure": "session_fail", "operator_required": "operator_required",
            "uninterpreted": "record_only"}
        label = message.payload["interpretation_label"]
        if label not in decisions:
            raise ValueError("Unknown timing-quality interpretation")
        identity = f"timing-decision-{message.evidence_id}"
        payload = {"session_id": session.session_id, "experiment_id": message.payload.get("experiment_id"),
            "originating_observation_id": message.evidence_id, "interpretation_label": label,
            "controller_decision": decisions[label], "interpretation": message.to_dict()}
        accepted = self._accept_action_payload(session, payload, identity=identity)
        return deepcopy(accepted.payload)

    def _record_action_decision(self, decision: ControllerActionDecision):
        return self._accept_action_payload(self._require_session(), decision.to_dict(), decision=decision)

    def _accept_action_payload(self, session, payload, *, identity=None, decision=None):
        """Atomically accept applicability and evidence before the health admission cutoff."""
        with self._service_operation_lock:
            if self._session is not session or payload.get("session_id") != session.session_id:
                raise RuntimeError("Controller decision does not match the original Session")
            message = next((m for m in self._controller_action_decision_evidence
                            if m.session_id == session.session_id and m.payload == payload), None)
            health_input = decision is not None and (decision.details or {}).get("interpretation") is not None
            previous = next((m for m in self._controller_action_decision_evidence
                if identity is not None and m.evidence_id == identity), None)
            if previous is None and health_input:
                previous = next((m for m in self._controller_action_decision_evidence
                    if m.session_id == session.session_id
                    and m.payload.get("originating_observation_id") == decision.originating_observation_id
                    and m.payload.get("experiment_id") == decision.experiment_id
                    and m.payload.get("live_source_id") == decision.live_source_id), None)
            if previous is not None:
                # Replay keeps the original decision time, but never aliases a
                # changed input or transport identity. Resolve under admission's
                # lock so simultaneous exact inputs also produce one decision.
                keys = previous.payload.keys() | payload.keys()
                if previous.session_id != session.session_id or any(
                        previous.payload.get(key) != payload.get(key) for key in keys
                        if not (health_input and key == "decision_time_s")):
                    raise ValueError("Conflicting Controller interpretation evidence identity")
                message = previous
            if message is None:
                progress = self._runtime_cleanup_progress or {}
                if progress.get("health_admission_closed"):
                    raise _HealthAdmissionClosed("Session health-decision admission is closed")
                if payload.get("controller_decision") in {"experiment_fail", "session_fail"}:
                    experiment = payload.get("experiment_id")
                    if (session.current_state not in {SessionState.RUNNING, SessionState.STOPPING}
                            or (experiment is not None and experiment != self._active_experiment_id)
                            or (payload["controller_decision"] == "experiment_fail" and experiment is None)):
                        raise RuntimeError("Fatal decision does not match the active acceptance context")
                if health_input:
                    decision = replace(decision, decision_time_s=self._current_session_time_s())
                    payload = decision.to_dict()
                message = RuntimeEvidenceMessage(identity or uuid4().hex, session.session_id,
                    "controller_action_decision", self._component_id, deepcopy(payload), True)
                if decision is not None:
                    self._controller_action_decisions.append(decision)
                self._controller_action_decision_evidence.append(message)
                if payload.get("controller_decision") != "record_only":
                    self._notify_gui_change("warning")
        # Retain acceptance before handoff, without nesting Controller/intake locks.
        if self._ingestor is not None:
            if not self._ingestor.has_durable_runtime_evidence(message):
                audit = self._ingestor.receive_runtime_evidence(message)
                if not audit.accepted:
                    raise RuntimeError("Controller decision evidence intake was not accepted")
        return message

    def _controller_decision_evidence_snapshot(self, session_id: str) -> dict[str, dict[str, Any]]:
        return {
            message.evidence_id: deepcopy(message.to_dict())
            for message in self._controller_action_decision_evidence
            if message.session_id == session_id
        }

    def _controller_owned_session_evidence_snapshot(
        self, session_id: str, *, persistent_only: bool = True,
    ) -> dict[str, dict[str, Any]]:
        """Select owned preservation obligations or all required producer publications."""
        snapshot = self._controller_decision_evidence_snapshot(session_id)
        for result in self._command_results:
            if isinstance(result.details, Mapping):
                contents = result.details.get("rejection_evidence")
                if isinstance(contents, dict):
                    message = RuntimeEvidenceMessage.from_dict(contents)
                    if (message.session_id == session_id and message.source_id == self._component_id
                            and (message.is_persistent or not persistent_only)):
                        snapshot[message.evidence_id] = deepcopy(message.to_dict())
        return snapshot

    def _require_controller_owned_evidence(self, session_id: str, confirmation: dict) -> None:
        """Require exact authoritative archive coverage without retiring unpreserved evidence."""
        if not isinstance(confirmation.get("runtime_evidence"), list):
            raise RuntimeError("Controller evidence archival readback is unavailable")
        archived = {message["evidence_id"]: message for message in confirmation["runtime_evidence"]}
        owned = self._controller_owned_session_evidence_snapshot(session_id)
        if any(json.dumps(archived.get(identity), sort_keys=True) != json.dumps(contents, sort_keys=True)
               for identity, contents in owned.items()):
            raise RuntimeError("Current Evidence Archive does not preserve required Controller-owned evidence")

    @service_operation()
    @_session_command
    async def execute_launched_controller_action_decision(
        self, decision: ControllerActionDecision | dict[str, Any],
    ) -> ControllerCommandResult:
        """Execute an accepted health/timing decision through the launched owners."""
        name = "execute_controller_action_decision"
        session = self._require_session()
        payload = {}
        try:
            if self._launch_communication is None:
                raise RuntimeError("A launched Session communication binding is required")
            payload = decision.to_dict() if isinstance(decision, ControllerActionDecision) else deepcopy(decision)
            action = payload["controller_decision"]
            if payload["session_id"] != session.session_id or action not in {
                    "record_only", "record_warning", "record_recoverable_failure",
                    "operator_required", "experiment_fail", "session_fail"}:
                raise ValueError("Invalid Controller action scope or consequence")
            if isinstance(decision, ControllerActionDecision):
                self._record_action_decision(decision)
            elif not any(m.payload == payload for m in self.controller_action_decision_evidence):
                raise ValueError("Timing action has not been recorded by this Controller")
            if action not in {"experiment_fail", "session_fail"}:
                return self._record_successful_command(name,
                    {"controller_decision": action, "lifecycle_mutated": False})
            if self._normal_stop_owns_cleanup(session):
                return await self._account_accepted_decision(session, payload)
            async with self._experiment_operation_lock:
                if self._session is not session:
                    raise RuntimeError("Session binding changed during health execution")
                if action == "experiment_fail":
                    experiment_id = payload.get("experiment_id")
                    if self._normal_stop_owns_cleanup(session):
                        return await self._account_accepted_decision(session, payload)
                    if self._active_experiment_id != experiment_id and any(
                            e.experiment_id == experiment_id and e.event_type in {
                                "experiment_stop", "experiment_fail", "experiment_abort"}
                            for e in session.experiment_lifecycle_evidence):
                        return await self._account_accepted_decision(session, payload)
                    if session.current_state != SessionState.RUNNING or self._active_experiment_id != experiment_id:
                        raise RuntimeError("Health decision does not match the active Experiment")
                    result = await self._end_launched_experiment(experiment_id, payload, "experiment_fail")
                    if result.succeeded:
                        accounted = await self._account_accepted_decision(session, payload)
                        return self._record_successful_command(name, {**result.details, **accounted.details})
                    return result
                # Resolve current ownership inside the same coordination path as
                # Normal Stop, including the lock-release/waiter handover interval.
                if self._normal_stop_owns_cleanup(session):
                    return await self._account_accepted_decision(session, payload)
                self._admit_session_closeout(session, "fatal")
                self._mark_session_failed("ControllerActionDecision requested Session failure", payload)
                return await self._stop_launched_session(
                    "ControllerActionDecision requested Session failure", failure=payload)
        except asyncio.CancelledError:
            self._record_failed_command(name, RuntimeError("Health action interrupted; remote outcome unconfirmed"),
                {"outcome_unconfirmed": True, "health_processing_confirmed": False})
            raise
        except Exception as error:
            return self._record_failed_command(name, error,
                {"outcome_unconfirmed": True,
                 **({"health_processing_confirmed": False}
                    if payload.get("controller_decision") in {"experiment_fail", "session_fail"} else {})})

    def _normal_stop_owns_cleanup(self, session):
        """Recognize admitted or interrupted Normal Stop without treating Kill as Normal Stop."""
        return (self._session is session and self._kill_closeout_session is not session
            and not (self._distributed_closeout or {}).get("kill", False)
            and (self._runtime_cleanup_progress or {}).get("owner") == "normal_stop")

    def _require_local_runtime_transition(self, session):
        """Reject local resource work once another runtime transition or closeout owns it."""
        self._require_in_process_workflow()
        if self._acquisition_node is None:
            raise RuntimeError("Local runtime execution requires a local AcquisitionNode; use launched commands")
        if (self._session is not session or self._normal_stop_owns_cleanup(session) or self._normal_stop_task is not None
                or self._acquisition_marker_session is session or self._experiment_operation_lock.locked()):
            raise RuntimeError("Session closeout or runtime transition owns cleanup")

    def _confirm_decision_accounting(self, session, evidence):
        """Describe accounted fatal evidence without conflating it with resource preservation."""
        if self._session is not session:
            raise RuntimeError("Fatal decision canonical consequence is unconfirmed")
        action = evidence.payload["controller_decision"]
        normal = self._normal_stop_owns_cleanup(session)
        experiment_ended = any(e.experiment_id == evidence.payload.get("experiment_id")
            and e.event_type in {"experiment_stop", "experiment_fail", "experiment_abort"}
            for e in session.experiment_lifecycle_evidence)
        if not (normal or (action == "session_fail" and session.current_state == SessionState.FAILED)
                or (action == "experiment_fail" and experiment_ended)):
            raise RuntimeError("Fatal decision closeout consequence is unconfirmed")
        if action == "experiment_fail" and not normal and self._launch_communication is None:
            # Canonical termination can precede failed scientific finalization.
            # The owner resumes unfinished streams and verifies finalized ones
            # idempotently, independently of which execution entry point retries.
            self._acquisition_node.finalize_experiment_scientific_outputs(evidence.payload["experiment_id"])
        return {"controller_decision": action, "session_id": session.session_id,
            "evidence_id": evidence.evidence_id, "session_state": session.current_state.value,
            "cleanup_owner": "normal_stop" if self._normal_stop_owns_cleanup(session) else "controller",
            "health_processing_confirmed": True, "durable_acceptance_confirmed": True,
            "preservation_confirmed": False, "binding_retained": True}

    def _health_processing_confirmed(self, session, payload, details):
        """Read affirmative decision accounting without inferring it from callback success."""
        if self._session is not session or not isinstance(details, dict):
            return False
        evidence = next((m for m in self._controller_action_decision_evidence
            if m.session_id == session.session_id and m.payload == payload), None)
        return (evidence is not None and details.get("health_processing_confirmed") is True
            and details.get("durable_acceptance_confirmed") is True
            and details.get("session_id") == session.session_id
            and details.get("evidence_id") == evidence.evidence_id
            and evidence.evidence_id in self._accounted_decision_ids(session))

    def _accounted_decision_ids(self, session):
        """Derive confirmed accounting from retained results, not a second proof cache."""
        return {result.details["evidence_id"] for result in self._command_results
            if isinstance(result.details, Mapping) and result.details.get("session_id") == session.session_id
            and result.details.get("health_processing_confirmed") is True
            and result.details.get("durable_acceptance_confirmed") is True
            and isinstance(result.details.get("evidence_id"), str)}

    def _health_admission_closed(self, session):
        with self._service_operation_lock:
            return (self._session is not session
                or (self._runtime_cleanup_progress or {}).get("health_admission_closed", False))

    def _require_health_accounting(self, session):
        accounted = self._accounted_decision_ids(session)
        if any(m.session_id == session.session_id
               and m.payload.get("controller_decision") in {"session_fail", "experiment_fail"}
               and m.evidence_id not in accounted for m in self._controller_action_decision_evidence):
            raise RuntimeError("Accepted fatal decisions still require durable accounting")

    async def _account_accepted_decision(self, session, payload):
        """Confirm an accepted decision without owning or repeating lifecycle execution."""
        evidence = next(m for m in self.controller_action_decision_evidence
                        if m.session_id == session.session_id and m.payload == payload)
        window = self._launch_result_window_s
        communication = self._launch_communication
        await asyncio.wait_for(communication.publish_evidence(evidence), window)
        if self._session is not session:
            raise RuntimeError("Controller Session changed during decision publication")
        ingestors = [p for p in session.configuration.expected_runtime_participants if p.component_type == "ingestor"]
        if len(ingestors) != 1:
            raise RuntimeError("Fatal decision requires one authoritative evidence receiving owner")
        result = await asyncio.wait_for(communication.request_persistence_command(
            ingestors[0], "read_runtime_evidence_acceptance", session.session_id,
            {"evidence": evidence.to_dict()}, window, command_id=uuid4().hex), window)
        if (self._session is not session
                or result is None or result.success is not True
                or result.payload.get("evidence_id") != evidence.evidence_id
                or result.payload.get("durable_acceptance_confirmed") is not True):
            raise RuntimeError("Fatal decision durable acceptance or canonical consequence is unconfirmed")
        if payload["controller_decision"] == "experiment_fail" and not self._normal_stop_owns_cleanup(session):
            # Other paths can record canonical termination before cleanup succeeds.
            # Account only after the actual launched owners confirm their work;
            # idempotent finalizers verify closed streams without rewriting them.
            await self._finalize_launched_experiment_outputs(session, payload["experiment_id"])
        return self._record_successful_command("execute_controller_action_decision",
            self._confirm_decision_accounting(session, evidence))

    @service_operation()
    def execute_controller_action_decision(
        self,
        decision: ControllerActionDecision,
    ) -> ControllerCommandResult:
        """Execute accepted Phase 8b lifecycle decisions."""

        def command() -> dict[str, Any]:
            session = self._require_session()
            if decision.session_id != session.session_id:
                raise RuntimeError(
                    "ControllerActionDecision session_id does not match active Session"
                )
            if decision.controller_decision not in {
                "record_only", "record_warning", "record_recoverable_failure",
                "operator_required", "experiment_fail", "session_fail",
            }:
                raise RuntimeError(
                    f"ControllerActionDecision is not executable in Phase 8b: {decision.controller_decision}"
                )
            self._record_action_decision(decision)
            if decision.controller_decision == "session_fail":
                if not self._normal_stop_owns_cleanup(session):
                    self._require_local_runtime_transition(session)
                    self._admit_session_closeout(session, "fatal")
                    self._mark_session_failed("ControllerActionDecision requested Session failure", decision.to_dict())
                    self._attempt_runtime_stop()
                evidence = next(m for m in self.controller_action_decision_evidence if m.payload == decision.to_dict())
                if self._ingestor is None:
                    raise RuntimeError("Local fatal accounting requires authoritative Ingestor acceptance")
                if not self._ingestor.has_durable_runtime_evidence(evidence):
                    self._ingestor.receive_runtime_evidence(evidence)
                if not self._ingestor.has_durable_runtime_evidence(evidence):
                    raise RuntimeError("Fatal decision durable acceptance is unconfirmed")
                return {**self._confirm_decision_accounting(session, evidence),
                        "cleanup_confirmed": self._runtime_cleanup_confirmed}
            if decision.controller_decision in {
                "record_only",
                "record_warning",
                "record_recoverable_failure",
                "operator_required",
            }:
                return {
                    "controller_decision": decision.controller_decision,
                    "lifecycle_mutated": False,
                }
            if decision.controller_decision == "experiment_fail":
                if self._normal_stop_owns_cleanup(session) or any(
                        e.experiment_id == decision.experiment_id and e.event_type in {
                            "experiment_stop", "experiment_fail", "experiment_abort"}
                        for e in session.experiment_lifecycle_evidence):
                    if not self._normal_stop_owns_cleanup(session):
                        self._require_local_runtime_transition(session)
                    evidence = next(m for m in self.controller_action_decision_evidence if m.payload == decision.to_dict())
                    if self._ingestor is None or not self._ingestor.has_durable_runtime_evidence(evidence):
                        raise RuntimeError("Fatal decision durable acceptance is unconfirmed")
                    return self._confirm_decision_accounting(session, evidence)
                if session.current_state != SessionState.RUNNING:
                    raise RuntimeError(
                        "Experiment failure requires a running Session"
                    )
                if self._active_experiment_id is None:
                    raise RuntimeError("No Experiment is active")
                if decision.experiment_id != self._active_experiment_id:
                    raise RuntimeError(
                        f"Active Experiment is '{self._active_experiment_id}', "
                        f"not '{decision.experiment_id}'"
                    )
                evidence = self._end_experiment(
                    experiment_id=decision.experiment_id,
                    event_type="experiment_fail",
                    details={
                        "originating_observation_id": (
                            decision.originating_observation_id
                        ),
                        "acquisition_health_policy": (
                            decision.acquisition_health_policy
                        ),
                        "interpretation_label": decision.interpretation_label,
                        "controller_decision": decision.controller_decision,
                    },
                )
                message = next(m for m in self.controller_action_decision_evidence if m.payload == decision.to_dict())
                if self._ingestor is None or not self._ingestor.has_durable_runtime_evidence(message):
                    raise RuntimeError("Fatal decision durable acceptance is unconfirmed")
                return {**evidence, **self._confirm_decision_accounting(session, message)}
            raise RuntimeError(
                "ControllerActionDecision is not executable in Phase 8b: "
                f"{decision.controller_decision}"
            )

        return self._run_command("execute_controller_action_decision", command)

    @service_operation(new_work=True)
    def create_session(self, config: SessionConfig) -> ControllerCommandResult:
        """Create one Session from accepted configuration."""

        def command() -> dict[str, Any]:
            if self._session is not None:
                raise RuntimeError("Controller already has a Session")
            if not config.session_id:
                raise ValueError("SessionConfig.session_id is required")
            self._session = Session(
                session_id=config.session_id,
                configuration=config,
            )
            return {"session_id": config.session_id}

        return self._run_command("create_session", command)

    @service_operation(new_work=True)
    def initialize_session(
        self,
        device_readiness_summary: Iterable[DeviceReadiness] | None = None,
        service_readiness: Iterable[ServiceReadiness] | None = None,
    ) -> ControllerCommandResult:
        """Initialize Session with readiness evidence supplied by runtime owners."""

        def command() -> dict[str, Any]:
            session = self._require_session()
            self._require_local_runtime_transition(session)
            session.initialize(
                device_readiness_summary=device_readiness_summary,
                service_readiness=service_readiness,
                acquisition_nodes=(self._acquisition_node,),
            )
            return {"session_state": session.current_state.value}

        return self._run_command("initialize_session", command)

    @service_operation(new_work=True)
    def start_session(self) -> ControllerCommandResult:
        """Start runtime first, then move Session lifecycle to running."""

        session = self._require_session()
        try:
            self._require_local_runtime_transition(session)
            if session.current_state != SessionState.INITIALIZED:
                raise RuntimeError("Session must be initialized before start")
            if self._ingestor is None:
                raise RuntimeError("Local Session start requires an explicit Ingestor reference")
        except Exception as error:
            return self._record_failed_command("start_session", error)
        self._runtime_cleanup_confirmed = False
        try:
            runtime_result = self._acquisition_node.start_runtime()
            if self._runtime_start_failed(runtime_result):
                raise RuntimeError("AcquisitionNode runtime start reported failure")
            session.start()
            self._write_initial_session_record()
        except Exception as error:
            self._attempt_runtime_stop()
            self._mark_session_failed(str(error))
            return self._record_failed_command("start_session", error)
        return self._record_successful_command(
            "start_session",
            {
                "session_state": session.current_state.value,
                "runtime_result": runtime_result,
            },
        )

    @service_operation()
    def run_one_iteration(self) -> ControllerCommandResult:
        """Run one bounded AcquisitionNode runtime iteration."""

        try:
            session = self._require_session()
            self._require_local_runtime_transition(session)
            if session.current_state != SessionState.RUNNING:
                raise RuntimeError("Acquisition requires a running Session")
        except Exception as error:
            return self._record_failed_command("run_one_iteration", error)
        try:
            summary = self._acquisition_node.run_one_iteration()
            if self._acquisition_node.status()["failed"]:
                raise RuntimeError("AcquisitionNode reported failed status")
            if self._active_experiment_id is not None:
                expiry = self._acquisition_node.read_experiment_expiry(self._active_experiment_id)
                if expiry is not None:
                    self.accept_experiment_expiry(expiry)
        except Exception as error:
            self._attempt_runtime_stop()
            self._mark_session_failed(str(error))
            return self._record_failed_command("run_one_iteration", error)
        return self._record_successful_command("run_one_iteration", summary)

    @service_operation(new_work=True)
    def start_experiment(
        self,
        experiment_id: str,
        details: dict[str, Any] | None = None,
        expected_participants: Iterable[ExpectedParticipant] = (),
        runtime_health_mapping: Iterable[ExperimentRuntimeHealthMapping] = (),
        *,
        scientific_outputs: Iterable[ScientificOutputSelection] = (),
        preparation_readiness: Iterable[ServiceReadiness] = (),
        preparation_outcomes: Iterable[GroupCommandOutcome] = (),
        configuration: ExperimentConfiguration | None = None,
    ) -> ControllerCommandResult:
        """Record canonical Experiment start evidence inside a running Session."""

        rejection_details = None

        def command() -> dict[str, Any]:
            nonlocal rejection_details
            session = self._require_session()
            self._require_local_runtime_transition(session)
            if not isinstance(configuration, ExperimentConfiguration):
                raise ValueError("An explicit ExperimentConfiguration is required")
            accepted_configuration = ExperimentConfiguration.from_dict(configuration.to_dict())
            selected = accepted_configuration.participating_devices
            if (not selected or set(selected) != {self._acquisition_node.node_id}
                    or any(identity not in {d.device_id for d in session.configuration.selected_devices}
                           for ids in selected.values() for identity in ids)):
                raise ValueError("Experiment participation must explicitly use Session-selected local devices")
            if not any(d.scientific_products and d.device_id in selected[self._acquisition_node.node_id]
                       for d in session.configuration.selected_devices):
                raise ValueError("An Experiment requires a participating device with declared scientific products")
            if session.current_state != SessionState.RUNNING:
                raise RuntimeError("Experiment start requires a running Session")
            if self._active_experiment_id is not None:
                raise RuntimeError(
                    f"Experiment '{self._active_experiment_id}' is already active"
                )
            if not experiment_id:
                raise ValueError("experiment_id is required")
            session.check_experiment_can_start(experiment_id)
            if self._synchronization_manager is None:
                raise RuntimeError("Experiment start requires SynchronizationManager Session Time")
            active_runtime_health_mapping = tuple(runtime_health_mapping)
            participants = tuple(expected_participants)
            start_details = dict(details) if details is not None else None
            outputs = tuple(scientific_outputs)
            existing = next((descriptor for descriptor in session.experiment_descriptors
                             if descriptor.experiment_id == experiment_id), None)
            if existing is not None:
                if outputs and outputs != existing.scientific_outputs:
                    raise ValueError("Scientific outputs conflict with existing Experiment descriptor")
                outputs = existing.scientific_outputs
            records = []
            outcomes = []
            try:
                records = list(preparation_readiness)
                outcomes = list(preparation_outcomes)
                if any(not isinstance(record, ServiceReadiness) for record in records):
                    raise TypeError("Preparation readiness must use ServiceReadiness")
                session.record_service_readiness(records)
                if any(record.required and not record.ready for record in records):
                    raise RuntimeError("Required Experiment preparation failed")
                for outcome in outcomes:
                    if (outcome.session_id != session.session_id or
                            outcome.command_type != "prepare_experiment_scientific_outputs"):
                        raise ValueError("Preparation command outcome does not match this Session/command")
                    if outcome.unresolved_outcomes or outcome.outcome == "unresolved":
                        raise RuntimeError("Required Experiment preparation remains unresolved")
                    if outcome.outcome != "succeeded" or not outcome.command_results:
                        raise RuntimeError("Required remote Experiment preparation failed")
                    for result in outcome.command_results:
                        if (result.session_id != session.session_id or result.command_id != outcome.command_id
                                or result.payload.get("experiment_id") != experiment_id):
                            raise ValueError("Preparation command result does not match requested Experiment")
                        if result.status != "succeeded" or not result.success:
                            raise RuntimeError("Required remote Experiment preparation is not confirmed successful")
                        readiness = result.payload.get("preparation")
                        if not isinstance(readiness, dict) or readiness.get("ready") is not True:
                            raise RuntimeError("Required remote scientific preparation did not succeed")
                if any(output.source_node_id != self._acquisition_node.node_id for output in outputs):
                    raise ValueError("Scientific output references an unknown AcquisitionNode")
                if self._storage_manager is None:
                    raise RuntimeError("Authoritative preservation StorageManager is required")
                recording_capacity = self._acquisition_node.check_experiment_capacity(outputs, accepted_configuration)
                validate_storage_capacity((recording_capacity,
                    self._storage_manager.check_experiment_capacity(accepted_configuration.preservation_budget_bytes,
                        session_id=self._session.session_id, recording_estimates=[
                            recording_capacity.get("estimate", {"valid": False})])))
                preparation = self._acquisition_node.prepare_experiment_scientific_outputs(
                    experiment_id, outputs, configuration=accepted_configuration)
                records.append(preparation)
                session.record_service_readiness((preparation,))
                if preparation.required and not preparation.ready:
                    raise RuntimeError(f"Scientific output preparation failed: {preparation.reason}")
            except Exception as error:
                message = RuntimeEvidenceMessage(
                    evidence_id=uuid4().hex, session_id=session.session_id,
                    evidence_type="experiment_start_rejected", source_id=self._component_id,
                    payload={"experiment_id": experiment_id, "reason": str(error),
                             "session_time_s": self._current_session_time_s(),
                             "preparations": [record.to_dict() for record in records if isinstance(record, ServiceReadiness)],
                             "command_outcomes": [outcome.to_dict() for outcome in outcomes if isinstance(outcome, GroupCommandOutcome)]},
                    is_persistent=False,
                )
                rejection_details = {"rejection_evidence": message.to_dict()}
                self._ingestor.receive_runtime_evidence(message)
                raise
            experiment_start_session_time_s = self._current_session_time_s()
            if experiment_start_session_time_s is None:
                raise RuntimeError(
                    "Experiment start requires SynchronizationManager Session Time"
                )
            session.ensure_experiment_descriptor(
                experiment_id,
                start_details,
                participants,
                scientific_outputs=outputs,
                configuration=accepted_configuration,
            )
            evidence = session.record_experiment_lifecycle(
                experiment_id=experiment_id,
                event_type="experiment_start",
                session_time_s=experiment_start_session_time_s,
                details=start_details,
            )
            self._active_experiment_id = experiment_id
            self._active_experiment_runtime_health_mapping = (
                active_runtime_health_mapping
            )
            try:
                deadline = self._acquisition_node.activate_experiment_runtime(
                    ActiveExperimentRuntimeContext(
                        experiment_id=experiment_id,
                        experiment_start_session_time_s=experiment_start_session_time_s,
                        duration_s=accepted_configuration.duration_s,
                    ), active_runtime_health_mapping,
                    closed_loop_grants=experiment_closed_loop_grants(
                            accepted_configuration, {self._acquisition_node.node_id: self._acquisition_node},
                            device_configurations={self._acquisition_node.node_id: {
                                adapter.device_id: adapter.initialization_config
                                for adapter in self._acquisition_node._experiment_adapters(accepted_configuration)
                                if getattr(adapter, "role", None) in {"speaker", "pump"}}})
                )
                self._remember_experiment_deadline(self._acquisition_node.node_id, experiment_id, deadline)
            except Exception as error:
                rejection_details = {"experiment_id": experiment_id, "phase": "activation",
                                     "cleanup_confirmed": False}
                try:
                    self._end_experiment(experiment_id, "experiment_fail",
                        {"reason": str(error), "phase": "activation", "end_time_unconfirmed": True,
                         "cleanup_confirmation": "see Controller command outcomes"},
                        end_time_unconfirmed=True)
                except Exception as cleanup_error:
                    cleanup = self._record_failed_command("finalize_experiment_cleanup", cleanup_error)
                    rejection_details["cleanup_error"] = cleanup.error
                else:
                    rejection_details["cleanup_confirmed"] = True
                raise
            return evidence.to_dict()

        try:
            details = command()
        except Exception as error:
            return self._record_failed_command("start_experiment", error, rejection_details)
        return self._record_successful_command("start_experiment", details)

    @service_operation()
    def stop_experiment(
        self,
        experiment_id: str,
        details: dict[str, Any] | None = None,
    ) -> ControllerCommandResult:
        """Record canonical Experiment stop evidence without stopping Session."""

        def command() -> dict[str, Any]:
            session = self._require_session()
            if session.current_state != SessionState.RUNNING:
                raise RuntimeError("Experiment stop requires a running Session")
            if self._active_experiment_id is None:
                raise RuntimeError("No Experiment is active")
            if experiment_id != self._active_experiment_id:
                raise RuntimeError(
                    f"Active Experiment is '{self._active_experiment_id}', "
                    f"not '{experiment_id}'"
                )
            return self._end_experiment(
                experiment_id=experiment_id,
                event_type="experiment_stop",
                details=details,
            )

        return self._run_command("stop_experiment", command)

    @service_operation()
    def stop_session(self, reason: str | None = None) -> ControllerCommandResult:
        """Stop runtime cleanup first, then move Session to stopping."""

        session = self._require_session()
        try:
            self._require_local_runtime_transition(session)
            if session.current_state != SessionState.RUNNING:
                raise RuntimeError("Session stop requires a running Session")
        except Exception as error:
            return self._record_failed_command("stop_session", error)
        self._runtime_cleanup_confirmed = False
        try:
            runtime_result = self._stop_local_session_runtime(session)
            if self._active_experiment_id is not None:
                self._end_experiment(self._active_experiment_id, "experiment_stop", details={"reason": reason})
        except Exception as error:
            self._mark_session_failed(str(error))
            return self._record_failed_command("stop_session", error)
        session.stop(reason=reason)
        return self._record_successful_command(
            "stop_session",
            {
                "session_state": session.current_state.value,
                "runtime_result": runtime_result,
            },
        )
    @service_operation()
    @_session_command
    async def release_session(self, *, communication: NatsControllerCommunication | None = None,
                              result_window_s: float | None = None,
                              expected_session_id: str | None = None) -> ControllerCommandResult:
        """Release a launched terminal binding after confirmed cleanup and persistence."""
        if self._launch_communication is not None:
            return await self._release_session_remote(communication, result_window_s, expected_session_id)
        return self._record_failed_command("release_session",
            RuntimeError("Session release requires a launched NATS binding"))

    def _retire_session_binding(self, outcome):
        """Retire only the Controller's already verified Session-specific state."""
        self._launch_communication._retire_session_state(self._session.session_id)
        self._last_released_session = outcome
        self._session = None
        self._launch_communication = None
        self._reserved_participants = ()
        self._launch_result_window_s = None
        self._launch_subscriptions = ()
        self._runtime_cleanup_confirmed = False
        self._finalization_confirmation = None
        self._controller_action_decisions.clear()
        self._controller_action_decision_evidence.clear()
        self._acquisition_marker_session = None
        self._acquisition_marker = None
        self._acquisition_marker_confirmed = False
        self._kill_closeout_session = None
        self._distributed_closeout = None
        self._normal_stop_failure_session = None
        self._runtime_cleanup_progress = None
        self._active_experiment_runtime_health_mapping = ()
        self._command_results.clear()

    async def _release_session_remote(self, communication, window, expected_session_id=None):
        from math import isfinite
        session = self._require_session(expected_session_id=expected_session_id)
        admitted = False
        try:
            self._require_runtime_cleanup(session)
            if (communication is not self._launch_communication or type(window) not in {int, float}
                    or not isfinite(window) or window <= 0
                    or self._normal_stop_task is not None or self._finalization_confirmation is None
                    or session.current_state not in {SessionState.COMPLETED, SessionState.FAILED, SessionState.ABORTED}
                    or not session.cleanup_occurred or not self._runtime_cleanup_confirmed
                    or self._active_experiment_id is not None or self._artifact_collection_in_progress):
                raise RuntimeError("Remote binding release prerequisites are unconfirmed")
            self._normal_stop_task = asyncio.current_task()
            admitted = True
            scope = self._distributed_closeout
            storage = RuntimeParticipant.from_dict(scope["storage"])
            intake = RuntimeParticipant.from_dict(scope["ingestor"])

            def require_release_coverage(preserved):
                self._require_runtime_cleanup(session)
                self._require_remote_preservation(session, preserved, storage, normal=not scope["kill"])
                if (preserved.get("controller_evidence_confirmed") is not True
                        or preserved.get("terminal_confirmed") is not True
                        or preserved.get("final_session_status") != session.final_status):
                    raise RuntimeError("Terminal Session Record does not cover this Controller's outcome")

            preserved = await self._closeout_owner_request(session, intake, "read_session_closeout", {}, window)
            require_release_coverage(preserved)
            for participant in session.configuration.expected_runtime_participants:
                if participant.component_type != "synchronization_manager":
                    continue
                await self._request_cleanup_release(session, participant, window,
                    {"ingestor_participant": intake.to_dict(), "result_window_s": window})
                require_release_coverage(preserved)
            if scope["kill"]:
                for participant in self._reserved_participants:
                    await self._request_cleanup_release(session, participant, window)
                    require_release_coverage(preserved)
            await self._closeout_owner_request(session, intake, "release_session", {}, window)
            require_release_coverage(preserved)
            for subscription in self._launch_subscriptions:
                from lab_sync_acquisition.nats_communication import _unsubscribe_session_subscription
                await _unsubscribe_session_subscription(subscription)
                with self._service_operation_lock:
                    if self._session is not session:
                        raise RuntimeError("Controller Session changed during subscription release")
                    self._launch_subscriptions = tuple(
                        pending for pending in self._launch_subscriptions if pending is not subscription)
                    require_release_coverage(preserved)
            preserved = await self._closeout_owner_request(session, intake, "read_session_closeout", {}, window)
            outcome = {"session_id": session.session_id, "session_state": session.current_state.value,
                       "final_session_status": deepcopy(session.final_status)}
            with self._service_operation_lock:
                require_release_coverage(preserved)
                self._retire_session_binding(outcome)
            return self._record_successful_command("release_session", outcome)
        except Exception as error:
            return self._record_failed_command("release_session", error)
        finally:
            if admitted and self._normal_stop_task is asyncio.current_task():
                self._normal_stop_task = None

    @_session_command
    async def reconcile_session_closeout(self, session_id: str, *, communication: NatsControllerCommunication,
                                        ingestor_participant: RuntimeParticipant,
                                        storage_participant: RuntimeParticipant, result_window_s: float) -> ControllerCommandResult:
        """Read known-Session durable closeout without restoring or transitioning a Session."""
        try:
            if ingestor_participant.component_type != "ingestor" or storage_participant.component_type != "storage_manager":
                raise ValueError("Explicit preservation owner identities are required")
            binding = self._session
            result = await communication.request_persistence_command(ingestor_participant, "read_session_closeout",
                session_id, {}, result_window_s, command_id=json.dumps([session_id, "read_session_closeout"], separators=(",", ":")))
            if self._session is not binding or result is None or not result.success:
                raise RuntimeError("Current closeout reconciliation is unconfirmed")
            if (result.payload.get("session_id") != session_id
                    or result.payload.get("storage_id") != storage_participant.component_id
                    or result.payload.get("preservation_confirmed") is not True):
                raise RuntimeError("Reconciliation owner/Session mismatch")
            return self._record_successful_command("reconcile_session_closeout", result.payload)
        except Exception as error:
            return self._record_failed_command("reconcile_session_closeout", error)

    @service_operation(new_work=True)
    def collect_session_artifacts(self) -> ControllerCommandResult:
        """Initiate post-session collection without changing lifecycle policy."""
        try:
            self._require_in_process_workflow()
            session = self._require_session()
            if session.current_state not in {SessionState.COMPLETED, SessionState.FAILED, SessionState.ABORTED}:
                raise RuntimeError("Artifact collection requires an ended Session")
            handoff = self._ingestor.compile_artifact_collection_handoff(session.session_id)
            result = self._storage_manager.collect_artifacts(handoff)
        except Exception as error:
            return self._record_failed_command("collect_session_artifacts", error)
        details = {"artifact_collection_result": result.to_dict()}
        if not result.succeeded:
            return self._record_failed_command(
                "collect_session_artifacts", RuntimeError("Artifact collection had failures"), details)
        return self._record_successful_command("collect_session_artifacts", details)

    @service_operation(new_work=True)
    @_session_command
    async def collect_session_artifacts_with_evidence(self) -> ControllerCommandResult:
        """Await collection evidence publication after acquisition end, before finalization."""
        try:
            self._require_in_process_workflow()
        except RuntimeError as error:
            return self._record_failed_command("collect_session_artifacts_with_evidence", error)
        if self._artifact_collection_in_progress:
            return self._record_failed_command(
                "collect_session_artifacts_with_evidence",
                RuntimeError("Artifact collection/publication is already in progress"))
        self._artifact_collection_in_progress = True
        try:
            session = self._require_session()
            if session.current_state != SessionState.STOPPING:
                raise RuntimeError("Collection evidence requires acquisition end before processing finalization")
            if self._acquisition_node.status()["is_running"]:
                raise RuntimeError("Artifact collection requires stopped acquisition runtime")
            handoff = self._ingestor.compile_artifact_collection_handoff(session.session_id)
            result = await self._storage_manager.collect_artifacts_with_evidence(handoff)
        except Exception as error:
            return self._record_failed_command("collect_session_artifacts_with_evidence", error)
        finally:
            self._artifact_collection_in_progress = False
        details = {"artifact_collection_result": result.to_dict()}
        if not result.succeeded:
            return self._record_failed_command(
                "collect_session_artifacts_with_evidence", RuntimeError("Artifact collection had failures"), details)
        return self._record_successful_command("collect_session_artifacts_with_evidence", details)

    @service_operation(new_work=True)
    def collect_saved_session_artifacts(self, session_id: str, *, evidence_id: str) -> ControllerCommandResult:
        """Coordinate explicit saved-handoff collection without restoring a Session binding."""
        try:
            self._require_in_process_workflow()
            details = self._storage_manager.collect_saved_artifacts(
                session_id, evidence_id=evidence_id, require_eligible=True)
        except Exception as error:
            return self._record_failed_command("collect_saved_session_artifacts", error)
        if not details["archival_confirmed"] or not details["artifact_collection_result"]["succeeded"]:
            return self._record_failed_command("collect_saved_session_artifacts",
                RuntimeError("Collection or collection-evidence preservation is incomplete"), details)
        return self._record_successful_command("collect_saved_session_artifacts", details)

    @service_operation(new_work=True)
    def collect_selected_session_artifacts(self, selections: Mapping[str, str]) -> ControllerCommandResult:
        """Collect independently selected Session IDs with caller-retained evidence identities."""
        try:
            self._require_in_process_workflow()
            if not isinstance(selections, Mapping) or not selections:
                raise ValueError("Select one or more Session IDs with stable collection evidence IDs")
            if any(not isinstance(sid, str) or not sid or not isinstance(identity, str) or not identity
                   for sid, identity in selections.items()):
                raise ValueError("Session and collection evidence identities must be nonempty strings")
            results = []
            for session_id, evidence_id in selections.items():
                status = self._storage_manager.get_saved_session_collection_status(session_id)
                item = {**status, "evidence_id": evidence_id, "succeeded": False,
                        "collection_outcome": None, "error": None}
                if status["eligible"] and status["collection_available"]:
                    try:
                        outcome = self._storage_manager.collect_saved_artifacts(
                            session_id, evidence_id=evidence_id, require_eligible=True)
                        item["collection_outcome"] = outcome
                        item["succeeded"] = bool(outcome["archival_confirmed"]
                                                 and outcome["artifact_collection_result"]["succeeded"])
                    except Exception as error:
                        item["error"] = f"{type(error).__name__}: {error}"
                results.append(item)
            successes = sum(item["succeeded"] for item in results)
            details = {"session_results": results, "summary": (
                "complete_success" if successes == len(results) else "partial_success" if successes else "failure")}
            if successes != len(results):
                return self._record_failed_command("collect_selected_session_artifacts",
                    RuntimeError("One or more selected Sessions could not be collected and preserved"), details)
            return self._record_successful_command("collect_selected_session_artifacts", details)
        except Exception as error:
            return self._record_failed_command("collect_selected_session_artifacts", error)

    @service_operation(new_work=True)
    @_session_command
    async def collect_saved_session_artifacts_remote(
        self, session_id: str, *, evidence_id: str,
        communication: NatsControllerCommunication,
        storage_participant: RuntimeParticipant, result_window_s: float,
        experimenter_name: str | None, administrator_mode: bool,
        deletion: dict | None = None, participants: Iterable[RuntimeParticipant] = (),
    ) -> ControllerCommandResult:
        """Collect one owned Session, optionally deleting explicitly selected verified originals."""
        name = "collect_saved_session_artifacts_remote"
        async with self._experiment_operation_lock:
            try:
                if deletion is not None:
                    fields = {"operation_id", "experiment_ids", "confirmed", "warning_acknowledged"}
                    if (not isinstance(deletion, dict) or not fields <= deletion.keys()
                            or deletion.keys() - fields - {"retry_of"}):
                        raise ValueError("Optional deletion requires only its exact scope and confirmations")
                await self._read_storage_session_owner(session_id, communication, storage_participant,
                    result_window_s, experimenter_name, administrator_mode)
                result = await self._collect_saved_session_artifacts_remote(session_id,
                    evidence_id=evidence_id, communication=communication,
                    storage_participant=storage_participant, result_window_s=result_window_s)
                if deletion is None or not result.succeeded:
                    return result
                deleted = await self._delete_original_artifacts(session_id, communication=communication,
                    storage_participant=storage_participant, result_window_s=result_window_s,
                    participants=participants, experimenter_name=experimenter_name,
                    administrator_mode=administrator_mode, policy="after_collection", **deletion)
                details = {**result.details, "deletion": deleted.to_dict()}
                return ControllerCommandResult(name, deleted.succeeded, details, deleted.error)
            except Exception as error:
                return self._record_failed_command(name, error)

    async def _collect_saved_session_artifacts_remote(
        self, session_id: str, *, evidence_id: str,
        communication: NatsControllerCommunication,
        storage_participant: RuntimeParticipant, result_window_s: float,
    ) -> ControllerCommandResult:
        """Request explicit saved-Session collection from its remote storage owner."""
        name = "collect_saved_session_artifacts_remote"
        try:
            if (not isinstance(storage_participant, RuntimeParticipant)
                    or storage_participant.component_type != "storage_manager"
                    or not isinstance(evidence_id, str) or not evidence_id):
                raise ValueError("Saved collection requires a StorageManager and stable evidence identity")
            result = await communication.request_persistence_command(
                storage_participant, "collect_saved_artifacts", session_id,
                {"evidence_id": evidence_id}, result_window_s,
                command_id=json.dumps([session_id, evidence_id], separators=(",", ":")))
            if result is None:
                return self._record_failed_command(name,
                    RuntimeError("StorageManager collection response is unavailable; outcome remains unconfirmed"),
                    {"outcome": "unconfirmed", "session_id": session_id,
                     "evidence_id": evidence_id,
                     "command_id": json.dumps([session_id, evidence_id], separators=(",", ":"))})
            details = result.payload
            if not result.success:
                return self._record_failed_command(name,
                    RuntimeError(result.reason or "StorageManager collection failed"), details)
            outcome = details.get("collection_outcome")
            if (details.get("session_id") != session_id
                    or not isinstance(outcome, dict)
                    or outcome.get("session_id") != session_id
                    or outcome.get("archival_confirmed") is not True
                    or outcome.get("collection_succeeded") is not True
                    or not isinstance(outcome.get("collection_evidence"), dict)
                    or outcome.get("collection_evidence", {}).get("evidence_id") != evidence_id):
                return self._record_failed_command(name,
                    RuntimeError("Exact collection preservation is unconfirmed"),
                    {"outcome": "unconfirmed", "session_id": session_id,
                     "evidence_id": evidence_id,
                     "command_id": json.dumps([session_id, evidence_id], separators=(",", ":"))})
            return self._record_successful_command(name, details)
        except Exception as error:
            return self._record_failed_command(name, error)

    @staticmethod
    def _require_storage_operator(experimenter_name, administrator_mode, owner=None):
        if type(administrator_mode) is not bool or (experimenter_name is not None
                and (not isinstance(experimenter_name, str) or not experimenter_name.strip())):
            raise ValueError("Storage requires a selected experimenter name and explicit administrator mode")
        if not administrator_mode and (not experimenter_name or owner != experimenter_name):
            raise PermissionError("Session ownership is missing, ambiguous or does not match the experimenter")

    @service_operation()
    async def estimate_experiment_storage(self, configuration, scientific_outputs, storage_location, *,
            communication, participants, storage_participant, result_window_s, expected_session_id=None):
        """Coordinate bounded read-only owner estimates for one exact preparation."""
        try:
            session = self._session
            if (session.session_id if session else None) != expected_session_id:
                raise ValueError("Preparation does not target the current Session")
            config = ExperimentConfiguration.from_dict(configuration)
            outputs = tuple(ScientificOutputSelection.from_dict(o) for o in scientific_outputs)
            nodes = {p.component_id: p for p in participants if p.component_type == "acquisition_node"}
            if set(config.participating_devices or {}) - nodes.keys():
                raise ValueError("Preparation references an unconfigured AcquisitionNode")
            if any(o.source_node_id not in (config.participating_devices or {}) for o in outputs):
                raise ValueError("Scientific output is outside Experiment participation")
            async def read(target, payload):
                result = await communication.request_runtime_command(target, "estimate_experiment_storage",
                    expected_session_id, payload, result_window_s)
                if self._session is not session:
                    raise RuntimeError("Session changed during estimation")
                if (result is None or result.success is not True or result.status != "succeeded"
                        or result.source_id != target.component_id or result.target_id != self._component_id
                        or result.session_id != expected_session_id or not isinstance(result.payload.get("estimate"), dict)):
                    raise RuntimeError("Owner estimation is unconfirmed")
                return result.payload["estimate"]
            async def node_read(node):
                try:
                    report = await read(nodes[node], {"configuration": config.to_dict(), "scientific_outputs":
                        [o.to_dict() for o in outputs if o.source_node_id == node]})
                    size = report.get("estimated_bytes")
                    if (report.get("node_id") != node or type(report.get("valid")) is not bool
                            or size is not None and (type(size) is not int or size < 0)
                            or report.get("valid") is False and size is not None
                            or not isinstance(report.get("unavailable"), list)
                            or any(not isinstance(reason, str) for reason in report["unavailable"])):
                        raise ValueError("Invalid owner estimate")
                    return report
                except (RuntimeError, ValueError) as error:
                    return {"node_id": node, "valid": False, "estimated_bytes": None,
                            "products": [], "unavailable": [str(error)]}
            reports = await asyncio.gather(*(node_read(node) for node in config.participating_devices or {}))
            if storage_participant.component_type != "storage_manager":
                raise ValueError("Preservation requires StorageManager")
            try:
                preservation = await read(storage_participant, {"recording_estimates": reports,
                                                               "storage_location": storage_location})
                if (type(preservation.get("available")) is not bool
                        or not isinstance(preservation.get("destinations"), list)
                        or any(not isinstance(d, dict) or not isinstance(d.get("destination"), str)
                               or type(d.get("required_bytes")) is not int or d["required_bytes"] < 0
                               for d in preservation["destinations"])
                        or preservation["available"] and not preservation["destinations"]):
                    raise RuntimeError("Invalid preservation estimate")
            except RuntimeError as error:
                preservation = {"available": False, "destinations": [], "reason": str(error)}
            if self._session is not session:
                raise RuntimeError("Session changed during estimation")
            complete = all(r.get("valid") is True and type(r.get("estimated_bytes")) is int for r in reports)
            return ControllerCommandResult("estimate_experiment_storage", True, {
                "session_id": expected_session_id, "configuration": config.to_dict(),
                "scientific_outputs": [o.to_dict() for o in outputs], "storage_location": storage_location,
                "recording": reports, "preservation": preservation,
                "expected_bytes": sum(r["estimated_bytes"] for r in reports) if complete else None})
        except (ValueError, RuntimeError, TypeError, KeyError) as error:
            return ControllerCommandResult("estimate_experiment_storage", False, error=str(error))

    async def _artifact_destination_request(self, operation, parameters, *, communication,
                                            storage_participant, result_window_s):
        if storage_participant.component_type != "storage_manager":
            raise ValueError("Artifact destinations require StorageManager")
        command_id = uuid4().hex
        try:
            result = await communication.request_persistence_command(storage_participant, operation,
                None, parameters, result_window_s, command_id=command_id)
        except Exception as error:
            raise RuntimeError(f"StorageManager destination operation is unconfirmed: communication failed ({type(error).__name__})") from None
        if result is None:
            raise RuntimeError("StorageManager destination operation is unconfirmed: no authoritative response")
        # Nonce and Controller-instance correlation are enforced by the communication boundary.
        if (not isinstance(result, RuntimeCommandResultMessage) or result.command_id != command_id
                or result.session_id is not None or result.source_id != storage_participant.component_id
                or result.target_id != self._component_id or type(result.success) is not bool
                or not isinstance(result.payload, dict)
                or ("storage_id" in result.payload and result.payload["storage_id"] != storage_participant.component_id)
                or (result.reason is not None and not isinstance(result.reason, str))):
            raise RuntimeError("StorageManager destination operation is unconfirmed: invalid confirmation")
        if result.status == "failed" and result.success is False:
            raise RuntimeError(f"StorageManager rejected destination operation: {result.reason or 'No reason provided'}")
        if (result.success is not True or result.status != "succeeded"
                or result.payload.get("storage_id") != storage_participant.component_id):
            raise RuntimeError("StorageManager destination operation is unconfirmed: invalid confirmation")
        return deepcopy(result.payload)

    @service_operation()
    @_session_command
    async def list_artifact_destinations(self, *, communication, storage_participant,
                                         result_window_s) -> ControllerCommandResult:
        """Read StorageManager-approved choices without granting filesystem authority."""
        try:
            payload = await self._artifact_destination_request("list_artifact_destinations", {},
                communication=communication, storage_participant=storage_participant,
                result_window_s=result_window_s)
            return ControllerCommandResult("list_artifact_destinations", True, payload)
        except Exception as error:
            return ControllerCommandResult("list_artifact_destinations", False, error=str(error))

    @service_operation(new_work=True)
    @_session_command
    async def register_artifact_destination(self, destination_id, name, root, *, experimenter_name,
            administrator_mode, communication, storage_participant, result_window_s) -> ControllerCommandResult:
        """Forward explicitly authorized destination registration to its filesystem owner."""
        try:
            if administrator_mode is not True or not isinstance(experimenter_name, str) or not experimenter_name.strip():
                raise PermissionError("Destination management requires an administrator")
            payload = await self._artifact_destination_request("register_artifact_destination",
                {"destination_id": destination_id, "name": name, "root": root,
                 "experimenter_name": experimenter_name, "administrator_mode": administrator_mode},
                communication=communication, storage_participant=storage_participant, result_window_s=result_window_s)
            return ControllerCommandResult("register_artifact_destination", True, payload)
        except Exception as error:
            return ControllerCommandResult("register_artifact_destination", False, error=str(error))

    @service_operation(new_work=True)
    @_session_command
    async def update_artifact_destination(self, destination_id, *, enabled, remove=False,
            experimenter_name, administrator_mode, communication, storage_participant,
            result_window_s) -> ControllerCommandResult:
        """Forward explicit administrative enable/disable/removal without changing Sessions."""
        try:
            if administrator_mode is not True or not isinstance(experimenter_name, str) or not experimenter_name.strip():
                raise PermissionError("Destination management requires an administrator")
            payload = await self._artifact_destination_request("update_artifact_destination",
                {"destination_id": destination_id, "enabled": enabled, "remove": remove,
                 "experimenter_name": experimenter_name, "administrator_mode": administrator_mode},
                communication=communication, storage_participant=storage_participant, result_window_s=result_window_s)
            return ControllerCommandResult("update_artifact_destination", True, payload)
        except Exception as error:
            return ControllerCommandResult("update_artifact_destination", False, error=str(error))

    async def _read_storage_session_owner(self, session_id, communication, storage, window, name, admin):
        if storage.component_type != "storage_manager":
            raise ValueError("Storage readback requires its authoritative owner")
        result = await communication.request_persistence_command(storage, "read_storage_session", session_id,
            {}, window, command_id=uuid4().hex)
        if result is None or not result.success or result.payload.get("session_id") != session_id:
            raise RuntimeError("Historical Session metadata is unconfirmed")
        self._require_storage_operator(name, admin, result.payload.get("experimenter_name"))
        return deepcopy(result.payload)

    @service_operation()
    @_session_command
    async def read_storage_sessions(self, *, communication, storage_participant, result_window_s,
                                    experimenter_name, administrator_mode) -> ControllerCommandResult:
        """List saved Sessions with Controller-enforced cooperative ownership filtering."""
        name = "read_storage_sessions"
        try:
            # Validate context before requesting any historical data.
            self._require_storage_operator(experimenter_name, administrator_mode, experimenter_name)
            if storage_participant.component_type != "storage_manager":
                raise ValueError("Storage enumeration requires StorageManager")
            result = await communication.request_persistence_command(storage_participant,
                "list_storage_sessions", None, {}, result_window_s, command_id=uuid4().hex)
            if result is None or not result.success or not isinstance(result.payload.get("sessions"), list):
                raise RuntimeError("Saved Session enumeration is unconfirmed")
            data = deepcopy(result.payload)
            data["sessions"] = [s for s in data["sessions"] if administrator_mode
                                or s.get("experimenter_name") == experimenter_name]
            return ControllerCommandResult(name, True, data)
        except Exception as error:
            return ControllerCommandResult(name, False, error=str(error))

    @service_operation()
    @_session_command
    async def read_storage_session(self, session_id, *, communication, storage_participant,
                                   participants, result_window_s, experimenter_name,
                                   administrator_mode) -> ControllerCommandResult:
        """Read one authorized historical Session and original/deletion status from node owners."""
        name = "read_storage_session"
        try:
            data = await self._read_storage_session_owner(session_id, communication, storage_participant,
                result_window_s, experimenter_name, administrator_mode)
            data["nodes"] = await self._read_original_owners(session_id, data, participants, communication, result_window_s)
            current = self._session
            if current is not None and current.session_id == session_id:
                data["controller_session"] = {"state": current.current_state.value,
                    "experiments": [d.to_dict() for d in current.experiment_descriptors],
                    "experiment_lifecycle_evidence": [e.to_dict() for e in current.experiment_lifecycle_evidence]}
            return ControllerCommandResult(name, True, data)
        except Exception as error:
            return ControllerCommandResult(name, False, error=str(error))

    async def _read_original_owners(self, session_id, data, participants, communication, window):
        nodes = {p.component_id: p for p in participants if p.component_type == "acquisition_node"}
        configuration = data.get("accepted_session_config") or {}
        expected = {p["component_id"] for p in configuration.get("expected_runtime_participants", [])
                    if p["component_type"] == "acquisition_node"}
        if expected - nodes.keys():
            raise RuntimeError(f"Original node owners unavailable: {sorted(expected - nodes.keys())}")
        reports = {}
        for identity, participant in nodes.items():
            if expected and identity not in expected:
                continue
            result = await communication.request_runtime_command(participant, "read_storage_history",
                session_id, {}, window)
            if result is None or not result.success:
                reports[identity] = {"confirmed": False, "reason": "Node historical state is unavailable"}
            else:
                report = deepcopy(result.payload)
                if report.get("inventory", {}).get("acquisition_node_id") != identity:
                    raise RuntimeError("Historical node identity mismatch")
                reports[identity] = {"confirmed": True, **report}
        return reports

    @service_operation(new_work=True)
    @_session_command
    async def delete_original_artifacts(self, session_id, *, communication, storage_participant,
                                        participants, result_window_s, experimenter_name,
                                        administrator_mode, operation_id, experiment_ids,
                                        confirmed, warning_acknowledged, retry_of=None,
                                        policy="manual") -> ControllerCommandResult:
        """Coordinate explicit Experiment/Session deletion, never scientific byte transfer."""
        async with self._experiment_operation_lock:
            return await self._delete_original_artifacts(session_id, communication=communication,
                storage_participant=storage_participant, participants=participants, result_window_s=result_window_s,
                experimenter_name=experimenter_name, administrator_mode=administrator_mode,
                operation_id=operation_id, experiment_ids=experiment_ids, confirmed=confirmed,
                warning_acknowledged=warning_acknowledged, retry_of=retry_of, policy=policy)

    async def _delete_original_artifacts(self, session_id, *, communication, storage_participant,
                                          participants, result_window_s, experimenter_name,
                                          administrator_mode, operation_id, experiment_ids, confirmed,
                                          warning_acknowledged, retry_of=None, policy="manual"):
        name = "delete_original_artifacts"
        outcomes = {}
        try:
            bound = self._session if self._session is not None and self._session.session_id == session_id else None
            if bound is not None:
                if (bound.current_state not in {SessionState.COMPLETED, SessionState.FAILED, SessionState.ABORTED}
                        or self._normal_stop_task is not None or self._acquisition_archival_active):
                    raise RuntimeError("Originals still belong to active Session closeout")
                self._require_runtime_cleanup(bound)
            if confirmed is not True or warning_acknowledged is not True or policy not in {"manual", "after_collection"}:
                raise ValueError("Explicit deletion confirmation and risk-warning acknowledgment are required")
            if experiment_ids is not None and (not isinstance(experiment_ids, list) or not experiment_ids
                    or any(not isinstance(e, str) or not e for e in experiment_ids)
                    or len(set(experiment_ids)) != len(experiment_ids)):
                raise ValueError("Select one or more unique Experiments, or None for the entire Session")
            data = await self._read_storage_session_owner(session_id, communication, storage_participant,
                result_window_s, experimenter_name, administrator_mode)
            if bound is not None and data.get("archival_confirmed") is not True:
                raise RuntimeError("Bound Session preservation obligations remain unresolved")
            participants = tuple(participants)
            ingestors = [p for p in participants if p.component_type == "ingestor"]
            if len(ingestors) != 1:
                raise ValueError("Deletion requires one receiving Ingestor")
            reports = await self._read_original_owners(session_id, data, participants, communication, result_window_s)
            if not reports or any(not r["confirmed"] or r["inventory"]["issues"] or r["deletions"]["issues"] for r in reports.values()):
                raise RuntimeError("Original discovery or deletion history is incomplete")
            # An unconfirmed manifest cannot safely establish whether it belongs to the selection.
            if any(e["identity_confirmed"] is not True or not isinstance(e.get("manifest"), dict)
                    or not isinstance(e["manifest"].get("experiment_id"), str)
                    or not e["manifest"]["experiment_id"].strip()
                    for r in reports.values() for e in r["inventory"]["artifacts"]):
                raise RuntimeError("Exact selected original scope is absent or ambiguous")
            selected = {node: [e for e in r["inventory"]["artifacts"] if experiment_ids is None
                              or e["manifest"]["experiment_id"] in experiment_ids]
                        for node, r in reports.items()}
            if (not any(selected.values())
                    or (experiment_ids is not None and set(experiment_ids) != {
                        e["manifest"]["experiment_id"] for entries in selected.values() for e in entries})):
                raise RuntimeError("Exact selected original scope is absent or ambiguous")
            request = {"session_id": session_id, "experiment_ids": experiment_ids,
                       "experimenter_name": experimenter_name, "administrator_mode": administrator_mode,
                       "confirmed": confirmed, "warning_acknowledged": warning_acknowledged,
                       "retry_of": retry_of, "policy": policy}
            if policy == "after_collection":
                proof = await communication.request_persistence_command(storage_participant,
                    "confirm_collected_originals", session_id,
                    {"manifests": [e["manifest"] for entries in selected.values() for e in entries]},
                    result_window_s, command_id=uuid4().hex)
                if proof is None or not proof.success:
                    raise RuntimeError("Exact collected original preservation is unconfirmed")
                request["collection_proof"] = {k: v for k, v in proof.payload.items() if k != "request_nonce"}
            for participant in participants:
                if participant.component_type != "acquisition_node" or not selected.get(participant.component_id):
                    continue
                local_manifests = [e["manifest"] for e in selected[participant.component_id]]
                local_request = {**request, "artifact_manifests": local_manifests}
                result = await communication.request_runtime_command(participant, "delete_original_artifacts", session_id,
                    {"operation_id": operation_id, "request": local_request, "ingestor_participant": ingestors[0].to_dict(),
                     "storage_participant": storage_participant.to_dict(),
                     "result_window_s": result_window_s}, result_window_s, command_id=uuid4().hex)
                outcomes[participant.component_id] = (result.to_dict() if result else {"success": False, "reason": "Deletion outcome is unconfirmed"})
                if result is not None and result.success:
                    record = result.payload.get("operation")
                    validate_deletion_operation(record, manifests=local_manifests)
                    if (record["operation_id"] != operation_id or record["request"] != local_request
                            or record["acquisition_node_id"] != participant.component_id
                            or result.payload.get("local_outcomes_durable") is not True
                            or not record["finished"] or any(f["status"] != "deleted" for f in record["files"])):
                        raise RuntimeError("Owner confirmation does not establish complete exact deletion")
            success = bool(outcomes) and all(r.get("success") is True
                and r.get("payload", {}).get("acceptance_confirmed") is True
                and r.get("payload", {}).get("archival_confirmed") is True
                and r.get("payload", {}).get("storage_participant") == storage_participant.to_dict()
                for r in outcomes.values())
            return ControllerCommandResult(name, success, {"session_id": session_id, "operation_id": operation_id,
                "nodes": outcomes}, None if success else "Deletion or evidence preservation is incomplete")
        except Exception as error:
            return ControllerCommandResult(name, False, {"session_id": session_id, "operation_id": operation_id,
                "nodes": outcomes}, str(error))

    @service_operation(new_work=True)
    @_session_command
    async def close_saved_session_archive_remote(
        self, session_id: str, *, communication: NatsControllerCommunication,
        storage_participant: RuntimeParticipant, result_window_s: float,
    ) -> ControllerCommandResult:
        """Explicitly request permanent evidence closure, never Session completion or release."""
        name = "close_saved_session_archive_remote"
        try:
            if (not isinstance(storage_participant, RuntimeParticipant)
                    or storage_participant.component_type != "storage_manager"):
                raise ValueError("Archive closure requires its authoritative StorageManager")
            result = await communication.request_persistence_command(
                storage_participant, "close_session_evidence_archive", session_id, {}, result_window_s,
                command_id=json.dumps([session_id, "close_session_evidence_archive"], separators=(",", ":")))
            if result is None:
                raise RuntimeError("StorageManager closure response is unavailable; outcome remains unconfirmed")
            details = result.payload
            closure = details.get("closure_outcome")
            if (not result.success or details.get("session_id") != session_id
                    or not isinstance(closure, dict) or closure.get("session_id") != session_id
                    or closure.get("archive_closed") is not True or closure.get("archival_confirmed") is not True):
                return self._record_failed_command(name,
                    RuntimeError(result.reason or "Exact permanent closure preservation is unconfirmed"), details)
            return self._record_successful_command(name, details)
        except Exception as error:
            return self._record_failed_command(name, error)

    @service_operation()
    def browser_control(self, client_id, context, operation, *, instance_id):
        """Own browser grants and fence new GUI admissions, not admitted operations."""
        from lab_sync_acquisition.communication import _validate_browser_context
        _validate_browser_context(context)
        if context is None:
            raise ValueError("Browser connection context is required")
        with self._service_operation_lock:
            before = (getattr(self, "_browser_holder", None), getattr(self, "_browser_generation", 0))
            if getattr(self, "_browser_instance", None) != instance_id:
                self._browser_instance = instance_id
                self._browser_holder = None
                self._browser_generation = 0
            identity = (client_id, context["browser_id"])
            read_only = operation in {"estimate_experiment_storage", "read_controller_state", "read_operation_outcome",
                "read_session_configuration", "read_application_progression", "get_node_inventory", "read_storage_sessions", "read_storage_session", "read_service_status", "read_synchronization_status", "list_artifact_destinations"}
            if operation in {"take_browser_control", "view_only"}:
                if context["instance_id"] != instance_id:
                    raise ValueError("Read current Controller identity before selecting control")
                if operation == "take_browser_control":
                    self._browser_holder = identity
                    self._browser_generation += 1
                elif self._browser_holder == identity:
                    self._browser_holder = None
                    self._browser_generation += 1
            elif not read_only and (context["instance_id"] != instance_id
                    or self._browser_holder != identity
                    or context["generation"] != self._browser_generation):
                raise PermissionError("Browser does not hold current Controller control")
            if before != (self._browser_holder, self._browser_generation):
                self._notify_gui_change("control")
            return {"instance_id": instance_id, "generation": self._browser_generation,
                "browser_id": context["browser_id"], "controlling": self._browser_holder == identity,
                "holder": list(self._browser_holder) if self._browser_holder else None}

    def _notify_gui_change(self, kind):
        """Signal an established change without adding scientific or notification history."""
        observer = self._gui_change_observer
        if observer is not None:
            observer(kind)

    @service_operation()
    def read_controller_state(self, *, instance_id, control, known_session_id=None):
        """Return detached current state; preserved records never resurrect a Session."""
        session = self._session
        status = self.get_status()
        last = self._last_result
        status["last_command"] = ({"command": last.command, "succeeded": last.succeeded,
                                   "error": last.error} if last is not None else None)
        timing = {}
        for message in self._controller_action_decision_evidence:
            interpretation = message.payload.get("interpretation")
            if (session and message.session_id == session.session_id and isinstance(interpretation, dict)
                    and interpretation.get("evidence_type") == "timing_quality_interpretation"):
                source = interpretation["source_id"]
                timing[source] = {"source_id": source, **{key: message.payload.get(key) for key in
                    ("experiment_id", "originating_observation_id", "interpretation_label", "controller_decision")}}
        configuration = session.configuration.to_dict() if session else None
        if configuration is not None and known_session_id == session.session_id:
            configuration.pop("protocol_plan", None)
        return ControllerCommandResult("read_controller_state", True, _to_plain_data({
            "controller_id": self._component_id, "instance_id": instance_id, "control": control,
            "status": status,
            "configuration": configuration,
            "session_lifecycle": session.transition_history if session else (),
            "experiments": session.experiment_descriptors if session else (),
            "timing": list(timing.values()),
            "closeout": {"cleanup_confirmed": self._runtime_cleanup_confirmed,
                         "preservation": self._finalization_confirmation},
        }))

    @service_operation()
    def read_session_configuration(self, *, expected_session_id: str | None = None) -> ControllerCommandResult:
        """Read the current launched Session's detached accepted values without mutation."""
        session = self._require_session(expected_session_id=expected_session_id)
        self._require_launched_workflow()
        return ControllerCommandResult("read_session_configuration", True,
            {"session_id": session.session_id, "configuration": session.configuration.to_dict()})

    @service_operation(new_work=True)
    @_session_command
    async def submit_application_progression(self, decision, *, expected_session_id=None):
        """Mediate durable application intake between operations without retaining its contents."""
        async with self._experiment_operation_lock:
            session = self._require_session(expected_session_id=expected_session_id)
            self._require_launched_workflow()
            if (session.current_state != SessionState.RUNNING or self._active_experiment_id is not None
                    or self._normal_stop_task is not None or self._normal_stop_owns_cleanup(session)
                    or self._acquisition_marker_session is session):
                raise RuntimeError("Progression changes require a running Session between operations")
            result = await self._request_launched_runtime(self._ingestor_participant(),
                "submit_application_progression", {"decision": deepcopy(decision)})
            if (not result or not result.success or result.payload.get("accepted") is not True
                    or result.payload.get("session_id") != session.session_id
                    or result.payload.get("decision_id") != decision.get("decision_id")):
                raise RuntimeError(result.reason if result else "Application progression acceptance is unconfirmed")
            return ControllerCommandResult("submit_application_progression", True, {
                "session_id": session.session_id, "decision_id": result.payload.get("decision_id"),
                "accepted": True})

    @service_operation()
    async def browse_scientific_inputs(self, node_id, *, path=None, offset=0, expected_session_id=None):
        """Mediate explicit read-only input navigation on an existing Session acquisition node."""
        async with self._experiment_operation_lock:
            session = self._require_session(expected_session_id=expected_session_id)
            self._require_launched_workflow()
            if (session.current_state != SessionState.RUNNING or self._active_experiment_id is not None
                    or self._normal_stop_task is not None or self._normal_stop_owns_cleanup(session)
                    or self._acquisition_marker_session is session):
                raise RuntimeError('Input browsing requires a running Session between operations')
            matches = [p for p in self._reserved_participants
                       if p.component_type == 'acquisition_node' and p.component_id == node_id]
            if len(matches) != 1:
                raise ValueError('Input browsing requires an accepted reserved acquisition node')
            result = await self._request_launched_runtime(matches[0], 'browse_scientific_inputs',
                {'path': path, 'offset': offset})
            self._require_session(expected_session_id=session.session_id)
            if result.payload.get('session_id') != session.session_id or result.payload.get('node_id') != node_id:
                raise RuntimeError('Input navigation response identity is unconfirmed')
            return ControllerCommandResult('browse_scientific_inputs', True, deepcopy(result.payload))

    @service_operation()
    async def register_native_artifact(self, node_id, *, experiment_id, source_device_id,
                                       data_product_id, path, details, finalization_confirmed,
                                       expected_session_id=None):
        """Mediate explicit per-file original identification and writer finality at its owner."""
        async with self._experiment_operation_lock:
            session = self._require_session(expected_session_id=expected_session_id)
            self._require_launched_workflow()
            if (session.current_state != SessionState.RUNNING or self._normal_stop_task is not None
                    or self._normal_stop_owns_cleanup(session)):
                raise RuntimeError("Native identification requires a running Session outside Session cleanup")
            matches = [p for p in self._reserved_participants
                       if p.component_type == "acquisition_node" and p.component_id == node_id]
            if len(matches) != 1:
                raise ValueError("Native identification requires a reserved AcquisitionNode")
            result = await self._request_launched_runtime(matches[0], "register_native_artifact", {
                "experiment_id": experiment_id, "source_device_id": source_device_id,
                "data_product_id": data_product_id, "path": path, "details": details,
                "finalization_confirmed": finalization_confirmed})
            manifest = result.payload.get("manifest", {})
            if any(manifest.get(key) != value for key, value in {
                    "session_id": session.session_id, "experiment_id": experiment_id,
                    "acquisition_node_id": node_id, "source_component_id": source_device_id}.items()):
                raise RuntimeError("Native artifact owner confirmation is mismatched")
            return ControllerCommandResult("register_native_artifact", True, deepcopy(result.payload))

    @service_operation()
    async def read_application_progression(self, *, expected_session_id=None, decision=None):
        """Return a selective live Ingestor projection without caching application state."""
        session = self._require_session(expected_session_id=expected_session_id)
        self._require_launched_workflow()
        participant = self._ingestor_participant()
        try:
            result = await self._request_launched_runtime(participant, "read_application_progression",
                {} if decision is None else {"decision": deepcopy(decision)})
        except Exception as error:
            return ControllerCommandResult("read_application_progression", False, {"outcome": "unconfirmed"},
                f"Application progression readback is unconfirmed: {error}")
        self._require_session(expected_session_id=session.session_id)
        if result is None or result.payload.get("outcome") == "unconfirmed":
            return ControllerCommandResult("read_application_progression", False, {"outcome": "unconfirmed"},
                result.reason if result else "Application progression readback is unconfirmed: missing response")
        if not result.success:
            raise ValueError(result.reason or "Application progression lookup rejected")
        if result.payload.get("session_id") != session.session_id:
            return ControllerCommandResult("read_application_progression", False, {"outcome": "unconfirmed"},
                "Application progression readback is unconfirmed: Session identity mismatch")
        return ControllerCommandResult("read_application_progression", True,
            {"session_id": session.session_id, "decisions": deepcopy(result.payload["decisions"]),
             **({"previously_accepted": result.payload["previously_accepted"]} if decision is not None else {})})

    def get_status(self) -> dict[str, Any]:
        """Return a small Controller view without redefining owned lifecycles."""

        return {
            "session_id": self._session.session_id if self._session else None,
            "session_state": (
                self._session.current_state.value if self._session else None
            ),
            "acquisition_runtime": (
                self._acquisition_node.status() if self._acquisition_node is not None else None
            ),
            "active_experiment_runtime_health_mapping": (
                self._active_experiment_runtime_health_mapping
            ),
            "last_command": self._last_result,
            "active_experiment_id": self._active_experiment_id,
            "experiment_lifecycle_evidence": self._session.experiment_lifecycle_evidence if self._session else (),
            "last_released_session": self._last_released_session,
        }

    def maintenance_evidence(self):
        """Return retained Controller evidence required at the service boundary."""
        scopes = {m.session_id for m in self._controller_action_decision_evidence}
        if self._session is not None:
            scopes.add(self._session.session_id)
        if self._acquisition_marker is not None:
            scopes.add(self._acquisition_marker.session_id)
        for result in self._command_results:
            if isinstance(result.details, Mapping) and isinstance(result.details.get("rejection_evidence"), dict):
                scopes.add(result.details["rejection_evidence"].get("session_id"))
        return (*self._reconciliation_evidence, *(RuntimeEvidenceMessage.from_dict(message)
            for scope in scopes if scope is not None
            for message in self._controller_owned_session_evidence_snapshot(scope).values()))

    def maintenance_blockers(self, ingestor, storage_manager) -> list[str]:
        """Report Controller-owned obligations without stopping other services."""
        blockers = []
        if self._runtime_cleanup_progress is not None and self._runtime_cleanup_progress.get("owner") == "launch":
            blockers.append("Unresolved failed-launch resource cleanup")
        if self._session is not None:
            if self._session.current_state not in {SessionState.COMPLETED, SessionState.FAILED, SessionState.ABORTED}:
                blockers.append("Active Session")
            try:
                self._require_runtime_cleanup(self._session)
            except RuntimeError:
                blockers.append("Unconfirmed Session cleanup")
            if self._finalization_confirmation is None:
                blockers.append("Unconfirmed final Session persistence")
            if self._controller_action_decision_evidence:
                try:
                    if storage_manager is None:
                        if any(not self._maintenance.evidence_preserved(m) for m in self._controller_action_decision_evidence):
                            raise RuntimeError("Current Controller decisions lack remote archival confirmation")
                    else:
                        with storage_manager.session_preservation_guard(self._session.session_id) as confirmation:
                            if confirmation is None:
                                raise RuntimeError("Controller decision Evidence Archive preservation is unconfirmed")
                            self._require_controller_owned_evidence(self._session.session_id, confirmation)
                            if self._acquisition_marker_session is self._session and self._acquisition_marker is not None:
                                expected = self._ingestor.compile_artifact_collection_handoff(self._session.session_id)
                                actual = storage_manager.read_artifact_collection_handoff(self._session.session_id)
                                if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
                                    raise RuntimeError("Current durable artifact handoff does not cover the closing Session")
                except Exception as error:
                    blockers.append(f"Controller decision preservation: {error}")
        if self._artifact_collection_in_progress or self._active_experiment_id is not None:
            blockers.append("Unfinished Controller-coordinated work")
        if self._framework_shutdown_active:
            if not self._coordinated_maintenance_matches():
                blockers.append("Unfinished framework shutdown coordination")
        if self._reconciliation_evidence:
            if storage_manager is None:
                unpreserved = any(not self._maintenance.evidence_preserved(m) for m in self._reconciliation_evidence)
            else:
                confirmation = storage_manager.get_framework_preservation_confirmation()
                unpreserved = confirmation is None or any(
                    not ingestor.has_durable_runtime_evidence(message) or message.to_dict() not in confirmation["runtime_evidence"]
                    for message in self._reconciliation_evidence)
            if unpreserved:
                blockers.append("Unpreserved Controller reconciliation evidence")
        return blockers

    @property
    def reconciliation_evidence(self) -> tuple[RuntimeEvidenceMessage, ...]:
        """Retained informational findings for existing publication/preservation paths."""
        return tuple(RuntimeEvidenceMessage.from_dict(deepcopy(m.to_dict()))
                     for m in self._reconciliation_evidence)

    @service_operation()
    @_session_command
    async def reconcile_outcomes(self, *, session_id: str | None = None,
                                 participants: Iterable[RuntimeParticipant] | None = None,
                                 communication: NatsControllerCommunication | None = None,
                                 result_window_s: float | None = None) -> dict[str, Any]:
        """Read retained scoped outcomes and current preservation without performing recovery."""
        if session_id is not None and (not isinstance(session_id, str) or not session_id):
            raise ValueError("Reconciliation requires a real Session identity or framework scope")
        if participants is not None:
            participants = tuple(participants)
            self._validate_participant_reconciliation(participants, result_window_s)
            if session_id is not None or communication is None:
                raise ValueError("Participant observation requires framework scope and current communication")
        elif communication is not None or result_window_s is not None:
            raise ValueError("Participant observation requires an explicit known scope")
        interface = getattr(self, "_maintenance", None)
        storage_manager, evidence_ingestor, source_id = self._storage_manager, self._ingestor, self._component_id
        if participants is not None and interface is not None:
            # Operational startup already has explicit evidence dependencies and participant identity.
            storage_manager, evidence_ingestor = interface.storage_manager, interface.ingestor
            source_id = interface.participant.component_id
        findings = {"session_id": session_id, "controller_id": source_id,
                    "framework_attempts": [], "session_command_outcomes": [],
                    "session_participant_outcomes": [],
                    "received_command_results": [],
                    "unresolved": [], "preservation_confirmed": False}
        if participants is not None:
            findings["participant_states"] = await self._observe_known_participants(
                participants, communication, result_window_s)
            findings["reported_session_ids"] = sorted({identity
                for entry in findings["participant_states"] for identity in entry["reported_session_ids"]})
            findings["unresolved"].extend({"participant": entry["participant"], "reason": entry["reason"]}
                for entry in findings["participant_states"] if entry["observed_state"] == "unknown")
        confirmation = None
        try:
            if storage_manager is not None:
                confirmation = (storage_manager.get_framework_preservation_confirmation()
                    if session_id is None else storage_manager.get_session_preservation_confirmation(session_id))
        except (OSError, ValueError) as error:
            findings["unresolved"].append({"session_id": session_id, "reason": str(error)})
        findings["preservation_confirmed"] = confirmation is not None
        if confirmation is None:
            findings["unresolved"].append({"session_id": session_id,
                "reason": "Current durable Evidence Archive preservation cannot be confirmed"})
        if session_id is None:
            archived = confirmation["runtime_evidence"] if confirmation else []
            with self._service_operation_lock:
                attempts = deepcopy(tuple(self._framework_shutdown_attempts.values()))
            for attempt in attempts:
                report = self._reconcile_framework_attempt(attempt, archived)
                findings["framework_attempts"].append(report)
                findings["unresolved"].extend(report["unresolved"])
        else:
            session = self._session
            if session is None or session.session_id != session_id:
                findings["unresolved"].append({"session_id": session_id,
                    "reason": "No retained Controller binding for this Session; no application restoration attempted"})
            else:
                findings["session_state"] = session.current_state.value
                if self._launch_communication is not None:
                    for result in self._launch_communication.command_results:
                        if result.session_id == session_id:
                            # Preserve replies as replies, not proof of whole-Session completion.
                            findings["received_command_results"].append({k: v for k, v in result.to_dict().items()
                                if k != "payload"})
                for result in tuple(self._command_results):
                    details = result.details
                    associated_session_id = details.get("session_id") if isinstance(details, Mapping) else None
                    if not isinstance(associated_session_id, str) or not associated_session_id:
                        findings["unresolved"].append({"session_id": None, "command": result.command,
                            "succeeded": result.succeeded, "error": result.error,
                            "reason": "Command outcome has no confirmed Session association"})
                        continue
                    if associated_session_id != session_id:
                        continue
                    # These are command outcomes, not proof that every participant completed.
                    snapshot = result.to_dict()
                    snapshot["details"] = {k: deepcopy(details[k]) for k in
                        ("session_id", "initialization", "outcome", "preservation_confirmed", "outcome_unconfirmed")
                        if k in details}
                    findings["session_command_outcomes"].append(snapshot)
                if confirmation and confirmation["session_record"].get("accepted_session_config", {}).get("session_id") != session_id:
                    findings["preservation_confirmed"] = False
                    findings["unresolved"].append({"session_id": session_id, "reason": "Session Record identity conflicts"})
                for participant in session.configuration.expected_runtime_participants:
                    reports = [entry for result in findings["session_command_outcomes"]
                               for entry in result["details"].get("initialization", ())
                               if entry.get("participant") == participant.to_dict()]
                    outcomes = {entry.get("outcome") for entry in reports}
                    outcome = ("conflicting" if len(outcomes) > 1 else "completed" if outcomes == {"succeeded"}
                               else "failed" if outcomes == {"failed"} else "unresolved")
                    findings["session_participant_outcomes"].append({"participant": participant.to_dict(),
                        "operation": "initialize_session", "outcome": outcome, "reports": deepcopy(reports)})
                    if outcome != "completed":
                        findings["unresolved"].append({"session_id": session_id,
                            "participant": participant.to_dict(), "reason": "No retained confirmed participant outcome"})
        previous = next((message for message in reversed(self._reconciliation_evidence)
                         if message.payload.get("findings", {}).get("session_id") == session_id), None)
        if previous is not None and previous.payload["findings"] == findings:
            current = storage_manager.get_framework_preservation_confirmation() if storage_manager else None
            preserved = bool(current and previous.to_dict() in current["runtime_evidence"])
            return {"findings": deepcopy(findings), "evidence": previous.to_dict(), "unchanged": True,
                    "acceptance_confirmed": bool(evidence_ingestor and evidence_ingestor.has_durable_runtime_evidence(previous)),
                    "archival_confirmed": preserved, "preservation_warning": None if preserved
                    else "Current reconciliation evidence archival is unconfirmed"}
        message = RuntimeEvidenceMessage(uuid4().hex, None, "controller_reconciliation",
            source_id, {"findings": deepcopy(findings)}, True)
        self._reconciliation_evidence.append(message)
        if interface is None:
            return {"findings": findings, "evidence": message.to_dict(), "unchanged": False,
                    "publication_confirmed": False, "acceptance_confirmed": False,
                    "archival_confirmed": False, "preservation_warning": "Controller framework evidence interface is not configured"}
        # Publishing new findings must not silently repair an unconfirmed archive.
        framework_safe = bool(storage_manager and storage_manager._framework_evidence_write_safe()
                              or interface._framework_communication is not None)
        status = await interface._record_framework_evidence(message, archive=framework_safe, require_existing_archive=True)
        return {"findings": findings, **status, "unchanged": False}

    def _validate_participant_reconciliation(self, participants, result_window_s) -> None:
        from math import isfinite
        supported = {"controller", "acquisition_node", "ingestor", "storage_manager", "synchronization_manager"}
        own_identity = getattr(getattr(self, "_maintenance", None), "participant",
                               RuntimeParticipant("controller", self._component_id))
        for participant in participants:
            if (not isinstance(participant, RuntimeParticipant) or participant.component_type not in supported
                    or participant == own_identity):
                raise ValueError("Reconciliation requires explicit remote principal-service identities")
            build_runtime_subject(None, "command", participant.component_type,
                                  participant.component_id, "check_readiness")
        if len(set(participants)) != len(participants):
            raise ValueError("Reconciliation participant identities must be unique")
        if (participants or result_window_s is not None) and (
                not isinstance(result_window_s, (int, float)) or isinstance(result_window_s, bool)
                or not isfinite(result_window_s) or result_window_s < 0
                or participants and result_window_s == 0):
            raise ValueError("Known participants require an explicit finite positive result window")

    async def _observe_known_participants(self, participants, communication, result_window_s) -> list[dict]:
        observations = []
        for participant in participants:
            entry = {"participant": participant.to_dict(), "observed_state": "unknown",
                     "reported_session_ids": [], "details": None,
                     "reason": "Current participant state is unconfirmed"}
            observations.append(entry)
            try:
                result = await asyncio.wait_for(communication.request_command(
                    participant, "check_readiness", None, {}, result_window_s), result_window_s)
            except Exception as error:
                entry["reason"] = str(error) or "Current participant state is unconfirmed"
                continue
            if result is None or not result.success:
                if result is not None and result.reason:
                    entry["reason"] = result.reason
                continue
            payload = result.payload
            if not isinstance(payload, dict):
                continue
            node = participant.component_type == "acquisition_node"
            if node:
                readiness = payload.get("acquisition_node_readiness")
                if not isinstance(readiness, dict) or readiness.get("node_id") != participant.component_id:
                    continue
            else:
                owner = payload.get("participant")
                readiness = payload.get("service_readiness")
                if owner is not None:
                    if owner != participant.to_dict():
                        continue
                elif (not isinstance(readiness, dict)
                        or readiness.get("component_id") != participant.component_id
                        or readiness.get("component_type") != participant.component_type):
                    continue
            entry["details"] = deepcopy(payload)
            diagnostics = payload.get("service_diagnostics")
            diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
            identities = []
            if node:
                owned = diagnostics.get("participation", {})
                if isinstance(owned, dict):
                    identities.extend((owned.get("session_id"), owned.get("reserved_for_session_id")))
                    running, failed = owned.get("is_running"), owned.get("failed")
                    if type(running) is bool and type(failed) is bool:
                        entry["observed_state"] = "failed" if failed else "active" if running else "stopped"
            else:
                retired = payload.get("operational_retirement_confirmed")
                if type(retired) is bool:
                    entry["observed_state"] = "stopped" if retired else "active"
                for key in ("session_binding", "session_intake"):
                    owned = diagnostics.get(key, {})
                    if isinstance(owned, dict):
                        identities.append(owned.get("session_id"))
                identities.append(diagnostics.get("prepared_session_id"))
                for key in ("restricted_timing_scopes", "unfinished_archive_scopes"):
                    scopes = diagnostics.get(key, ())
                    if isinstance(scopes, (list, tuple)):
                        identities.extend(scopes)
                collection = diagnostics.get("collection_evidence", ())
                if isinstance(collection, (list, tuple)):
                    for evidence in collection:
                        if isinstance(evidence, dict) and evidence.get("archival_outcome") == "unresolved":
                            identities.append(evidence.get("session_id"))
            entry["reported_session_ids"] = sorted({identity for identity in identities
                                                    if isinstance(identity, str) and identity})
            if entry["observed_state"] != "unknown":
                entry["reason"] = None
        return observations

    def _reconcile_framework_attempt(self, attempt: dict, archived: list[dict]) -> dict:
        report = {"stop_attempt_id": attempt["stop_attempt_id"],
                  "recorded_outcome": attempt["outcome"], "participant_outcomes": [], "unresolved": []}
        archived_results = [entry["result"] for message in archived
            if message.get("source_id") == self._component_id
            and message.get("evidence_type") == "service_maintenance_evidence"
            and message["payload"].get("stop_attempt_id") == attempt["stop_attempt_id"]
            for entry in message["payload"].get("results", ()) if entry.get("result") is not None]
        for participant in attempt["scope"]:
            commands = [c for c in attempt["commands"] if c["participant"] == participant
                        and c["command_type"] in {"stop", "kill", "cancel"}]
            entry = {"participant": deepcopy(participant), "outcome": "unresolved",
                     "command_id": None, "archival_confirmed": False}
            reason = "No confirmed retirement command result"
            if commands:
                command = commands[-1]
                entry["command_id"] = command["command_id"]
                candidates = [r["result"] for r in attempt["results"]
                    if r["command_id"] == command["command_id"] and r.get("result") is not None]
                if candidates:
                    result = candidates[-1]
                    payload = result.get("payload", {})
                    owned = payload.get("attempt", {}) or {}
                    correlated = (result.get("command_id") == command["command_id"]
                        and result.get("session_id") is None
                        and result.get("source_id") == participant["component_id"]
                        and result.get("target_id") == self._component_id
                        and owned.get("target") == participant
                        and owned.get("stop_attempt_id") == command["payload"]["stop_attempt_id"]
                        and owned.get("framework_stop_attempt_id") == attempt["stop_attempt_id"])
                    conflicts = [r for r in (*candidates, *archived_results)
                                 if r.get("command_id") == command["command_id"] and r != result]
                    if conflicts or not correlated:
                        entry["outcome"] = "conflicting"
                        reason = "Participant evidence conflicts or cannot be correlated"
                    elif (result.get("status") == "succeeded" and result.get("success") is True
                          and payload.get("outcome") == "completed"
                          and payload.get("termination_confirmed") is True):
                        entry["outcome"] = "completed"
                    elif result.get("status") == "failed" and result.get("success") is False:
                        entry["outcome"] = "failed"
                        reason = result.get("reason") or "Participant reported failure"
                    entry["archival_confirmed"] = result in archived_results
                    entry["result"] = deepcopy(result)
            if entry["outcome"] != "completed":
                report["unresolved"].append({"stop_attempt_id": attempt["stop_attempt_id"],
                    "participant": deepcopy(participant), "command_id": entry["command_id"], "reason": reason})
            report["participant_outcomes"].append(entry)
        completed = sum(p["outcome"] == "completed" for p in report["participant_outcomes"])
        report["partial_completion"] = 0 < completed < len(report["participant_outcomes"])
        return report

    def maintenance_diagnostics(self, ingestor, storage_manager) -> dict[str, Any]:
        """Report owned bindings and actual framework-attempt results without executing recovery."""
        interface = getattr(self, "_maintenance", None)
        blockers = self.maintenance_blockers(ingestor, storage_manager)
        return {
            "session_binding": {"session_id": self._session.session_id if self._session else None,
                "state": self._session.current_state.value if self._session else None,
                "cleanup_confirmed": self._runtime_cleanup_confirmed,
                "administrative_outcome": (interface._administrative_outcome({"session_id": self._session.session_id})
                                            if interface and self._session else None)},
            "last_binding_release": dict(self._last_released_session) if self._last_released_session else None,
            "failed_launch_cleanup": ({"session_id": self._runtime_cleanup_progress["session_id"],
                "participants": [RuntimeParticipant(*key).to_dict()
                    for key in self._runtime_cleanup_progress["participants"]]}
                if self._runtime_cleanup_progress is not None
                and self._runtime_cleanup_progress.get("owner") == "launch" else None),
            "last_reconciliation": (deepcopy(self._reconciliation_evidence[-1].payload["findings"])
                                    if self._reconciliation_evidence else None),
            "framework_attempts": {identity: {"actual_outcome": attempt["outcome"],
                "obligation_outcome": "completed" if attempt["outcome"] == "completed" else
                    (interface._administrative_outcome({"framework_stop_attempt_id": identity}) if interface else None) or "unresolved",
                "participant_scope": deepcopy(attempt["scope"]),
                "recovery_assessment": None if attempt["outcome"] == "completed" else "administrator_intervention"}
                for identity, attempt in self._framework_shutdown_attempts.items()},
            "restricted_coordination": "current Session and unfinished framework attempts" if blockers else None,
            "blocking_conditions": blockers,
        }

    def _coordinated_maintenance_matches(self) -> bool:
        """Recognize this coordinator's own participant attempt, not an unrelated Stop/Kill."""
        interface = getattr(self, "_maintenance", None)
        active = interface._attempt if interface is not None else None
        framework_id = self._framework_shutdown_attempt_id
        record = self._framework_shutdown_attempts.get(framework_id)
        return (self._framework_shutdown_active and active is not None and record is not None
                and active.get("framework_stop_attempt_id") == framework_id
                and active.get("requester_id") == self._component_id
                and any(item["participant"] == interface.participant.to_dict()
                        and item["stop_attempt_id"] == active.get("stop_attempt_id")
                        for item in record["participant_attempts"]))

    async def _close_maintenance_resources(self, force: bool) -> None:
        with self._service_operation_lock:
            unrelated = self._framework_shutdown_active and not self._coordinated_maintenance_matches()
            coordinator = self._framework_shutdown_task if unrelated else None
            if unrelated:
                if not force or coordinator is None or coordinator is asyncio.current_task():
                    raise RuntimeError("Framework shutdown coordination is not quiescent")
                coordinator.cancel()
        if coordinator is not None:
            # Join cancellation/cleanup before retirement can commit. Parent
            # cancellation propagates; it never becomes a quiescence confirmation.
            await asyncio.gather(coordinator, return_exceptions=True)
        interface = getattr(self, "_maintenance", None)
        if interface is not None:
            with self._service_operation_lock:
                # Join dispatch continuations before irreversible retirement.
                # A coordinator may finish its own retirement/result exchange.
                own_coordinator = self._framework_shutdown_task if self._coordinated_maintenance_matches() else None
                dispatches = tuple(task for task in interface._controller_dispatch_tasks
                    if task is not asyncio.current_task() and task is not own_coordinator)
                for task in dispatches:
                    task.cancel()
            if dispatches:
                await asyncio.gather(*dispatches, return_exceptions=True)
        for subscription in self._launch_subscriptions:
            await subscription.unsubscribe()
        self._launch_subscriptions = ()

    @service_operation()
    def _require_session(self, *, expected_session_id: str | None = None) -> Session:
        if self._session is None:
            raise RuntimeError("Controller has no Session")
        if expected_session_id is not None and self._session.session_id != expected_session_id:
            raise RuntimeError("Controller Session does not match the requested Session")
        return self._session

    def _require_in_process_workflow(self) -> None:
        """Keep historical direct-owner operations outside an established NATS binding."""
        if self._launch_communication is not None:
            raise RuntimeError("This in-process operation cannot execute against a launched Session; "
                               "use launched owner commands")

    def _require_launched_workflow(self) -> None:
        """Require the existing Session communication binding before brokered side effects."""
        if self._launch_communication is None:
            raise RuntimeError("A launched Session communication binding is required")

    def _run_command(self, name: str, command: Any) -> ControllerCommandResult:
        try:
            self._require_in_process_workflow()
            details = command()
        except Exception as error:
            return self._record_failed_command(name, error)
        else:
            return self._record_successful_command(name, details)

    def _record_failed_command(
        self, name: str, error: Exception, details: Any = None
    ) -> ControllerCommandResult:
        result = ControllerCommandResult(
            command=name,
            succeeded=False,
            error=f"{type(error).__name__}: {error}",
            details=details,
        )
        return self._record_command_result(result)

    def _record_successful_command(
        self, name: str, details: Any
    ) -> ControllerCommandResult:
        result = ControllerCommandResult(
            command=name,
            succeeded=True,
            details=details,
        )
        return self._record_command_result(result)

    def _record_command_result(
        self, result: ControllerCommandResult
    ) -> ControllerCommandResult:
        with self._service_operation_lock:
            origin = _command_origin.get()
            if (origin is not None and origin[0] is self and origin[1] is not None
                    and origin[1] is not self._session):
                details = dict(result.details) if isinstance(result.details, Mapping) else {"outcome": result.details}
                details["session_id"] = origin[1].session_id if origin[1] is not None else None
                return replace(result, details=details)
            self._last_result = result
            self._command_results.append(result)
        if not result.succeeded:
            self._notify_gui_change("warning")
        return result

    def _runtime_start_failed(self, runtime_result: Any) -> bool:
        if getattr(runtime_result, "succeeded", True) is False:
            return True
        if isinstance(runtime_result, dict):
            if runtime_result.get("succeeded") is False:
                return True
            return any(
                getattr(item, "succeeded", True) is False
                for item in runtime_result.get("device_start_results", ())
            )
        return False

    def _attempt_runtime_stop(self) -> None:
        try:
            self._require_local_runtime_transition(self._require_session())
        except RuntimeError:
            return
        try:
            self._stop_local_session_runtime(self._require_session())
        except Exception as error:
            self._record_failed_command("stop_runtime_cleanup", error)

    def _stop_local_session_runtime(self, session):
        """Execute local Session cleanup for orderly Stop and failure callers."""
        self._require_local_runtime_transition(session)
        self._runtime_cleanup_confirmed = False
        if self._acquisition_node.status()["cleanup_confirmed"] and not self._acquisition_node.status()["is_running"]:
            self._runtime_cleanup_confirmed = True
            return {"participant_cleanup_confirmed": True}
        result = self._acquisition_node.stop_runtime()
        self._runtime_cleanup_confirmed = self._acquisition_node.status()["cleanup_confirmed"]
        return result

    def _end_experiment(
        self, experiment_id: str, event_type: str, details: dict[str, Any] | None = None,
        *, end_time_unconfirmed: bool = False,
    ) -> dict[str, Any]:
        self._require_local_runtime_transition(self._require_session())
        evidence = self._require_session().record_experiment_lifecycle(
            experiment_id, event_type, None if end_time_unconfirmed else self._current_session_time_s(), details,
        )
        self._active_experiment_id = None
        self._active_experiment_runtime_health_mapping = ()
        self._acquisition_node.clear_experiment_runtime_context()
        self._acquisition_node.clear_experiment_runtime_health_mapping()
        self._acquisition_node.finalize_experiment_scientific_outputs(experiment_id)
        return evidence.to_dict()

    def _mark_session_failed(self, reason: str, details: dict[str, Any] | None = None) -> None:
        """Record canonical failure; the invoking runtime owner retains physical cleanup."""
        session = self._require_session()
        normal_stop = self._normal_stop_owns_cleanup(session)
        if normal_stop:
            self._normal_stop_failure_session = session
        if session.current_state == SessionState.RUNNING:
            if self._active_experiment_id is not None:
                try:
                    end_time = None if normal_stop else self._current_session_time_s()
                except Exception:
                    # Missing timing must not suppress mandatory canonical failure.
                    end_time = None
                session.record_experiment_lifecycle(self._active_experiment_id, "experiment_fail",
                    end_time, {"reason": reason, **(details or {}),
                        **({"timing_unconfirmed": True} if end_time is None else {}),
                        **({"cleanup_owner": "normal_stop"} if normal_stop else {})})
                self._active_experiment_id = None
                self._active_experiment_runtime_health_mapping = ()
            session.stop(reason=reason)
        if session.current_state in {SessionState.INITIALIZED, SessionState.STOPPING}:
            session.fail(reason=reason)

    def _session_record_evidence(self) -> dict[str, Any]:
        session = self._require_session()
        return {
            "accepted_session_config": session.configuration,
            "lifecycle_evidence": session.transition_history,
            "readiness_evidence": session.readiness_checks,
            "device_readiness_evidence": session.device_readiness_summary,
            "service_readiness_evidence": session.service_readiness_checks,
            "final_session_status": session.final_status,
            "cleanup_evidence": {
                "cleanup_occurred": session.cleanup_occurred,
                "cleanup_sequence": session.cleanup_sequence,
            },
            "warnings_or_failures": tuple(
                result for result in self._command_results if not result.succeeded
            ),
            "experiment_lifecycle_evidence": session.experiment_lifecycle_evidence,
            "experiment_descriptors": session.experiment_descriptors,
        }

    def _session_ingest_state(self) -> tuple[Any, ...]:
        return (self._ingestor.accepted_runtime_evidence, self._ingestor.runtime_evidence_audit)

    def _write_initial_session_record(self) -> Path:
        session = self._require_session()
        return self._storage_manager.write_initial_session_record(
            session.session_id,
            **self._session_record_evidence(),
        )

    def _current_session_time_s(self) -> float | None:
        if self._synchronization_manager is None:
            return None
        return self._synchronization_manager.current_session_time_s
