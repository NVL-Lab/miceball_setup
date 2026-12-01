"""Runtime session lifecycle model."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from copy import deepcopy
from math import isfinite
from pathlib import Path
from typing import Any, ClassVar, Iterable, TYPE_CHECKING

from lab_sync_acquisition.acquisition_health import AcquisitionHealthPolicy
from lab_sync_acquisition.communication import RuntimeParticipant
from lab_sync_acquisition.device import DeviceDeclaration
from lab_sync_acquisition.device_adapter import DeviceReadiness
from lab_sync_acquisition.service_readiness import ServiceReadiness
from lab_sync_acquisition.local_storage import LocalStorageManager

if TYPE_CHECKING:
    from lab_sync_acquisition.acquisition_node import AcquisitionNode


class SessionState(str, Enum):
    """Accepted Phase 1 session lifecycle states."""

    CREATED = "created"
    INITIALIZED = "initialized"
    RUNNING = "running"
    STOPPING = "stopping"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"


@dataclass(frozen=True)
class SessionConfig:
    """Accepted configuration for one Session run."""

    selected_devices: list[DeviceDeclaration] | None
    storage_location: str | None  # Approved final scientific-artifact destination identity.
    protocol_plan: Any | None
    error_evidence_location: str | None = None  # Historical configurations only; no Session destination is required.
    session_id: str | None = None
    session_parameters: dict[str, Any] | None = None
    device_configurations: dict[str, Any] | None = None
    synchronization_configuration: dict[str, Any] | None = None
    acquisition_configuration: dict[str, Any] | None = None
    acquisition_health_policies: tuple[AcquisitionHealthPolicy, ...] = ()
    ingestion_configuration: dict[str, Any] | None = None
    storage_configuration: dict[str, Any] | None = None
    protocol_reference: Any | None = None
    expected_runtime_participants: tuple[RuntimeParticipant, ...] = ()
    local_storage_roots: dict[str, str] | None = None

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            object.__setattr__(self, name, deepcopy(getattr(self, name)))

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-like plain-data representation."""

        return deepcopy({
            "session_id": self.session_id,
            "local_storage_roots": self.local_storage_roots,
            "selected_devices": (
                [
                    device.to_dict()
                    for device in self.selected_devices
                ]
                if self.selected_devices is not None
                else None
            ),
            "storage_location": self.storage_location,
            "protocol_plan": self.protocol_plan,
            **({"error_evidence_location": self.error_evidence_location} if self.error_evidence_location is not None else {}),
            "session_parameters": self.session_parameters,
            "device_configurations": self.device_configurations,
            "synchronization_configuration": self.synchronization_configuration,
            "acquisition_configuration": self.acquisition_configuration,
            "acquisition_health_policies": [
                policy.to_dict()
                for policy in self.acquisition_health_policies
            ],
            "ingestion_configuration": self.ingestion_configuration,
            "storage_configuration": self.storage_configuration,
            "protocol_reference": self.protocol_reference,
            "expected_runtime_participants": [
                participant.to_dict()
                for participant in self.expected_runtime_participants
            ],
        })


