"""NATS communication boundary for Phase 10 runtime messages."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager, nullcontext
from hashlib import sha256
from copy import deepcopy
import json
import logging
from collections.abc import Awaitable, Callable, Iterable
from contextvars import ContextVar
from dataclasses import dataclass, replace
from time import get_clock_info, monotonic
from typing import Any
from uuid import uuid4

from nats.aio.client import Client as NATS
from nats.aio.subscription import Subscription
from nats.errors import ConnectionReconnectingError, NoRespondersError
from nats.js.api import AckPolicy, ConsumerConfig, DeliverPolicy, DiscardPolicy, Header, RetentionPolicy, StorageType, StreamConfig
from nats.js.client import JetStreamContext
from nats.js.errors import NotFoundError, KeyWrongLastSequenceError

from lab_sync_acquisition.acquisition_node import AcquisitionNode
from lab_sync_acquisition.communication import (
    COMMAND_RESULT_STATUSES,
    ExternalSessionLaunchRequest,
    ExternalSessionLaunchResult,
    ExternalControllerRequest,
    ExternalControllerResult,
    EXTERNAL_CONTROLLER_OPERATIONS,
    SERVICE_RECOVERY_COMMAND_TYPES,
    GroupCommandOutcome,
    LAB_COMMAND_RESULTS,
    LAB_COMMANDS,
    LAB_EVIDENCE,
    RuntimeCommandMessage,
    RuntimeCommandResultMessage,
    RuntimeEvidenceMessage,
    RuntimeParticipant,
    RuntimeTelemetryMessage,
    build_runtime_subject,
    parse_runtime_subject,
    aggregate_group_command_results,
    build_group_command_messages,
)
from lab_sync_acquisition.ingestor import InMemoryIngestor
from lab_sync_acquisition.controller import Controller, ControllerActionDecision, ControllerCommandResult, _HealthAdmissionClosed
from lab_sync_acquisition.session import ScientificOutputSelection, ExperimentConfiguration
from lab_sync_acquisition.device import DeviceDeclaration
from lab_sync_acquisition.synchronization import SynchronizationManager
from lab_sync_acquisition.experiment_runtime import ActiveExperimentRuntimeContext, ExperimentRuntimeHealthMapping
from lab_sync_acquisition.service_readiness import ServiceReadiness
from lab_sync_acquisition.service_maintenance import service_operation, _deployment_diagnostic
from lab_sync_acquisition.nats_configuration import UNSET, nats_connect_options, report_nats_error
from lab_sync_acquisition.communication import DEPENDENT_MAINTENANCE_COMMANDS
from lab_sync_acquisition.storage import PersistentStorageManager, _to_plain_data


RuntimeResultCallback = Callable[[RuntimeCommandResultMessage], Awaitable[None]]
RuntimeEvidenceCallback = Callable[[RuntimeEvidenceMessage], Awaitable[None]]
ControllerDecisionCallback = Callable[[ControllerActionDecision | dict[str, Any]], Awaitable[Any]]
RuntimeTelemetryCallback = Callable[[RuntimeTelemetryMessage], Awaitable[None]]

from lab_sync_acquisition.controller_authority import (ControllerClaimSnapshot, OccupiedControllerClaim,
    open_controller_claim_store, AUTHORITY_READ_COMMANDS, controller_independent_command, _admitted_commands)

logger = logging.getLogger(__name__)


async def _unsubscribe_session_subscription(subscription) -> None:
    """Finish SDK-local closure and transport teardown before release advances."""
    if not isinstance(subscription, Subscription):
        await subscription.unsubscribe()
        return

    client = subscription._conn
    if not client.is_connected:
        raise RuntimeError("Subscription teardown requires a connected NATS transport")
    responsibility = getattr(subscription, "_session_responsibility", None)
    if responsibility is not None:
        jetstream, stream, consumer = responsibility
        try:
            info = await jetstream.consumer_info(stream, consumer)
        except NotFoundError:
            info = None
        if info is not None and (info.num_pending != 0 or info.num_ack_pending != 0):
            raise RuntimeError("Session consumer still has unresolved deliveries")
    task = asyncio.current_task()
    cancellations = task.cancelling()
    if subscription._closed:
        # nats-py closes/removes local interest before awaiting UNSUB delivery.
        # Repeating this protocol operation is safe; repeating unsubscribe() is not.
        await client._send_unsubscribe(subscription._id)
    else:
        await subscription.unsubscribe()
    await client.flush()
    if not client.is_connected:
        raise RuntimeError("NATS transport disconnected during subscription teardown")
    tasks = [subscription._wait_for_msgs_task]
    if isinstance(subscription, JetStreamContext.PushSubscription):
        state = subscription._sub._jsi
        tasks.extend((state._hbtask, state._fctask))
    tasks = [pending for pending in tasks if pending is not None]
    for pending in tasks:
        pending.cancel()
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
    # Some SDK flush paths suppress cancellation; that is not release confirmation.
    if task.cancelling() > cancellations:
        raise asyncio.CancelledError()
    if responsibility is not None:
        try:
            await jetstream.delete_consumer(stream, consumer)
        except NotFoundError:
            pass


class DurablePublicationError(RuntimeError):
    """Explicit failure to obtain intended JetStream stream acceptance."""

    def __init__(
        self,
        message_class: str,
        message_id: str,
        subject: str,
        intended_stream: str,
        reason: str,
    ) -> None:
        self.message_class = message_class
        self.message_id = message_id
        self.subject = subject
        self.intended_stream = intended_stream
        self.reason = reason
        super().__init__(
            "Durable publication failed: "
            f"message_class={message_class}, message_id={message_id}, "
            f"subject={subject}, intended_stream={intended_stream}, "
            f"reason={reason}"
        )


_core_command_reply = ContextVar("core_command_reply", default=None)
_TRANSIENT_READS = frozenset({
    "browse_scientific_inputs",
    "check_readiness", "get_inventory", "read_controller_admission", "read_operational_instance",
    "list_storage_sessions", "read_storage_session", "read_session_preservation",
    "get_saved_session_collection_status", "confirm_collected_originals", "compile_session_evidence",
    "read_runtime_evidence_acceptance", "read_session_closeout", "read_experiment_expiry",
    "read_session_time", "read_storage_history", "verify_acquisition_receipt",
    "read_application_progression",
})
_INSTANCE_SCOPED_ADMIN = frozenset({"stop", "kill", "cancel", "prepare_stop"}) | SERVICE_RECOVERY_COMMAND_TYPES


class _CoreCommandDelivery:
    """Adapt a transient request to the existing admission and owner dispatch."""

    def __init__(self, message):
        self.data = message.data
        self.subject = message.subject

    async def ack(self):
        pass


class _ResultInterest:
    """One logical result observer, sharing its service's native delivery interest."""

    def __init__(self, boundary, callback):
        self.boundary = boundary
        self.callback = callback
        self.tasks = {}

    async def unsubscribe(self):
        self.boundary._result_interests.discard(self)
        others = tuple(done for task, done in self.tasks.items() if task is not asyncio.current_task())
        if others:
            await asyncio.gather(*(asyncio.shield(task) for task in others))
        if self.boundary.component_type not in {
                "controller", "ingestor", "storage_manager", "acquisition_node", "synchronization_manager"}:
            async with self.boundary._result_subscription_lock:
                if not self.boundary._result_interests and self.boundary._result_subscription is not None:
                    await self.boundary._result_subscription.unsubscribe()
                    self.boundary._result_subscription = None


class _SharedResultDelivery:
    """Only the shared receiver acknowledges after all observers finish safely."""

    def __init__(self, message):
        self.message = message

    def __getattr__(self, name):
        return getattr(self.message, name)

    async def ack(self):
        pass


