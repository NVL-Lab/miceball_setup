"""Minimum live device adapter lifecycle interface."""

from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass, replace
from collections.abc import Mapping
from copy import deepcopy
from math import isfinite
from enum import Enum
from typing import Any, Iterable

from lab_sync_acquisition.device import ScientificProductDeclaration


def validate_device_parameter_values(parameters: Mapping[str, Any], definitions: Mapping[str, Any]) -> None:
    """Validate partial configured values against the adapter-owned declarations."""
    if not isinstance(parameters, Mapping):
        raise TypeError("Session device parameters must be a mapping")
    for name, value in parameters.items():
        if name not in definitions:
            raise ValueError(f"Unsupported Session parameter: {name}")
        definition = definitions[name]
        if value is None and definition.get("nullable", False):
            continue
        kind = definition["type"]
        valid = {"integer": type(value) is int, "number": type(value) in {int, float},
                 "boolean": type(value) is bool, "string": type(value) is str}.get(kind, False)
        if not valid or (type(value) in {int, float} and not isfinite(value)):
            raise ValueError(f"Invalid type or nonfinite value for Session parameter: {name}")
        if ("allowed_values" in definition and value not in definition["allowed_values"]
                or "minimum" in definition and value < definition["minimum"]
                or "maximum" in definition and value > definition["maximum"]
                or "exclusive_minimum" in definition and value <= definition["exclusive_minimum"]):
            raise ValueError(f"Session parameter violates adapter constraints: {name}")


def validate_administrative_readback(report, definitions):
    """Validate the optional filtered saved/loaded consumer contract."""
    if (not isinstance(report, dict) or set(report) != {'available', 'revision', 'saved', 'loaded', 'blockers', 'reason'}
            or type(report['available']) is not bool or not isinstance(report['blockers'], list)
            or any(not isinstance(reason, str) for reason in report['blockers'])
            or report['reason'] is not None and not isinstance(report['reason'], str)):
        raise ValueError('Invalid administrative configuration readback')
    if report['available']:
        revision = report['revision']
        if not isinstance(revision, str) or len(revision) != 64 or any(c not in '0123456789abcdef' for c in revision):
            raise ValueError('Invalid saved configuration revision')
    elif report['revision'] is not None or report['saved'] != {} or not report['reason']:
        raise ValueError('Unavailable configuration must not claim saved values')
    for kind in ('saved', 'loaded'):
        values = report[kind]
        if not isinstance(values, dict) or not set(values).issubset(definitions):
            raise ValueError('Unknown administrative device identity')
        for identity, parameters in values.items():
            validate_device_parameter_values(parameters, definitions[identity])
            if any(definitions[identity][name].get('adjustment_scope', 'experimenter') != 'administrator' for name in parameters):
                raise ValueError('Readback contains non-administrative values')


class DeviceAdapterState(str, Enum):
    """Minimum lifecycle states for a live device adapter."""

    DECLARED = "declared"
    INITIALIZED = "initialized"
    READY = "ready"
    RUNNING = "running"
    STOPPED = "stopped"
    SHUTDOWN = "shutdown"
    FAILED = "failed"


