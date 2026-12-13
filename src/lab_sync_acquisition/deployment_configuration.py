"""Deployment-local inputs for the existing explicit-role launchers."""

from __future__ import annotations

import json
from math import isfinite
from pathlib import Path
from lab_sync_acquisition.nats_configuration import AUTH_FIELDS, nats_connect_options

from lab_sync_acquisition.communication import RuntimeParticipant, build_runtime_subject
from lab_sync_acquisition.storage import SshRetrievalEndpoint
from lab_sync_acquisition.acquisition_filesystem import validate_required_filesystem, validate_required_filesystem_paths


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate configuration field: {key}")
        result[key] = value
    return result


def create_installed_adapter(name, declaration):
    """Construct an explicitly supported adapter without initializing hardware."""
    from lab_sync_acquisition.opencv_camera import SeeedIMX219OpenCVCameraAdapter
    from lab_sync_acquisition.cabmi_devices import (
        CaBMIDeviceAdapter, MicroscopeDeviceAdapter, SpeakerDeviceAdapter,
        WaterPumpDeviceAdapter, LickometerDeviceAdapter,
    )
    devices = {"cabmi": CaBMIDeviceAdapter, "slidebook_microscope": MicroscopeDeviceAdapter,
               "speaker": SpeakerDeviceAdapter, "water_pump": WaterPumpDeviceAdapter,
               "lickometer": LickometerDeviceAdapter}
    if name in devices:
        return devices[name](declaration.device_id, declaration.device_type,
                             declaration.declared_capabilities, declaration.required)
    if name != 'seeed_imx219_opencv':
        raise ValueError('Unsupported installed adapter')
    return SeeedIMX219OpenCVCameraAdapter(declaration.device_id, declaration.device_type,
        declaration.declared_capabilities, declaration.required)


def validate_acquisition_node_configuration(data, *, adapters=None, base_directory=None):
    """Validate the complete existing hardware document using adapter-owned constraints."""
    from lab_sync_acquisition.device import DeviceDeclaration
    required = {'node_id', 'role', 'local_storage_root', 'error_evidence_location', 'devices'}
    if not isinstance(data, dict) or not required <= set(data) or set(data) - required - {'required_filesystem'}:
        raise ValueError('Node installation requires identity, role, local storage, errors and devices')
    if 'required_filesystem' in data and data['required_filesystem'] is None:
        raise ValueError('required_filesystem must be a declaration when provided')
    validate_required_filesystem(data.get('required_filesystem'))
    for key in ('node_id', 'role', 'local_storage_root', 'error_evidence_location'):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError('Node installation requires nonempty ' + key)
    validate_required_filesystem_paths(data.get('required_filesystem'),
        data['local_storage_root'], data['error_evidence_location'], base_directory=base_directory)
    build_runtime_subject(None, 'command', 'acquisition_node', data['node_id'], 'stop')
    if not isinstance(data['devices'], list) or not data['devices']:
        raise ValueError('Node installation requires a nonempty installed-device list')
    identities = set()
    for item in data['devices']:
        if not isinstance(item, dict) or set(item) != {'adapter', 'declaration', 'configuration'}:
            raise ValueError('Each installed device requires adapter, declaration and configuration')
        declaration = DeviceDeclaration.from_dict(item['declaration'])
        if (not isinstance(declaration.device_id, str) or not declaration.device_id.strip()
                or declaration.device_id in identities or not isinstance(declaration.device_type, str)
                or not declaration.device_type.strip() or type(declaration.enabled) is not bool
                or type(declaration.required) is not bool or declaration.declared_capabilities is None
                or any(not isinstance(value, str) or not value for value in declaration.declared_capabilities)):
            raise ValueError('Invalid installed device identity or declaration')
        identities.add(declaration.device_id)
        installed = create_installed_adapter(item['adapter'], declaration)
        adapter = installed if adapters is None else adapters.get(declaration.device_id)
        if adapter is None or type(adapter) is not type(installed):
            raise ValueError('Saved adapter selection differs from this node')
        adapter.validate_configuration(item['configuration'])
    return data