class NatsCommunicationBoundary:
    """Own NATS connection, serialization, routing, and acknowledgement mechanics."""

    def __init__(
        self,
        component_type: str,
        component_id: str,
        servers: tuple[str, ...] = ("nats://127.0.0.1:4222",),
        *, nats_username=UNSET, nats_password=UNSET,
    ) -> None:
        self.component_type = component_type
        self.component_id = component_id
        self.servers = servers
        self._connect_options = nats_connect_options(servers, nats_username=nats_username, nats_password=nats_password)
        self._authenticated = "user" in self._connect_options or any("@" in server for server in servers)
        self._client: NATS | None = None
        self._jetstream: JetStreamContext | None = None
        self._close_task: asyncio.Task[None] | None = None
        self._dependency_result_observer = None
        self.maintenance_command_handled: Callable[[RuntimeCommandMessage, RuntimeCommandResultMessage], None] | None = None
        self._pending_dependent_deliveries = {}
        self._maintenance_delivery_tasks = {}
        self._framework_evidence_subscriptions = []
        self._participant_command_subscriptions = {}
        self._participant_command_lock = asyncio.Lock()
        self._partial_result_subscriptions: dict[Subscription, NATS] = {}
        self._partial_result_cleanup_task: asyncio.Task | None = None
        self._controller_claim_attempted = False
        self._occupied_controller_claim = None
        self._controller_claim = None
        self._controller_claim_released = False
        self._controller_claim_lock = asyncio.Lock()
        self._controller_authority_configuration = None
        self._controller_registration_lock = asyncio.Lock()
        self._result_interests = set()
        self._result_subscription = None
        self._result_subscription_lock = asyncio.Lock()
        self._core_read_subscription = None

    @property
    def controller_claim_owner(self) -> str | None:
        """Confirmed claim owner, independent of transient transport connectivity."""
        return (self._controller_claim[1] if self._controller_claim is not None
                and not self._controller_claim_released else None)

    async def acquire_controller_claim(self, *, operational_instance_id: str,
                                       account: str, bucket: str, key: str,
                                       timeout_s: float) -> int:
        """Acquire once from verified existing authority storage; uncertainty never admits work."""
        from math import isfinite
        if (self.component_type != "controller" or
                any(not isinstance(v, str) or not v.strip() for v in
                    (operational_instance_id, account, bucket, key)) or
                type(timeout_s) not in {int, float} or not isfinite(timeout_s) or timeout_s <= 0):
            raise ValueError("Explicit Controller instance, authority account/bucket/key and positive timeout required")
        async with self._controller_claim_lock:
            if self._controller_claim_attempted:
                raise RuntimeError("Controller claim acquisition already attempted; ownership cannot be assumed or reacquired")
            if not self.connected or self._jetstream is None:
                raise RuntimeError("Controller authority storage is unavailable")
            self.configure_controller_authority(account=account, bucket=bucket, key=key, timeout_s=timeout_s)
            self._controller_claim_attempted = True
            async with asyncio.timeout(timeout_s):
                kv = await open_controller_claim_store(self, account=account, bucket=bucket,
                                                       key=key, timeout_s=timeout_s)
                self._controller_authority_configuration = (account, bucket, key, timeout_s)
                try:
                    revision = await kv.create(key, operational_instance_id.encode("utf-8"))
                except KeyWrongLastSequenceError:
                    snapshot = await self.inspect_controller_claim(account=account, bucket=bucket, key=key, timeout_s=timeout_s)
                    if snapshot.operational_instance_id == operational_instance_id:
                        raise RuntimeError('Controller acquisition ownership is unconfirmed') from None
                    self._occupied_controller_claim = snapshot
                    raise OccupiedControllerClaim(snapshot) from None
                if type(revision) is not int or revision <= 0:
                    raise RuntimeError("Controller claim acquisition revision is unconfirmed")
                self._controller_claim = (kv, operational_instance_id, key, revision, timeout_s, bucket)
                return revision

    async def _permit_recovered_controller_acquisition(self, snapshot):
        """Reopen only a proven failed occupied-key attempt after caller-confirmed manual recovery."""
        async with self._controller_claim_lock:
            if (self._occupied_controller_claim != snapshot or snapshot is None
                    or not self._controller_claim_attempted or self._controller_claim is not None):
                raise RuntimeError('No definitively refused occupied Controller acquisition')
            self._occupied_controller_claim = None
            self._controller_claim_attempted = False

    async def release_controller_claim(self, *, operational_instance_id: str) -> None:
        """Release this boundary's exact acquired owner/revision; never remove a later claim."""
        async with self._controller_claim_lock:
            retained = self._controller_claim
            maintenance = getattr(self, "_maintenance_owner", None)
            if (retained is None or retained[1] != operational_instance_id
                    or maintenance is None or not maintenance.terminated
                    or maintenance.operational_instance_id != operational_instance_id):
                raise RuntimeError("Claim release requires its owning Controller's irreversible retirement")
            if self._controller_claim_released:
                return
            kv, _, key, revision, timeout_s, bucket = retained
            subject, stream = f"$KV.{bucket}.{key}", f"KV_{bucket}"
            owner = operational_instance_id.encode("utf-8")
            async with asyncio.timeout(timeout_s):
                # Read the first retained record for this key after acquisition.
                # Only an exact conditional deletion proves prior completion;
                # absence or a replacement value is never such proof.
                try:
                    proof = await self._jetstream.get_msg(stream, seq=revision + 1,
                                                         subject=subject, next=True)
                except NotFoundError:
                    proof = None
                if (proof is not None and proof.subject == subject and proof.sequence > revision
                        and proof.data == owner and proof.headers is not None
                        and proof.headers.get("KV-Operation") == "DEL"
                        and proof.headers.get(Header.EXPECTED_LAST_SUBJECT_SEQUENCE) == str(revision)):
                    self._controller_claim_released = True
                    return
                current = await kv.get(key)
                if current.revision != revision or current.value != owner:
                    raise RuntimeError("Controller claim owner/revision no longer matches the acquired authority")
                # Standard KV DEL, with owner evidence retained in the same KV
                # record. The server still enforces the original acquired revision.
                ack = await self._jetstream.publish(subject, owner, timeout=timeout_s, headers={
                    "KV-Operation": "DEL", Header.EXPECTED_LAST_SUBJECT_SEQUENCE: str(revision)})
                if ack.stream != stream or type(ack.seq) is not int or ack.seq <= revision:
                    raise RuntimeError("Controller conditional release acknowledgment is unconfirmed")
            self._controller_claim_released = True

    def configure_controller_authority(self, *, account, bucket, key, timeout_s):
        """Set this service's explicit installation claim scope; missing storage never grants authority."""
        from math import isfinite
        if (any(not isinstance(v, str) or not v.strip() for v in (account, bucket, key))
                or type(timeout_s) not in (int, float) or not isfinite(timeout_s) or timeout_s <= 0):
            raise ValueError("Explicit authority scope and positive timeout are required")
        scope = (account, bucket, key, timeout_s)
        if self._controller_authority_configuration not in (None, scope):
            raise RuntimeError("Cannot replace this boundary's authority configuration")
        self._controller_authority_configuration = scope

    async def inspect_controller_claim(self, *, account, bucket, key, timeout_s):
        """Read the exact occupied claim after verifying authoritative account/storage."""
        async with asyncio.timeout(timeout_s):
            kv = await open_controller_claim_store(self, account=account, bucket=bucket,
                                                   key=key, timeout_s=timeout_s)
            entry = await kv.get(key)
            return ControllerClaimSnapshot(account, bucket, key, entry.value.decode("utf-8"), entry.revision)

    async def clear_controller_claim(self, snapshot, *, administrator_id, authorized,
                                     termination_verified, termination_evidence, timeout_s):
        """Conditionally clear an inspected dead owner's claim on explicit operator attestation.

        Termination evidence must come from independent host/process inspection,
        never from NATS silence, readiness or operational-retirement acknowledgment.
        An exception, including a lost acknowledgment, is an unconfirmed outcome.
        """
        if (not isinstance(snapshot, ControllerClaimSnapshot) or authorized is not True
                or termination_verified is not True
                or any(not isinstance(v, str) or not v.strip() for v in (administrator_id, termination_evidence))):
            raise ValueError("Explicit administrator authorization and independently verified termination are required")
        async with self._controller_claim_lock, asyncio.timeout(timeout_s):
            current = await self.inspect_controller_claim(account=snapshot.account, bucket=snapshot.bucket,
                key=snapshot.key, timeout_s=timeout_s)
            if current != snapshot:
                raise RuntimeError("Inspected Controller claim owner/revision has changed")
            ack = await self._jetstream.publish(f"$KV.{snapshot.bucket}.{snapshot.key}",
                snapshot.operational_instance_id.encode("utf-8"), timeout=timeout_s,
                headers={"KV-Operation": "DEL", Header.EXPECTED_LAST_SUBJECT_SEQUENCE: str(snapshot.revision)})
            if ack.stream != "KV_" + snapshot.bucket or type(ack.seq) is not int or ack.seq <= snapshot.revision:
                raise RuntimeError("Manual claim clearing outcome is unconfirmed")

    def _controller_admission(self):
        owner = getattr(self, "_maintenance_owner", None)
        if owner is None:
            owner = getattr(getattr(self, "_runtime_service", None), "_maintenance", None)
            if owner is not None:
                self._maintenance_owner = owner
        if owner is None:
            raise RuntimeError("Receiving service operational lifetime is unconfirmed")
        return owner.controller_command_admission

    def _check_command_admission(self, command):
        owner = getattr(self, "_maintenance_owner", None)
        if (id(owner), command.command_id, command.controller_instance_id, command.controller_claim_revision) in _admitted_commands.get():
            return
        if controller_independent_command(command):
            return
        self._controller_admission().admit(command)

    async def _receive_authorized_command(self, receive, message):
        command = RuntimeCommandMessage.from_dict(json.loads(message.data.decode("utf-8")))
        if command.target_id != self.component_id:
            await message.ack()
            return None
        execute = False
        try:
            if (command.command_type in _INSTANCE_SCOPED_ADMIN and command.issuer_type != "controller"):
                owner = getattr(self, "_maintenance_owner", None)
                if owner is None or command.receiver_instance_id != owner.operational_instance_id:
                    raise RuntimeError("Administrative command belongs to an invalid operational instance")
            if command.command_type in {"read_controller_admission", "register_controller"}:
                if (command.session_id is not None or not command.command_id or not command.source_id
                        or set(command.payload) != {"request_nonce"}
                        or not isinstance(command.payload["request_nonce"], str) or not command.payload["request_nonce"]):
                    raise ValueError("Controller registration requires exact fresh request correlation")
            if command.command_type == "read_controller_admission":
                owner = self._controller_admission().maintenance
                result = _participant_result(self, command, True, None,
                    {"receiver_instance_id": owner.operational_instance_id,
                     "request_nonce": command.payload.get("request_nonce")})
            elif command.command_type == "register_controller":
                async with self._controller_registration_lock:
                    if self._controller_authority_configuration is None:
                        raise RuntimeError("Service authority storage is not configured")
                    account, bucket, key, window = self._controller_authority_configuration
                    snapshot = await self.inspect_controller_claim(account=account, bucket=bucket, key=key, timeout_s=window)
                    payload = self._controller_admission().register(command, snapshot)
                    result = _participant_result(self, command, True, None,
                        {**payload, "request_nonce": command.payload.get("request_nonce")})
                    owner = self._controller_admission().maintenance
                    with owner._admission_lock:
                        owner._commands[command.command_id] = command.to_dict()
                        owner._results[command.command_id] = result
            else:
                self._check_command_admission(command)
                execute = True
        except Exception as error:
            result = _participant_result(self, command, False, str(error),
                                        {"request_nonce": command.payload.get("request_nonce")})
        if execute:
            # Only admission errors become rejection results. Execution/delivery
            # failures propagate so JetStream retains the original command.
            token = _admitted_commands.set((*_admitted_commands.get(),
                (id(getattr(self, "_maintenance_owner", None)), command.command_id,
                 command.controller_instance_id, command.controller_claim_revision)))
            try:
                # Authority is admission metadata, not a new logical command
                # identity. Existing result/attempt histories retain their contracts.
                return await receive(message)
            finally:
                _admitted_commands.reset(token)
        await self.publish_command_result(result, command.command_type)
        await message.ack()
        return result

    async def register_controller(self, participant, *, result_window_s):
        """Register this Controller with a current receiving operational lifetime."""
        from math import isfinite
        if type(result_window_s) not in (int, float) or not isfinite(result_window_s) or result_window_s <= 0:
            raise ValueError("A positive finite registration result window is required")
        owner = getattr(self, "_maintenance_owner", None)
        if owner is None:
            raise RuntimeError("Controller registration requires its confirmed operational claim")
        task = asyncio.current_task()
        with owner._admission_lock:
            owner._require_controller_dispatch()
            owner._controller_dispatch_tasks[task] = owner._controller_dispatch_tasks.get(task, 0) + 1
        try:
            return await self._register_controller(participant, result_window_s=result_window_s)
        finally:
            with owner._admission_lock:
                count = owner._controller_dispatch_tasks[task] - 1
                if count:
                    owner._controller_dispatch_tasks[task] = count
                else:
                    del owner._controller_dispatch_tasks[task]

    async def _register_controller(self, participant, *, result_window_s):
        """Confirm registration against this receiving service's current operational lifetime."""
        owner = getattr(self, "_maintenance_owner", None)
        if owner is None or not owner.controller_authority_confirmed:
            raise RuntimeError("Controller registration requires its confirmed operational claim")
        requests = NatsControllerCommunication(self)
        async def exchange(operation, receiver=None):
            nonce = uuid4().hex
            subscription = await requests.subscribe_command_results(None, new_only=True,
                participant=participant, command_type=operation,
                result_filter=lambda r: r.payload.get("request_nonce") == nonce)
            try:
                command = RuntimeCommandMessage(uuid4().hex, None, operation, self.component_id,
                    participant.component_id, {"request_nonce": nonce}, issuer_type="controller",
                    controller_instance_id=owner.operational_instance_id,
                    controller_claim_revision=self._controller_claim[3], receiver_instance_id=receiver)
                event = requests._command_result_events.setdefault(command.command_id, asyncio.Event())
                with owner._admission_lock:
                    owner._require_controller_dispatch()
                await self._publish_command_wire(command, participant.component_type)
                deadline = asyncio.get_running_loop().time() + result_window_s
                while True:
                    matches = [r for r in requests.command_results if r.command_id == command.command_id
                               and r.source_id == participant.component_id and r.target_id == self.component_id
                               and r.payload.get("request_nonce") == nonce]
                    if matches:
                        result = matches[-1]
                        if (result.session_id is not None or type(result.success) is not bool
                                or not result.success or result.status != "succeeded"
                                or not isinstance(result.result_id, str) or not result.result_id):
                            raise RuntimeError(result.reason or "Controller registration acknowledgment is inconsistent")
                        return result.payload
                    if asyncio.get_running_loop().time() >= deadline:
                        raise TimeoutError("Controller registration acknowledgment is unconfirmed")
                    event.clear()
                    await asyncio.wait_for(event.wait(), max(0, deadline - asyncio.get_running_loop().time()))
            finally:
                await subscription.unsubscribe()
        async with asyncio.timeout(result_window_s):
            current = await exchange("read_controller_admission")
            receiver = current.get("receiver_instance_id")
            if not isinstance(receiver, str) or not receiver:
                raise RuntimeError("Receiving service identity is unconfirmed")
            accepted = await exchange("register_controller", receiver)
            expected = {"receiver_instance_id": receiver, "controller_instance_id": owner.operational_instance_id,
                        "controller_claim_revision": self._controller_claim[3]}
            if any(accepted.get(k) != v for k, v in expected.items()):
                raise RuntimeError("Controller registration acknowledgment identity mismatch")
            return expected

    @property
    def connected(self) -> bool:
        """Whether the underlying NATS client is connected."""

        return self._client is not None and self._client.is_connected

    def check_ready(self) -> ServiceReadiness:
        """Report NATS availability through the existing service contract."""

        ready = self.connected
        return ServiceReadiness(
            component_id="nats",
            component_type="communication",
            required=True,
            ready=ready,
            reason="connected" if ready else "not_connected",
        )

    async def connect(self) -> None:
        """Preserve startup failure handling, then enable SDK-owned runtime reconnection."""

        if self._client is not None:
            raise RuntimeError("Close the owned NATS client before starting another connection")
        # Own the client before its handshake can open a transport or be cancelled.
        self._client = NATS()
        self._jetstream = None
        failure = None
        try:
            await self._client.connect(**self._connect_options, allow_reconnect=False, error_cb=report_nats_error,
                                       disconnected_cb=self._acquisition_disconnected,
                                       reconnected_cb=self._resume_acquisition_publication)
            # Arm runtime recovery only after the initial handshake. Passing these
            # options into connect() would also change initial failure behavior.
            self._client.options.update(allow_reconnect=True, max_reconnect_attempts=-1)
            self._jetstream = self._client.jetstream()
            self._record_acquisition_connection(True)
        except Exception as error:
            failure = ConnectionError(f"NATS startup connection failed ({type(error).__name__})")
            try:
                await self.close()
            except Exception:
                failure = ConnectionError("NATS startup connection and cleanup unconfirmed")
        except BaseException:
            await self.close()
            raise
        if failure is not None:
            raise failure

    def _record_acquisition_connection(self, connected):
        owner = getattr(self, "_runtime_service", None)
        if isinstance(owner, AcquisitionNode):
            try:
                owner._record_closed_loop_connection(connected)
            except Exception:
                # Scientific persistence failure must not disable SDK reconnection.
                logger.exception("closed_loop_connection_recording_unconfirmed")

    async def _acquisition_disconnected(self):
        self._record_acquisition_connection(False)

    async def _resume_acquisition_publication(self) -> None:
        self._record_acquisition_connection(True)
        notification = getattr(self, "_acquisition_publication_notification", None)
        if notification is not None:
            notification.set()
        restored = getattr(self, "_connection_restored", None)
        if restored is not None:
            await restored()

    async def close(self) -> None:
        """Finish owned cleanup before releasing references or propagating cancellation."""

        client = self._client
        if client is None:
            return
        if self._close_task is None:
            async def finish():
                await self._finish_partial_result_subscriptions()
                for state in tuple(self._framework_evidence_subscriptions):
                    subscription = state["subscription"]
                    if subscription is not None:
                        if subscription._closed:
                            if subscription.pending_msgs:
                                raise RuntimeError("Framework evidence subscription closed with unprocessed messages")
                        else:
                            await asyncio.wait_for(subscription.drain(), client.options["drain_timeout"])
                    if state["pending"]:
                        subjects = sorted({message.subject for message in state["pending"].values()})
                        raise RuntimeError("Framework evidence handling remains unconfirmed: " + ", ".join(subjects))
                    self._framework_evidence_subscriptions.remove(state)
                if self._jetstream is not None:
                    client.options["allow_reconnect"] = False
                deliveries = tuple(self._maintenance_delivery_tasks.values())
                for delivery in deliveries:
                    delivery.cancel()
                if deliveries:
                    await asyncio.gather(*deliveries, return_exceptions=True)
                if self._jetstream is None or client.is_closed or not client.is_connected:
                    await client.close()
                else:
                    try:
                        await client.drain()
                    except ConnectionReconnectingError:
                        # SDK drain rejects reconnect admission; close cancels and
                        # joins that transport work without claiming a drain.
                        await client.close()

            self._close_task = asyncio.create_task(finish())
        task = self._close_task
        cancellation = None
        failure = None
        # nats-py sets is_closed before closing its transport. Join the original
        # operation, including after repeated caller cancellation, rather than
        # starting a second close that would return early on that flag.
        while True:
            try:
                await asyncio.shield(task)
                break
            except asyncio.CancelledError as error:
                if task.cancelled():
                    raise
                cancellation = error
            except Exception as error:
                if not self._authenticated:
                    raise
                failure = ConnectionError(f"NATS cleanup unconfirmed ({type(error).__name__})")
                break
        if failure is not None:
            raise failure
        if self._close_task is task and self._client is client:
            self._client = None
            self._jetstream = None
            self._close_task = None
            self._participant_command_subscriptions.clear()
            self._result_subscription = None
            self._core_read_subscription = None
            self._result_interests.clear()
        if cancellation is not None:
            raise cancellation

    async def flush(self) -> None:
        """Synchronize pending Core NATS protocol operations with the server."""

        await self._require_client().flush()

    async def _subscribe_jetstream(self, subject, callback, **options):
        """Own SDK subscriptions even when construction raises before returning a handle."""
        await self._finish_partial_result_subscriptions()
        jetstream = self._require_jetstream()
        durable, stream = options.get("durable"), options.get("stream")
        if durable is not None and stream is not None:
            try:
                existing = await jetstream.consumer_info(stream, durable)
            except NotFoundError:
                existing = None
            if existing is not None:
                config = existing.config
                if (config.durable_name != durable or config.ack_policy != AckPolicy.EXPLICIT
                        or config.deliver_policy != DeliverPolicy.ALL or config.max_ack_pending != 1
                        or config.mem_storage or config.filter_subject != subject or config.filter_subjects
                        or config.max_deliver not in (None, -1)):
                    raise RuntimeError("Required consumer configuration needs explicit existing-installation transition")
        try:
            return await jetstream.subscribe(subject, cb=callback, manual_ack=True, **options)
        except BaseException:
            # nats-py registers the Core subscription before awaiting SUB/flush.
            # Manual ACK preserves this exact callback identity; never collect
            # another concurrent request's interest or the client's reply inbox.
            if isinstance(jetstream, JetStreamContext):
                client = jetstream._nc
                for subscription in tuple(client._subs.values()):
                    if subscription._cb is callback:
                        self._partial_result_subscriptions[subscription] = client
            try:
                await self._finish_partial_result_subscriptions()
            except BaseException:
                logger.warning("Partial result subscription cleanup was interrupted or failed")
            raise

    async def _subscribe_results(self, callback):
        interest = _ResultInterest(self, callback)
        async with self._result_subscription_lock:
            self._result_interests.add(interest)
            try:
                if self._result_subscription is None:
                    async def receive(message):
                        delivery = _SharedResultDelivery(message)
                        task = asyncio.current_task()
                        for observer in tuple(self._result_interests):
                            if observer not in self._result_interests:
                                continue
                            done = asyncio.get_running_loop().create_future()
                            observer.tasks[task] = done
                            try:
                                await observer.callback(delivery)
                            finally:
                                observer.tasks.pop(task, None)
                                done.set_result(None)
                        await message.ack()
                    durable = "results_" + sha256(
                        f"{self.component_type}:{self.component_id}".encode()).hexdigest()[:24]
                    self._result_subscription = await self._subscribe_jetstream(
                        f"command_results.{self.component_id}.>", receive,
                        stream="LAB_COMMAND_RESULTS", **({"durable": durable} if self.component_type in {
                            "controller", "ingestor", "storage_manager", "acquisition_node", "synchronization_manager"} else {}),
                        config=ConsumerConfig(deliver_policy=DeliverPolicy.ALL,
                            ack_policy=AckPolicy.EXPLICIT, max_ack_pending=1))
            except BaseException:
                self._result_interests.discard(interest)
                raise
        return interest

    async def _subscribe_session_evidence(self, session_id, purpose, subject, callback, *, durable=None):
        if durable is None:
            durable = "evidence_" + sha256(
                f"{self.component_type}:{self.component_id}:{session_id}:{purpose}".encode()).hexdigest()[:32]
        subscription = await self._subscribe_jetstream(subject, callback,
            stream="LAB_EVIDENCE", durable=durable,
            config=ConsumerConfig(deliver_policy=DeliverPolicy.ALL, ack_policy=AckPolicy.EXPLICIT,
                max_ack_pending=1, mem_storage=False,
                metadata={"purpose": purpose, **({"session_id": session_id} if session_id is not None else {})}))
        info = await subscription.consumer_info()
        config = info.config
        if (config.durable_name != durable or config.ack_policy != AckPolicy.EXPLICIT
                or config.deliver_policy != DeliverPolicy.ALL or config.max_ack_pending != 1
                or config.mem_storage or config.filter_subject != subject or config.filter_subjects):
            await subscription.unsubscribe()
            raise RuntimeError("Required evidence consumer configuration is unconfirmed")
        if session_id is not None:
            subscription._session_responsibility = (self._require_jetstream(), "LAB_EVIDENCE", durable)
        return subscription

    async def _retire_delivery_interests(self):
        """Retire owned native interests only after confirmed operational retirement."""
        owner = getattr(self, "_maintenance_owner", None)
        if owner is None or not owner.terminated:
            raise RuntimeError("Delivery interests require confirmed service retirement")
        async with self._participant_command_lock, self._result_subscription_lock:
            if any(state["pending"] for state in self._framework_evidence_subscriptions):
                raise RuntimeError("Framework evidence deliveries remain unresolved")
            subscriptions = list(self._participant_command_subscriptions.values())
            subscriptions.extend(state["subscription"] for state in self._framework_evidence_subscriptions)
            subscriptions.append(self._result_subscription)
            for subscription in subscriptions:
                if subscription is None:
                    continue
                try:
                    info = await subscription.consumer_info()
                except NotFoundError:
                    info = None
                if info is not None and (info.num_pending != 0 or info.num_ack_pending != 0):
                    raise RuntimeError("Service consumer still has unresolved deliveries")
                await _unsubscribe_session_subscription(subscription)
                if info is not None and info.config.durable_name:
                    try:
                        await self._require_jetstream().delete_consumer(subscription._stream, info.name)
                    except NotFoundError:
                        pass
            self._participant_command_subscriptions.clear()
            self._result_subscription = None
            self._result_interests.clear()
            self._framework_evidence_subscriptions.clear()

    async def _finish_partial_result_subscriptions(self):
        """Join partial subscription cleanup; unresolved handles stay owned for explicit retry."""
        if not self._partial_result_subscriptions and self._partial_result_cleanup_task is None:
            return

        async def cleanup():
            errors = []
            processed = set()
            while any(sub not in processed for sub in self._partial_result_subscriptions):
                for subscription, client in tuple(self._partial_result_subscriptions.items()):
                    if subscription in processed:
                        continue
                    processed.add(subscription)
                    try:
                        if not subscription._closed:
                            await subscription.unsubscribe()
                    except BaseException as error:
                        errors.append(error)
                    callback_task = subscription._wait_for_msgs_task
                    if subscription._closed and callback_task is not None:
                        await asyncio.gather(callback_task, return_exceptions=True)
                    if (subscription._closed and subscription._id not in client._subs
                            and (callback_task is None or callback_task.done())):
                        self._partial_result_subscriptions.pop(subscription, None)
            if errors:
                raise errors[0]

        if self._partial_result_cleanup_task is not None and self._partial_result_cleanup_task.done():
            self._partial_result_cleanup_task = None
        if self._partial_result_cleanup_task is None:
            self._partial_result_cleanup_task = asyncio.create_task(cleanup())
        task = self._partial_result_cleanup_task
        cancelled = False
        try:
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    cancelled = True
            task.result()
        finally:
            if task.done() and self._partial_result_cleanup_task is task:
                self._partial_result_cleanup_task = None
        if self._partial_result_subscriptions:
            raise RuntimeError("Partial result subscription cleanup remains unconfirmed")
        if cancelled:
            raise asyncio.CancelledError()

    async def ensure_streams(self) -> None:
        """Create runtime streams; existing-installation conversion is explicit work."""
        jetstream = self._require_jetstream()
        for name, subjects in (
            ("LAB_COMMANDS", ["messages.*.command.*.*.*", "messages.command.*.*.*"]),
            ("LAB_COMMAND_RESULTS", ["command_results.>"]),
            ("LAB_EVIDENCE", ["messages.*.evidence.*.*.*", "messages.evidence.*.*.*"]),
        ):
            try:
                info = await jetstream.stream_info(name)
            except NotFoundError:
                await jetstream.add_stream(config=StreamConfig(
                    name=name, subjects=subjects, storage=StorageType.FILE,
                    retention=RetentionPolicy.INTEREST))
                continue
            if set(info.config.subjects or ()) != set(subjects):
                raise RuntimeError(f"{name} requires explicit existing-installation transition")
            if info.config.storage != StorageType.FILE:
                raise RuntimeError(f"{name} requires persistent storage")
            if info.config.retention != RetentionPolicy.INTEREST:
                raise RuntimeError(f"{name} requires explicit existing-installation transition to InterestPolicy")
            config = info.config
            # InterestPolicy does not override expiry or discard-old limits.
            bounded = any((getattr(config, field, None) or 0) > 0
                          for field in ("max_msgs", "max_bytes"))
            per_subject = (config.max_msgs_per_subject or 0) > 0
            if ((config.max_age or 0) > 0 or getattr(config, "allow_msg_ttl", False)
                    or bounded and config.discard != DiscardPolicy.NEW
                    or per_subject and (config.discard != DiscardPolicy.NEW
                                        or not config.discard_new_per_subject)):
                raise RuntimeError(f"{name} requires explicit existing-installation transition: "
                                   "retention limits can discard unacknowledged messages")

    async def publish_command(
        self,
        message: RuntimeCommandMessage,
        target_component_type: str,
    ) -> None:
        """Publish a durable command and require JetStream acceptance."""
        async with self._authorized_dispatch(message, target_component_type) as admitted:
            await self._publish_command_wire(admitted, target_component_type)

    @asynccontextmanager
    async def _authorized_dispatch(self, message, target_component_type):
        """Share existing registration/dispatch ownership across durable commands and protected reads."""
        service_owned = (self.component_type == "controller" and
            message.command_type in (DEPENDENT_MAINTENANCE_COMMANDS | {"preserve_service_evidence"}))
        if service_owned:
            message = replace(message, issuer_type="controller_service")
        elif self.component_type == "controller" and message.command_type not in AUTHORITY_READ_COMMANDS:
            owner = getattr(self, "_maintenance_owner", None)
            if owner is None or not owner.controller_authority_confirmed:
                raise RuntimeError("Controller command dispatch requires operational authority")
            task = asyncio.current_task()
            with owner._admission_lock:
                owner._require_controller_dispatch()
                owner._controller_dispatch_tasks[task] = owner._controller_dispatch_tasks.get(task, 0) + 1
            try:
                registration = await self.register_controller(RuntimeParticipant(target_component_type, message.target_id),
                                                            result_window_s=self._controller_claim[4])
                with owner._admission_lock:
                    owner._require_controller_dispatch()
                    for name, value in registration.items():
                        retained = getattr(message, name)
                        if retained is not None and retained != value:
                            raise RuntimeError("Command attempt belongs to a previous operational instance")
                    message = replace(message, issuer_type="controller", **registration)
                yield message
            finally:
                with owner._admission_lock:
                    count = owner._controller_dispatch_tasks[task] - 1
                    if count:
                        owner._controller_dispatch_tasks[task] = count
                    else:
                        del owner._controller_dispatch_tasks[task]
            return
        elif message.issuer_type is None:
            message = replace(message, issuer_type=self.component_type)
        if message.command_type in _INSTANCE_SCOPED_ADMIN and message.receiver_instance_id is None:
            raise RuntimeError("Administrative command requires its admitted recipient instance")
        yield message

    async def _publish_command_wire(self, message, target_component_type):
        self._validate_source_id(message.source_id)
        subject = build_runtime_subject(
            message.session_id,
            "command",
            target_component_type,
            message.target_id,
            message.command_type,
        )
        await self._publish_durable(
            subject,
            message.to_dict(),
            "LAB_COMMANDS",
            "command",
            message.command_id,
        )
        logger.info(
            "command_published command_id=%s subject=%s",
            message.command_id,
            subject,
        )

    async def publish_command_result(
        self,
        message: RuntimeCommandResultMessage,
        message_type: str,
    ) -> None:
        """Publish a durable command result and require stream acceptance."""

        self._validate_source_id(message.source_id)
        reply = _core_command_reply.get()
        if reply is not None:
            if reply[0] != id(self):
                raise RuntimeError("Transient result owner mismatch")
            await self._require_client().publish(reply[1], self._encode(message.to_dict()))
            return
        subject = build_runtime_subject(
            message.session_id,
            "command_result",
            self.component_type,
            self.component_id,
            message_type,
            recipient_id=message.target_id,
        )
        await self._publish_durable(
            subject,
            message.to_dict(),
            "LAB_COMMAND_RESULTS",
            "command_result",
            message.result_id,
        )
        if message_type in {"read_operational_instance", "register_operational_dependent", "check_readiness"}:
            _deployment_diagnostic("response.published", operation=message_type,
                command_id=message.command_id, source=message.source_id, target=message.target_id,
                outcome="succeeded" if message.success else "failed")

    async def _request_read(self, command, participant, timeout_s):
        self._validate_source_id(command.source_id)
        build_runtime_subject(command.session_id, "command", participant.component_type,
                              participant.component_id, command.command_type)
        subject = f"runtime_read.{participant.component_type}.{participant.component_id}.{command.command_type}"
        try:
            dispatch = (nullcontext(command) if command.command_type in AUTHORITY_READ_COMMANDS
                        else self._authorized_dispatch(command, participant.component_type))
            async with dispatch as admitted:
                reply = await self._require_client().request(subject, self._encode(admitted.to_dict()), timeout=timeout_s)
        except (TimeoutError, NoRespondersError):
            return None
        try:
            return RuntimeCommandResultMessage.from_dict(json.loads(reply.data))
        except (ValueError, TypeError, KeyError):
            return None

    async def publish_evidence(self, message: RuntimeEvidenceMessage) -> None:
        """Publish durable evidence once through the evidence stream."""

        self._validate_source_id(message.source_id)
        subject = build_runtime_subject(
            message.session_id,
            "evidence",
            self.component_type,
            self.component_id,
            message.evidence_type,
        )
        await self._publish_durable(
            subject,
            message.to_dict(),
            "LAB_EVIDENCE",
            "evidence",
            message.evidence_id,
        )

    async def publish_telemetry(self, message: RuntimeTelemetryMessage) -> None:
        """Publish transient telemetry through Core NATS only."""

        self._validate_source_id(message.source_id)
        client = self._require_client()
        subject = build_runtime_subject(
            message.session_id,
            "telemetry",
            self.component_type,
            self.component_id,
            message.telemetry_type,
        )
        await client.publish(subject, self._encode(message.to_dict()))

    async def subscribe_readiness_announcements(
        self, participant: RuntimeParticipant, callback: RuntimeEvidenceCallback,
    ) -> Subscription:
        """Consume only newly published dependency announcements, never historical readiness."""
        subject = build_runtime_subject(None, "evidence", participant.component_type,
                                        participant.component_id, "service_readiness")

        async def receive(message):
            evidence = RuntimeEvidenceMessage.from_dict(json.loads(message.data.decode("utf-8")))
            await callback(evidence)

        subscription = await self._require_client().subscribe(subject, cb=receive)
        await self.flush()
        return subscription

    async def subscribe_telemetry(
        self,
        subject: str,
        callback: RuntimeTelemetryCallback,
    ) -> Subscription:
        """Subscribe to transient telemetry without JetStream persistence."""

        async def receive(message: Any) -> None:
            telemetry = RuntimeTelemetryMessage.from_dict(
                json.loads(message.data.decode("utf-8"))
            )
            await callback(telemetry)

        return await self._require_client().subscribe(subject, cb=receive)

    async def _publish_durable(
        self,
        subject: str,
        data: dict[str, Any],
        stream: str,
        message_class: str,
        message_id: str,
    ) -> None:
        try:
            acknowledgement = await self._require_jetstream().publish(
                subject,
                self._encode(data),
                stream=stream,
            )
        except Exception as error:
            raise DurablePublicationError(
                message_class=message_class,
                message_id=message_id,
                subject=subject,
                intended_stream=stream,
                reason=str(error),
            ) from error
        if acknowledgement.stream != stream:
            raise DurablePublicationError(
                message_class=message_class,
                message_id=message_id,
                subject=subject,
                intended_stream=stream,
                reason=(
                    "JetStream acknowledged unexpected stream "
                    f"{acknowledgement.stream}"
                ),
            )

    def _require_client(self) -> NATS:
        if self._client is None or not self._client.is_connected:
            raise RuntimeError("NATS communication boundary is not connected")
        return self._client

    def _require_jetstream(self) -> JetStreamContext:
        self._require_client()
        if self._jetstream is None:
            raise RuntimeError("JetStream context is unavailable")
        return self._jetstream

    @staticmethod
    def _encode(data: dict[str, Any]) -> bytes:
        return json.dumps(data, separators=(",", ":")).encode("utf-8")

    def _validate_source_id(self, source_id: str) -> None:
        if source_id != self.component_id:
            raise ValueError(
                "Runtime message source_id does not match communication boundary"
            )


@dataclass
class _RuntimeStopAttempt:
    """Communication-owned observations for one admitted, completely identified Stop."""

    command: RuntimeCommandMessage
    resolution: str | None = None
    observed: RuntimeCommandResultMessage | None = None
    confirmation: RuntimeCommandResultMessage | None = None
    invalid: bool = False

    def invalidate(self):
        self.invalid = True
        self.observed = None
        self.confirmation = None


def _external_operation_result(request, status, outcome=None, error=None):
    """Keep legacy launch and bounded Session-operation wire formats distinct."""
    if isinstance(request, ExternalSessionLaunchRequest):
        return ExternalSessionLaunchResult(request.controller_id, request.client_id,
            request.request_id, status, outcome, error)
    return ExternalControllerResult(request.controller_id, request.client_id, request.request_id,
        request.operation, request.session_id, status, outcome, error)


class NatsExternalSessionLaunchClient:
    """Request explicit Controller operations without owning or replaying execution."""

    def __init__(self, boundary: NatsCommunicationBoundary):
        self._boundary = boundary

    async def request_launch(self, request: ExternalSessionLaunchRequest, *, timeout_s: float) -> ExternalSessionLaunchResult:
        """Submit the caller's stable request; timeout leaves the outcome uncertain."""
        request = ExternalSessionLaunchRequest.from_dict(request.to_dict())
        return await self._request(request, "launch_session", ExternalSessionLaunchResult, timeout_s)

    async def request_operation(self, request: ExternalControllerRequest, *, timeout_s: float) -> ExternalControllerResult:
        """Submit one fixed Session/Experiment operation, never arbitrary RPC."""
        request = ExternalControllerRequest.from_dict(request.to_dict())
        return await self._request(request, request.operation, ExternalControllerResult, timeout_s)

    async def _request(self, request, operation, result_type, timeout_s):
        from math import isfinite
        if request.client_id != self._boundary.component_id:
            raise ValueError("External client identity must match its communication boundary")
        if type(timeout_s) not in {int, float} or not isfinite(timeout_s) or timeout_s <= 0:
            raise ValueError("A positive finite response timeout is required")
        subject = f"controller_external.{request.controller_id}.{request.client_id}.{operation}"
        try:
            message = await self._boundary._require_client().request(
                subject, self._boundary._encode(request.to_dict()), timeout=timeout_s)
            result = result_type.from_dict(json.loads(message.data.decode("utf-8")))
            if (result.controller_id, result.client_id, result.request_id) != (
                    request.controller_id, request.client_id, request.request_id):
                raise ValueError("External Controller response identity mismatch")
            if isinstance(request, ExternalControllerRequest) and (result.operation, result.session_id) != (
                    request.operation, request.session_id):
                raise ValueError("External operation or Session response identity mismatch")
            return result
        except asyncio.CancelledError:
            raise
        except Exception as error:
            return _external_operation_result(request, "uncertain", error=str(error))


