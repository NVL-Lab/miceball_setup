"""Decision 467's bounded scientific values, separate from display telemetry."""

from copy import deepcopy
from math import isfinite
from uuid import uuid4


def experiment_closed_loop_grants(configuration, nodes, *, device_configurations=None):
    """Issue Experiment-scoped channel identities from Controller-validated participation."""
    grants = []
    selected = configuration.participating_devices or {}
    for node, devices in (device_configurations if device_configurations is not None
                           else configuration.device_configurations or {}).items():
        for device, settings in devices.items():
            if "source_node" not in settings and "source_device" not in settings:
                continue
            source_node, source_device = settings.get("source_node"), settings.get("source_device")
            if (node not in nodes or device not in selected.get(node, ())
                    or source_node not in nodes or source_device not in selected.get(source_node, ())):
                raise ValueError("Closed-loop sources and recipients must participate in this Experiment")
            if settings.get("source_kind") not in {"frequency", "reward"}:
                raise ValueError("An explicit frequency or reward source kind is required")
            grants.append({"channel_id": uuid4().hex, "source_node": source_node,
                           "source_device": source_device, "target_node": node, "target_device": device,
                           "kind": settings["source_kind"]})
    return tuple(grants)


def closed_loop_subject(session_id, experiment_id, grant):
    """Address only the explicitly authorized source/recipient Experiment channel."""
    parts = ("closed_loop", session_id, experiment_id, grant["source_node"],
             grant["target_node"], grant["channel_id"])
    if any(not isinstance(p, str) or not p or any(c.isspace() or c in ".*>" for c in p) for p in parts):
        raise ValueError("Invalid closed-loop subject identity")
    return ".".join(parts)


def validate_closed_loop_message(message):
    """Validate complete occurrence/correlation information without granting execution."""
    required = {"session_id", "experiment_id", "channel_id", "source_node", "source_device",
                "target_node", "target_device", "kind", "sequence", "event_id", "frame",
                "decision_local_time_s", "decision_session_time_s", "uncertainty_s", "frequency_hz"}
    if not isinstance(message, dict) or set(message) != required:
        raise ValueError("Malformed closed-loop scientific message")
    for key in ("session_id", "experiment_id", "channel_id", "source_node", "source_device",
                "target_node", "target_device", "event_id"):
        if not isinstance(message[key], str) or not message[key]:
            raise ValueError("Missing closed-loop identity")
    if message["kind"] not in {"frequency", "reward"}:
        raise ValueError("Unsupported closed-loop scientific operation")
    if type(message["sequence"]) is not int or message["sequence"] < 0:
        raise ValueError("Closed-loop sequence must be a nonnegative integer")
    frame = message["frame"]
    if (not isinstance(frame, dict) or not isinstance(frame.get("capture_id"), str) or not frame["capture_id"]
            or type(frame.get("frame_index")) is not int or frame["frame_index"] < 0):
        raise ValueError("Actual microscope capture and frame identities are required")
    for key in ("decision_local_time_s", "decision_session_time_s", "uncertainty_s"):
        if type(message[key]) not in (int, float) or not isfinite(message[key]):
            raise ValueError("Scientific occurrence timing must be finite")
    if message["uncertainty_s"] < 0:
        raise ValueError("Timing uncertainty cannot be negative")
    value = message["frequency_hz"]
    if message["kind"] == "frequency":
        if type(value) not in (int, float) or not isfinite(value) or value <= 0:
            raise ValueError("A positive calculated frequency is required")
    elif value is not None:
        raise ValueError("A reward is not a frequency update")
    return deepcopy(message)