@dataclass(frozen=True)
class ReadinessCheck:
    """Recorded result for a lifecycle readiness condition."""

    name: str
    status: str
    reason: str
    sequence: int

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-like plain-data representation."""

        return {
            "name": self.name,
            "status": self.status,
            "reason": self.reason,
            "sequence": self.sequence,
        }


@dataclass(frozen=True)
class LifecycleTransition:
    """Recorded lifecycle state transition."""

    from_state: SessionState
    to_state: SessionState
    sequence: int
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-like plain-data representation."""

        return {
            "from_state": self.from_state.value,
            "to_state": self.to_state.value,
            "sequence": self.sequence,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ExpectedParticipant:
    """Plain-data declaration of expected Experiment contribution."""

    participant_id: str
    participant_type: str
    expected_contribution: str
    required: bool

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-like plain-data representation."""

        return {
            "participant_id": self.participant_id,
            "participant_type": self.participant_type,
            "expected_contribution": self.expected_contribution,
            "required": self.required,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExpectedParticipant:
        """Reconstruct a declaration from its plain-data representation."""

        return cls(
            participant_id=data["participant_id"],
            participant_type=data["participant_type"],
            expected_contribution=data["expected_contribution"],
            required=data["required"],
        )


@dataclass(frozen=True)
class ScientificOutputSelection:
    """Explicit reference to a declared product, without schema or format overrides."""

    source_device_id: str
    source_node_id: str
    data_product_id: str

    def __post_init__(self) -> None:
        for name in ("source_device_id", "source_node_id", "data_product_id"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise ValueError(f"{name} must be a nonempty string")

    def to_dict(self) -> dict[str, Any]:
        """Return only the selected product's existing identities."""
        return {
            "source_device_id": self.source_device_id,
            "source_node_id": self.source_node_id,
            "data_product_id": self.data_product_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScientificOutputSelection:
        """Reconstruct an explicit output selection from plain data."""
        return cls(**data)


@dataclass(frozen=True)
class ExperimentConfiguration:
    """Explicit duration, operating overrides and all-inclusive destination budgets."""

    duration_s: float
    recording_budgets: dict[str, int] | None = None
    preservation_budget_bytes: int | None = None
    device_configurations: dict[str, dict[str, dict[str, Any]]] | None = None
    participating_devices: dict[str, list[str]] | None = None

    def __post_init__(self) -> None:
        if type(self.duration_s) not in (int, float) or not isfinite(self.duration_s) or self.duration_s <= 0:
            raise ValueError("Experiment duration_s must be positive and finite")
        budgets = self.recording_budgets
        if budgets is not None and (not isinstance(budgets, dict) or any(
                not isinstance(key, str) or not key or type(value) is not int or value < 0
                for key, value in budgets.items())):
            raise ValueError("Recording budgets require node identities and nonnegative byte counts")
        value = self.preservation_budget_bytes
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("Preservation budget must be a nonnegative byte count")
        overrides = self.device_configurations
        if overrides is not None and (not isinstance(overrides, dict) or any(
                not isinstance(node, str) or not node or not isinstance(devices, dict) or any(
                    not isinstance(device, str) or not device or not isinstance(parameters, dict)
                    for device, parameters in devices.items()) for node, devices in overrides.items())):
            raise ValueError("Operating overrides must identify nodes, devices and parameter dictionaries")
        object.__setattr__(self, "recording_budgets", deepcopy(budgets))
        object.__setattr__(self, "device_configurations", deepcopy(overrides))
        devices = self.participating_devices
        if devices is not None and (not isinstance(devices, dict) or any(
                not isinstance(node, str) or not node or not isinstance(ids, (list, tuple)) or not ids
                or any(not isinstance(identity, str) or not identity for identity in ids)
                or len(set(ids)) != len(ids) for node, ids in devices.items())):
            raise ValueError("Experiment participation must identify nodes and distinct nonempty device lists")
        object.__setattr__(self, "participating_devices",
                           {node: list(ids) for node, ids in devices.items()} if devices is not None else None)

    def to_dict(self) -> dict[str, Any]:
        return deepcopy({"duration_s": self.duration_s, "recording_budgets": self.recording_budgets,
                         "preservation_budget_bytes": self.preservation_budget_bytes,
                         "device_configurations": self.device_configurations,
                         "participating_devices": self.participating_devices})

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExperimentConfiguration:
        return cls(**data)


@dataclass(frozen=True)
class ExperimentDescriptor:
    """Persistent scientific identity for one Experiment in a Session."""

    experiment_id: str
    details: dict[str, Any] | None = None
    expected_participants: tuple[ExpectedParticipant, ...] = ()
    scientific_outputs: tuple[ScientificOutputSelection, ...] = ()
    configuration: ExperimentConfiguration | None = None

    def __post_init__(self) -> None:
        outputs = tuple(self.scientific_outputs)
        if any(not isinstance(output, ScientificOutputSelection) for output in outputs):
            raise TypeError("scientific_outputs must contain ScientificOutputSelection objects")
        if len(set(outputs)) != len(outputs):
            raise ValueError("Duplicate scientific output selection")
        object.__setattr__(self, "scientific_outputs", outputs)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-like plain-data representation."""

        return {
            "experiment_id": self.experiment_id,
            "details": self.details,
            "configuration": self.configuration.to_dict() if self.configuration is not None else None,
            "scientific_outputs": [output.to_dict() for output in self.scientific_outputs],
            "expected_participants": [
                participant.to_dict()
                for participant in self.expected_participants
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExperimentDescriptor:
        """Reconstruct a descriptor from its plain-data representation."""

        return cls(
            experiment_id=data["experiment_id"],
            details=dict(data["details"]) if data.get("details") is not None else None,
            expected_participants=tuple(
                ExpectedParticipant.from_dict(participant)
                for participant in data.get("expected_participants", ())
            ),
            scientific_outputs=tuple(
                ScientificOutputSelection.from_dict(output)
                for output in data.get("scientific_outputs", ())
            ),
            configuration=(ExperimentConfiguration.from_dict(data["configuration"])
                           if data.get("configuration") is not None else None),
        )


@dataclass(frozen=True)
class ExperimentLifecycleEvidence:
    """Canonical Session-owned evidence for one Experiment lifecycle event."""

    experiment_id: str
    event_type: str
    session_time_s: float | None
    sequence: int
    details: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-like plain-data representation."""

        return {
            "experiment_id": self.experiment_id,
            "event_type": self.event_type,
            "session_time_s": self.session_time_s,
            "sequence": self.sequence,
            "details": self.details,
        }


class SessionLifecycleError(Exception):
    """Raised when a session lifecycle operation is not allowed."""


@dataclass
class Session:
    """Owns lifecycle state and in-memory lifecycle records for one session."""

    session_id: str | None
    configuration: SessionConfig | None
    current_state: SessionState = field(default=SessionState.CREATED, init=False)
    cleanup_occurred: bool = field(default=False, init=False)
    cleanup_sequence: int | None = field(default=None, init=False)
    final_status: dict[str, Any] | None = field(default=None, init=False)
    _transition_history: list[LifecycleTransition] = field(
        default_factory=list, init=False, repr=False
    )
    _readiness_checks: list[ReadinessCheck] = field(
        default_factory=list, init=False, repr=False
    )
    _device_readiness_summary: list[DeviceReadiness] = field(
        default_factory=list, init=False, repr=False
    )
    _service_readiness_checks: list[ServiceReadiness] = field(
        default_factory=list, init=False, repr=False
    )
    _experiment_lifecycle_evidence: list[ExperimentLifecycleEvidence] = field(
        default_factory=list, init=False, repr=False
    )
    _experiment_descriptors: list[ExperimentDescriptor] = field(
        default_factory=list, init=False, repr=False
    )
    _sequence: int = field(default=0, init=False, repr=False)

    def __setattr__(self, name, value):
        if name == "configuration":
            if name in self.__dict__:
                raise AttributeError("Accepted Session configuration cannot be replaced")
            value = deepcopy(value)
        object.__setattr__(self, name, value)

    def __getattribute__(self, name):
        value = object.__getattribute__(self, name)
        # Keep the existing dataclass constructor while exposing only detached
        # configuration values, including nested adapter/product declarations.
        return deepcopy(value) if name == "configuration" else value

    def __delattr__(self, name):
        if name == "configuration":
            raise AttributeError("Accepted Session configuration cannot be deleted")
        object.__delattr__(self, name)

    _ALLOWED_TRANSITIONS: ClassVar[set[tuple[SessionState, SessionState]]] = {
        (SessionState.CREATED, SessionState.INITIALIZED),
        (SessionState.INITIALIZED, SessionState.RUNNING),
        (SessionState.INITIALIZED, SessionState.FAILED),
        (SessionState.RUNNING, SessionState.STOPPING),
        (SessionState.STOPPING, SessionState.COMPLETED),
        (SessionState.STOPPING, SessionState.FAILED),
        (SessionState.STOPPING, SessionState.ABORTED),
    }
    _TERMINAL_STATES: ClassVar[set[SessionState]] = {
        SessionState.COMPLETED,
        SessionState.FAILED,
        SessionState.ABORTED,
    }

    @property
    def transition_history(self) -> tuple[LifecycleTransition, ...]:
        """Recorded lifecycle transitions in sequence order."""

        return tuple(self._transition_history)

    @property
    def readiness_checks(self) -> tuple[ReadinessCheck, ...]:
        """Recorded readiness checks in sequence order."""

        return tuple(self._readiness_checks)

    @property
    def device_readiness_summary(self) -> tuple[DeviceReadiness, ...]:
        """Recorded device readiness evidence supplied during initialization."""

        return tuple(self._device_readiness_summary)

    @property
    def service_readiness_checks(self) -> tuple[ServiceReadiness, ...]:
        """Recorded service readiness evidence supplied during initialization."""

        return tuple(self._service_readiness_checks)

    @property
    def experiment_lifecycle_evidence(
        self,
    ) -> tuple[ExperimentLifecycleEvidence, ...]:
        """Canonical Experiment lifecycle evidence in Session timeline order."""

        return tuple(self._experiment_lifecycle_evidence)

    @property
    def experiment_descriptors(self) -> tuple[ExperimentDescriptor, ...]:
        """Experiment descriptors in first-start order."""

        return deepcopy(tuple(self._experiment_descriptors))

    def ensure_experiment_descriptor(
        self,
        experiment_id: str,
        details: dict[str, Any] | None = None,
        expected_participants: Iterable[ExpectedParticipant] = (),
        *,
        scientific_outputs: Iterable[ScientificOutputSelection] = (),
        configuration: ExperimentConfiguration | None = None,
    ) -> ExperimentDescriptor:
        """Create one descriptor for an Experiment or return the existing one."""

        outputs = tuple(scientific_outputs)
        for descriptor in self._experiment_descriptors:
            if descriptor.experiment_id == experiment_id:
                if configuration != descriptor.configuration:
                    raise ValueError("Experiment configuration conflicts with existing descriptor")
                if outputs and outputs != descriptor.scientific_outputs:
                    raise ValueError("Scientific outputs conflict with existing Experiment descriptor")
                return deepcopy(descriptor)

        descriptor = ExperimentDescriptor(
            experiment_id=experiment_id,
            details=dict(details) if details is not None else None,
            expected_participants=tuple(expected_participants),
            scientific_outputs=outputs,
            configuration=configuration,
        )
        self._experiment_descriptors.append(deepcopy(descriptor))
        return deepcopy(descriptor)

    def record_experiment_lifecycle(
        self,
        experiment_id: str,
        event_type: str,
        session_time_s: float | None,
        details: dict[str, Any] | None = None,
    ) -> ExperimentLifecycleEvidence:
        """Record canonical Experiment lifecycle evidence while Session runs."""

        if self.current_state != SessionState.RUNNING:
            raise SessionLifecycleError(
                "Experiment lifecycle evidence requires Session state 'running'"
            )
        if event_type not in {
            "experiment_start",
            "experiment_stop",
            "experiment_fail",
            "experiment_abort",
        }:
            raise ValueError(f"Unsupported Experiment lifecycle event: {event_type}")
        if event_type == "experiment_start":
            self.check_experiment_can_start(experiment_id)
        evidence = ExperimentLifecycleEvidence(
            experiment_id=experiment_id,
            event_type=event_type,
            session_time_s=session_time_s,
            sequence=self._next_sequence(),
            details=dict(details) if details is not None else None,
        )
        self._experiment_lifecycle_evidence.append(evidence)
        return evidence

    def check_experiment_can_start(self, experiment_id: str) -> None:
        """Reject reuse of a terminal execution identity before preparation starts."""
        if not experiment_id:
            raise ValueError("experiment_id is required")
        if any(evidence.experiment_id == experiment_id and evidence.event_type in {
            "experiment_stop", "experiment_fail", "experiment_abort",
        } for evidence in self._experiment_lifecycle_evidence):
            raise SessionLifecycleError(
                f"Experiment '{experiment_id}' is terminal; another execution requires a new experiment_id"
            )

    def record_service_readiness(self, records: Iterable[ServiceReadiness]) -> None:
        """Preserve service/preparation results in the existing readiness evidence."""
        self._record_service_readiness(records)

    def initialize(
        self,
        device_readiness_summary: Iterable[DeviceReadiness] | None = None,
        service_readiness: Iterable[ServiceReadiness] | None = None,
        *,
        acquisition_nodes: Iterable[AcquisitionNode] = (),
    ) -> None:
        """Move from created to initialized after declaration checks pass."""

        self._ensure_transition_allowed(SessionState.INITIALIZED)
        local_storage_readiness = []
        for node in acquisition_nodes:
            declarations = (self.configuration.selected_devices or ()) if self.configuration else ()
            roots = (self.configuration.local_storage_roots or {}) if self.configuration else {}
            root = roots.get(node.node_id, node.default_local_storage_root)
            manager = node.local_storage_manager
            if root is None and manager is None and not any(d.scientific_products for d in declarations):
                continue
            try:
                if not node.node_id:
                    raise ValueError("Local scientific storage requires explicit AcquisitionNode identity")
                if manager is None:
                    if root is None:
                        raise ValueError("Local scientific storage root is not configured")
                    manager = node.prepare_local_storage(self.session_id, declarations, root)
                elif root is not None and manager.root_path != Path(root):
                    raise ValueError("Attached LocalStorageManager root conflicts with Session configuration")
                node.attach_local_storage_manager(manager, declarations)
                local_storage_readiness.append(manager.check_ready())
            except Exception as error:
                local_storage_readiness.append(ServiceReadiness(
                    node.node_id or "acquisition_node", "local_storage_manager", True, False,
                    f"{type(error).__name__}: {error}",
                ))
        checks = [
            (
                "session_id_exists",
                self.session_id is not None and self.session_id != "",
                "session_id_declared",
            ),
            (
                "configuration_exists",
                self.configuration is not None,
                "configuration_declared",
            ),
            (
                "selected_devices_declared",
                self.configuration is not None
                and self.configuration.selected_devices is not None,
                "selected_devices_declared",
            ),
            (
                "storage_location_declared",
                self.configuration is not None
                and self.configuration.storage_location is not None,
                "storage_location_declared",
            ),
            (
                "protocol_plan_declared",
                self.configuration is not None
                and self.configuration.protocol_plan is not None,
                "protocol_plan_declared",
            ),
        ]
        checks.extend(self._selected_device_declaration_checks())
        device_readiness_failures = self._record_device_readiness_summary(
            device_readiness_summary
        )
        service_readiness_failures = self._record_service_readiness(
            (*tuple(service_readiness or ()), *local_storage_readiness)
        )
        failures = self._record_checks(checks)
        failures.extend(device_readiness_failures)
        failures.extend(service_readiness_failures)
        if failures:
            failed_names = ", ".join(failures)
            raise SessionLifecycleError(
                f"Session cannot initialize; readiness failed: {failed_names}"
            )

        self._transition_to(SessionState.INITIALIZED)

    def start(self) -> None:
        """Move from initialized to running."""

        self._ensure_transition_allowed(SessionState.RUNNING)
        self._transition_to(SessionState.RUNNING)

    def stop(self, reason: str | None = None) -> None:
        """Move from running to stopping."""

        self._transition_to(SessionState.STOPPING, reason=reason)

    def complete(self, reason: str | None = None) -> None:
        """Finalize cleanup and mark the session completed."""

        self._finish(SessionState.COMPLETED, reason)

    def fail(self, reason: str | None = None) -> None:
        """Finalize cleanup and mark the session failed."""

        self._finish(SessionState.FAILED, reason)

    def abort(self, reason: str | None = None) -> None:
        """Finalize cleanup and mark the session aborted."""

        self._finish(SessionState.ABORTED, reason)

    def _finish(self, terminal_state: SessionState, reason: str | None) -> None:
        self._cleanup(terminal_state)
        self.final_status = {
            "state": terminal_state.value,
            "reason": reason,
            "cleanup_occurred": self.cleanup_occurred,
            "sequence": self._next_sequence(),
        }
        self._transition_to(terminal_state, reason=reason)

    def _cleanup(self, terminal_state: SessionState) -> None:
        cleanup_allowed = self.current_state == SessionState.STOPPING or (
            self.current_state == SessionState.INITIALIZED
            and terminal_state == SessionState.FAILED
        )
        if not cleanup_allowed:
            raise SessionLifecycleError(
                "Cleanup requires state 'stopping', or 'initialized' for a "
                f"pre-running failure; got '{self.current_state.value}'"
            )
        if not self.cleanup_occurred:
            self.cleanup_occurred = True
            self.cleanup_sequence = self._next_sequence()

    def _transition_to(
        self, new_state: SessionState, reason: str | None = None
    ) -> None:
        self._ensure_transition_allowed(new_state)

        record = LifecycleTransition(
            from_state=self.current_state,
            to_state=new_state,
            sequence=self._next_sequence(),
            reason=reason,
        )
        self._transition_history.append(record)
        self.current_state = new_state

    def _ensure_transition_allowed(self, new_state: SessionState) -> None:
        if self.current_state in self._TERMINAL_STATES:
            raise SessionLifecycleError(
                f"Terminal session state '{self.current_state.value}' cannot transition"
            )

        transition = (self.current_state, new_state)
        if transition not in self._ALLOWED_TRANSITIONS:
            raise SessionLifecycleError(
                f"Transition '{self.current_state.value}' -> '{new_state.value}' "
                "is not allowed"
            )

    def _record_checks(
        self, checks: list[tuple[str, bool, str]]
    ) -> list[str]:
        failures = []
        for name, passed, reason in checks:
            self._readiness_checks.append(
                ReadinessCheck(
                    name=name,
                    status="PASS" if passed else "FAIL",
                    reason=reason if passed else "missing_required_declaration",
                    sequence=self._next_sequence(),
                )
            )
            if not passed:
                failures.append(name)
        return failures

    def _selected_device_declaration_checks(
        self,
    ) -> list[tuple[str, bool, str]]:
        if self.configuration is None or self.configuration.selected_devices is None:
            return []

        checks = []
        for index, device in enumerate(self.configuration.selected_devices):
            prefix = f"selected_devices[{index}]"
            checks.extend(
                [
                    (
                        f"{prefix}.device_id_exists",
                        device.device_id is not None and device.device_id != "",
                        "device_id_declared",
                    ),
                    (
                        f"{prefix}.device_type_exists",
                        device.device_type is not None and device.device_type != "",
                        "device_type_declared",
                    ),
                    (
                        f"{prefix}.enabled_is_boolean",
                        isinstance(device.enabled, bool),
                        "enabled_declared_as_boolean",
                    ),
                    (
                        f"{prefix}.required_is_boolean",
                        isinstance(device.required, bool),
                        "required_declared_as_boolean",
                    ),
                    (
                        f"{prefix}.declared_capabilities_declared",
                        device.declared_capabilities is not None,
                        "declared_capabilities_declared",
                    ),
                ]
            )
        return checks

    def _record_device_readiness_summary(
        self,
        device_readiness_summary: Iterable[DeviceReadiness] | None,
    ) -> list[str]:
        if device_readiness_summary is None:
            return []

        failures = []
        for record in device_readiness_summary:
            self._device_readiness_summary.append(record)
            required = any(declaration.device_id == record.device_id and declaration.required
                           for declaration in self.configuration.selected_devices or ())
            if required and not record.ready:
                failures.append(f"device_readiness[{record.device_id}]")
        return failures

    def _record_service_readiness(
        self,
        service_readiness: Iterable[ServiceReadiness] | None,
    ) -> list[str]:
        if service_readiness is None:
            return []

        failures = []
        for record in service_readiness:
            self._service_readiness_checks.append(record)
            if record.required and not record.ready:
                failures.append(f"service_readiness[{record.component_id}]")
        return failures

    def _next_sequence(self) -> int:
        self._sequence += 1
        return self._sequence