class NatsExternalSessionLaunchReceiver:
    """Service-owned bounded lifecycle dispatch and lifetime-only request outcomes.

    Broker permissions must restrict this subject to the designated client.
    A client_id is routing data, never an authentication mechanism.
    """

    def __init__(self, boundary: NatsCommunicationBoundary, controller: Controller, *,
                 communication: NatsControllerCommunication, maintenance,
                 client_id: str, participants: Iterable[RuntimeParticipant], result_window_s: float,
                 browser_control_required: bool = False):
        from math import isfinite
        build_runtime_subject(None, "command", "client", client_id, "launch")
        if boundary.component_type != "controller" or controller._component_id != boundary.component_id:
            raise ValueError("External receiver must use its existing Controller identity")
        if maintenance.service is not controller or maintenance.participant != RuntimeParticipant("controller", boundary.component_id):
            raise ValueError("External receiver requires its Controller's existing maintenance interface")
        if type(result_window_s) not in {int, float} or not isfinite(result_window_s) or result_window_s <= 0:
            raise ValueError("A positive finite participant result window is required")
        self._boundary = boundary
        self._controller = controller
        self._communication = communication
        self._maintenance = maintenance
        self._client_id = client_id
        self._participants = tuple(participants)
        self._window = result_window_s
        self._requests = {}
        self._subscriptions = []
        self._closed = False
        self._change_tasks = set()
        self._change_observer = self._notify_change
        if type(browser_control_required) is not bool:
            raise ValueError("Browser control requirement must be explicit boolean")
        self._browser_control_required = browser_control_required

    async def start(self) -> None:
        """Own exact supported subscriptions, disjoint from runtime/maintenance."""
        if self._closed or self._subscriptions:
            raise RuntimeError("External Controller receiver cannot be started twice")
        self._controller._gui_change_observer = self._change_observer
        for operation in ("launch_session", *EXTERNAL_CONTROLLER_OPERATIONS):
            subject = f"controller_external.{self._boundary.component_id}.{self._client_id}.{operation}"
            async def receive(message, operation=operation):
                await self._receive(message, operation)
            setup = asyncio.create_task(self._boundary._require_client().subscribe(subject, cb=receive))
            try:
                self._subscriptions.append(await asyncio.shield(setup))
            except asyncio.CancelledError:
                self._subscriptions.append(await NatsControllerCommunication._join_runtime_request_step(setup, propagate_cancellation=False))
                raise
        await self._boundary.flush()

    def _notify_change(self, kind, request=None):
        """Publish a bounded invalidation, never a duplicate authoritative snapshot."""
        if self._closed:
            return
        notice = {"controller_id": self._boundary.component_id,
            "instance_id": self._maintenance.operational_instance_id,
            "session_id": self._controller.get_status()["session_id"], "kind": kind,
            "generation": getattr(self._controller, "_browser_generation", 0),
            "holder": getattr(self._controller, "_browser_holder", None)}
        if request is not None:
            notice.update(request_id=request.request_id, operation=("launch_session" if isinstance(request, ExternalSessionLaunchRequest) else request.operation))
        async def publish():
            try:
                await self._boundary._require_client().publish(
                    f"controller_updates.{self._boundary.component_id}.{self._client_id}",
                    self._boundary._encode(notice))
            except Exception as error:
                logger.warning("Controller change notification unconfirmed (%s)", type(error).__name__)
        task = asyncio.create_task(publish())
        self._change_tasks.add(task)
        task.add_done_callback(self._change_tasks.discard)

    async def _receive(self, message, operation):
        try:
            if self._closed:
                raise RuntimeError("External launch admission is closed")
            model = ExternalSessionLaunchRequest if operation == "launch_session" else ExternalControllerRequest
            request = model.from_dict(json.loads(message.data.decode("utf-8")))
            if isinstance(request, ExternalControllerRequest) and request.operation != operation:
                raise ValueError("External request operation does not match routing")
            if (request.controller_id != self._boundary.component_id
                    or request.client_id != self._client_id):
                raise ValueError("External launch target/client identity mismatch")
            if not message.reply or not message.reply.startswith("_INBOX."):
                raise ValueError("External launch requires a NATS request inbox")
            parameters = json.dumps({"operation": operation, "request": request.to_dict()},
                sort_keys=True, separators=(",", ":"), allow_nan=False)
            if operation == "submit_application_progression":
                retained = request.to_dict()
                retained["parameters"] = {"fingerprint": sha256(parameters.encode("utf-8")).hexdigest()}
                parameters = json.dumps({"operation": operation, "request": retained}, sort_keys=True)
            if self._browser_control_required and request.browser_context is None:
                raise ValueError("This external client requires browser connection context")
            record = self._requests.get(request.request_id)
            if operation in {"browse_scientific_inputs", "read_application_progression", "estimate_experiment_storage", "read_controller_state", "read_operation_outcome", "get_node_inventory", "read_service_status", "read_synchronization_status", "list_artifact_destinations"}:
                if record is not None:
                    raise ValueError("Read request identity conflicts with a retained operation")
                if request.browser_context is not None:
                    self._controller.browser_control(request.client_id, request.browser_context, operation,
                        instance_id=self._maintenance.operational_instance_id)
                # Live snapshots/queries do not accumulate cached historical snapshots.
                record = [parameters, None, None]
                await self._execute(request, record)
            elif record is not None:
                if record[0] != parameters:
                    raise ValueError("Conflicting parameters for an existing logical request")
            else:
                if request.browser_context is not None:
                    self._controller.browser_control(request.client_id, request.browser_context, operation,
                        instance_id=self._maintenance.operational_instance_id)
                # No suspension between lookup, registration and task ownership.
                record = [parameters, None, None]
                self._requests[request.request_id] = record
                record[1] = asyncio.create_task(self._execute(request, record))
            result = record[2] or _external_operation_result(request, "pending")
        except (ValueError, TypeError, KeyError, AttributeError, RuntimeError, PermissionError) as error:
            # Malformed IDs cannot safely be reflected into a correlated result.
            try:
                data = json.loads(message.data.decode("utf-8"))
                if operation == "launch_session":
                    result = ExternalSessionLaunchResult(self._boundary.component_id, self._client_id,
                        data["request_id"], "rejected", error=str(error))
                else:
                    result = ExternalControllerResult(self._boundary.component_id, self._client_id,
                        data["request_id"], operation, data["session_id"], "rejected", error=str(error))
            except (ValueError, TypeError, KeyError, AttributeError):
                return
        if message.reply and message.reply.startswith("_INBOX."):
            await self._boundary._require_client().publish(message.reply, self._boundary._encode(result.to_dict()))

    async def _execute(self, request, record):
        try:
            new_work = isinstance(request, ExternalSessionLaunchRequest) or request.operation in {
                "update_device_configuration",
                "start_launched_session", "start_launched_experiment", "delete_original_artifacts",
                "collect_saved_session_artifacts_remote"}
            # Retirement must not count its own issuer as unfinished Controller work.
            retirement = isinstance(request, ExternalControllerRequest) and request.operation in {
                "stop_service", "kill_service", "cancel_service", "shutdown_framework"}
            outcome = await (self._dispatch(request) if retirement else
                            self._execute_new_work(request) if new_work else self._execute_existing_work(request))
            if isinstance(outcome.details, dict) and outcome.details.get("outcome") == "unconfirmed":
                result = _external_operation_result(request, "uncertain", error=outcome.error)
            else:
                result = _external_operation_result(request, "succeeded" if outcome.succeeded else "failed",
                    _to_plain_data(outcome.to_dict()), outcome.error)
        except asyncio.CancelledError:
            result = _external_operation_result(request, "failed",
                error="Service execution interrupted; cleanup may remain outstanding")
        except Exception as error:
            result = _external_operation_result(request, "rejected", error=str(error))
        record[2] = result
        operation = "launch_session" if isinstance(request, ExternalSessionLaunchRequest) else request.operation
        if operation in {"launch_session", "start_launched_session", "start_launched_experiment",
                "stop_launched_experiment", "normal_stop_session", "kill_session", "release_session",
                "take_browser_control", "view_only", "submit_application_progression", "update_device_configuration",
                "register_artifact_destination", "update_artifact_destination", "collect_saved_session_artifacts_remote",
                "delete_original_artifacts", "stop_service", "kill_service", "cancel_service", "shutdown_framework",
                *SERVICE_RECOVERY_COMMAND_TYPES}:
            self._notify_change("operation", request)

    @service_operation(new_work=True)
    async def _execute_new_work(self, request):
        return await self._dispatch(request)

    @service_operation()
    async def _execute_existing_work(self, request):
        return await self._dispatch(request)

    async def _dispatch(self, request):
        if isinstance(request, ExternalControllerRequest):
            instance = self._maintenance.operational_instance_id
            if request.operation in {"read_controller_state", "take_browser_control", "view_only"}:
                control = (self._controller.browser_control(request.client_id, request.browser_context,
                    "read_controller_state", instance_id=instance) if request.browser_context else None)
                state = self._controller.read_controller_state(instance_id=instance, control=control,
                    known_session_id=request.parameters.get("known_session_id") if request.operation == "read_controller_state" else None)
                state.details["browser_control_required"] = self._browser_control_required
                state.details["configured_nodes"] = [p.component_id for p in self._participants
                                                     if p.component_type == "acquisition_node"]
                state.details["configured_services"] = [p.to_dict() for p in
                    dict.fromkeys((*self._participants, self._maintenance.participant))]
                state.details["pending_operations"] = []
                for retained, _, result in self._requests.values():
                    if result is None:
                        pending = json.loads(retained)
                        state.details["pending_operations"].append({"operation": pending["operation"],
                            "request_id": pending["request"]["request_id"],
                            "session_id": pending["request"].get("session_id")})
                return ControllerCommandResult(request.operation, True, state.details)
            if request.operation == "read_operation_outcome":
                target = self._requests.get(request.parameters["target_request_id"])
                same = request.parameters["instance_id"] == instance
                if same and target and target[2] and target[2].status == "uncertain":
                    await self._reconcile_collection_outcome(target)
                result = target[2].to_dict() if same and target and target[2] else None
                return ControllerCommandResult(request.operation, True, {"instance_id": instance,
                    "status": "unknown" if not same or target is None else result["status"] if result else "pending",
                    "result": result})
            if request.operation == 'register_native_artifact':
                return await self._controller.register_native_artifact(**request.parameters,
                    expected_session_id=request.session_id)
            if request.operation == 'browse_scientific_inputs':
                result = await self._controller.browse_scientific_inputs(**request.parameters,
                    expected_session_id=request.session_id)
                if request.browser_context is not None:
                    self._controller.browser_control(request.client_id, request.browser_context, request.operation,
                        instance_id=self._maintenance.operational_instance_id)
                return result
            if request.operation == "get_node_inventory":
                matches = [p for p in self._participants if p.component_type == "acquisition_node"
                           and p.component_id == request.parameters["node_id"]]
                if len(matches) != 1:
                    raise ValueError("Inventory requires a configured AcquisitionNode")
                result = await self._controller.get_node_inventory(matches[0], communication=self._communication,
                    result_window_s=self._window)
                return ControllerCommandResult(request.operation, True, result)
            if request.operation == 'update_device_configuration':
                matches = [p for p in self._participants if p.component_type == 'acquisition_node'
                           and p.component_id == request.parameters['node_id']]
                if len(matches) != 1:
                    raise ValueError('Configuration update requires a configured AcquisitionNode')
                return await self._controller.update_device_configuration(matches[0],
                    **{k: v for k, v in request.parameters.items() if k != 'node_id'},
                    communication=self._communication, result_window_s=self._window)
            if request.operation in ({"read_service_status", "stop_service", "kill_service", "cancel_service"} | SERVICE_RECOVERY_COMMAND_TYPES):
                participant = RuntimeParticipant.from_dict(request.parameters["participant"])
                if participant not in (*self._participants, self._maintenance.participant):
                    raise ValueError("Service operation requires an exact configured participant")
                p = request.parameters
                if request.operation == "read_service_status":
                    reason = "Current readiness is unconfirmed"
                    if participant == self._maintenance.participant:
                        payload = self._maintenance._readiness_payload()
                    else:
                        result = await self._communication.request_runtime_command(
                            participant, "check_readiness", None, {}, self._window)
                        payload = result.payload if result and result.success else {}
                        if result is not None and not result.success and result.reason:
                            reason = result.reason
                    report = NatsServiceMaintenanceCommunication._readiness_report(participant,
                        payload.get("service_readiness"))
                    node = payload.get("acquisition_node_readiness")
                    if participant.component_type == "acquisition_node" and isinstance(node, dict):
                        if node.get("node_id") == participant.component_id and type(node.get("ready")) is bool:
                            report = ServiceReadiness(participant.component_id, participant.component_type,
                                True, node["ready"], "ready" if node["ready"] else "node_prerequisites_unready")
                    return ControllerCommandResult(request.operation, True, {
                        "participant": participant.to_dict(), "current": report is not None,
                        "report": report.to_dict() if report else None, "details": deepcopy(payload),
                        "reason": None if report else reason})
                recovery = request.operation in SERVICE_RECOVERY_COMMAND_TYPES
                operation = request.operation if recovery else request.operation.removesuffix("_service")
                if recovery:
                    payload = {"authorization_evidence_id": p["authorization_evidence_id"],
                        "administrator_id": p["administrator_id"], "obligation": deepcopy(p["obligation"])}
                    try:
                        result = await self._communication.request_runtime_command(participant, operation, None,
                            payload, self._window, command_id=p["recovery_command_id"])
                    except (ValueError, RuntimeError, OSError, TimeoutError):
                        result = None
                    valid = result is not None and result.payload.get("command_id") == p["recovery_command_id"]
                    valid = (valid and result.payload.get("target") == participant.to_dict()
                        and result.payload.get("operation") == operation
                        and result.payload.get("authorization_evidence_id") == p["authorization_evidence_id"]
                        and result.payload.get("obligation") == p["obligation"])
                    if not valid:
                        return ControllerCommandResult(operation, False, {"outcome": "unconfirmed"},
                            "Recovery outcome is unconfirmed; no automatic retry")
                    return ControllerCommandResult(operation, result.success, deepcopy(result.payload), result.reason)
                attempt_id = request.request_id if operation == "stop" else p["stop_attempt_id"]
                payload = {"administrator_id": p["administrator_id"], "stop_attempt_id": attempt_id}
                if operation == "kill":
                    payload["authorized"] = True
                try:
                    result = await self._communication.request_runtime_command(participant, operation, None,
                        payload, self._window, command_id=request.request_id)
                except (ValueError, RuntimeError, OSError, TimeoutError):
                    result = None
                if result is None:
                    return ControllerCommandResult(request.operation, False,
                        {"participant": participant.to_dict(), "stop_attempt_id": attempt_id,
                         "outcome": "unconfirmed"}, "Service maintenance outcome is unconfirmed; do not replay")
                attempt = result.payload.get("attempt")
                valid = (isinstance(attempt, dict) and attempt.get("stop_attempt_id") == attempt_id
                    and attempt.get("target") == participant.to_dict()
                    and all(isinstance(attempt.get(k, []), list) for k in ("blockers", "failures", "remaining_obligations")))
                if not valid or (result.success and (result.payload.get("outcome") != "completed"
                        or result.payload.get("termination_confirmed") is not True)):
                    return ControllerCommandResult(request.operation, False,
                        {"participant": participant.to_dict(), "stop_attempt_id": attempt_id,
                         "outcome": "unconfirmed"}, "Invalid owner maintenance confirmation")
                return ControllerCommandResult(request.operation, result.success,
                    deepcopy(result.payload), result.reason)
            if request.operation == "shutdown_framework":
                return await self._controller.shutdown_framework(
                    tuple(dict.fromkeys((*self._participants, self._maintenance.participant))),
                    communication=self._communication, stop_attempt_id=request.request_id,
                    administrator_id=request.parameters["administrator_id"], result_window_s=self._window)
            if request.operation == "estimate_experiment_storage":
                return await self._controller.estimate_experiment_storage(
                    communication=self._communication, participants=self._participants,
                    storage_participant=self._storage_participant(), result_window_s=self._window,
                    expected_session_id=request.session_id, **deepcopy(request.parameters))
            if request.operation in {"list_artifact_destinations", "register_artifact_destination", "update_artifact_destination"}:
                return await getattr(self._controller, request.operation)(
                    communication=self._communication, storage_participant=self._storage_participant(),
                    result_window_s=self._window, **deepcopy(request.parameters))
            # Trust-boundary check; Controller also rechecks after lifecycle lock waits.
            if (request.operation not in {"collect_saved_session_artifacts_remote", "read_storage_sessions",
                                          "read_storage_session", "delete_original_artifacts"}
                    and self._controller.get_status()["session_id"] != request.session_id):
                raise ValueError("External operation does not target the current Controller Session")
            p = request.parameters
            expected = {"expected_session_id": request.session_id}
            if request.operation == "read_synchronization_status":
                self._controller._require_session(**expected)
                targets = [p for p in self._participants if p.component_type == "synchronization_manager"]
                if len(targets) != 1:
                    raise ValueError("Timing readback requires one configured SynchronizationManager")
                result = await self._communication.request_runtime_command(targets[0], "read_session_time",
                    request.session_id, {}, self._window)
                self._controller._require_session(**expected)
                payload = result.payload if result and result.success else None
                if payload is not None and (payload.get("session_id") != request.session_id
                        or payload.get("source_id") != targets[0].component_id
                        or not isinstance(payload.get("qualities"), list)):
                    payload = None
                return ControllerCommandResult(request.operation, True,
                    {"session_id": request.session_id, "current": payload is not None,
                     "timing": deepcopy(payload), "reason": None if payload else "Session timing evidence is unavailable"})
            if request.operation in {"read_storage_sessions", "read_storage_session", "delete_original_artifacts"}:
                arguments = {"communication": self._communication, "storage_participant": self._storage_participant(),
                             "result_window_s": self._window, **deepcopy(p)}
                if request.operation == "read_storage_sessions":
                    return await self._controller.read_storage_sessions(**arguments)
                return await getattr(self._controller, request.operation)(request.session_id,
                    participants=self._participants, **arguments)
            if request.operation == "read_session_configuration":
                return self._controller.read_session_configuration(**expected)
            if request.operation in {"submit_application_progression", "read_application_progression"}:
                return await getattr(self._controller, request.operation)(**deepcopy(p), **expected)
            if request.operation == "start_launched_session":
                return await self._controller.start_launched_session(**expected)
            if request.operation == "start_launched_experiment":
                mappings = p.get("runtime_health_mapping")
                if mappings is not None:
                    mappings = {node: tuple(ExperimentRuntimeHealthMapping.from_dict(m) for m in values)
                                for node, values in mappings.items()}
                return await self._controller.start_launched_experiment(p["experiment_id"],
                    scientific_outputs=tuple(ScientificOutputSelection.from_dict(o) for o in p["scientific_outputs"]),
                    configuration=ExperimentConfiguration.from_dict(p["configuration"]),
                    details=deepcopy(p.get("details")), runtime_health_mapping=mappings,
                    storage_participant=self._storage_participant(), **expected)
            if request.operation == "stop_launched_experiment":
                return await self._controller.stop_launched_experiment(p["experiment_id"],
                    details=deepcopy(p.get("details")), **expected)
            if request.operation == "reconcile_launched_experiment_expiry":
                confirmed = await self._controller.reconcile_launched_experiment_expiry(p["experiment_id"], **expected)
                return ControllerCommandResult(request.operation, confirmed,
                    {"session_id": request.session_id, "experiment_id": p["experiment_id"], "expiry_confirmed": confirmed},
                    None if confirmed else "Experiment expiry remains unconfirmed")
            if request.operation == "normal_stop_session":
                return await self._controller.normal_stop_session(communication=self._communication,
                    storage_participant=self._storage_participant(), result_window_s=self._window,
                    reason=p.get("reason"), **expected)
            if request.operation == "kill_session":
                return await self._controller.kill_session(communication=self._communication,
                    storage_participant=self._storage_participant(), result_window_s=self._window,
                    operator_authorized=p["operator_authorized"], reason=p.get("reason"), **expected)
            if request.operation == "collect_saved_session_artifacts_remote":
                return await self._controller.collect_saved_session_artifacts_remote(request.session_id,
                    evidence_id=p["evidence_id"], communication=self._communication,
                    storage_participant=self._storage_participant(), result_window_s=self._window,
                    experimenter_name=p["experimenter_name"], administrator_mode=p["administrator_mode"],
                    deletion=deepcopy(p.get("deletion")), participants=self._participants)
            if request.operation == "release_session":
                return await self._controller.release_session(communication=self._communication,
                    result_window_s=self._window, **expected)
            raise ValueError("Unsupported external Controller operation")
        known = {p.component_id for p in self._participants if p.component_type == "acquisition_node"}
        if not set(request.selections) <= known:
            raise ValueError("Launch selects an unregistered AcquisitionNode")
        return await self._controller.launch_session(
            {node: tuple(DeviceDeclaration.from_dict(d) for d in devices)
             for node, devices in request.selections.items()},
            communication=self._communication, participants=self._participants,
            config_parameters=deepcopy(request.config_parameters), result_window_s=self._window,
            scientific_outputs=tuple(ScientificOutputSelection.from_dict(d) for d in request.scientific_outputs))

    def _storage_participant(self):
        matches = [p for p in self._participants if p.component_type == "storage_manager"]
        if len(matches) != 1:
            raise ValueError("External operation requires one configured StorageManager")
        return matches[0]

    async def _reconcile_collection_outcome(self, record):
        """Resolve an uncertain collection from its exact archived owner outcome, without execution."""
        original = json.loads(record[0])
        if original["operation"] != "collect_saved_session_artifacts_remote":
            return
        request = ExternalControllerRequest.from_dict(original["request"])
        parameters = request.parameters
        try:
            data = await self._controller._read_storage_session_owner(request.session_id,
                self._communication, self._storage_participant(), self._window,
                parameters["experimenter_name"], parameters["administrator_mode"])
            if data.get("archival_confirmed") is not True or data.get("collection_progress", {}).get("outcome_archived") is not True:
                return
            evidence = next((item for item in data["collection_history"]
                if item["evidence_id"] == parameters["evidence_id"]
                and item["session_id"] == request.session_id
                and item["source_id"] == self._storage_participant().component_id), None)
            if evidence is None:
                return
            succeeded = all(item.get("collection_status") == "success" and item.get("verification_status") == "verified"
                            for item in evidence["payload"]["artifact_results"])
            details = {"session_id": request.session_id, "collection_outcome": {
                "session_id": request.session_id, "collection_evidence": evidence,
                "collection_succeeded": succeeded, "archival_confirmed": True, "outcome_durable": True}}
            # Collection proof never authorizes a new destructive continuation.
            unresolved_deletion = parameters.get("deletion") is not None
            status = "uncertain" if unresolved_deletion else "succeeded" if succeeded else "failed"
            error = ("Collection outcome recovered; requested original deletion remains unconfirmed"
                     if unresolved_deletion else None if succeeded else "Archived collection or verification failed")
            outcome = ControllerCommandResult(request.operation, succeeded and not unresolved_deletion, details, error)
            record[2] = _external_operation_result(request, status, _to_plain_data(outcome.to_dict()), error)
        except (RuntimeError, ValueError, TypeError, KeyError):
            return

    async def close(self, *, retiring_command_id=None) -> None:
        """Close admission and join owned work; client teardown never calls this."""
        self._closed = True
        if self._controller._gui_change_observer is self._change_observer:
            self._controller._gui_change_observer = None
        if self._change_tasks:
            await asyncio.gather(*tuple(self._change_tasks), return_exceptions=True)
        for subscription in tuple(self._subscriptions):
            await _unsubscribe_session_subscription(subscription)
            self._subscriptions.remove(subscription)
        attempt = self._maintenance._attempt
        retirement = (retiring_command_id is not None and attempt is not None
            and any(command["command_id"] == retiring_command_id and command["command_type"] in {"stop", "kill", "prepare_stop"}
                    for command in attempt["commands"]))
        for request_id, (parameters, task, _) in self._requests.items():
            # The retiring command cannot wait for itself through an owner callback.
            request = json.loads(parameters)
            self_retirement = (retirement and request_id == retiring_command_id
                and request["operation"] in {"stop_service", "kill_service"}
                and request["request"]["parameters"]["participant"] == self._maintenance.participant.to_dict())
            coordinated_retirement = retirement and task is self._controller._framework_shutdown_task
            if not self_retirement and not coordinated_retirement:
                await asyncio.shield(task)