@dataclass(frozen=True)
class DeviceReadiness:
    """Readiness result reported by a live device adapter."""

    device_id: str
    ready: bool
    reason: str
    capabilities_available: tuple[str, ...]

    def __init__(
        self,
        device_id: str,
        ready: bool,
        reason: str,
        capabilities_available: Iterable[str],
    ) -> None:
        object.__setattr__(self, "device_id", device_id)
        object.__setattr__(self, "ready", ready)
        object.__setattr__(self, "reason", reason)
        object.__setattr__(
            self,
            "capabilities_available",
            tuple(capabilities_available),
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-like plain-data representation."""

        return {
            "device_id": self.device_id,
            "ready": self.ready,
            "reason": self.reason,
            "capabilities_available": list(self.capabilities_available),
        }


@dataclass(frozen=True)
class DeviceStatus:
    """Status snapshot for a live device adapter."""

    device_id: str
    device_type: str
    declared_capabilities: tuple[str, ...]
    state: DeviceAdapterState
    initialized: bool
    ready: bool
    running: bool
    stopped: bool
    failed: bool
    shutdown: bool


class DeviceAdapterLifecycleError(Exception):
    """Raised when a live device adapter lifecycle operation is invalid."""


class DeviceReadinessNotImplementedError(DeviceAdapterLifecycleError):
    """Raised when a live adapter has no concrete readiness implementation."""


class _PartialScientificCollectionError(RuntimeError):
    """Carry completed native records without disguising collection failure."""

    def __init__(self, original_error: Exception, partial_collection: dict[str, Any]) -> None:
        super().__init__(f"{type(original_error).__name__}: {original_error}")
        self.original_error = original_error
        self.partial_collection = partial_collection


@dataclass
class DeviceAdapter:
    """Minimum live runtime control interface for one device adapter."""

    device_id: str
    device_type: str
    declared_capabilities: tuple[str, ...]
    required: bool
    _state: DeviceAdapterState = field(
        default=DeviceAdapterState.DECLARED, init=False, repr=False
    )
    _initialization_config: Any | None = field(default=None, init=False, repr=False)

    def __init__(
        self,
        device_id: str,
        device_type: str,
        declared_capabilities: Iterable[str],
        required: bool,
    ) -> None:
        self.device_id = device_id
        self.device_type = device_type
        self.declared_capabilities = tuple(declared_capabilities)
        self.required = required
        self._state = DeviceAdapterState.DECLARED
        self._initialization_config = None
        self._shutdown_completed = False

    @property
    def state(self) -> DeviceAdapterState:
        """Current adapter lifecycle state."""

        return self._state

    @property
    def initialization_config(self) -> Any | None:
        """Configuration supplied during initialization."""

        return self._initialization_config

    def initialize(self, config: Any) -> None:
        """Initialize the live adapter with explicit configuration."""

        self._require_state(DeviceAdapterState.DECLARED)
        self._shutdown_completed = False
        self._initialization_config = config
        self._set_state(DeviceAdapterState.INITIALIZED)

    def get_session_parameter_definitions(self) -> dict[str, dict[str, Any]]:
        """Describe operator-adjustable parameters; an empty mapping exposes none."""
        return {}

    def validate_session_parameters(self, parameters: Mapping[str, Any]) -> None:
        """Reject unsupported overrides and values outside adapter-owned constraints."""
        definitions = self.get_session_parameter_definitions()
        validate_device_parameter_values(parameters, definitions)
        if any(definitions[name].get("adjustment_scope", "experimenter") != "experimenter" for name in parameters):
            raise ValueError("Ordinary overrides cannot modify administrator parameters")

    def validate_configuration(self, configuration: Any) -> None:
        """Validate complete configured values without granting override permission."""
        from dataclasses import asdict
        values = asdict(configuration) if is_dataclass(configuration) else configuration
        if not isinstance(values, Mapping):
            raise TypeError("Device configuration must provide named values")
        definitions = self.get_session_parameter_definitions()
        validate_device_parameter_values({name: values[name] for name in definitions if name in values}, definitions)

    def resolve_session_configuration(self, deployment_config: Any, overrides=None) -> Any:
        """Validate partial Session overrides without changing installation defaults."""
        if overrides is None:
            return deepcopy(deployment_config)
        self.validate_session_parameters(overrides)
        if not overrides:
            return deepcopy(deployment_config)
        if is_dataclass(deployment_config) and not isinstance(deployment_config, type):
            return replace(deepcopy(deployment_config), **deepcopy(dict(overrides)))
        if deployment_config is None or isinstance(deployment_config, Mapping):
            return {**deepcopy(dict(deployment_config or {})), **deepcopy(dict(overrides))}
        raise TypeError("Adapter must resolve its non-mapping installation configuration")

    def check_ready(self) -> DeviceReadiness:
        """Report declared eligibility or concrete initialized acquisition readiness."""

        if self.state == DeviceAdapterState.DECLARED:
            return self._mark_ready()
        self._require_state(DeviceAdapterState.INITIALIZED)
        self._set_state(DeviceAdapterState.FAILED)
        raise DeviceReadinessNotImplementedError(
            "DeviceAdapter.check_ready requires a concrete readiness implementation"
        )

    def start(self) -> None:
        """Start the live adapter after it reports ready."""

        self._require_state(DeviceAdapterState.READY)
        self._set_state(DeviceAdapterState.RUNNING)

    def stop(self) -> None:
        """Stop the live adapter after it has started."""

        self._require_state(DeviceAdapterState.RUNNING)
        self._set_state(DeviceAdapterState.STOPPED)

    def shutdown(self) -> None:
        """Complete device cleanup before returning the retained adapter to DECLARED."""

        if self.state == DeviceAdapterState.DECLARED and self._shutdown_completed:
            return
        if self.state not in {
            DeviceAdapterState.INITIALIZED,
            DeviceAdapterState.READY,
            DeviceAdapterState.FAILED,
            DeviceAdapterState.SHUTDOWN,
        }:
            self._require_state(DeviceAdapterState.STOPPED)
        try:
            self._shutdown_resources()
        except Exception:
            self._set_state(DeviceAdapterState.FAILED)
            raise
        self._initialization_config = None
        self._shutdown_completed = True
        self._set_state(DeviceAdapterState.DECLARED)

    def _shutdown_resources(self) -> None:
        """Release adapter-specific resources before the generic cleanup transition."""

    def get_status(self) -> DeviceStatus:
        """Return a status snapshot for the live adapter."""

        return DeviceStatus(
            device_id=self.device_id,
            device_type=self.device_type,
            declared_capabilities=self.declared_capabilities,
            state=self._state,
            initialized=self._state
            in {
                DeviceAdapterState.INITIALIZED,
                DeviceAdapterState.READY,
                DeviceAdapterState.RUNNING,
                DeviceAdapterState.STOPPED,
                DeviceAdapterState.SHUTDOWN,
            },
            ready=self._state
            in {
                DeviceAdapterState.READY,
                DeviceAdapterState.RUNNING,
                DeviceAdapterState.STOPPED,
                DeviceAdapterState.SHUTDOWN,
            },
            running=self._state is DeviceAdapterState.RUNNING,
            stopped=self._state
            in {
                DeviceAdapterState.STOPPED,
                DeviceAdapterState.SHUTDOWN,
            },
            failed=self._state is DeviceAdapterState.FAILED,
            shutdown=(
                self._state is DeviceAdapterState.SHUTDOWN
                or (self._state is DeviceAdapterState.DECLARED and self._shutdown_completed)
            ),
        )

    def collect_products(
        self, products: Iterable[ScientificProductDeclaration], *, session_id: str,
        experiment_id: str | None, acquisition_node_id: str,
    ) -> dict[str, Any]:
        """Produce explicitly selected scientific products, separately from operational evidence."""
        if tuple(products):
            raise NotImplementedError("Adapter does not support the selected scientific products")
        return {"scientific_products": {}, "operational_evidence": ()}

    def prepare_experiment(self, *, session_id, configuration, selected_devices, products) -> None:
        """Prepare selected work without granting permission to execute it."""

    def begin_experiment(self, *, session_id, context) -> None:
        """Receive the node's admitted Experiment scope, not Session start alone."""

    def end_experiment(self, *, session_id, experiment_id) -> None:
        """Cooperatively stop scoped work before the node confirms finalization."""

    def _require_state(self, expected_state: DeviceAdapterState) -> None:
        if self._state is not expected_state:
            actual_state = self._state
            self._set_state(DeviceAdapterState.FAILED)
            raise DeviceAdapterLifecycleError(
                f"DeviceAdapter operation requires state "
                f"'{expected_state.value}', got '{actual_state.value}'"
            )

    def _mark_ready(self) -> DeviceReadiness:
        if self.state == DeviceAdapterState.DECLARED:
            return DeviceReadiness(
                self.device_id, True, "declared_for_initialization", self.declared_capabilities
            )
        if self.state not in {DeviceAdapterState.READY, DeviceAdapterState.RUNNING}:
            self._require_state(DeviceAdapterState.INITIALIZED)
        if self.state != DeviceAdapterState.RUNNING:
            self._set_state(DeviceAdapterState.READY)
        return DeviceReadiness(
            device_id=self.device_id,
            ready=True,
            reason="ready",
            capabilities_available=self.declared_capabilities,
        )

    def _set_state(self, state: DeviceAdapterState) -> None:
        self._state = state