def read_acquisition_node_configuration(path):
    """Read and validate hardware JSON without opening hardware or constructing a node."""
    data = json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=_unique_object)
    return validate_acquisition_node_configuration(data, base_directory=Path(path).absolute().parent)


def _local_path(directory, value, field):
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{field} requires a nonempty local path")
    return directory / Path(value)


def _identity(value, kind, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} requires an explicit participant identity")
    try:
        build_runtime_subject(None, "command", kind, value, "stop")
    except ValueError as error:
        raise ValueError(f"Invalid {field}: {error}") from error


def load_service_configuration(path, role):
    """Validate one explicitly selected role's JSON settings without connecting or opening hardware."""
    path = Path(path).absolute()
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
        return _validate_service_configuration(data, path.parent, role)
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise ValueError(f"Deployment configuration {path}: {error}") from error


def load_retrieval_configuration(path):
    """Read only installation retrieval inputs from the existing StorageManager service file."""
    path = Path(path).absolute()
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
        if not isinstance(data, dict):
            raise ValueError("Expected the StorageManager deployment configuration object")
        _identity(data["storage_id"], "storage_manager", "storage_id")
        return {"storage_root": _local_path(path.parent, data["storage_root"], "storage_root"),
                "component_id": data["storage_id"],
                "retrieval_endpoints": _parse_retrieval_endpoints(path.parent, data["retrieval_endpoints"])}
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise ValueError(f"Deployment retrieval configuration {path}: {error}") from error


def _parse_retrieval_endpoints(directory, endpoints):
    if not isinstance(endpoints, dict):
        raise ValueError("retrieval_endpoints requires an explicit node-to-endpoint object")
    parsed = {}
    for node_id, endpoint in endpoints.items():
        _identity(node_id, "acquisition_node", "retrieval_endpoints node")
        if (not isinstance(endpoint, dict) or not {"host", "username", "key_filename"} <= endpoint.keys()
                or endpoint.keys() - {"host", "username", "port", "key_filename", "known_hosts_path"}):
            raise ValueError("Retrieval endpoints require host, username and key_filename; only port and known_hosts_path are optional")
        if any(not isinstance(endpoint[k], str) or not endpoint[k].strip() for k in ("host", "username")):
            raise ValueError("Retrieval host and username must be nonempty strings")
        port = endpoint.get("port", 22)
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("Retrieval port must be an integer in 1..65535")
        endpoint = dict(endpoint)
        for field in ("key_filename", "known_hosts_path"):
            if field in endpoint:
                reference = _local_path(directory, endpoint[field], f"retrieval {field}")
                if not reference.is_file():
                    raise ValueError(f"Retrieval {field} must reference an existing local file")
                endpoint[field] = str(reference)
        parsed[node_id] = SshRetrievalEndpoint(**endpoint)
    return parsed