class NatsControllerCommunication:
    """Controller-side command publication and command-result consumption."""

    def __init__(self, boundary: NatsCommunicationBoundary) -> None:
        self._boundary = boundary
        self._command_results: tuple[RuntimeCommandResultMessage, ...] = ()
        self._command_result_events: dict[str, asyncio.Event] = {}
        self._maintenance_requests: list[dict[str, Any]] = []
        self._health_receivers: dict[str, list[dict[str, Any]]] = {}
        self._runtime_stop_commands: dict[tuple, RuntimeCommandMessage] = {}
        # Same lifetime as command_results; traffic cannot invent an admitted attempt.
        self._runtime_stop_attempts: dict[tuple, _RuntimeStopAttempt] = {}
        self._unpublished_evidence: dict[str, RuntimeEvidenceMessage] = {}

    @property
    def maintenance_requests(self) -> tuple[dict[str, Any], ...]:
        """Administrative attempt identities and authorization retained at the issuer."""
        from copy import deepcopy
        return tuple(deepcopy(self._maintenance_requests))

    @property
    def command_results(self) -> tuple[RuntimeCommandResultMessage, ...]:
        """Command results received in delivery order."""

        return self._command_results

    def check_ready(self) -> ServiceReadiness:
        return self._boundary.check_ready()

    async def request_persistence_command(
        self, participant: RuntimeParticipant, command_type: str, session_id: str | None,
        payload: dict[str, Any], result_window_s: float, *, command_id: str,
    ) -> RuntimeCommandResultMessage | None:
        """Request current owner readback without accepting history or an earlier attempt's reply."""
        supported = {"storage_manager": {"read_session_preservation",
                                        "get_saved_session_collection_status", "collect_saved_artifacts",
                                        "close_session_evidence_archive", "list_storage_sessions",
                                        "read_storage_session", "confirm_collected_originals",
                                        "list_artifact_destinations", "register_artifact_destination",
                                        "update_artifact_destination", "admit_session_artifact_destination",
                                        "read_session_artifact_destination"},
                     "ingestor": {"compile_session_evidence", "verify_acquisition_receipt",
                                  "read_runtime_evidence_acceptance", "admit_session_kill",
                                  "preserve_session_acquisition", "read_session_closeout",
                                  "preserve_session_terminal_record", "release_session", "preserve_service_evidence",
                                  "preserve_initial_session_record", "freeze_application_progression"}}
        if (not isinstance(participant, RuntimeParticipant)
                or command_type not in supported.get(participant.component_type, set())
                or "request_nonce" in payload
                or (command_type == "preserve_service_evidence" and session_id is not None)
                or (command_type in {"list_storage_sessions", "list_artifact_destinations", "register_artifact_destination", "update_artifact_destination"} and session_id is not None)
                or (command_type not in {"preserve_service_evidence", "list_storage_sessions", "list_artifact_destinations", "register_artifact_destination", "update_artifact_destination"}
                    and (not isinstance(session_id, str) or not session_id))):
            raise ValueError("Unsupported scoped persistence request")
        nonce = uuid4().hex
        if command_type in _TRANSIENT_READS:
            return await self.request_command(participant, command_type, session_id,
                {**deepcopy(payload), "request_nonce": nonce}, result_window_s, command_id=command_id)
        requests = NatsControllerCommunication(self._boundary)
        subscription = await requests.subscribe_command_results(session_id, new_only=True,
            participant=participant, command_type=command_type,
            result_filter=lambda result: result.payload.get("request_nonce") == nonce)
        try:
            return await requests.request_command(participant, command_type, session_id,
                {**deepcopy(payload), "request_nonce": nonce}, result_window_s, command_id=command_id)
        finally:
            await subscription.unsubscribe()

    async def request_maintenance_readback(self, participant, operation, payload, result_window_s):
        """Request fresh instance/dependency confirmation through existing scoped command/results."""
        from math import isfinite
        if (operation not in DEPENDENT_MAINTENANCE_COMMANDS or "request_nonce" in payload
                or type(result_window_s) not in {int, float} or not isfinite(result_window_s) or result_window_s <= 0):
            raise ValueError("Unsupported dependent maintenance request")
        nonce = uuid4().hex
        if operation in _TRANSIENT_READS:
            return await self.request_command(participant, operation, None,
                {**deepcopy(payload), "request_nonce": nonce}, result_window_s)
        requests = NatsControllerCommunication(self._boundary)
        subscription = await requests.subscribe_command_results(None, new_only=True,
            participant=participant, command_type=operation,
            result_filter=lambda result: result.payload.get("request_nonce") == nonce)
        try:
            return await asyncio.wait_for(requests.request_command(participant, operation, None,
                {**deepcopy(payload), "request_nonce": nonce}, result_window_s), result_window_s)
        except TimeoutError:
            return None
        finally:
            await subscription.unsubscribe()

    async def request_command(self, participant: RuntimeParticipant, command_type: str,
                              session_id: str | None, payload: dict[str, Any],
                              result_window_s: float, *, command_id: str | None = None) -> RuntimeCommandResultMessage | None:
        """Issue once and await the correlated final result; missing remains unconfirmed."""
        if command_type == "stop_runtime":
            payload = deepcopy(payload)
            if "request_nonce" not in payload:
                payload["request_nonce"] = uuid4().hex
            if not isinstance(payload["request_nonce"], str) or not payload["request_nonce"]:
                raise ValueError("Stop requires a nonempty attempt nonce")
        return await self._request_command(participant, command_type, session_id, payload,
            result_window_s, command_id=command_id)

    def _admit_runtime_stop(self, participant, command):
        """Select a current invocation without forgetting historical attempt integrity."""
        key = (command.session_id, participant.component_type, participant.component_id)
        identity = self._runtime_stop_attempt_identity(key, command)
        attempt = self._runtime_stop_attempts.get(identity)
        if attempt is not None and attempt.command.to_dict() != command.to_dict():
            raise ValueError("Conflicting scoped Stop attempt identity")
        previous = self._runtime_stop_commands.get(key)
        if (previous is not None and previous.command_id == command.command_id
                and previous.payload.get("request_nonce") == command.payload.get("request_nonce")):
            if previous.to_dict() != command.to_dict():
                raise ValueError("Conflicting scoped Stop attempt identity")
            return previous
        if attempt is None:
            self._runtime_stop_attempts[identity] = _RuntimeStopAttempt(deepcopy(command))
        else:
            attempt.confirmation = None
        # A historical replay gets a new invocation token. It cannot reactivate
        # an older coroutine that was superseded while awaiting transport.
        self._runtime_stop_commands[key] = command
        return command

    @staticmethod
    def _runtime_stop_attempt_identity(key, command):
        return (*key, command.command_type, command.source_id, command.target_id,
                command.command_id, command.payload.get("request_nonce"))

    def _find_runtime_stop_attempt(self, subject, envelope):
        """Identify current or historical admitted proof before full result decoding."""
        try:
            route = parse_runtime_subject(subject)
        except ValueError:
            return None
        if not isinstance(envelope, dict) or not isinstance(envelope.get("payload"), dict):
            return None
        key = (route["session_id"], route["component_type"], route["component_id"])
        fields = tuple(envelope.get(name) for name in ("session_id", "source_id", "target_id", "command_id"))
        nonce = envelope["payload"].get("request_nonce")
        if (any(type(value) is not str for value in (*fields, nonce))
                or fields[0] != key[0] or fields[1] != key[2]
                or subject != build_runtime_subject(key[0], "command_result", key[1], key[2], "stop_runtime",
                                                    recipient_id=fields[2])):
            return None
        return self._runtime_stop_attempts.get((*key, "stop_runtime", fields[2], fields[1], fields[3], nonce))

    async def _request_command(self, participant, command_type, session_id, payload,
                               result_window_s, *, command_id=None, admitted_stop=None):
        from uuid import uuid4
        from math import isfinite
        if not isinstance(result_window_s, (int, float)) or not isfinite(result_window_s) or result_window_s < 0:
            raise ValueError("result_window_s must be finite and nonnegative")
        command_id = uuid4().hex if command_id is None else command_id
        if not isinstance(command_id, str) or not command_id or command_id in self._command_result_events:
            raise ValueError("A nonempty, non-overlapping command identity is required")
        event = self._command_result_events.setdefault(command_id, asyncio.Event())
        observer = getattr(self._boundary, "_dependency_result_observer", None)
        observation = observer(participant, command_type) if observer is not None else None
        result = None
        command = None
        key = (session_id, participant.component_type, participant.component_id)
        diagnostic_started = monotonic()
        try:
            command = admitted_stop or RuntimeCommandMessage(command_id, session_id, command_type,
                self._boundary.component_id, participant.component_id, deepcopy(payload))
            if (command_type in _INSTANCE_SCOPED_ADMIN
                    and self._boundary.component_type != "controller"):
                readback = await self.request_maintenance_readback(participant,
                    "read_operational_instance", {}, result_window_s)
                if (readback is None or not readback.success
                        or not isinstance(readback.payload.get("operational_instance_id"), str)
                        or not readback.payload["operational_instance_id"]):
                    return None
                command = replace(command, receiver_instance_id=readback.payload["operational_instance_id"])
            if command_type == "stop_runtime":
                key = (session_id, participant.component_type, participant.component_id)
                if admitted_stop is None:
                    command = self._admit_runtime_stop(participant, command)
                if self._runtime_stop_commands.get(key) is not command:
                    return None
            if command_type in ({"stop", "kill", "cancel", "prepare_stop", "check_stop_readiness"} | SERVICE_RECOVERY_COMMAND_TYPES):
                if any(previous["command_id"] == command_id and previous != command.to_dict()
                       for previous in self._maintenance_requests):
                    raise ValueError("Conflicting administrative command identity")
                self._maintenance_requests.append(deepcopy(command.to_dict()))
            if command_type in {"read_operational_instance", "register_operational_dependent", "check_readiness"}:
                _deployment_diagnostic("command.submitted", command_id=command_id, operation=command_type,
                    source=self._boundary.component_id, target=participant.component_id, budget_s=result_window_s)
            # Retain the objects during this call: a new delivery may have the
            # same result ID and contents, but cached replies cannot finish it.
            received_before = {id(reply): reply for reply in self._command_results}
            if command_type in _TRANSIENT_READS:
                reply = await self._boundary._request_read(command, participant, result_window_s)
                if (reply is None or reply.command_id != command.command_id or reply.session_id != command.session_id
                        or reply.source_id != participant.component_id or reply.target_id != command.source_id
                        or reply.payload.get("request_nonce") != payload.get("request_nonce")):
                    return None
                self._command_results += (reply,)
            else:
                await self.publish_command(command, participant.component_type)
            if command_type in {"read_operational_instance", "register_operational_dependent", "check_readiness"}:
                _deployment_diagnostic("command.published", command_id=command_id, operation=command_type)

            def matches_attempt(reply):
                return (reply.command_id == command_id and reply.session_id == session_id
                    and reply.source_id == participant.component_id
                    and reply.target_id == self._boundary.component_id
                    and reply.payload.get("request_nonce") == payload.get("request_nonce")
                    and reply.status in {"succeeded", "failed"})

            deadline = asyncio.get_running_loop().time() + result_window_s
            while not any(matches_attempt(reply) and id(reply) not in received_before
                          for reply in self._command_results):
                event.clear()
                await asyncio.wait_for(event.wait(), max(0, deadline - asyncio.get_running_loop().time()))
            replies = [reply for reply in self._command_results if matches_attempt(reply)]
            if command_type == "stop_runtime":
                attempt = self._runtime_stop_attempts[self._runtime_stop_attempt_identity(key, command)]
                if self._runtime_stop_commands.get(key) is not command or attempt.invalid:
                    return None
            # Delivery/result IDs may differ on duplicate publication, but the
            # owner's resolution of one attempt must remain identical.
            try:
                resolutions = {json.dumps([reply.status, reply.success, reply.reason, reply.payload],
                    sort_keys=True, separators=(",", ":"), allow_nan=False) for reply in replies}
            except (TypeError, ValueError):
                return None
            if (len(resolutions) != 1 or any(type(reply.success) is not bool
                    or reply.success != (reply.status == "succeeded") for reply in replies)):
                logger.warning("Conflicting or invalid command resolutions command_id=%s", command_id)
                return None
            result = replies[0]
            if command_type == "stop_runtime":
                # Only a callback on the actual owner/type/operation subject can
                # establish this resolution; body correlation alone is not proof.
                if attempt.resolution not in resolutions:
                    result = None
                elif result.success is True:
                    attempt.confirmation = deepcopy(result)
        except TimeoutError:
            return None
        finally:
            self._command_result_events.pop(command_id, None)
            if command_type in _TRANSIENT_READS:
                self._command_results = tuple(reply for reply in self._command_results
                                              if reply.command_id != command_id)
            if command_type in {"read_operational_instance", "register_operational_dependent", "check_readiness"}:
                outcome = "unconfirmed" if result is None else "rejected" if not result.success else "succeeded"
                if command_type == "check_readiness" and result is not None and result.success:
                    report = NatsServiceMaintenanceCommunication._readiness_report(participant,
                        result.payload.get("service_readiness"))
                    outcome = "unknown" if report is None else "ready" if report.ready else "not_ready"
                    node = result.payload.get("acquisition_node_readiness")
                    if (participant.component_type == "acquisition_node" and isinstance(node, dict)
                            and node.get("node_id") == participant.component_id and type(node.get("ready")) is bool):
                        outcome = "ready" if node["ready"] else "not_ready"
                _deployment_diagnostic("command.result", command_id=command_id, operation=command_type,
                    target=participant.component_id, outcome=outcome, elapsed_s=monotonic() - diagnostic_started)
            if command_type == "stop_runtime" and self._runtime_stop_commands.get(key) is not command:
                result = None
            await self._notify_dependency_result(observation, command_type, result)
        if command_type == "stop_runtime":
            if self._runtime_stop_commands.get(key) is not command:
                return None
            if result is not None and result.success is True:
                return self.session_acquisition_completion(participant, session_id)
        return result

    async def request_runtime_command(self, participant: RuntimeParticipant, command_type: str,
                                      session_id: str | None, payload: dict[str, Any], result_window_s: float,
                                      *, command_id: str | None = None) -> RuntimeCommandResultMessage | None:
        """Issue scoped runtime work with fresh per-attempt reply correlation."""
        if (((not isinstance(session_id, str) or not session_id)
                and not (session_id is None and command_type in ({"estimate_experiment_storage", "check_readiness", "get_inventory", "update_device_configuration", "stop", "kill", "cancel"} | SERVICE_RECOVERY_COMMAND_TYPES)))
                or "request_nonce" in payload
                or not isinstance(participant, RuntimeParticipant)):
            raise ValueError("An explicit Session, participant and caller payload are required")
        nonce = uuid4().hex
        command_id = uuid4().hex if command_id is None else command_id
        if command_type in _TRANSIENT_READS:
            return await self.request_command(participant, command_type, session_id,
                {**deepcopy(payload), "request_nonce": nonce}, result_window_s, command_id=command_id)
        command = RuntimeCommandMessage(command_id, session_id, command_type,
            self._boundary.component_id, participant.component_id, {**deepcopy(payload), "request_nonce": nonce})
        requests = NatsControllerCommunication(self._boundary)
        if command_type == "stop_runtime":
            command = self._admit_runtime_stop(participant, command)
            key = (session_id, participant.component_type, participant.component_id)
            # Both consumers observe one owned attempt, including pending-phase
            # contradictions. Handover must never replace either consumer's veto.
            requests._runtime_stop_commands = self._runtime_stop_commands
            requests._runtime_stop_attempts = self._runtime_stop_attempts
        setup = asyncio.create_task(requests.subscribe_command_results(session_id, new_only=True,
            participant=participant, command_type=command_type,
            result_filter=lambda result: (result.payload.get("request_nonce") == nonce
                and result.source_id == participant.component_id and result.session_id == session_id)))
        try:
            subscription = await asyncio.shield(setup)
        except asyncio.CancelledError:
            # Setup may have installed transport interest before its await returns.
            # Join it and remove that interest rather than abandon its handle.
            try:
                subscription = await self._join_runtime_request_step(setup, propagate_cancellation=False)
            except BaseException:
                raise asyncio.CancelledError() from None
            try:
                await self._join_runtime_request_step(asyncio.create_task(subscription.unsubscribe()),
                    propagate_cancellation=False)
            finally:
                raise asyncio.CancelledError()
        try:
            result = await requests._request_command(participant, command_type, session_id,
                command.payload, result_window_s, command_id=command_id,
                admitted_stop=command if command_type == "stop_runtime" else None)
            if result is not None:
                self._command_results += (result,)
        finally:
            await self._join_runtime_request_step(asyncio.create_task(subscription.unsubscribe()))
        if command_type == "stop_runtime":
            if self._runtime_stop_commands.get(key) is not command:
                return None
            if result is not None and result.success is True:
                return self.session_acquisition_completion(participant, session_id)
        return result

    @staticmethod
    async def _join_runtime_request_step(task, *, propagate_cancellation=True):
        """Keep subscription setup/teardown owned through repeated cancellation."""
        cancelled = False
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                cancelled = True
        result = task.result()
        if cancelled and propagate_cancellation:
            raise asyncio.CancelledError()
        return result

    @staticmethod
    async def _notify_dependency_result(observation, command_type, result):
        if observation is not None:
            try:
                await observation(command_type, result)
            except Exception as error:
                logger.warning("Dependency readiness observation could not be recorded: %s", error)

    async def publish_command(
        self,
        message: RuntimeCommandMessage,
        target_component_type: str = "acquisition_node",
    ) -> None:
        """Publish one Controller-created command through JetStream."""

        await self._boundary.publish_command(message, target_component_type)

    async def publish_group_command(
        self,
        command_id: str,
        session_id: str,
        command_type: str,
        component_type: str,
        expected_participants: tuple[RuntimeParticipant, ...],
        payload: dict[str, Any],
    ) -> tuple[RuntimeCommandMessage, ...]:
        """Fan one command intent out to configured members of a component group."""

        messages = build_group_command_messages(
            command_id=command_id,
            session_id=session_id,
            command_type=command_type,
            source_id=self._boundary.component_id,
            component_type=component_type,
            expected_participants=expected_participants,
            payload=payload,
        )
        observer = getattr(self._boundary, "_dependency_result_observer", None)
        for message in messages:
            participant = RuntimeParticipant(component_type, message.target_id)
            observation = observer(participant, command_type) if observer is not None else None
            try:
                await self._boundary.publish_command(message, component_type)
            except BaseException:
                await self._notify_dependency_result(observation, command_type, None)
                raise
        return messages

    async def await_group_command_outcome(
        self,
        command_id: str,
        session_id: str,
        command_type: str,
        component_type: str,
        expected_participants: tuple[RuntimeParticipant, ...],
        result_window_s: float,
    ) -> GroupCommandOutcome:
        """Wait the issuer-defined result window and record missing targets."""

        if result_window_s < 0:
            raise ValueError("result_window_s must be non-negative")
        observer = getattr(self._boundary, "_dependency_result_observer", None)
        expected_ids = {
            participant.component_id
            for participant in expected_participants
            if participant.component_type == component_type
        }
        deadline = asyncio.get_running_loop().time() + result_window_s
        event = self._command_result_events.setdefault(command_id, asyncio.Event())
        while not expected_ids.issubset(
            {
                result.source_id
                for result in self._command_results
                if result.command_id == command_id
                and result.session_id == session_id
            }
        ):
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                break
            event.clear()
            try:
                await asyncio.wait_for(event.wait(), timeout=remaining)
            except TimeoutError:
                break
        outcome = aggregate_group_command_results(
            command_id=command_id,
            session_id=session_id,
            command_type=command_type,
            component_type=component_type,
            expected_participants=expected_participants,
            command_results=self._command_results,
            unresolved_reason=(
                "Expected command result was not received within "
                f"the issuer-defined {result_window_s} second window"
            ),
        )
        for unresolved in outcome.unresolved_outcomes:
            participant = RuntimeParticipant(unresolved.expected_target_type, unresolved.expected_target_id)
            observation = observer(participant, command_type) if observer is not None else None
            await self._notify_dependency_result(observation, command_type, None)
        return outcome

    async def subscribe_command_results(
        self,
        session_id: str | None,
        callback: RuntimeResultCallback | None = None,
        *, new_only: bool = False,
        result_filter: Callable[[RuntimeCommandResultMessage], bool] | None = None,
        participant: RuntimeParticipant | None = None,
        command_type: str | None = None,
        invalid_result_callback: Callable[[str], None] | None = None,
    ) -> Subscription:
        """Consume durable results addressed to this command issuer."""

        if (participant is None) != (command_type is None):
            raise ValueError("Result subject scoping requires both participant and command type")

        async def receive(message: Any) -> None:
            try:
                route = parse_runtime_subject(message.subject)
                if (route["session_id"] != session_id or (participant is not None and (
                        route["component_type"] != participant.component_type
                        or route["component_id"] != participant.component_id
                        or route["message_type"] != command_type))):
                    await message.ack()
                    return
                envelope = json.loads(message.data.decode("utf-8"))
                owner = getattr(self._boundary, "_maintenance_owner", None)
                operation = parse_runtime_subject(message.subject)["message_type"]
                if (self._boundary.component_type == "controller" and owner is not None
                        and operation not in (AUTHORITY_READ_COMMANDS | DEPENDENT_MAINTENANCE_COMMANDS | {"preserve_service_evidence"})
                        and (not isinstance(envelope, dict) or envelope.get("controller_instance_id") != owner.operational_instance_id)):
                    await message.ack()
                    return
                if self._reject_malformed_stop_result(message.subject, envelope):
                    if invalid_result_callback is not None:
                        invalid_result_callback("Malformed correlated Stop result")
                    await message.ack()
                    return
                result = RuntimeCommandResultMessage.from_dict(envelope)
            except (ValueError, TypeError, KeyError, AttributeError):
                if invalid_result_callback is None:
                    raise
                invalid_result_callback("Malformed command result")
                await message.ack()
                return
            if result.target_id != self._boundary.component_id:
                if invalid_result_callback is not None:
                    invalid_result_callback("Command result addressed to another requester")
                await message.ack()
                return
            if (route["recipient_id"] != result.target_id or route["component_id"] != result.source_id
                    or route["session_id"] != result.session_id):
                raise ValueError("Command result subject/body mismatch")
            # Scoped request filtering must not discard integrity observations
            # about another known attempt owned by this same issuer lifetime.
            self._observe_runtime_stop_result(message.subject, result)
            if result_filter is not None and not result_filter(result):
                await message.ack()
                return
            self._command_results = self._command_results + (result,)
            event = self._command_result_events.get(result.command_id)
            if event is not None:
                event.set()
            logger.info(
                "command_result_received command_id=%s status=%s",
                result.command_id,
                result.status,
            )
            if callback is not None:
                await callback(result)
            await message.ack()

        return await self._boundary._subscribe_results(receive)

    async def subscribe_experiment_expiry_evidence(self, session_id: str, controller: Controller):
        """Deliver node expiry proof through existing evidence subjects, never lifecycle commands."""
        async def receive(message):
            evidence = RuntimeEvidenceMessage.from_dict(json.loads(message.data.decode("utf-8")))
            route = parse_runtime_subject(message.subject)
            if (route["session_id"] != session_id or evidence.session_id != session_id
                    or route["component_type"] != "acquisition_node" or route["component_id"] != evidence.source_id
                    or route["message_type"] != "experiment_duration_expired"):
                raise ValueError("Expiry evidence subject/body mismatch")
            controller.accept_experiment_expiry(evidence)
            await message.ack()
        return await self._boundary._subscribe_session_evidence(session_id, "expiry",
            f"messages.{session_id}.evidence.acquisition_node.*.experiment_duration_expired", receive)

    async def subscribe_health_interpretation_evidence(
        self,
        session_id: str,
        controller: Controller,
        callback: ControllerDecisionCallback | None = None,
    ) -> Subscription:
        """Consume decision-relevant evidence without relaying or republishing it."""

        subject = f"messages.{session_id}.evidence.*.*.*"
        state = {"controller": controller, "session": controller._session,
                 "processed": {}, "inflight": {}, "active": 0}
        state["decisions"] = next((receiver["decisions"]
            for receiver in self._health_receivers.get(session_id, ())
            if receiver["controller"] is controller and receiver["session"] is controller._session), {})
        self._health_receivers.setdefault(session_id, []).append(state)

        async def receive(message: Any) -> None:
            evidence_message = RuntimeEvidenceMessage.from_dict(
                json.loads(message.data.decode("utf-8"))
            )
            if evidence_message.evidence_type not in {"health_interpretation", "timing_quality_interpretation"}:
                await message.ack()
                return
            if evidence_message.session_id != session_id or controller._session is not state["session"]:
                raise RuntimeError("Controller health subscription Session binding changed")
            route = parse_runtime_subject(message.subject)
            if (route["session_id"] != session_id
                    or route["component_id"] != evidence_message.source_id
                    or route["message_type"] != evidence_message.evidence_type):
                raise ValueError("Controller health subject/body mismatch")
            if controller._launch_communication is not None and (
                    route["component_type"] != "acquisition_node"
                    or evidence_message.source_id not in {p.component_id for p in controller._reserved_participants}):
                raise ValueError("Health interpretation source is not a reserved AcquisitionNode")
            content = json.dumps(evidence_message.to_dict(), sort_keys=True,
                                 separators=(",", ":"), allow_nan=False)
            previous = state["processed"].get(evidence_message.evidence_id,
                state["inflight"].get(evidence_message.evidence_id))
            if previous is not None:
                if previous != content:
                    raise ValueError("Conflicting Controller health evidence identity")
                if evidence_message.evidence_id not in state["processed"]:
                    raise RuntimeError("Controller health processing is still in progress")
                await message.ack()
                return
            state["active"] += 1
            state["inflight"][evidence_message.evidence_id] = content
            try:
                recorded = state["decisions"].get(evidence_message.evidence_id)
                if recorded is not None:
                    if recorded[0] != content:
                        raise ValueError("Conflicting Controller health evidence identity")
                    if recorded[1] is None:
                        await message.ack()
                        return
                    decision = recorded[1]
                else:
                    try:
                        if evidence_message.evidence_type == "timing_quality_interpretation":
                            decision = controller.process_timing_quality_interpretation(evidence_message)
                        else:
                            decision = controller.process_health_interpretation(evidence_message)
                    except _HealthAdmissionClosed:
                        # Definitive refusal creates no admitted decision. Earlier
                        # accepted decisions still require complete accounting.
                        state["decisions"][evidence_message.evidence_id] = (content, None)
                        await message.ack()
                        return
                state["decisions"][evidence_message.evidence_id] = (content, decision)
                if callback is not None:
                    outcome = await callback(decision)
                    details = getattr(outcome, "details", None)
                    if isinstance(details, dict) and details.get("health_processing_confirmed") is False:
                        raise RuntimeError("Fatal health evidence or canonical consequence remains unconfirmed")
                else:
                    details = None
                payload = decision.to_dict() if hasattr(decision, "to_dict") else decision
                if payload.get("controller_decision") in {"session_fail", "experiment_fail"}:
                    if not controller._health_processing_confirmed(state["session"], payload, details):
                        raise RuntimeError("Fatal health requires affirmative durable and canonical accounting")
                await message.ack()
                state["processed"][evidence_message.evidence_id] = content
            finally:
                state["inflight"].pop(evidence_message.evidence_id, None)
                state["active"] -= 1

        state["subscription"] = await self._boundary._subscribe_session_evidence(
            session_id, "health", subject, receive)
        return state["subscription"]

    async def confirm_session_health_processing(self, session_id: str, controller: Controller) -> bool:
        """Confirm current native delivery and owned processing, without broker history."""
        states = self._health_receivers.get(session_id, ())
        for state in states:
            if state["controller"] is not controller or state["active"]:
                return False
            subscription = state.get("subscription")
            if subscription is None:
                return False
            info = await subscription.consumer_info()
            if info.num_pending != 0 or info.num_ack_pending != 0 or state["active"]:
                return False
        return True

    def _retire_session_state(self, session_id):
        """Retire communication working state after the existing verified release."""
        if any(message.session_id == session_id for message in self._unpublished_evidence.values()):
            raise RuntimeError("Session still has unpublished Controller evidence")
        self._health_receivers.pop(session_id, None)
        self._runtime_stop_commands = {key: value for key, value in self._runtime_stop_commands.items()
                                       if key[0] != session_id}
        self._runtime_stop_attempts = {key: value for key, value in self._runtime_stop_attempts.items()
                                       if key[0] != session_id}
        self._command_results = tuple(result for result in self._command_results if result.session_id != session_id)

    def session_acquisition_completion(self, participant: RuntimeParticipant,
                                       session_id: str) -> RuntimeCommandResultMessage | None:
        """Read only the scoped Stop resolution, unless a received conflict invalidated it."""
        key = (session_id, participant.component_type, participant.component_id)
        command = self._runtime_stop_commands.get(key)
        attempt = (self._runtime_stop_attempts.get(self._runtime_stop_attempt_identity(key, command))
                   if command is not None else None)
        result = attempt.confirmation if attempt is not None and not attempt.invalid else None
        if (command is None or result is None or command.command_type != "stop_runtime"
                or result.command_id != command.command_id or result.session_id != session_id
                or result.source_id != participant.component_id or result.target_id != command.source_id
                or result.payload.get("request_nonce") != command.payload.get("request_nonce")
                or result.status != "succeeded" or result.success is not True):
            return None
        return deepcopy(result)

    def runtime_stop_resolution(self, participant: RuntimeParticipant,
                                session_id: str) -> RuntimeCommandResultMessage | None:
        """Read a current owner resolution for retry classification, not producer completion."""
        key = (session_id, participant.component_type, participant.component_id)
        command = self._runtime_stop_commands.get(key)
        attempt = (self._runtime_stop_attempts.get(self._runtime_stop_attempt_identity(key, command))
                   if command is not None else None)
        if attempt is None or attempt.invalid or attempt.observed is None:
            return None
        return deepcopy(attempt.observed)

    def _observe_runtime_stop_result(self, subject, result):
        """Invalidate an accepted scoped Stop when later delivery contradicts that attempt."""
        attempt = self._find_runtime_stop_attempt(subject, result.to_dict())
        if attempt is None or result.status not in {"succeeded", "failed"}:
            return None
        try:
            resolution = json.dumps([result.status, result.success, result.reason, result.payload],
                sort_keys=True, separators=(",", ":"), allow_nan=False)
            if type(result.success) is not bool or result.success != (result.status == "succeeded"):
                raise ValueError("Invalid Stop resolution")
        except (TypeError, ValueError):
            attempt.invalidate()
            return
        if attempt.resolution is not None and attempt.resolution != resolution:
            attempt.invalidate()
        elif not attempt.invalid:
            attempt.resolution = resolution
            if attempt.observed is None:
                attempt.observed = deepcopy(result)

    def _reject_malformed_stop_result(self, subject, envelope):
        """Invalidate only an exactly identified Stop attempt before full decoding."""
        attempt = self._find_runtime_stop_attempt(subject, envelope)
        if attempt is None:
            return False
        try:
            status = envelope["status"]
            if (type(status) is not str or status not in COMMAND_RESULT_STATUSES
                    or type(envelope["success"]) is not bool
                    or (status in {"succeeded", "failed"} and envelope["success"] != (status == "succeeded"))
                    or type(envelope["result_id"]) is not str or not envelope["result_id"]
                    or (envelope["reason"] is not None and type(envelope["reason"]) is not str)):
                raise ValueError("Invalid Stop resolution")
            json.dumps(envelope, allow_nan=False)
            RuntimeCommandResultMessage.from_dict(envelope)
        except (ValueError, TypeError, KeyError, AttributeError):
            attempt.invalidate()
            logger.warning("Malformed scoped Stop result command_id=%s", attempt.command.command_id)
            return True
        return False

    async def publish_evidence(self, message: RuntimeEvidenceMessage) -> None:
        """Publish Controller-owned evidence with the existing durable stream acknowledgment."""
        self._boundary._validate_source_id(message.source_id)
        previous = self._unpublished_evidence.get(message.evidence_id)
        if previous is not None and json.dumps(previous.to_dict(), sort_keys=True) != json.dumps(message.to_dict(), sort_keys=True):
            raise ValueError("Conflicting retained Controller evidence identity")
        retained = RuntimeEvidenceMessage.from_dict(deepcopy(message.to_dict()))
        self._unpublished_evidence[message.evidence_id] = retained
        await self._boundary.publish_evidence(retained)
        self._unpublished_evidence.pop(message.evidence_id, None)

    def unpublished_session_evidence(self, session_id: str) -> tuple[RuntimeEvidenceMessage, ...]:
        """Read retained unconfirmed Controller publications for one Session only."""
        return tuple(RuntimeEvidenceMessage.from_dict(deepcopy(m.to_dict()))
                     for m in self._unpublished_evidence.values() if m.session_id == session_id)


