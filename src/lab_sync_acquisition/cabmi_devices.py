"""Bounded adapters for independently supplied CaBMI and behavioral implementations."""

from copy import deepcopy
from time import monotonic

from .device_adapter import DeviceAdapter, DeviceAdapterState, DeviceReadiness


class CaBMIDeviceAdapter(DeviceAdapter):
    """Expose an external CaBMI collaborator without implementing its science."""

    role = "cabmi"

    def __init__(self, device_id, device_type, declared_capabilities, required, *, implementation=None):
        super().__init__(device_id, device_type, declared_capabilities, required)
        self._external_implementation = implementation
        self.implementation = implementation
        self._experiment = None

    def get_session_parameter_definitions(self):
        definitions = {"implementation": {"type": "string", "allowed_values": ["external", "simulated"]},
                       "input_path": {"type": "string"}, "native_path": {"type": "string"}}
        if self.role == "cabmi":
            definitions["microscope_device"] = {"type": "string"}
        if self.role in {"speaker", "pump"}:
            definitions.update({"source_node": {"type": "string"}, "source_device": {"type": "string"},
                "source_kind": {"type": "string", "allowed_values": ["frequency" if self.role == "speaker" else "reward"]}})
        return definitions

    def initialize(self, config):
        self._require_state(DeviceAdapterState.DECLARED)
        self.validate_configuration(config)
        if config.get("implementation") not in {"external", "simulated"}:
            raise ValueError("An explicit external or simulated implementation is required")
        self.implementation = (SimulatedCaBMIDevice() if config["implementation"] == "simulated"
                               else self._external_implementation)
        super().initialize(deepcopy(config))

    def check_ready(self):
        if self.state == DeviceAdapterState.DECLARED:
            return super().check_ready()
        if self.implementation is None:
            return DeviceReadiness(self.device_id, False, "External device implementation is unavailable", ())
        ready = self.implementation.check_ready()
        if ready is not True:
            return DeviceReadiness(self.device_id, False, "External device readiness is unconfirmed", ())
        return self._mark_ready()

    def prepare_experiment(self, *, session_id, configuration, selected_devices, products):
        if self.role == "cabmi":
            microscope = self.initialization_config.get("microscope_device")
            source = next((a for a in selected_devices if a.device_id == microscope), None)
            if not isinstance(source, MicroscopeDeviceAdapter):
                raise ValueError("CaBMI requires its explicit co-located participating microscope")
            if not any(p.storage_format == "native" for p in products.get(microscope, ())):
                raise ValueError("Original microscope scientific products must be selected")
        if self.role in {"speaker", "pump", "cabmi"} and not any(
                p.product_type == "closed_loop_events" for p in products.get(self.device_id, ())):
            raise ValueError("Closed-loop scientific event recording must be selected")
        self.implementation.prepare(deepcopy(self.initialization_config), session_id=session_id)

    def begin_experiment(self, *, session_id, context):
        if self._experiment == (session_id, context.experiment_id):
            return
        if self._experiment is not None:
            raise RuntimeError("Device has unresolved Experiment work")
        self._experiment = (session_id, context.experiment_id)
        self.implementation.start(session_id=session_id, experiment_id=context.experiment_id)

    def end_experiment(self, *, session_id, experiment_id):
        if self._experiment is None:
            return
        if self._experiment != (session_id, experiment_id):
            raise ValueError("Device termination scope mismatch")
        # An exception retains the scope so cleanup can be explicitly retried.
        self.implementation.stop(session_id=session_id, experiment_id=experiment_id)
        self._experiment = None

    def stop(self):
        if self._experiment is not None:
            self.end_experiment(session_id=self._experiment[0], experiment_id=self._experiment[1])
        super().stop()

    def _shutdown_resources(self):
        if self._experiment is not None:
            self.end_experiment(session_id=self._experiment[0], experiment_id=self._experiment[1])
        if self.implementation is not None:
            self.implementation.close()

    def collect_products(self, products, *, session_id, experiment_id, acquisition_node_id):
        if self._experiment != (session_id, experiment_id):
            raise RuntimeError("Scientific device lacks active Experiment authorization")
        result = self.implementation.collect(tuple(p.data_product_id for p in products),
                                             session_id=session_id, experiment_id=experiment_id)
        result = deepcopy(result)
        result.setdefault("scientific_products", {})
        result.setdefault("operational_evidence", ())
        return result

    def execute_closed_loop(self, message):
        """Initiate device-specific output only from the node's serialized valid scope."""
        if self.role not in {"speaker", "pump"} or self._experiment is None:
            raise RuntimeError("Device cannot execute closed-loop output")
        if (self.role == "speaker") != (message["kind"] == "frequency"):
            raise ValueError("Closed-loop operation does not match the device")
        return self.implementation.execute(deepcopy(message))

class MicroscopeDeviceAdapter(CaBMIDeviceAdapter):
    """Observe externally controlled microscope products without starting SlideBook."""

    role = "microscope"


class SpeakerDeviceAdapter(CaBMIDeviceAdapter):
    """Delegate continuous sound and between-update behavior to its implementation."""

    role = "speaker"


class WaterPumpDeviceAdapter(CaBMIDeviceAdapter):
    """Delegate TTL pulse generation and physical safeguards to its implementation."""

    role = "pump"


class LickometerDeviceAdapter(CaBMIDeviceAdapter):
    """Delegate signal detection and native occurrence timestamps to its implementation."""

    role = "lickometer"


class SimulatedCaBMIDevice:
    """Explicit software-only input/output collaborator; never claims physical execution."""

    def __init__(self):
        self.collections = []
        self.executions = []
        self.active = None

    def check_ready(self):
        return True

    def prepare(self, configuration, *, session_id):
        self.configuration = deepcopy(configuration)

    def start(self, *, session_id, experiment_id):
        self.active = (session_id, experiment_id)

    def stop(self, *, session_id, experiment_id):
        self.active = None

    def close(self):
        self.active = None

    def collect(self, products, *, session_id, experiment_id):
        return self.collections.pop(0) if self.collections else {"scientific_products": {}, "operational_evidence": ()}

    def execute(self, message):
        if self.active is None:
            raise RuntimeError("Simulated device is inactive")
        self.executions.append(deepcopy(message))
        return {"simulated": True, "execution_local_time_s": monotonic()}
