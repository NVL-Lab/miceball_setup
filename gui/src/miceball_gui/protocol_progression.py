"""Application-owned Protocol applicability, derived from authoritative readback."""

from copy import deepcopy
import hashlib
import json


def protocol_progression(snapshot, decisions):
    """Project current fulfillment without copying execution history or owning lifecycle."""
    configuration = snapshot.get("configuration") or {}
    if configuration.get("protocol_reference") is None:
        return []
    plan = configuration.get("protocol_plan") or {}
    steps = plan.get("steps")
    if not isinstance(steps, list):
        raise ValueError("Accepted Protocol procedure is unavailable")
    events = snapshot["status"].get("experiment_lifecycle_evidence", [])
    current = {item["occurrence_id"]: item for item in decisions}
    projected, predecessors = [], {}
    blocker = None
    for step in steps:
        included = step["mandatory"] or step["id"] in plan.get("included", [])
        decision = current.get(step["id"])
        applicability = (decision or {}).get("applicability", {})
        boundary = applicability.get("boundary", -1)
        successful = []
        for descriptor in snapshot.get("experiments", []):
            if descriptor.get("details", {}).get("protocol_occurrence_id") != step["id"]:
                continue
            history = [event for event in events if event["experiment_id"] == descriptor["experiment_id"]]
            if history and history[-1]["event_type"] == "experiment_stop":
                successful.append((history[-1]["sequence"], descriptor))
        latest = max(successful, key=lambda item: item[0], default=None)
        outcome, token, basis, recording = None, None, {}, None
        if latest and latest[0] > boundary:
            sequence, descriptor = latest
            outcome, token = "completed", ["execution", descriptor["experiment_id"], sequence]
            basis = descriptor.get("details", {}).get("progression_basis", {})
        elif decision:
            outcome = decision["outcome"]
            token = applicability.get("fulfillment", ["decision", decision["decision_id"]])
            basis = applicability.get("predecessors", {})
            recording = deepcopy(decision.get("input"))
        reassessment = bool(outcome) and basis != predecessors
        fulfilled = bool(outcome) and not reassessment
        item = {"occurrence_id": step["id"], "included": included,
            "outcome": outcome, "input": recording, "fulfillment": token,
            "reassessment": reassessment, "fulfilled": fulfilled,
            "eligible": included and blocker is None, "blocked_by": blocker,
            "predecessors": deepcopy(predecessors),
            "completion_sequence": latest[0] if latest else -1}
        projected.append(item)
        if included:
            predecessors[step["id"]] = token if fulfilled else None
            if not fulfilled and blocker is None:
                blocker = step["id"]
    return projected


def prepare_protocol_action(snapshot, decisions, operation, parameters):
    """Enforce order and attach only applicability metadata to existing submissions."""
    projection = protocol_progression(snapshot, decisions)
    if not projection:
        return deepcopy(parameters)
    parameters = deepcopy(parameters)
    executing = operation == "start_launched_experiment"
    if not executing:
        decision = parameters.get("decision")
        if (not isinstance(decision, dict) or set(decision) != {"occurrence_id", "decision_id", "outcome", "input"}
                or decision.get("outcome") not in (None, "skipped", "satisfied", "confirmed")):
            raise ValueError("Invalid application fulfillment request")
    occurrence = (parameters.get("details", {}).get("protocol_occurrence_id") if executing
                  else parameters["decision"]["occurrence_id"])
    item = next((entry for entry in projection if entry["occurrence_id"] == occurrence), None)
    if item is None or not item["included"]:
        raise ValueError("Select an included Step from the accepted Protocol")
    decision = None if executing else parameters["decision"]
    submission_fingerprint = None if executing else hashlib.sha256(json.dumps(decision,
        sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    clearing = decision is not None and decision["outcome"] is None
    if not clearing and not item["eligible"]:
        raise ValueError(f"Waiting for Step {item['blocked_by']}")
    if executing:
        parameters["details"]["progression_basis"] = item["predecessors"]
        return parameters
    step = next(step for step in snapshot["configuration"]["protocol_plan"]["steps"] if step["id"] == occurrence)
    if decision["outcome"] == "skipped" and step["mandatory"]:
        raise ValueError("Required Steps cannot be skipped")
    boundary = max((event["sequence"] for event in snapshot["status"].get("experiment_lifecycle_evidence", [])), default=0)
    fulfillment = ["decision", decision["decision_id"]]
    if decision["outcome"] == "confirmed":
        if not item["reassessment"]:
            raise ValueError("Step does not require reassessment")
        decision["outcome"], decision["input"] = item["outcome"], item["input"]
        fulfillment = item["fulfillment"]
    decision["applicability"] = {"boundary": boundary, "predecessors": item["predecessors"],
                                 "fulfillment": fulfillment, "submission_fingerprint": submission_fingerprint}
    return parameters