class NatsAcquisitionNodeCommunication:
    """NATS adapter that invokes supported public AcquisitionNode commands."""

    SUPPORTED_COMMAND_TYPES = frozenset(
        {
            "check_readiness",
            "start_runtime",
            "run_one_iteration",
            "stop_runtime",
            "get_inventory", "update_device_configuration", "reserve", "release_reservation",
            "initialize_session", "abort_session_initialization",
            "prepare_experiment_scientific_outputs",
            "register_native_artifact",
            "read_local_time", "accept_synchronization_quality", "activate_experiment_runtime",
            "finalize_experiment_scientific_outputs",
            "estimate_experiment_storage", "check_experiment_capacity", "read_experiment_expiry",
        }
    )

    def __init__(
        self,
        boundary: NatsCommunicationBoundary,
        acquisition_node: AcquisitionNode,
    ) -> None:
        self._boundary = boundary
        self._acquisition_node = acquisition_node
        boundary._runtime_service = acquisition_node
        if boundary.connected:
            boundary._record_acquisition_connection(True)
        self._results_by_command_id: dict[str, RuntimeCommandResultMessage] = {}
        self._commands_by_id: dict[str, dict[str, Any]] = {}
        self._published_runtime_evidence_count = 0
        self._published_artifact_manifest_count = 0
        self._closed_loop_subscriptions = {}
        self._pending_frequencies = {}
        self._publication_lock = asyncio.Lock()
        self._publication_requested = asyncio.Event()
        self._publication_task: asyncio.Task | None = None
        boundary._acquisition_publication_notification = self._publication_requested
        self._unpublished_evidence: dict[str, RuntimeEvidenceMessage] = {}
        self._sustained_acquisition_enabled = False
        self._acquisition_task: asyncio.Task | None = None
        self._acquisition_execution_lock = asyncio.Lock()

    @property
    def acquisition_execution_active(self) -> bool:
        """Whether this adapter owns an unfinished sustained acquisition task."""
        return self._acquisition_task is not None and not self._acquisition_task.done()

    async def start_acquisition_execution(self) -> None:
        """Enable service-local iteration scheduling for active scientific Experiments."""
        self._sustained_acquisition_enabled = True
        self._request_evidence_publication()
        await self._refresh_acquisition_execution()

    def _request_evidence_publication(self) -> None:
        if self._sustained_acquisition_enabled and (
                self._publication_task is None or self._publication_task.done()):
            self._boundary._acquisition_publication_notification = self._publication_requested
            self._publication_task = asyncio.create_task(self._run_evidence_publication())
        self._publication_requested.set()

    async def _run_evidence_publication(self) -> None:
        while True:
            await self._publication_requested.wait()
            self._publication_requested.clear()
            if not self._boundary.connected:
                # SDK reconnection wakes the same publisher, including after expiry.
                continue
            try:
                await self._publish_acquisition_evidence()
            except Exception:
                logger.exception("sustained_acquisition_publication_unconfirmed")
                self._publication_requested.set()
                await asyncio.sleep(0)

    async def _finish_evidence_publication(self) -> None:
        # Retirement cannot discard pending evidence to make cleanup succeed.
        await self._publish_acquisition_evidence()
        task = self._publication_task
        if task is not None:
            task.cancel()
            try:
                await asyncio.gather(task, return_exceptions=True)
            finally:
                if task.done() and self._publication_task is task:
                    self._publication_task = None
        self._boundary._acquisition_publication_notification = None

    async def stop_acquisition_execution(self) -> None:
        """Disable scheduling and join its owned task; this does not finalize devices."""
        self._sustained_acquisition_enabled = False
        async with self._acquisition_execution_lock:
            await self._finish_acquisition_execution()

    async def _finish_acquisition_execution(self) -> None:
        task = self._acquisition_task
        if task is None:
            return
        task.cancel()
        try:
            await asyncio.gather(task, return_exceptions=True)
        finally:
            if task.done() and self._acquisition_task is task:
                self._acquisition_task = None

    async def _refresh_acquisition_execution(self) -> None:
        await self._refresh_closed_loop_subscriptions()
        self._request_evidence_publication()
        async with self._acquisition_execution_lock:
            if self._sustained_acquisition_enabled and self._acquisition_node.experiment_runtime_active:
                if not self.acquisition_execution_active:
                    self._acquisition_task = asyncio.create_task(self._run_acquisition())
            else:
                await self._finish_acquisition_execution()

    async def _run_acquisition(self) -> None:
        # Bounded synchronous iterations and lifecycle commands share the service
        # event loop: finalization cannot overlap a camera read or local append.
        while self._sustained_acquisition_enabled and self._acquisition_node.experiment_runtime_active:
            try:
                if not self._acquisition_node.expire_experiment_if_due():
                    if self._acquisition_node.scientific_acquisition_active:
                        self._acquisition_node.run_one_iteration()
                await self.publish_closed_loop_decisions()
            except Exception:
                logger.exception("sustained_acquisition_failed")
                try:
                    self._acquisition_node.stop_runtime()
                except Exception:
                    logger.exception("sustained_acquisition_cleanup_unconfirmed")
                self._request_evidence_publication()
                await self._refresh_closed_loop_subscriptions()
                return
            self._request_evidence_publication()
            if (self._acquisition_node.experiment_runtime_active
                    and not self._acquisition_node.scientific_acquisition_active):
                await asyncio.sleep(self._acquisition_node.experiment_deadline_remaining_s)
            await asyncio.sleep(0)
        await self._refresh_closed_loop_subscriptions()

    async def _refresh_closed_loop_subscriptions(self):
        from .closed_loop import closed_loop_subject
        node = self._acquisition_node
        context = node._active_experiment_runtime_context
        wanted = {closed_loop_subject(node._session_id, context.experiment_id, grant): grant
                  for grant in node._closed_loop_grants
                  if context is not None and grant["target_node"] == node.node_id}
        for subject in tuple(self._closed_loop_subscriptions):
            if subject not in wanted:
                await self._closed_loop_subscriptions.pop(subject).unsubscribe()
                self._pending_frequencies.pop(subject, None)
        for subject, grant in wanted.items():
            if subject in self._closed_loop_subscriptions:
                continue

            def execute(data, received):
                try:
                    node.execute_closed_loop(data, received_local_time_s=received)
                except Exception:
                    logger.exception("closed_loop_execution_unconfirmed")

            def execute_latest(subject):
                pending = self._pending_frequencies.pop(subject, None)
                if pending is not None:
                    execute(*pending)

            async def receive(message, subject=subject, grant=deepcopy(grant)):
                from .closed_loop import validate_closed_loop_message
                try:
                    data = validate_closed_loop_message(json.loads(message.data))
                    if message.subject != subject or any(data[k] != v for k, v in grant.items()):
                        raise ValueError("Closed-loop transport/channel authorization mismatch")
                    received = monotonic()
                    if data["kind"] == "frequency":
                        pending = self._pending_frequencies.get(subject)
                        if pending is None:
                            asyncio.get_running_loop().call_soon(execute_latest, subject)
                        if pending is None or data["sequence"] > pending[0]["sequence"]:
                            self._pending_frequencies[subject] = (data, received)
                    else:
                        execute(data, received)
                except Exception:
                    logger.exception("closed_loop_delivery_rejected")

            self._closed_loop_subscriptions[subject] = await self._boundary._require_client().subscribe(
                subject, cb=receive)
        if wanted:
            await self._boundary.flush()

    async def publish_closed_loop_decisions(self):
        """Attempt current Core delivery once; disconnect never creates actuation replay."""
        from .closed_loop import closed_loop_subject
        node = self._acquisition_node
        with node._reservation_lock:
            pending, node._closed_loop_outbox = node._closed_loop_outbox, []
        for message in pending:
            outcome = "transport_unavailable"
            if self._boundary.connected and message["source_node"] == self._boundary.component_id:
                try:
                    await self._boundary._require_client().publish(closed_loop_subject(
                        message["session_id"], message["experiment_id"], message),
                        self._boundary._encode(message))
                    outcome = "published_core_unconfirmed_execution"
                except Exception:
                    logger.warning("closed_loop_transport_unconfirmed")
            with node._reservation_lock:
                if (node._active_experiment_runtime_context is not None
                        and node._active_experiment_runtime_context.experiment_id == message["experiment_id"]):
                    node._record_closed_loop(message["source_device"], {**message,
                        "outcome": outcome, "acquisition_node_local_time_s": monotonic()})

    async def _publish_acquisition_evidence(self):
        await self.publish_new_artifact_manifest_evidence()
        await self.publish_new_runtime_evidence()

    async def subscribe_commands(self) -> tuple[Subscription, Subscription]:
        """Consume commands routed to this AcquisitionNode instance."""

        async def receive(message: Any) -> None:
            try:
                command = _logical_command(RuntimeCommandMessage.from_dict(
                    json.loads(message.data.decode("utf-8"))
                ))
                logger.info(
                    "command_received command_id=%s command_type=%s",
                    command.command_id,
                    command.command_type,
                )
                if command.target_id != self._boundary.component_id:
                    await message.ack()
                    return
                if command.command_type in {"read_storage_history", "delete_original_artifacts"}:
                    @service_operation(new_work=command.command_type == "delete_original_artifacts")
                    async def storage_operation(owner):
                        result = await self._execute_storage_command(command)
                        await self._boundary.publish_command_result(result, command.command_type)
                        await message.ack()
                    await storage_operation(self._acquisition_node)
                    return
                elif command.command_type == 'browse_scientific_inputs':
                    result = await asyncio.to_thread(self.execute_command, command)
                else:
                    result = (await _execute_maintenance_command(self._boundary, self._acquisition_node, command)
                              if command.command_type in ({"stop", "kill", "cancel", "prepare_stop", "check_stop_readiness"} | SERVICE_RECOVERY_COMMAND_TYPES | DEPENDENT_MAINTENANCE_COMMANDS) else self.execute_command(command))
                if command.command_type not in _TRANSIENT_READS:
                    await self._refresh_acquisition_execution()
                    await self.publish_new_artifact_manifest_evidence()
                    if command.session_id is not None:
                        await self.publish_new_runtime_evidence()
                        for pending in tuple(self._unpublished_evidence.values()):
                            if pending.session_id == command.session_id:
                                await self.publish_evidence(pending)
                if "request_nonce" in command.payload:
                    result = replace(result, payload={**result.payload, "request_nonce": command.payload["request_nonce"]})
                await self._boundary.publish_command_result(result, command.command_type)
                logger.info("command_result_published command_id=%s status=%s",
                            result.command_id, result.status)
                await message.ack()
                return result
            except Exception:
                logger.exception("command_delivery_processing_failed")
                raise

        return await _subscribe_participant_commands(self._boundary, receive)

    async def _execute_storage_command(self, command):
        payload = {}
        try:
            _validate_owner_request(self._boundary, command)
            if command.command_type == "read_storage_history":
                if set(command.payload) != {"request_nonce"}:
                    raise ValueError("Historical readback accepts only a Session identity")
                payload = self._acquisition_node.read_storage_history(session_id=command.session_id)
            else:
                if set(command.payload) != {"operation_id", "request", "ingestor_participant", "storage_participant", "result_window_s", "request_nonce"}:
                    raise ValueError("Deletion requires its exact admitted scope and receiving owner")
                request = command.payload["request"]
                if request.get("session_id") != command.session_id:
                    raise ValueError("Deletion request Session mismatch")
                ingestor = RuntimeParticipant.from_dict(command.payload["ingestor_participant"])
                storage = RuntimeParticipant.from_dict(command.payload["storage_participant"])
                window = command.payload["result_window_s"]
                from math import isfinite
                if (ingestor.component_type != "ingestor" or storage.component_type != "storage_manager"
                        or type(window) not in (int, float)
                        or not isfinite(window) or window <= 0):
                    raise ValueError("Deletion preservation requires Ingestor and a positive result window")
                maintenance = getattr(self._acquisition_node, "_maintenance", None)
                if maintenance is not None and maintenance._framework_communication is not None:
                    if (ingestor != maintenance._framework_ingestor or storage != maintenance._framework_storage):
                        raise ValueError("Deletion preservation owners differ from node deployment")
                if request.get("policy") == "after_collection":
                    manifests = (request.get("collection_proof") or {}).get("exact_originals")
                    fresh = await NatsControllerCommunication(self._boundary).request_persistence_command(
                        storage, "confirm_collected_originals", command.session_id,
                        {"manifests": manifests}, window, command_id=uuid4().hex)
                    if (fresh is None or not fresh.success or
                            {k: v for k, v in fresh.payload.items() if k != "request_nonce"} != request.get("collection_proof")):
                        raise RuntimeError("Current exact collected-original proof is unconfirmed")
                record = self._acquisition_node.delete_original_artifacts(
                    operation_id=command.payload["operation_id"], request=request)
                payload = {"operation": record, "local_outcomes_durable": True,
                           "acceptance_confirmed": False, "archival_confirmed": False}
                messages = [m for m in self._acquisition_node.deletion_evidence(session_id=command.session_id)
                            if m.payload["operation_id"] == record["operation_id"]]
                if len(messages) != 1:
                    raise RuntimeError("Exact deletion evidence is unavailable")
                evidence = messages[0]
                await self._boundary.publish_evidence(evidence)
                proof = await NatsControllerCommunication(self._boundary).request_persistence_command(
                    ingestor, "preserve_service_evidence", None,
                    {"evidence": [evidence.to_dict()], "acceptance_window_s": window}, window,
                    command_id=uuid4().hex)
                if (proof is None or not proof.success or proof.payload.get("acceptance_confirmed") is not True
                        or proof.payload.get("archival_confirmed") is not True
                        or proof.payload.get("storage_participant") != storage.to_dict()
                         or proof.payload.get("accepted_evidence") != [
                             {"session_id": evidence.session_id, "evidence_id": evidence.evidence_id}]):
                    raise RuntimeError("Deletion evidence durable acceptance/preservation is unconfirmed")
                payload.update(acceptance_confirmed=True, archival_confirmed=True)
                payload["storage_participant"] = storage.to_dict()
                if maintenance is not None and maintenance._framework_communication is not None:
                    with maintenance._admission_lock:
                        maintenance._remote_preserved_evidence[(None, evidence.evidence_id)] = evidence.to_dict()
                if not record["finished"] or any(f["status"] != "deleted" for f in record["files"]):
                    raise RuntimeError("Deletion has partial, missing or uncertain file outcomes")
            return _participant_result(self._boundary, command, True, None, payload)
        except Exception as error:
            return _participant_result(self._boundary, command, False, str(error), payload)

    def execute_command(
        self,
        command: RuntimeCommandMessage,
    ) -> RuntimeCommandResultMessage:
        """Execute one supported command once and return explicit result evidence."""

        try:
            self._boundary._check_command_admission(command)
        except RuntimeError as error:
            return self._result(command, "failed", False, str(error), {})
        command = _logical_command(command)
        previous = self._results_by_command_id.get(command.command_id)
        identity = command.to_dict()
        identity["payload"] = {k: v for k, v in command.payload.items() if k != "request_nonce"}
        if previous is not None:
            if self._commands_by_id.get(command.command_id) != identity:
                return self._result(command, "failed", False, "Conflicting runtime command identity", {})
            if command.command_type != "read_local_time":
                return previous

        logger.info(
            "execute_command_entered command_id=%s command_type=%s",
            command.command_id,
            command.command_type,
        )

        try:
            if command.target_id != self._boundary.component_id:
                raise ValueError("Command target does not match participant")
            if command.command_type not in {"estimate_experiment_storage", "check_readiness", "get_inventory", "update_device_configuration", "reserve", "release_reservation", "initialize_session", "abort_session_initialization"}:
                AcquisitionNode._validate_session_id(command.session_id)
            if command.command_type not in {"check_readiness", "get_inventory", "update_device_configuration", "reserve", "release_reservation", "initialize_session", "abort_session_initialization"} and command.session_id != self._acquisition_node.status()["session_id"]:
                raise RuntimeError("Command session_id does not match AcquisitionNode")
            if command.command_type == 'register_native_artifact':
                payload = {"manifest": self._acquisition_node.register_native_artifact(
                    **{k: v for k, v in command.payload.items() if k != 'request_nonce'}).to_dict()}
            elif command.command_type == 'browse_scientific_inputs':
                payload = self._acquisition_node.browse_scientific_inputs(command.session_id,
                    **{k: v for k, v in command.payload.items() if k != 'request_nonce'})
                if 'request_nonce' in command.payload:
                    payload['request_nonce'] = command.payload['request_nonce']
            elif command.command_type == "get_inventory":
                payload = self._acquisition_node.get_inventory()
                if "request_nonce" in command.payload:
                    payload["request_nonce"] = command.payload["request_nonce"]
            elif command.command_type == 'update_device_configuration':
                required = {'device_id', 'parameters', 'expected_revision', 'administrator_id', 'authorized', 'request_nonce'}
                if command.session_id is not None or set(command.payload) != required:
                    raise ValueError('Administrative configuration requires exact Session-independent scope')
                payload = self._acquisition_node.update_device_configuration(
                    **{k: v for k, v in command.payload.items() if k != 'request_nonce'})
            elif command.command_type == "read_local_time":
                payload = {"received_local_time_s": monotonic(), "sent_local_time_s": monotonic(),
                           "acquisition_node_id": self._boundary.component_id,
                           "local_clock_resolution_s": get_clock_info("monotonic").resolution}
            elif command.command_type == "accept_synchronization_quality":
                self._acquisition_node.accept_synchronization_quality(command.session_id, command.source_id,
                                                                     command.payload["quality"])
                payload = {"confirmed": True}
            elif command.command_type == "activate_experiment_runtime":
                context = ActiveExperimentRuntimeContext.from_dict(command.payload["context"])
                deadline = self._acquisition_node.activate_experiment_runtime(context,
                    tuple(ExperimentRuntimeHealthMapping.from_dict(m) for m in command.payload["health_mapping"]),
                    authorized_mapping=command.payload.get("authorized_mapping"),
                    closed_loop_grants=command.payload.get("closed_loop_grants", ()))
                payload = {"confirmed": True, "experiment_id": context.experiment_id, "deadline": deadline}
            elif command.command_type == "finalize_experiment_scientific_outputs":
                experiment_id = command.payload["experiment_id"]
                if (not isinstance(experiment_id, str) or not experiment_id
                        or experiment_id not in self._acquisition_node._prepared_scientific_outputs):
                    raise ValueError("Unknown Experiment scientific outputs")
                manifests = self._acquisition_node.finalize_experiment_scientific_outputs(experiment_id)
                payload = {"experiment_id": experiment_id, "manifests": [m.to_dict() for m in manifests],
                           "confirmed": True}
            elif command.command_type in {"reserve", "release_reservation", "abort_session_initialization"}:
                succeeded = getattr(self._acquisition_node, command.command_type)(command.session_id)
                payload = {"confirmed": succeeded}
                if not succeeded:
                    raise RuntimeError(f"Node rejected {command.command_type}")
            elif command.command_type == "initialize_session":
                preparation = self._acquisition_node.initialize_session(command.session_id,
                    tuple(DeviceDeclaration.from_dict(d) for d in command.payload["selected_devices"]),
                    command.payload.get("device_configurations"),
                    tuple(ScientificOutputSelection.from_dict(s) for s in command.payload.get("scientific_outputs", ())))
                payload = {"preparation": preparation.to_dict()}
                if not preparation.ready:
                    raise RuntimeError(preparation.reason)
            elif command.command_type == "check_readiness":
                readiness = self._acquisition_node.check_node_readiness((self._boundary.check_ready(),))
                payload = {
                    "acquisition_node_readiness": readiness.to_dict(),
                }
                maintenance = getattr(self._acquisition_node, "_maintenance", None)
                if maintenance is not None:
                    payload.update(maintenance._diagnostic_payload())
                elif callable(getattr(self._acquisition_node, "maintenance_diagnostics", None)):
                    try:
                        payload["service_diagnostics"] = self._acquisition_node.maintenance_diagnostics(
                            self._acquisition_node._ingestor, None)
                    except Exception as error:
                        payload["diagnostics_unconfirmed"] = str(error)
            elif command.command_type == "prepare_experiment_scientific_outputs":
                experiment_id = command.payload["experiment_id"]
                preparation = self._acquisition_node.prepare_experiment_scientific_outputs(
                    experiment_id, tuple(ScientificOutputSelection.from_dict(item)
                                         for item in command.payload["scientific_outputs"]),
                    configuration=ExperimentConfiguration.from_dict(command.payload["configuration"]))
                payload = {"experiment_id": experiment_id, "preparation": preparation.to_dict()}
                if preparation.ready:
                    payload["closed_loop_device_configurations"] = {
                        adapter.device_id: deepcopy(adapter.initialization_config)
                        for adapter in self._acquisition_node._experiment_adapters(
                            self._acquisition_node._experiment_configurations[experiment_id])
                        if getattr(adapter, "role", None) in {"speaker", "pump"}}
                if preparation.required and not preparation.ready:
                    result = self._result(command, "failed", False, preparation.reason, payload)
                    self._results_by_command_id[command.command_id] = result
                    self._commands_by_id[command.command_id] = deepcopy(identity)
                    return result
            elif command.command_type == "estimate_experiment_storage":
                payload = {"estimate": self._acquisition_node.estimate_experiment_storage(
                    tuple(ScientificOutputSelection.from_dict(item) for item in command.payload["scientific_outputs"]),
                    ExperimentConfiguration.from_dict(command.payload["configuration"]))}
            elif command.command_type == "check_experiment_capacity":
                payload = {"capacity": self._acquisition_node.check_experiment_capacity(
                    tuple(ScientificOutputSelection.from_dict(item) for item in command.payload["scientific_outputs"]),
                    ExperimentConfiguration.from_dict(command.payload["configuration"]))}
            elif command.command_type == "read_experiment_expiry":
                evidence = self._acquisition_node.read_experiment_expiry(command.payload["experiment_id"])
                payload = {"expiry_evidence": evidence.to_dict() if evidence is not None else None}
            elif command.command_type == "start_runtime":
                outcome = self._acquisition_node.start_runtime()
                if any(not item.succeeded for item in outcome.get("device_start_results", ())):
                    raise RuntimeError("Device runtime start failed")
                payload = {"session_time_s": outcome["session_time_s"]}
            elif command.command_type == "run_one_iteration":
                summary = self._acquisition_node.run_one_iteration()
                payload = {
                    "iteration_index": summary.iteration_index,
                    "collections_seen": summary.collections_seen,
                    "scientific_observations": summary.scientific_observations,
                }
            elif command.command_type == "stop_runtime":
                outcome = self._acquisition_node.stop_runtime()
                if any(not item.succeeded for item in (*outcome.get("device_stop_results", ()), *outcome.get("device_shutdown_results", ()))):
                    raise RuntimeError("Device stop/shutdown did not confirm successful cleanup")
                payload = {
                    "final_session_time_s": outcome["final_session_time_s"]
                }
            else:
                raise ValueError(
                    f"Unsupported AcquisitionNode command: {command.command_type}"
                )
            unconfirmed = command.command_type == 'update_device_configuration' and payload.get('outcome') == 'unconfirmed'
            result = self._result(command, "failed" if unconfirmed else "succeeded", not unconfirmed,
                                  payload.get('reason') if unconfirmed else None, payload)
        except Exception as error:
            result = self._result(command, "failed", False, str(error), {})
        if command.command_type not in _TRANSIENT_READS:
            self._results_by_command_id[command.command_id] = result
            self._commands_by_id[command.command_id] = deepcopy(identity)
        return result

    async def publish_new_artifact_manifest_evidence(self) -> None:
        """Publish produced manifest lifecycle evidence through the existing boundary."""
        await self._publish_evidence_prefix(artifacts=True)

    async def publish_new_runtime_evidence(self) -> None:
        """Publish retained operational evidence once per confirmed cursor entry."""
        await self._publish_evidence_prefix(artifacts=False)

    async def _publish_evidence_prefix(self, *, artifacts: bool) -> None:
        async with self._publication_lock:
            owner = self._acquisition_node
            messages = owner._artifact_manifest_evidence if artifacts else owner._runtime_evidence
            cursor = "_published_artifact_manifest_count" if artifacts else "_published_runtime_evidence_count"
            # Capture a finite boundary; new Session evidence cannot extend this flush.
            boundary = len(messages)
            while getattr(self, cursor) < boundary:
                await self._publish_retained_evidence(messages[getattr(self, cursor)])
                setattr(self, cursor, getattr(self, cursor) + 1)
            retired = owner._retire_publication_prefix(messages, getattr(self, cursor))
            setattr(self, cursor, getattr(self, cursor) - retired)

    async def publish_evidence(self, message: RuntimeEvidenceMessage) -> None:
        """Publish AcquisitionNode-owned durable runtime evidence."""
        async with self._publication_lock:
            await self._publish_retained_evidence(message)

    async def _publish_retained_evidence(self, message: RuntimeEvidenceMessage) -> None:

        if message.source_id != self._boundary.component_id:
            raise ValueError("Runtime evidence source_id does not match AcquisitionNode")
        previous = self._unpublished_evidence.get(message.evidence_id)
        if previous is not None and json.dumps(previous.to_dict(), sort_keys=True) != json.dumps(message.to_dict(), sort_keys=True):
            raise ValueError("Conflicting retained AcquisitionNode evidence identity")
        retained = RuntimeEvidenceMessage.from_dict(deepcopy(message.to_dict()))
        self._unpublished_evidence[message.evidence_id] = retained
        await self._boundary.publish_evidence(retained)
        self._unpublished_evidence.pop(message.evidence_id, None)

    def _result(
        self,
        command: RuntimeCommandMessage,
        status: str,
        success: bool,
        reason: str | None,
        payload: dict[str, Any],
    ) -> RuntimeCommandResultMessage:
        return RuntimeCommandResultMessage(
            result_id=f"result-{self._boundary.component_id}-{command.command_id}",
            command_id=command.command_id,
            session_id=command.session_id,
            source_id=self._boundary.component_id,
            target_id=command.source_id,
            status=status,
            success=success,
            reason=reason,
            payload=payload,
            controller_instance_id=command.controller_instance_id,
        )