def _validate_service_configuration(data, directory, role):
    pair = role in {"ingestor", "storage-manager"}
    common = {"servers", "ingestor_id", "storage_id", "preservation_window_s", "result_window_s",
              "controller_claim_account", "controller_claim_bucket", "controller_claim_key"}
    specific = {
        "controller": {"service_id", "synchronization_id", "known_nodes", "result_window_s",
                       "controller_claim_account", "controller_claim_bucket", "controller_claim_key"},
        "synchronization-manager": {"service_id", "result_window_s"},
        "acquisition-node": {"synchronization_id", "node_config", "result_window_s"},
        "ingestor": {"storage_root", "global_artifact_root", "retrieval_endpoints",
                     "recovery_journal_root", "framework_journal"},
    }
    specific["storage-manager"] = specific["ingestor"]
    if role not in specific:
        raise ValueError("Configuration requires an explicitly selected service role")
    required = common | specific[role]
    optional = set(AUTH_FIELDS) | ({"service_id"} if role == "acquisition-node" else set())
    if not pair:
        optional.add("registration_window_s")
    if role == "controller":
        optional |= {"external_client_id", "browser_control_required"}
    if pair:
        optional |= {"no_operational_dependents", "external_dependents", "result_window_s"}
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    missing, unknown = required - data.keys(), data.keys() - required - optional
    if missing or unknown:
        raise ValueError(f"Missing fields: {sorted(missing)}; unsupported fields: {sorted(unknown)}")
    data = dict(data)
    if not pair:
        data.setdefault("registration_window_s", 180.0)
        window = data["registration_window_s"]
        if type(window) not in (int, float) or not isfinite(window) or window <= 0:
            raise ValueError("registration_window_s must be positive and finite")
    servers = data["servers"]
    nats_connect_options(servers, **{k: data[k] for k in AUTH_FIELDS if k in data})
    data["servers"] = tuple(servers)
    for field in ("preservation_window_s", "result_window_s"):
        value = data[field]
        if (type(value) not in {int, float} or not isfinite(value)
                or value < 0 or (field == "result_window_s" and value == 0) or (not pair and value == 0)):
            raise ValueError(f"{field} must be finite and {'nonnegative' if pair else 'positive'}")
    for field, kind in (("ingestor_id", "ingestor"), ("storage_id", "storage_manager"),
                        ("service_id", role.replace("-", "_")),
                        ("synchronization_id", "synchronization_manager")):
        if field in data:
            _identity(data[field], kind, field)
    for field in ("controller_claim_account", "controller_claim_bucket", "controller_claim_key"):
        if not isinstance(data[field], str) or not data[field].strip():
            raise ValueError(f"{field} requires an explicit installation authority value")
    if role == "controller":
        if "external_client_id" in data:
            _identity(data["external_client_id"], "client", "external_client_id")
        if "browser_control_required" in data and (type(data["browser_control_required"]) is not bool
                or (data["browser_control_required"] and "external_client_id" not in data)):
            raise ValueError("browser_control_required needs a boolean and external_client_id")
        nodes = data["known_nodes"]
        if not isinstance(nodes, list):
            raise ValueError("known_nodes requires an explicit list, including [] when none are registered")
        for node in nodes:
            _identity(node, "acquisition_node", "known_nodes")
        if len(set(nodes)) != len(nodes):
            raise ValueError("known_nodes contains conflicting duplicate node identities")
        data["known_nodes"] = tuple(nodes)
    if role == "acquisition-node":
        data["node_config"] = _local_path(directory, data["node_config"], "node_config")
        node = read_acquisition_node_configuration(data["node_config"])
        if "service_id" in data and data["service_id"] != node["node_id"]:
            raise ValueError("service_id conflicts with the persistent node_id in node_config")
        data.setdefault("service_id", node["node_id"])
    if pair:
        isolated = data.pop("no_operational_dependents", None)
        dependents = data.pop("external_dependents", None)
        if dependents is None:
            if isolated is not True:
                raise ValueError("Explicit no_operational_dependents=true or external_dependents with result_window_s is required; actual dependents must be configured")
        else:
            if isolated is not None or not isinstance(dependents, list) or not dependents:
                raise ValueError("external_dependents requires a nonempty list, without no_operational_dependents")
            parsed = []
            for item in dependents:
                if (not isinstance(item, dict) or set(item) != {"component_type", "component_id"}
                        or item["component_type"] not in {"controller", "acquisition_node", "synchronization_manager"}):
                    raise ValueError("Invalid external dependent participant")
                _identity(item["component_id"], item["component_type"], "external dependent")
                parsed.append(RuntimeParticipant.from_dict(item))
            if len(set(parsed)) != len(parsed):
                raise ValueError("Duplicate external dependent identity")
            window = data.get("result_window_s")
            if type(window) not in {int, float} or not isfinite(window) or window <= 0:
                raise ValueError("External dependents require positive finite result_window_s")
            data["external_dependents"] = tuple(parsed)
        for field in ("storage_root", "global_artifact_root", "recovery_journal_root", "framework_journal"):
            data[field] = _local_path(directory, data[field], field)
            if data[field].exists() and (data[field].is_dir() if field == "framework_journal" else not data[field].is_dir()):
                raise ValueError(f"{field} has the wrong local file/directory type")
        data["retrieval_endpoints"] = _parse_retrieval_endpoints(directory, data["retrieval_endpoints"])
        data["operational_dependents"] = {}
    return data