SESSION_CLOSEOUT_OPERATIONS = frozenset({"preserve_initial_session_record", "admit_session_kill", "preserve_session_acquisition",
    "read_session_closeout", "preserve_session_terminal_record", "release_session", "freeze_application_progression"})




class NatsIngestorCommunication:
    """NATS evidence consumer that hands durable evidence to Ingestor."""

    def __init__(
        self,
        boundary: NatsCommunicationBoundary,
        ingestor: InMemoryIngestor,
    ) -> None:
        self._boundary = boundary
        self._ingestor = ingestor
        boundary._runtime_service = ingestor
        self._results_by_command_id = {}
        self._evidence_subscriptions: dict[str | None, Subscription] = {}
        self._closeout_lock = asyncio.Lock()
        self._pending_closeout_results = {}

    async def subscribe_commands(self) -> tuple[Subscription, Subscription]:
        """Receive readiness and Session preparation over the existing command stream."""
        async def receive(message: Any) -> RuntimeCommandResultMessage | None:
            command = _logical_command(RuntimeCommandMessage.from_dict(json.loads(message.data.decode("utf-8"))))
            if command.target_id != self._boundary.component_id:
                await message.ack()
                return
            if command.command_type in SESSION_CLOSEOUT_OPERATIONS and command.command_type not in _TRANSIENT_READS:
                async with self._closeout_lock:
                    key = json.dumps(command.to_dict(), sort_keys=True)
                    retained = self._pending_closeout_results.get(key)
                    try:
                        _validate_owner_request(self._boundary, command)
                        for pending_key, pending in self._pending_closeout_results.items():
                            if (pending.session_id == command.session_id
                                    and pending.payload.get("request_nonce") == command.payload.get("request_nonce")
                                    and (pending.command_id != command.command_id
                                        or pending.target_id != command.source_id
                                        or json.dumps(json.loads(pending_key)["payload"], sort_keys=True, allow_nan=False)
                                            != json.dumps(command.payload, sort_keys=True, allow_nan=False))):
                                raise ValueError("Retained closeout resolution conflicts with attempt identity")
                        if retained is not None and not retained.success:
                            result = retained
                        else:
                            result = await self._execute_closeout_command(command)
                            if result.success and retained is not None:
                                result = retained
                    except Exception as error:
                        result = _participant_result(self._boundary, command, False, str(error),
                            {"request_nonce": command.payload.get("request_nonce")})
                    self._pending_closeout_results[key] = deepcopy(result)
                    await self._boundary.publish_command_result(result, command.command_type)
                    await message.ack()
                return
            result = (await self._execute_closeout_command(command)
                      if command.command_type == "read_session_closeout" else
                      await self._execute_evidence_readback(command)
                      if command.command_type in {"compile_session_evidence", "verify_acquisition_receipt",
                                                 "read_runtime_evidence_acceptance", "preserve_service_evidence",
                                                 "submit_application_progression", "read_application_progression"} else
                      await _execute_maintenance_command(self._boundary, self._ingestor, command)
                      if command.command_type in ({"stop", "kill", "cancel", "prepare_stop", "check_stop_readiness"} | SERVICE_RECOVERY_COMMAND_TYPES | DEPENDENT_MAINTENANCE_COMMANDS) else
                      _execute_service_command(self._boundary, self._ingestor, command, self._results_by_command_id))
            if result.success and command.command_type == "initialize_session" and command.session_id not in self._evidence_subscriptions:
                try:
                    self._evidence_subscriptions[command.session_id] = await self.subscribe_evidence(command.session_id)
                except Exception as error:
                    result = _participant_result(self._boundary, command, False, str(error), {})
                    self._results_by_command_id[command.command_id] = result
            if result.success and command.command_type == "abort_session_initialization":
                subscription = self._evidence_subscriptions.get(command.session_id)
                if subscription is not None:
                    try:
                        await _unsubscribe_session_subscription(subscription)
                        del self._evidence_subscriptions[command.session_id]
                    except Exception as error:
                        result = _participant_result(self._boundary, command, False, str(error), {})
                        self._results_by_command_id[command.command_id] = result
            await self._boundary.publish_command_result(result, command.command_type)
            await message.ack()
            return result
        return await _subscribe_participant_commands(self._boundary, receive)

    async def _execute_closeout_command(self, command):
        nonce = command.payload.get("request_nonce")
        try:
            _validate_owner_request(self._boundary, command)
            if command.command_id != json.dumps([command.session_id, command.command_type], separators=(",", ":")):
                raise ValueError("Closeout command identity must match Session and operation")
            intake = self._ingestor
            operation = command.command_type
            supplied = set(command.payload) - {"request_nonce"}
            if operation == "freeze_application_progression":
                if supplied:
                    raise ValueError("Progression finalization accepts only the Session identity")
                payload = intake.freeze_application_progression(command.session_id)
                return _participant_result(self._boundary, command, True, None, {**payload, "request_nonce": nonce})
            expected = command.payload.get("expected")
            if operation == "read_session_closeout":
                supplied -= {"expected"}
            if operation == "preserve_initial_session_record":
                if supplied != {"session_record"}:
                    raise ValueError("Initial persistence requires the complete Session Record")
                payload = intake.preserve_initial_session_record(command.session_id, command.payload["session_record"])
                payload = {k: v for k, v in payload.items() if k != "session_record"}
                payload["configuration_confirmed"] = True
            elif operation == "admit_session_kill":
                if supplied != {"operator_authorized"} or command.payload["operator_authorized"] is not True:
                    raise ValueError("Kill admission requires explicit operator authorization")
                if intake.session_id is None:
                    saved = intake.read_session_closeout(command.session_id)
                    if saved["acquisition_preservation_eligible"]:
                        raise RuntimeError("Kill cannot replace finalized Normal Stop")
                else:
                    intake.admit_kill_closeout(command.session_id)
                payload = {"session_id": command.session_id, "kill_admitted": True}
            elif operation == "preserve_session_acquisition":
                required = {"mode", "marker", "session_record", "controller_evidence", "uncertainties"}
                if supplied - {"acceptance_window_s"} != required:
                    raise ValueError("Closeout preservation payload is incomplete")
                mode = command.payload["mode"]
                if mode not in {"normal", "kill"}:
                    raise ValueError("Unknown closeout mode")
                window = command.payload.get("acceptance_window_s")
                if "acceptance_window_s" in supplied:
                    from math import isfinite
                    if (mode != "normal" or type(window) not in (int, float)
                            or not isfinite(window) or window < 0):
                        raise ValueError("Normal closeout requires a finite nonnegative acceptance window")
                if intake.session_id is None:
                    payload = intake.read_session_closeout(command.session_id)
                    if (payload["session_record"]["accepted_session_config"] != command.payload["session_record"]["accepted_session_config"]
                            or (mode == "normal" and (not payload["acquisition_preservation_eligible"]
                                or payload["finalized_intake"]["marker"] != command.payload["marker"]))
                            or (mode == "kill" and payload["acquisition_preservation_eligible"])):
                        raise RuntimeError("Saved closeout does not match the requested operation")
                elif mode == "normal":
                    try:
                        marker = RuntimeEvidenceMessage.from_dict(command.payload["marker"])
                    except (ValueError, TypeError, KeyError):
                        raise ValueError("invalid_completion_marker") from None
                    if marker.session_id != command.session_id:
                        raise ValueError("session_mismatch")
                    if marker.source_id != command.source_id:
                        raise ValueError("marker_source_mismatch")
                    journal = intake.recovery_journal_path
                    failure = self._marker_acceptance_failure(marker)
                    if failure == "marker_not_durably_accepted" and window is not None:
                        accepted = await intake.await_durable_runtime_evidence(marker, window)
                        if intake.session_id != command.session_id:
                            raise RuntimeError("session_mismatch")
                        if intake.recovery_journal_path != journal:
                            raise RuntimeError("journal_binding_changed")
                        failure = self._marker_acceptance_failure(marker)
                        if not accepted and failure == "marker_not_durably_accepted":
                            failure = "durable_acceptance_deadline_expired"
                    if failure is not None:
                        raise RuntimeError(f"Completion marker acceptance unconfirmed: {failure}")
                    receipt = await self.verify_acquisition_evidence_receipt(marker)
                    if not receipt.get("durable_receipt_confirmed"):
                        raise RuntimeError(f"Complete acquisition receipt is unconfirmed: {receipt.get('reason')}")
                    intake.finalize_acquisition_intake(marker, receipt)
                if intake.session_id is not None:
                    payload = intake.preserve_session_closeout(command.session_id, mode=mode,
                        session_record=command.payload["session_record"],
                        controller_evidence=command.payload["controller_evidence"],
                        uncertainties=command.payload["uncertainties"])
                expected = {"accepted_session_config": command.payload["session_record"]["accepted_session_config"],
                            "controller_evidence": command.payload["controller_evidence"]}
            elif operation == "preserve_session_terminal_record":
                if supplied != {"session_record"}:
                    raise ValueError("Terminal persistence requires the Controller Session Record")
                payload = intake.preserve_terminal_session_record(command.session_id, command.payload["session_record"])
                expected = {"accepted_session_config": command.payload["session_record"]["accepted_session_config"],
                    "final_session_status": command.payload["session_record"]["final_session_status"],
                    "session_lifecycle_evidence": command.payload["session_record"]["lifecycle_evidence"]}
            elif operation == "read_session_closeout":
                if supplied:
                    raise ValueError("Closeout readback accepts only a Session identity")
                payload = intake.read_session_closeout(command.session_id)
            elif operation == "release_session":
                if supplied:
                    raise ValueError("Session release accepts only its Session identity")
                if intake.session_id == command.session_id:
                    intake.release_session(command.session_id)
                elif intake.session_id is not None:
                    raise RuntimeError("Release cannot retire another Session binding")
                else:
                    preserved = intake.read_session_closeout(command.session_id)
                    if ((preserved["session_record"].get("final_session_status") or {}).get("state")
                            not in {"completed", "failed", "aborted"}):
                        raise RuntimeError("Prior binding release is unconfirmed")
                subscription = self._evidence_subscriptions.get(command.session_id)
                if subscription is not None:
                    await _unsubscribe_session_subscription(subscription)
                    self._evidence_subscriptions.pop(command.session_id, None)
                payload = {"session_id": command.session_id, "released": True}
            else:
                raise ValueError("Unsupported closeout operation")
            if operation in {"preserve_session_acquisition", "preserve_session_terminal_record", "read_session_closeout"}:
                payload = intake._closeout_confirmation(payload, expected)
            return _participant_result(self._boundary, command, True, None,
                {**payload, "request_nonce": nonce})
        except Exception as error:
            return _participant_result(self._boundary, command, False, str(error),
                {"request_nonce": nonce})


    async def _execute_evidence_readback(self, command):
        nonce = command.payload.get("request_nonce")
        try:
            if command.command_type == "preserve_service_evidence":
                if (command.session_id is not None or command.target_id != self._boundary.component_id
                        or self._boundary.component_id != self._ingestor._component_id
                        or any(not isinstance(v, str) or not v for v in
                               (nonce, command.command_id, command.source_id))
                        or set(command.payload) != {"evidence", "acceptance_window_s", "request_nonce"}
                        or not self._boundary.check_ready().ready):
                    raise ValueError("Producer preservation requires exact framework request identities")
                window = command.payload["acceptance_window_s"]
                from math import isfinite
                if type(window) not in {int, float} or not isfinite(window) or window < 0:
                    raise ValueError("A finite nonnegative acceptance window is required")


                async with self._closeout_lock:
                    for retained_key, retained in self._pending_closeout_results.items():
                        if retained.session_id is None and retained.payload.get("request_nonce") == nonce and (
                                retained.command_id != command.command_id or retained.target_id != command.source_id
                                or json.dumps(json.loads(retained_key)["payload"], sort_keys=True, allow_nan=False)
                                    != json.dumps(command.payload, sort_keys=True, allow_nan=False)):
                            raise ValueError("Retained producer preservation conflicts with request identity")
                    key = json.dumps(command.to_dict(), sort_keys=True)
                    previous = self._pending_closeout_results.get(key)
                    if previous is not None and not previous.success:
                        return previous
                    payload = await self._ingestor.preserve_service_evidence(
                        command.payload["evidence"], command.source_id, window)
                    payload["accepted_evidence"] = [{"session_id": m["session_id"], "evidence_id": m["evidence_id"]}
                                                    for m in payload.pop("evidence")]
                    result = previous if previous is not None else _participant_result(self._boundary, command, True, None,
                        {**payload, "request_nonce": nonce})
                    self._pending_closeout_results[key] = deepcopy(result)
                    return result
            _validate_owner_request(self._boundary, command)
            if self._boundary.component_id != self._ingestor._component_id:
                raise ValueError("Ingestor communication identity differs from its owner")
            if command.command_type == "submit_application_progression":
                if set(command.payload) != {"decision", "request_nonce"}:
                    raise ValueError("Progression submission requires one decision")
                payload = self._ingestor.submit_application_progression(
                    command.session_id, command.payload["decision"], command.source_id)
                return _participant_result(self._boundary, command, True, None,
                    {**payload, "request_nonce": nonce})
            if command.command_type == "read_application_progression":
                if set(command.payload) not in ({"request_nonce"}, {"request_nonce", "decision"}):
                    raise ValueError("Progression readback accepts only Session correlation")
                try:
                    payload = self._ingestor.read_application_progression(command.session_id,
                        decision=command.payload.get("decision"), requester_id=command.source_id)
                except (RuntimeError, OSError) as error:
                    return _participant_result(self._boundary, command, False, str(error),
                        {"request_nonce": nonce, "outcome": "unconfirmed"})
                return _participant_result(self._boundary, command, True, None,
                    {**payload, "request_nonce": nonce})
            if command.command_type == "read_runtime_evidence_acceptance":
                if set(command.payload) != {"evidence", "request_nonce"}:
                    raise ValueError("Acceptance readback requires exactly one runtime evidence message")
                evidence = RuntimeEvidenceMessage.from_dict(command.payload["evidence"])
                if evidence.session_id != command.session_id:
                    raise ValueError("Evidence does not match the requested Session")
                journal = self._ingestor.recovery_journal_path
                confirmed = False
                if journal is not None:
                    with self._ingestor.durable_runtime_evidence_history_guard(
                            command.session_id, journal, (evidence,)) as confirmed:
                        payload = {"evidence_id": evidence.evidence_id,
                                   "durable_acceptance_confirmed": confirmed,
                                   "request_nonce": nonce}
                else:
                    if self._ingestor.session_id is None:
                        self._ingestor.read_session_closeout(command.session_id)
                        confirmation = self._ingestor._storage_manager.get_persisted_session_preservation_confirmation(command.session_id)
                        confirmed = (evidence.evidence_id in confirmation["compilation_summary"]["runtime_evidence_origins"]["ingestor"]
                            and evidence.to_dict() in confirmation["runtime_evidence"])
                    payload = {"evidence_id": evidence.evidence_id,
                               "durable_acceptance_confirmed": confirmed, "request_nonce": nonce}
                return _participant_result(self._boundary, command, confirmed,
                    None if confirmed else "Exact journal-backed evidence acceptance is unconfirmed", payload)
            if command.command_type == "compile_session_evidence":
                if set(command.payload) != {"request_nonce"}:
                    raise ValueError("Compilation accepts only the requested Session identity")
                payload = self._ingestor.compile_durable_session_evidence(command.session_id)
                return _participant_result(self._boundary, command, True, None, {**payload, "request_nonce": nonce})
            if set(command.payload) != {"marker", "request_nonce"} or not isinstance(command.payload["marker"], dict):
                raise ValueError("Receipt verification requires exactly one completion marker")
            marker = RuntimeEvidenceMessage.from_dict(command.payload["marker"])
            if marker.session_id != command.session_id:
                raise ValueError("Completion marker does not match the requested Session")
            proof = await self.verify_acquisition_evidence_receipt(marker)
            confirmed = proof.get("durable_receipt_confirmed") is True
            return _participant_result(self._boundary, command, confirmed,
                None if confirmed else proof.get("reason"), {**proof, "request_nonce": nonce})
        except Exception as error:
            return _participant_result(self._boundary, command, False, str(error),
                {"request_nonce": nonce})

    async def subscribe_evidence(
        self,
        session_id: str | None,
        callback: RuntimeEvidenceCallback | None = None,
    ) -> Subscription:
        """Consume Session evidence with restart-safe explicit ACK progress."""

        if session_id is None:
            self._ingestor.compile_framework_runtime_evidence()
        elif self._ingestor.recovery_journal_path is None or self._ingestor.session_id != session_id:
            raise ValueError("Broker evidence intake requires the matching Session recovery journal")
        subject = "messages.evidence.*.*.*" if session_id is None else f"messages.{session_id}.evidence.*.*.*"
        jetstream = self._boundary._require_jetstream()
        journal = self._ingestor.recovery_journal_path

        framework_state = {"subscription": None, "pending": {}} if session_id is None else None
        if framework_state is not None:
            self._boundary._framework_evidence_subscriptions.append(framework_state)

        async def receive_evidence(message: Any) -> None:
            if session_id is not None and (
                    self._ingestor.session_id != session_id
                    or self._ingestor.recovery_journal_path != journal):
                raise RuntimeError("Session binding changed before evidence intake")
            evidence = RuntimeEvidenceMessage.from_dict(
                json.loads(message.data.decode("utf-8"))
            )
            tokens = message.subject.split(".")
            component_index = 2 if session_id is None else 3
            if (len(tokens) != component_index + 3 or evidence.session_id != session_id
                    or message.subject != build_runtime_subject(session_id, "evidence",
                        tokens[component_index], evidence.source_id, evidence.evidence_type)):
                raise ValueError("Runtime evidence Session/source/type identity does not match its NATS subject")
            if session_id is None:
                # Retirement commits under the same intake lock. Do not race a
                # retired owner into operational intake, including from a thread.
                with self._ingestor._intake_lock:
                    maintenance = getattr(self._ingestor, "_maintenance", None)
                    retired_duplicate = maintenance is not None and maintenance.terminated
                    if retired_duplicate:
                        with self._ingestor.framework_journal_guard():
                            if not self._ingestor.has_durable_runtime_evidence(evidence):
                                raise RuntimeError("Retired Ingestor cannot confirm an exact durable framework duplicate")
                    else:
                        audit = self._ingestor.receive_runtime_evidence(evidence)
                if retired_duplicate:
                    await message.ack()
                    return
            else:
                audit = self._ingestor.receive_runtime_evidence(evidence)
            if audit.reason == "acquisition_intake_finalized":
                if self._ingestor.session_id != session_id or self._ingestor.recovery_journal_path != journal:
                    raise RuntimeError("Finalized Session binding changed before discard acknowledgment")
                await message.ack_sync()
                return
            if session_id is not None and (not audit.accepted
                    or not self._ingestor.has_durable_runtime_evidence(evidence)):
                raise ValueError("Session evidence was not durably accepted")
            # Durable acceptance does not prove that an earlier callback finished.
            # Consumers must tolerate identical redelivery, including after restart.
            if callback is not None and audit.accepted:
                await callback(evidence)
            if session_id is None:
                await message.ack()
            else:
                if (self._ingestor.session_id != session_id
                        or self._ingestor.recovery_journal_path != journal):
                    raise RuntimeError("Session binding changed before evidence acknowledgment")
                await message.ack_sync()

        async def receive(message: Any) -> None:
            if framework_state is None:
                await receive_evidence(message)
                return
            # Keep failed/cancelled deliveries, not just active SDK queue work:
            # nats-py considers even a failed callback finished during drain.
            identity = (message.subject, message.data)
            framework_state["pending"][identity] = message
            await receive_evidence(message)
            framework_state["pending"].pop(identity)
            # SDK queue reads and ACK submission need not suspend during replay.
            await asyncio.sleep(0)

        if framework_state is not None:
            subscription = await self._boundary._subscribe_session_evidence(
                None, "framework_intake", subject, receive)
            framework_state["subscription"] = subscription
            self._evidence_subscriptions[None] = subscription
        else:
            subscription = await self._boundary._subscribe_session_evidence(
                session_id, "session_intake", subject, receive, durable=self._session_consumer_name(session_id))
        if session_id is not None and (
                self._ingestor.session_id != session_id
                or self._ingestor.recovery_journal_path != journal):
            await subscription.unsubscribe()
            raise RuntimeError("Session binding changed during evidence subscription")
        return subscription

    @staticmethod
    def _session_consumer_name(session_id: str) -> str:
        return "ingestor-session-" + sha256(session_id.encode("utf-8")).hexdigest()


    def _marker_acceptance_failure(self, marker):
        """Distinguish pending exact intake from definite marker or journal failures."""
        intake = self._ingestor
        with intake._intake_lock:
            if (marker.evidence_type != "acquisition_evidence_completion" or marker.is_persistent is not False
                    or any(not isinstance(value, str) or not value for value in (marker.evidence_id, marker.source_id))):
                return "invalid_completion_marker"
            if marker.session_id is None or marker.session_id != intake.session_id:
                return "session_mismatch"
            if intake.recovery_journal_path is None:
                return "journal_unavailable"
            if intake._journal_failed:
                return "journal_failed"
            if not intake.has_durable_runtime_evidence(marker):
                if any(item.evidence_id == marker.evidence_id for item in intake.accepted_runtime_evidence):
                    return "conflicting_marker_contents"
                return "marker_not_durably_accepted"
        return None

    async def verify_acquisition_evidence_receipt(self, marker: RuntimeEvidenceMessage) -> dict[str, Any]:
        """Confirm durable intake and completion of the native receiving responsibility."""
        result = {"session_id": marker.session_id, "evidence_id": marker.evidence_id,
                  "durable_receipt_confirmed": False, "reason": "unconfirmed_intake"}
        finalized = self._ingestor.finalized_acquisition_intake(marker.session_id)
        if finalized is not None:
            if finalized["marker"] != marker.to_dict():
                result["reason"] = "finalized_marker_mismatch"
                return result
            return deepcopy(finalized["receipt"])
        failure = self._marker_acceptance_failure(marker)
        if failure is not None:
            result["reason"] = failure
            return result
        journal = self._ingestor.recovery_journal_path
        try:
            consumer = await self._boundary._require_jetstream().consumer_info(
                "LAB_EVIDENCE", self._session_consumer_name(marker.session_id))
            config = consumer.config
            if (config.ack_policy != AckPolicy.EXPLICIT or config.max_ack_pending != 1
                    or config.filter_subject != f"messages.{marker.session_id}.evidence.*.*.*"
                    or not config.durable_name or config.mem_storage
                    or consumer.num_pending != 0 or consumer.num_ack_pending != 0):
                result["reason"] = "outstanding_native_deliveries"
                return result
            with self._ingestor.durable_runtime_evidence_history_guard(
                    marker.session_id, journal, (marker,)) as confirmed:
                if confirmed:
                    result.update(durable_receipt_confirmed=True, reason="durable_intake_complete")
                else:
                    result["reason"] = "journal_acceptance_unconfirmed"
        except Exception as error:
            result["reason"] = f"unconfirmed_intake: {error}"
        return result


def _validate_owner_request(boundary, command) -> None:
    if (command.target_id != boundary.component_id
            or any(not isinstance(value, str) or not value for value in
                   (command.command_id, command.source_id, command.session_id))):
        raise ValueError("Owner request requires matching target, command, requester, and Session identities")
    if not isinstance(command.payload.get("request_nonce"), str) or not command.payload["request_nonce"]:
        raise ValueError("Owner request requires current-request reply correlation")
    if not boundary.check_ready().ready:
        raise ConnectionError("Required NATS connection is not ready")


class NatsStorageManagerCommunication:
    """Route Session-scoped persistence and current readback to one authoritative storage owner."""

    def __init__(self, boundary: NatsCommunicationBoundary, storage_manager: PersistentStorageManager):
        if (not isinstance(storage_manager, PersistentStorageManager)
                or boundary.component_type != "storage_manager"
                or boundary.component_id != storage_manager._component_id):
            raise ValueError("Storage communication must match its authoritative owner")
        self._boundary = boundary
        self._storage_manager = storage_manager
        boundary._runtime_service = storage_manager
        self._collection_command_lock = asyncio.Lock()
        self._pending_collection_results = {}

    async def _execute_owned(self, command):
        """Keep blocking owner work off the loop and join it before cancellation escapes."""
        task = asyncio.create_task(asyncio.to_thread(self.execute_command, command))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    pass
            raise

    async def subscribe_commands(self) -> tuple[Subscription, Subscription]:
        """Receive existing command envelopes; publish owner results before acknowledging delivery."""
        async def receive(message):
            command = _logical_command(RuntimeCommandMessage.from_dict(json.loads(message.data.decode("utf-8"))))
            if command.target_id != self._boundary.component_id:
                await message.ack()
                return
            if command.command_type in {"collect_saved_artifacts", "close_session_evidence_archive"}:
                async with self._collection_command_lock:
                    identity = json.dumps([command.source_id, command.payload.get("request_nonce")],
                                          sort_keys=True, allow_nan=False)
                    retained = self._pending_collection_results.get(identity)
                    if retained is not None and retained[0] != command.to_dict():
                        result = _participant_result(self._boundary, command, False,
                            "Conflicting collection attempt identity",
                            {"request_nonce": command.payload.get("request_nonce")})
                    elif retained is None:
                        result = await self._execute_owned(command)
                        summary = None
                        if result.success and command.command_type == "close_session_evidence_archive":
                            confirmation = await asyncio.to_thread(
                                self._storage_manager.get_persisted_session_preservation_confirmation, command.session_id)
                            if confirmation is None or confirmation['compilation_summary'].get('archive_closed') is not True:
                                raise RuntimeError('Current archive closure is unconfirmed')
                            summary = confirmation['compilation_summary']
                        self._pending_collection_results[identity] = (command.to_dict(), deepcopy(result), summary)
                    else:
                        result = retained[1]
                        if result.success and command.command_type == "close_session_evidence_archive":
                            result = await asyncio.to_thread(self._reconfirm_archive_closure, command, result, retained[2])
                    await self._boundary.publish_command_result(result, command.command_type)
            else:
                result = (await _execute_maintenance_command(self._boundary, self._storage_manager, command)
                          if command.command_type in ({"stop", "kill", "cancel", "prepare_stop", "check_stop_readiness"}
                                                     | SERVICE_RECOVERY_COMMAND_TYPES | DEPENDENT_MAINTENANCE_COMMANDS)
                           else await self._execute_owned(command))
                await self._boundary.publish_command_result(result, command.command_type)
            await message.ack()
            return result
        return await _subscribe_participant_commands(self._boundary, receive)

    def _validate_saved_session_request(self, command):
        _validate_owner_request(self._boundary, command)
        if command.command_type == "close_session_evidence_archive":
            if (set(command.payload) != {"request_nonce"}
                    or command.command_id != json.dumps(
                        [command.session_id, command.command_type], separators=(",", ":"))):
                raise ValueError("Archive closure requires its canonical Session/operation identity and reply correlation")
            return
        if (set(command.payload) != {"request_nonce", "evidence_id"}
                or not isinstance(command.payload["evidence_id"], str) or not command.payload["evidence_id"]):
            raise ValueError("Saved collection requires only a stable evidence identity and reply correlation")
        if command.command_id != json.dumps(
                [command.session_id, command.payload["evidence_id"]], separators=(",", ":")):
            raise ValueError("Collection command identity must match its Session and evidence identity")

    def _reconfirm_archive_closure(self, command, result, summary):
        confirmation = self._storage_manager.get_persisted_session_preservation_confirmation(command.session_id)
        if (confirmation is None
                or confirmation["compilation_summary"].get("archive_closed") is not True
                or confirmation["compilation_summary"] != summary):
            raise RuntimeError("Closed archive history lacks matching current preservation")
        return result

    def execute_command(self, command: RuntimeCommandMessage) -> RuntimeCommandResultMessage:
        """Execute scoped owner persistence/readback, never recovery or arbitrary remote method calls."""
        nonce = command.payload.get("request_nonce")
        try:
            self._boundary._check_command_admission(command)
            command = _logical_command(command)
            if command.command_type == "check_readiness":
                return _execute_service_command(self._boundary, self._storage_manager, command, {})
            if command.command_type == "estimate_experiment_storage":
                if (command.target_id != self._boundary.component_id or not isinstance(nonce, str) or not nonce
                        or set(command.payload) != {"request_nonce", "recording_estimates", "storage_location"}
                        or not self._boundary.check_ready().ready):
                    raise ValueError("Estimation requires exact owner correlation")
                estimate = self._storage_manager.estimate_experiment_storage(
                    command.payload["recording_estimates"], session_id=command.session_id,
                    storage_location=command.payload["storage_location"])
                return _participant_result(self._boundary, command, True, None,
                                           {"estimate": estimate, "request_nonce": nonce})
            if command.command_type in {"list_artifact_destinations", "register_artifact_destination", "update_artifact_destination"}:
                if (command.session_id is not None or command.target_id != self._boundary.component_id
                        or not command.command_id or not command.source_id or not isinstance(nonce, str)
                        or not nonce or not self._boundary.check_ready().ready):
                    raise ValueError("Destination management requires framework-scoped correlation")
                arguments = {k: v for k, v in command.payload.items() if k != "request_nonce"}
                schemas = {"list_artifact_destinations": (set(), set()),
                    "register_artifact_destination": ({"destination_id", "name", "root", "experimenter_name", "administrator_mode"}, set()),
                    "update_artifact_destination": ({"destination_id", "enabled", "experimenter_name", "administrator_mode"}, {"remove"})}
                required, optional = schemas[command.command_type]
                if not required <= arguments.keys() or arguments.keys() - required - optional:
                    raise ValueError("Invalid destination operation parameters")
                payload = getattr(self._storage_manager, command.command_type)(**arguments)
                return _participant_result(self._boundary, command, True, None, {**payload, "request_nonce": nonce})
            if command.command_type == "list_storage_sessions":
                if (command.session_id is not None or command.target_id != self._boundary.component_id
                        or not command.command_id or not command.source_id or not isinstance(nonce, str) or not nonce
                        or set(command.payload) != {"request_nonce"} or not self._boundary.check_ready().ready):
                    raise ValueError("Historical enumeration requires framework-scoped correlation")
                return _participant_result(self._boundary, command, True, None,
                    {**self._storage_manager.list_storage_sessions(), "request_nonce": nonce})
            _validate_owner_request(self._boundary, command)
            if command.command_type == "admit_session_artifact_destination":
                if set(command.payload) != {"request_nonce", "destination_id"}:
                    raise ValueError("Destination admission requires an approved identity")
                payload = self._storage_manager.admit_session_artifact_destination(
                    command.session_id, command.payload["destination_id"])
            elif command.command_type == "read_session_artifact_destination":
                if set(command.payload) != {"request_nonce"}:
                    raise ValueError("Destination readback requires only Session identity")
                payload = self._storage_manager.read_session_artifact_destination(command.session_id)
            elif command.command_type == "read_storage_session":
                if set(command.payload) != {"request_nonce"}:
                    raise ValueError("Historical readback accepts only a Session identity")
                payload = self._storage_manager.read_storage_session(command.session_id)
            elif command.command_type == "confirm_collected_originals":
                if set(command.payload) != {"request_nonce", "manifests"}:
                    raise ValueError("Preservation proof requires exact manifests")
                payload = self._storage_manager.confirm_collected_originals(command.session_id, command.payload["manifests"])
            elif command.command_type == "check_experiment_capacity":
                payload = {"capacity": self._storage_manager.check_experiment_capacity(
                    command.payload.get("required_bytes"), session_id=command.session_id,
                    recording_estimates=command.payload.get("recording_estimates"))}
            elif command.command_type in {"get_saved_session_collection_status", "collect_saved_artifacts"}:
                collecting = command.command_type == "collect_saved_artifacts"
                expected = {"request_nonce", "evidence_id"} if collecting else {"request_nonce"}
                if set(command.payload) != expected:
                    raise ValueError("Saved collection accepts only Session and stable evidence identity")
                if collecting:
                    self._validate_saved_session_request(command)
                status = self._storage_manager.get_saved_session_collection_status(command.session_id)
                payload = {"session_id": command.session_id, "collection_status": status}
                if collecting:
                    if not status["eligible"] or not status["collection_available"]:
                        return _participant_result(self._boundary, command, False,
                            status["availability_reason"] or status["eligibility_reason"],
                            {**payload, "request_nonce": nonce})
                    # The owner revalidates under its collection/preservation guards;
                    # this status snapshot never authorizes retrieval on its own.
                    outcome = self._storage_manager.collect_saved_artifacts(command.session_id,
                        evidence_id=command.payload["evidence_id"], require_eligible=True)
                    payload["collection_outcome"] = {k: v for k, v in outcome.items()
                        if k != "artifact_collection_result"}
                    payload["collection_outcome"]["collection_succeeded"] = outcome["artifact_collection_result"]["succeeded"]
                    confirmed = (outcome["archival_confirmed"] is True
                                 and outcome["artifact_collection_result"]["succeeded"] is True)
                    return _participant_result(self._boundary, command, confirmed,
                        None if confirmed else "Collection or collection-evidence preservation is incomplete",
                        {**payload, "request_nonce": nonce})
            elif command.command_type == "close_session_evidence_archive":
                self._validate_saved_session_request(command)
                closure = self._storage_manager.close_session_evidence_archive(command.session_id)
                confirmation = self._storage_manager.get_persisted_session_preservation_confirmation(command.session_id)
                if (confirmation is None or confirmation["compilation_summary"].get("archive_closed") is not True):
                    raise RuntimeError("Current permanent closure preservation is unconfirmed")
                payload = {"session_id": command.session_id, "closure_outcome": {
                    k: closure[k] for k in ("session_id", "archive_closed", "archival_confirmed")}}
            elif command.command_type == "read_session_preservation":
                if set(command.payload) != {"request_nonce"}:
                    raise ValueError("Preservation readback accepts only the requested Session identity")
                confirmation = self._storage_manager.get_persisted_session_preservation_confirmation(command.session_id)
                payload = {"session_id": command.session_id, "archival_confirmed": confirmation is not None,
                           "confirmation": confirmation}
                if confirmation is None:
                    return _participant_result(self._boundary, command, False,
                        "Current persisted Session preservation is unconfirmed", {**payload, "request_nonce": nonce})
            else:
                raise ValueError("Unsupported StorageManager persistence/readback command")
            return _participant_result(self._boundary, command, True, None, {**payload, "request_nonce": nonce})
        except Exception as error:
            return _participant_result(self._boundary, command, False, str(error), {"request_nonce": nonce})


def _participant_result(boundary: NatsCommunicationBoundary, command: RuntimeCommandMessage,
                        success: bool, reason: str | None, payload: dict[str, Any]) -> RuntimeCommandResultMessage:
    if "request_nonce" in command.payload:
        payload = {**payload, "request_nonce": command.payload["request_nonce"]}
    return RuntimeCommandResultMessage(f"result-{boundary.component_id}-{command.command_id}",
        command.command_id, command.session_id, boundary.component_id, command.source_id,
        "succeeded" if success else "failed", success, reason, payload,
        controller_instance_id=command.controller_instance_id)


def _execute_service_command(boundary: NatsCommunicationBoundary, service: Any,
                             command: RuntimeCommandMessage, results: dict) -> RuntimeCommandResultMessage:
    try:
        boundary._check_command_admission(command)
    except RuntimeError as error:
        return _participant_result(boundary, command, False, str(error), {})
    command = _logical_command(command)
    if command.command_id in results:
        previous = results[command.command_id]
        return (replace(previous, payload={**previous.payload, "request_nonce": command.payload["request_nonce"]})
                if "request_nonce" in command.payload else previous)
    try:
        if command.target_id != boundary.component_id:
            raise ValueError("Command target does not match participant")
        if not boundary.check_ready().ready:
            raise ConnectionError("Required NATS connection is not ready")
        if command.command_type == "check_readiness":
            report = service.check_ready().to_dict()
            report.update(component_id=boundary.component_id, component_type=boundary.component_type)
            payload = {"service_readiness": report}
            maintenance = getattr(service, "_maintenance", None)
            if maintenance is not None:
                payload.update(maintenance._diagnostic_payload())
                payload["participant"] = maintenance.participant.to_dict()
                payload["operational_retirement_confirmed"] = maintenance.terminated
            elif callable(getattr(service, "maintenance_diagnostics", None)):
                payload["service_diagnostics"] = service.maintenance_diagnostics(None, None)
        elif command.command_type == "initialize_session":
            preparation = service.prepare_session(command.session_id)
            if not preparation.ready:
                raise RuntimeError(preparation.reason)
            report = preparation.to_dict()
            report.update(component_id=boundary.component_id, component_type=boundary.component_type)
            payload = {"preparation": report}
        elif command.command_type == "abort_session_initialization":
            payload = {"confirmed": service.abort_session_initialization(command.session_id)}
            if payload["confirmed"] is not True:
                raise RuntimeError("Participant cleanup is unconfirmed")
        else:
            raise ValueError(f"Unsupported service command: {command.command_type}")
        result = _participant_result(boundary, command, True, None, payload)
    except Exception as error:
        result = _participant_result(boundary, command, False, str(error), {})
    if command.command_type not in _TRANSIENT_READS:
        results[command.command_id] = result
    return result


async def _complete_maintenance_delivery(boundary, command, result):
    """Join dependent confirmation only for the exact result already published and ACKed."""
    if (command.session_id is not None or command.target_id != boundary.component_id
            or command.command_type not in {"stop", "kill", "cancel", "prepare_stop"}):
        return
    interface = getattr(boundary, "_maintenance_owner", None)
    if (interface is not None and result is not None and result.success
            and command.command_type in {"stop", "kill"}
            and result.payload.get("termination_confirmed") is True):
        retained = boundary._pending_dependent_deliveries.get(command.command_id)
        if retained is not None and (retained[0].to_dict() != command.to_dict()
                or retained[1].to_dict() != result.to_dict()):
            raise RuntimeError("Conflicting retirement delivery identity")
        boundary._pending_dependent_deliveries[command.command_id] = (command, result)
        if boundary._close_task is not None or command.command_id in boundary._maintenance_delivery_tasks:
            return

        async def complete():
            try:
                # Ingestor reads this owner back through the same subscription.
                # Release the callback, but retain delivery and exit obligations.
                await interface.complete_retirement(command, result)
                await boundary._retire_delivery_interests()
                observer = boundary.maintenance_command_handled
                if observer is not None:
                    observer(command, result)
                boundary._pending_dependent_deliveries.pop(command.command_id, None)
            except Exception:
                logger.exception("Retirement delivery remains unconfirmed; process retained")
            finally:
                boundary._maintenance_delivery_tasks.pop(command.command_id, None)

        boundary._maintenance_delivery_tasks[command.command_id] = asyncio.create_task(complete())
        return
    observer = getattr(boundary, "maintenance_command_handled", None)
    if observer is not None:
        observer(command, result)


def _logical_command(command):
    # Recipient lifetime fences delivery, not logical command identity. Keep the
    # Controller lifetime in command history to preserve original ownership.
    if command.issuer_type == "controller":
        return replace(command, receiver_instance_id=None)
    return replace(command, issuer_type=None, controller_instance_id=None,
                   controller_claim_revision=None, receiver_instance_id=None)


async def _subscribe_participant_commands(boundary: NatsCommunicationBoundary, receive: Callable) -> tuple[Subscription, Subscription]:
    async with boundary._participant_command_lock:
        for subject in (f"messages.*.command.{boundary.component_type}.{boundary.component_id}.*",
                        f"messages.command.{boundary.component_type}.{boundary.component_id}.*"):
            existing = boundary._participant_command_subscriptions.get(subject)
            if existing is not None and not getattr(existing, "_closed", False) and getattr(existing, "active", True):
                continue
            async def handled(message):
                result = await boundary._receive_authorized_command(receive, message)
                command = _logical_command(RuntimeCommandMessage.from_dict(json.loads(message.data.decode("utf-8"))))
                await _complete_maintenance_delivery(boundary, command, result)

            durable = "commands_" + sha256(subject.encode()).hexdigest()[:32]
            options = {"stream": "LAB_COMMANDS", "durable": durable,
                       "config": ConsumerConfig(deliver_policy=DeliverPolicy.ALL,
                           ack_policy=AckPolicy.EXPLICIT, max_ack_pending=1, mem_storage=False)}
            # Retain each completed installation immediately. Failed SDK-local
            # construction uses the same cleanup boundary as command results.
            subscription = await boundary._subscribe_jetstream(subject, handled, **options)
            boundary._participant_command_subscriptions[subject] = subscription
        if boundary._core_read_subscription is None:
            async def read(message):
                command = RuntimeCommandMessage.from_dict(json.loads(message.data))
                if (command.command_type not in _TRANSIENT_READS
                        or message.subject != f"runtime_read.{boundary.component_type}.{boundary.component_id}.{command.command_type}"
                        or not message.reply.startswith("_INBOX.")):
                    return
                token = _core_command_reply.set((id(boundary), message.reply))
                try:
                    await boundary._receive_authorized_command(receive, _CoreCommandDelivery(message))
                finally:
                    _core_command_reply.reset(token)
            boundary._core_read_subscription = await boundary._require_client().subscribe(
                f"runtime_read.{boundary.component_type}.{boundary.component_id}.*", cb=read)
            await boundary.flush()
        return tuple(boundary._participant_command_subscriptions.values())


class NatsSynchronizationManagerCommunication:
    """Measure clocks over NATS; SynchronizationManager retains all timing decisions."""

    def __init__(self, boundary: NatsCommunicationBoundary, synchronization_manager: SynchronizationManager) -> None:
        self._boundary = boundary
        self._synchronization_manager = synchronization_manager
        boundary._runtime_service = synchronization_manager
        self._results_by_command_id = {}
        self._commands_by_id = {}
        self._command_lock = asyncio.Lock()
        self._runtime_lock = asyncio.Lock()
        self._assessment_task = None
        self._measurement_intervals = {}
        self._subscriptions = ()
        self._published_timing_evidence: dict[str, set[str]] = {}
        self._timing_publication_progress: dict[str, list[int]] = {}

    async def _measure_node(self, session_id, node_id, *, replace_mapping, measurement_end_session_time_s=None):
        owner = self._synchronization_manager
        config = owner.distributed_configuration
        requester = NatsControllerCommunication(self._boundary)
        node = RuntimeParticipant("acquisition_node", node_id)
        exchanges = []
        sequence = owner._measured_mapping_quality.get(node_id, {}).get("assessment_sequence")
        try:
            for _ in range(config.exchanges):
                sent = owner.current_session_time_s
                if measurement_end_session_time_s is not None and sent >= measurement_end_session_time_s:
                    if exchanges:
                        owner.mark_synchronization_unavailable(session_id, node_id, self._boundary.component_id,
                            "Periodic measurement interval ended before the complete batch", exchanges=exchanges)
                    return None
                result = await requester.request_runtime_command(node, "read_local_time", session_id,
                                                                {}, config.result_window_s)
                received = owner.current_session_time_s
                if (result is None or result.success is not True
                        or result.payload.get("acquisition_node_id") != node_id):
                    raise RuntimeError(f"Cross-clock exchange unconfirmed: {node_id}")
                exchanges.append({"sent_session_time_s": sent,
                    "received_local_time_s": result.payload["received_local_time_s"],
                    "sent_local_time_s": result.payload["sent_local_time_s"],
                    "local_clock_resolution_s": result.payload["local_clock_resolution_s"],
                    "received_session_time_s": received})
            quality = owner.assess_cross_clock_exchanges(session_id, node_id, exchanges,
                            replace_mapping=replace_mapping, source_id=self._boundary.component_id)
            await self._deliver_quality(session_id, node, quality)
            return quality
        except (Exception, asyncio.CancelledError) as error:
            latest = owner._measured_mapping_quality.get(node_id, {})
            # Owner validation already records rejected batches. Transport failures
            # and cancellation must also retain the actually received partial batch.
            if latest.get("assessment_sequence") == sequence or latest.get("acceptable"):
                owner.mark_synchronization_unavailable(session_id, node_id, self._boundary.component_id,
                    f"{type(error).__name__}: {error}", exchanges=exchanges)
            raise

    async def _deliver_quality(self, session_id, node, quality):
        result = await NatsControllerCommunication(self._boundary).request_runtime_command(
            node, "accept_synchronization_quality", session_id, {"quality": quality},
            self._synchronization_manager.distributed_configuration.result_window_s)
        if result is None or result.success is not True or result.payload.get("confirmed") is not True:
            raise RuntimeError("Node mapping/quality acceptance is unconfirmed")

    async def _publish_timing_message(self, message):
        """Advance Session publication progress only after durable stream confirmation."""
        published = self._published_timing_evidence.setdefault(message.session_id, set())
        if message.evidence_id not in published:
            await self._boundary.publish_evidence(message)
            published.add(message.evidence_id)

    async def _publish_timing(self, session_id):
        progress = self._timing_publication_progress.setdefault(session_id, [0, 0])
        mapping_end, quality_end, messages = self._synchronization_manager._timing_publication_batch(
            session_id, self._boundary.component_id, mapping_start=progress[0], quality_start=progress[1],
            published_ids=self._published_timing_evidence.get(session_id, ()))
        for history, position, message in messages:
            await self._publish_timing_message(message)
            progress[history] = position
        progress[:] = [mapping_end, quality_end]

    async def _periodic_assessment(self, session_id):
        owner = self._synchronization_manager
        while owner.is_running and owner._prepared_session_id == session_id:
            await asyncio.sleep(owner.distributed_configuration.assessment_interval_s)
            try:
                async with self._runtime_lock:
                    if not owner.is_running or owner._prepared_session_id != session_id:
                        return
                    for node_id, interval in tuple(self._measurement_intervals.items()):
                        if owner.current_session_time_s >= interval[1]:
                            del self._measurement_intervals[node_id]
                            continue
                        try:
                            await self._measure_node(session_id, node_id,
                                replace_mapping=owner._mapping_renewal_due(node_id),
                                measurement_end_session_time_s=interval[1])
                        except Exception:
                            quality = owner._measured_mapping_quality[node_id]
                            try:
                                await self._deliver_quality(session_id, RuntimeParticipant("acquisition_node", node_id), quality)
                            except Exception:
                                logger.warning("Synchronization quality delivery unconfirmed for %s", node_id)
                    # Publication retries are independent of measurement eligibility.
                    await self._publish_timing(session_id)
            except Exception:
                logger.exception("Periodic synchronization cycle failed; evidence retained for the next configured assessment")

    async def close(self) -> None:
        """Release transport subscriptions and assessment tasks without altering Session lifecycle."""
        if self._assessment_task is not None:
            self._assessment_task.cancel()
            try:
                await self._assessment_task
            except asyncio.CancelledError:
                pass
            self._assessment_task = None
        for subscription in self._subscriptions:
            await subscription.unsubscribe()
        self._subscriptions = ()

    async def subscribe_commands(self) -> tuple[Subscription, Subscription]:
        async def execute(message: Any) -> RuntimeCommandResultMessage | None:
            command = _logical_command(RuntimeCommandMessage.from_dict(json.loads(message.data.decode("utf-8"))))
            if command.target_id != self._boundary.component_id:
                await message.ack()
                return
            owner = self._synchronization_manager
            identity = command.to_dict()
            identity["payload"] = {k: v for k, v in command.payload.items() if k != "request_nonce"}
            try:
                previous = self._results_by_command_id.get(command.command_id)
                if previous is not None and self._commands_by_id.get(command.command_id) != identity:
                    raise ValueError("Conflicting synchronization command identity")
                if command.command_type == "stop_runtime" and previous is None:
                    if command.session_id != owner._prepared_session_id:
                        raise ValueError("Synchronization command Session mismatch")
                    # The periodic task may own the runtime lock while awaiting NATS.
                    # Serialize commands, but leave that lock free until cancellation finishes.
                    task = self._assessment_task
                    if task is not None:
                        task.cancel()
                        try:
                            await task
                        except asyncio.CancelledError:
                            pass
                        self._assessment_task = None
                async with self._runtime_lock:
                    if previous is not None and command.command_type != "read_session_time":
                        result = previous
                    elif command.command_type in {"start_runtime", "assess_synchronization", "resynchronize"}:
                        if owner._prepared_session_id != command.session_id:
                            raise ValueError("Synchronization command Session mismatch")
                        node_ids = command.payload["node_ids"]
                        if (not isinstance(node_ids, list) or not node_ids or len(set(node_ids)) != len(node_ids)
                                or any(not isinstance(n, str) or not n for n in node_ids)):
                            raise ValueError("Explicit unique AcquisitionNode identities are required")
                        from math import isfinite
                        duration = command.payload.get("measurement_duration_s")
                        retiring = "retire_measurements_started_at_s" in command.payload
                        if "measurement_duration_s" in command.payload and (
                                command.command_type != "assess_synchronization" or retiring
                                or type(duration) not in (int, float) or not isfinite(duration) or duration <= 0):
                            raise ValueError("Explicit positive finite measurement duration required")
                        if retiring:
                            start = command.payload["retire_measurements_started_at_s"]
                            if (command.command_type != "assess_synchronization"
                                    or type(start) not in (int, float) or not isfinite(start)):
                                raise ValueError("Exact measurement interval start required")
                            for node_id in node_ids:
                                interval = self._measurement_intervals.get(node_id)
                                if interval is not None and interval[0] == start:
                                    del self._measurement_intervals[node_id]
                            result = _participant_result(self._boundary, command, True, None,
                                {"measurements_retired": True, "session_time_s": owner.current_session_time_s})
                        else:
                            if command.command_type == "start_runtime":
                                owner.start_distributed_session(command.session_id)
                            if self._assessment_task is None or self._assessment_task.done():
                                self._assessment_task = asyncio.create_task(self._periodic_assessment(command.session_id))
                            qualities = []
                            for node_id in node_ids:
                                qualities.append(await self._measure_node(command.session_id, node_id,
                                    replace_mapping=command.command_type != "assess_synchronization"
                                        or duration is not None and owner._mapping_renewal_due(node_id)))
                            await self._publish_timing(command.session_id)
                            start = owner.current_session_time_s
                            acceptable = all(q["acceptable"] for q in qualities)
                            bounds = {}
                            if duration is not None and acceptable:
                                bounds = {node: owner._deadline_crossing_bound(node, start + duration)
                                          for node in node_ids}
                                self._measurement_intervals.update({node: (start, end) for node, end in bounds.items()})
                            result = _participant_result(self._boundary, command, acceptable,
                                None if acceptable else "Synchronization quality is unacceptable",
                                {"qualities": qualities, "session_time_s": start,
                                 "measurement_end_session_time_s": bounds})
                    elif command.command_type == "read_session_time":
                        if owner._prepared_session_id != command.session_id or not owner.is_running:
                            raise RuntimeError("Current Session clock is unavailable")
                        result = _participant_result(self._boundary, command, True, None,
                            {**owner.read_synchronization_status(command.session_id),
                             "source_id": self._boundary.component_id})
                    elif command.command_type == "stop_runtime":
                        self._measurement_intervals.clear()
                        await owner.complete_session_evidence_publication(command.session_id,
                            source_id=self._boundary.component_id, publisher=self._publish_timing_message)
                        result = _participant_result(self._boundary, command, True, None,
                                                     {"session_time_s": owner.current_session_time_s})
                    elif command.command_type == "release_session":
                        if set(command.payload) != {"request_nonce", "ingestor_participant", "result_window_s"}:
                            raise ValueError("Synchronization release requires an explicit receiving owner")
                        from math import isfinite
                        window = command.payload["result_window_s"]
                        if type(window) not in {int, float} or not isfinite(window) or window <= 0:
                            raise ValueError("Synchronization release requires a positive finite result window")
                        participant = RuntimeParticipant.from_dict(command.payload["ingestor_participant"])
                        if participant.component_type != "ingestor":
                            raise ValueError("Synchronization release requires the Ingestor identity")
                        messages = tuple(m for m in (*owner._mapping_publication_evidence.values(),
                            *owner._distributed_evidence) if m.session_id == command.session_id)
                        requests = NatsControllerCommunication(self._boundary)
                        for evidence in messages:
                            acceptance = await requests.request_persistence_command(participant,
                                "read_runtime_evidence_acceptance", command.session_id,
                                {"evidence": evidence.to_dict()}, command.payload["result_window_s"],
                                command_id=json.dumps([command.session_id, evidence.evidence_id]))
                            if (acceptance is None or not acceptance.success
                                    or acceptance.payload.get("durable_acceptance_confirmed") is not True):
                                raise RuntimeError("Synchronization evidence durable acceptance is unconfirmed")
                        released = owner.release_session(command.session_id, accepted_evidence=messages)
                        if released:
                            self._published_timing_evidence.pop(command.session_id, None)
                            self._timing_publication_progress.pop(command.session_id, None)
                        result = _participant_result(self._boundary, command, released, None,
                            {"session_id": command.session_id, "released": released})
                    elif command.command_type == "initialize_session" and "synchronization_configuration" in command.payload:
                        preparation = owner.prepare_session(command.session_id)
                        owner.configure_distributed_session(command.session_id, command.payload["synchronization_configuration"])
                        report = preparation.to_dict()
                        report.update(component_id=self._boundary.component_id, component_type=self._boundary.component_type)
                        result = _participant_result(self._boundary, command, preparation.ready, preparation.reason,
                                                     {"preparation": report})
                    else:
                        result = (await _execute_maintenance_command(self._boundary, owner, command)
                            if command.command_type in ({"stop", "kill", "cancel", "prepare_stop", "check_stop_readiness"} | SERVICE_RECOVERY_COMMAND_TYPES | DEPENDENT_MAINTENANCE_COMMANDS)
                            else _execute_service_command(self._boundary, owner, command, self._results_by_command_id))
                    if command.command_type not in _TRANSIENT_READS:
                        self._results_by_command_id[command.command_id] = result
                        self._commands_by_id[command.command_id] = deepcopy(identity)
            except Exception as error:
                result = _participant_result(self._boundary, command, False, f"{type(error).__name__}: {error}", {})
            if "request_nonce" in command.payload:
                result = replace(result, payload={**result.payload, "request_nonce": command.payload["request_nonce"]})
            await self._boundary.publish_command_result(result, command.command_type)
            await message.ack()
            return result

        async def receive(message: Any) -> RuntimeCommandResultMessage | None:
            async with self._command_lock:
                return await execute(message)

        self._subscriptions = await _subscribe_participant_commands(self._boundary, receive)
        return self._subscriptions


async def _execute_maintenance_command(boundary, service, command):
    interface = getattr(service, "_maintenance", None)
    if interface is not None:
        boundary._maintenance_owner = interface
    if interface is None:
        from uuid import uuid4
        return RuntimeCommandResultMessage(uuid4().hex, command.command_id, command.session_id,
                    command.target_id, command.source_id, "failed", False,
                    "Individual-service maintenance is not configured", {"outcome": "failed", "termination_confirmed": False})
    if interface.evidence_publisher is None:
        interface.evidence_publisher = boundary.publish_evidence
    result = await interface.execute_command(command)
    # Recovery returns owner evidence rather than _result(); retain transport correlation.
    return replace(result, controller_instance_id=command.controller_instance_id,
        payload={**result.payload, "request_nonce": command.payload.get("request_nonce")})


class NatsServiceMaintenanceCommunication:
    """Service-owned startup/readiness integration and participant-scoped maintenance."""

    def __init__(self, boundary: NatsCommunicationBoundary, maintenance, *,
                 startup_participants: Iterable[RuntimeParticipant] | None = None,
                 startup_result_window_s: float | None = None):
        if (maintenance.participant.component_id != boundary.component_id
                or maintenance.participant.component_type != boundary.component_type):
            raise ValueError("Maintenance participant does not match communication boundary")
        self._boundary = boundary
        self._maintenance = maintenance
        boundary._maintenance_owner = maintenance
        self._readiness_subscriptions = ()
        self._request_subscription = None
        self._requests = NatsControllerCommunication(boundary)
        self._startup_status = None
        self._completed_registration = None
        self._subscription_lock = asyncio.Lock()
        self._result_observer = None
        if maintenance.participant.component_type != "controller" and (
                startup_participants is not None or startup_result_window_s is not None):
            raise ValueError("Startup participant reconciliation belongs to Controller")
        self._startup_participants = (tuple(maintenance.dependency_readiness)
            if startup_participants is None else tuple(startup_participants))
        self._startup_result_window_s = startup_result_window_s
        if maintenance.evidence_publisher is None:
            maintenance.evidence_publisher = boundary.publish_evidence

    async def start(self) -> dict[str, Any]:
        """Subscribe/announce startup and reconcile Controller's known remote participants."""
        async with self._subscription_lock:
            status = await self._start()
        if self._maintenance._dependent_delivery_required:
            await self._maintenance.register_ingestor_dependency(refresh=False)
            await self._registration_completed()
            status = self._startup_status
        return status

    async def _registration_completed(self):
        """Complete startup once for the confirmed binding, never during maintenance."""
        maintenance = self._maintenance
        maintenance._require_registration_admission(False)
        if self._startup_status is None or self._request_subscription is None:
            raise RuntimeError("Startup observation is not installed")
        subscription = self._request_subscription
        binding = dict(maintenance._dependency_registration)
        if self._completed_registration == binding:
            return
        # Reconciliation itself observes readiness. Suppress reentrant completion
        # for the same binding, but permit a later attempt if completion fails.
        self._completed_registration = binding
        try:
            _deployment_diagnostic("startup.readiness-publication", source=maintenance.participant.component_id)
            status = await self.publish_readiness()
            if status is None:
                raise RuntimeError("Startup readiness completion is unavailable")
            if maintenance.participant.component_type == "controller":
                started = monotonic()
                _deployment_diagnostic("startup.reconciliation", source=maintenance.participant.component_id)
                status["reconciliation"] = await maintenance.service.reconcile_outcomes(
                    participants=self._startup_participants, communication=self._requests,
                    result_window_s=self._startup_result_window_s)
                reconciliation = status["reconciliation"]
                _deployment_diagnostic("startup.reconciliation-result", source=maintenance.participant.component_id,
                    unresolved_count=len(reconciliation.get("findings", {}).get("unresolved", [])),
                    outcome="findings_preserved" if reconciliation.get("archival_confirmed") else "findings_preservation_unconfirmed",
                    elapsed_s=monotonic() - started)
                for entry in reconciliation.get("findings", {}).get("unresolved", []):
                    participant = entry.get("participant")
                    if isinstance(participant, dict):
                        _deployment_diagnostic("startup.dependency-unconfirmed", target=participant.get("component_id"),
                            outcome="unknown")
            maintenance._require_registration_admission(False)
            if (maintenance._dependency_registration != binding or self._completed_registration != binding
                    or self._request_subscription is not subscription):
                raise RuntimeError("Startup registration completion was superseded")
            self._startup_status = status
        except BaseException:
            if self._completed_registration == binding:
                self._completed_registration = None
            raise

    async def _resume_registration(self, participant, payload):
        maintenance = self._maintenance
        if not maintenance._dependent_delivery_required or participant != maintenance._framework_ingestor:
            return
        identity = payload.get("operational_instance_id") if isinstance(payload, dict) else None
        if not maintenance.observe_ingestor_instance(identity) or self._startup_status is None:
            return
        if (maintenance._dependency_registration is not None
                and self._completed_registration == maintenance._dependency_registration):
            return
        try:
            await maintenance.register_ingestor_dependency(refresh=False)
            await self._registration_completed()
        except Exception as error:
            logger.warning("Ingestor registration remains unconfirmed (%s)", type(error).__name__)

    async def _start(self):
        if self._maintenance.participant.component_type == "controller":
            self._maintenance.service._validate_participant_reconciliation(
                self._startup_participants, self._startup_result_window_s)
        if not self._boundary.check_ready().ready:
            raise ConnectionError("Required NATS startup connection is not ready")
        if self._maintenance.terminated or self._maintenance._closeout_started:
            raise RuntimeError("Service must satisfy existing operational reuse protections")
        if self._request_subscription is not None or self._readiness_subscriptions:
            if self._startup_status is None:
                raise RuntimeError("Subscription cleanup remains unconfirmed")
            from copy import deepcopy
            return deepcopy(self._startup_status)
        subscriptions = []
        observer = None
        try:
            for participant in self._maintenance.dependency_readiness:
                async def receive(evidence, participant=participant):
                    if getattr(self._boundary, "_dependency_result_observer", None) is not observer:
                        return
                    if (evidence.session_id is not None or evidence.evidence_type != "service_readiness"
                            or evidence.source_id != participant.component_id
                            or evidence.payload.get("participant") != participant.to_dict()):
                        report = None
                    else:
                        report = self._readiness_report(participant, evidence.payload.get("service_readiness"))
                    changed = self._maintenance.receive_dependency_readiness(participant, report)
                    if report is not None:
                        await self._resume_registration(participant, evidence.payload)
                    if changed:
                        await self.publish_readiness()
                subscriptions.append(await self._boundary.subscribe_readiness_announcements(participant, receive))
                self._readiness_subscriptions = tuple(subscriptions)
            self._request_subscription = await self._requests.subscribe_command_results(None)
            subscription = self._request_subscription

            def observer(participant, command_type):
                with self._maintenance._admission_lock:
                    if (self._request_subscription is not subscription
                            or getattr(self._boundary, "_dependency_result_observer", None) is not observer):
                        return None
                    # Later checks also supersede earlier pending checks, regardless of delivery order.
                    if (command_type == "check_readiness"
                            and participant in self._maintenance._dependency_readiness_versions):
                        self._maintenance._dependency_readiness_versions[participant] += 1
                    version = self._maintenance._dependency_readiness_versions.get(participant)

                async def observe(command_type, result):
                    if (self._request_subscription is subscription
                            and getattr(self._boundary, "_dependency_result_observer", None) is observer):
                        await self._observe_dependency_result(participant, command_type, result, version)
                return observe

            self._result_observer = observer
            self._boundary._dependency_result_observer = observer
            self._startup_status = await self._maintenance.announce_readiness(startup=True)
            await self.publish_readiness()
            if (self._maintenance.participant.component_type == "controller"
                    and not self._maintenance._dependent_delivery_required):
                self._startup_status["reconciliation"] = await self._maintenance.service.reconcile_outcomes(
                    participants=self._startup_participants, communication=self._requests,
                    result_window_s=self._startup_result_window_s)
            return self._startup_status
        except BaseException:
            try:
                await self._close()
            except Exception as error:
                logger.warning("Startup subscription cleanup remains unconfirmed: %s", error)
            raise

    async def close(self) -> None:
        """Release these communication subscriptions without terminating or restarting a service."""
        async with self._subscription_lock:
            await self._close()

    async def _close(self):
        self._startup_status = None
        try:
            for subscription in self._readiness_subscriptions:
                await subscription.unsubscribe()
                self._readiness_subscriptions = tuple(s for s in self._readiness_subscriptions if s is not subscription)
            if self._request_subscription is not None:
                await self._request_subscription.unsubscribe()
                self._request_subscription = None
        finally:
            self._completed_registration = None
            if getattr(self._boundary, "_dependency_result_observer", None) is self._result_observer:
                self._boundary._dependency_result_observer = None
                for participant in self._maintenance.dependency_readiness:
                    self._maintenance.receive_dependency_readiness(participant, None)

    async def publish_readiness(self) -> dict[str, Any] | None:
        """Publish meaningful changes using the service's existing producer-evidence path."""
        if (self._startup_status is None or self._maintenance.terminated
                or self._maintenance._closeout_started or self._maintenance._attempt is not None
                or getattr(self._maintenance.service, "_framework_shutdown_active", False)):
            return None
        return await self._maintenance.announce_readiness()

    @staticmethod
    def _readiness_report(participant, data):
        if not isinstance(data, dict):
            return None
        try:
            report = ServiceReadiness(**data)
        except TypeError:
            return None
        if (report.component_id != participant.component_id or report.component_type != participant.component_type
                or type(report.ready) is not bool or type(report.required) is not bool or not isinstance(report.reason, str)):
            return None
        return report

    @service_operation()
    async def request_dependency_command(
        self, participant: RuntimeParticipant, command_type: str,
        session_id: str | None, payload: dict[str, Any], result_window_s: float,
    ) -> RuntimeCommandResultMessage | None:
        """Reuse correlated requests; unconfirmed communication invalidates only current availability."""
        if participant not in self._maintenance.dependency_readiness:
            raise ValueError("Dependency is not configured for this service")
        if command_type != "check_readiness":
            self._maintenance._require_registration_admission(False)
            if self._maintenance._dependent_delivery_required and self._maintenance._dependency_registration is None:
                raise RuntimeError("Operational admission requires confirmed Ingestor dependent registration")
        if self._request_subscription is None or self._startup_status is None:
            raise RuntimeError("Startup communication subscriptions are not active")
        subscription = self._request_subscription
        result = await self._requests.request_command(participant, command_type, session_id, payload, result_window_s)
        if self._request_subscription is not subscription:
            raise RuntimeError("Dependency request belongs to an earlier communication binding")
        return result

    async def _observe_dependency_result(self, participant, command_type, result, observation_version):
        if participant not in self._maintenance.dependency_readiness:
            return
        if result is None or command_type == "check_readiness":
            report = None
            if result is not None and result.success:
                data = result.payload.get("service_readiness")
                if participant.component_type == "acquisition_node":
                    node = result.payload.get("acquisition_node_readiness")
                    if isinstance(node, dict) and node.get("node_id") == participant.component_id and type(node.get("ready")) is bool:
                        data = ServiceReadiness(participant.component_id, participant.component_type,
                            True, node["ready"], "ready" if node["ready"] else "node_prerequisites_unready").to_dict()
                report = self._readiness_report(participant, data)
            with self._maintenance._admission_lock:
                # A confirmed response must not replace observations made since its request began.
                if (report is not None and observation_version !=
                        self._maintenance._dependency_readiness_versions[participant]):
                    return
                changed = self._maintenance.receive_dependency_readiness(participant, report)
            if report is not None:
                await self._resume_registration(participant, result.payload)
            if changed:
                await self.publish_readiness()

    async def check_dependency_readiness(self, participant: RuntimeParticipant,
                                         result_window_s: float) -> ServiceReadiness | None:
        """Explicit operational check; never triggered redundantly by a fresh announcement."""
        await self.request_dependency_command(participant, "check_readiness", None, {}, result_window_s)
        return self._maintenance.dependency_readiness[participant]

    async def subscribe_commands(self) -> tuple[Subscription, Subscription]:
        """Use existing JetStream command subscriptions and command-result publication."""
        async def receive(message):
            command = _logical_command(RuntimeCommandMessage.from_dict(json.loads(message.data.decode("utf-8"))))
            if command.target_id != self._boundary.component_id:
                await message.ack()
                return
            if command.command_type == "check_readiness":
                try:
                    if not self._boundary.check_ready().ready:
                        raise ConnectionError("Required NATS connection is not ready")
                    payload = self._maintenance._readiness_payload()
                    if payload["service_readiness"] is None:
                        raise RuntimeError(payload.get("readiness_error", "Current readiness is unknown"))
                    result = _participant_result(self._boundary, command, True, None, payload)
                except Exception as error:
                    result = _participant_result(self._boundary, command, False, str(error), {})
            else:
                result = await self._maintenance.execute_command(command)
            await self._boundary.publish_command_result(result, command.command_type)
            await message.ack()
            return result
        return await _subscribe_participant_commands(self._boundary, receive)
