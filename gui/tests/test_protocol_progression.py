"""Application workflows over detached authoritative Session information."""

from copy import deepcopy
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from miceball_gui.protocol_progression import protocol_progression, prepare_protocol_action


class ProtocolProgressionTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = {"configuration": {"protocol_reference": "Procedure", "protocol_plan": {
            "included": ["one", "two", "three", "four"], "steps": [
                {"id": name, "mandatory": name in ("one", "four")} for name in ("one", "two", "three", "four")]}},
            "status": {"experiment_lifecycle_evidence": []}, "experiments": []}
        self.decisions = []
        self.serial = 0

    def decide(self, occurrence, outcome, input=None):
        self.serial += 1
        decision = {"occurrence_id": occurrence, "decision_id": str(self.serial), "outcome": outcome, "input": input}
        decision = prepare_protocol_action(self.snapshot, self.decisions, "submit_application_progression", {"decision": decision})["decision"]
        self.decisions = [item for item in self.decisions if item["occurrence_id"] != occurrence] + [decision]
        return decision

    def execute(self, occurrence, *, success=True):
        self.serial += 1
        identity = f"experiment-{self.serial}"
        prepared = prepare_protocol_action(self.snapshot, self.decisions, "start_launched_experiment",
            {"experiment_id": identity, "details": {"protocol_occurrence_id": occurrence}})
        self.snapshot["experiments"].append({"experiment_id": identity, "details": prepared["details"]})
        self.snapshot["status"]["experiment_lifecycle_evidence"].append({"experiment_id": identity,
            "sequence": self.serial, "event_type": "experiment_stop" if success else "experiment_fail"})

    def projection(self):
        return {item["occurrence_id"]: item for item in protocol_progression(self.snapshot, self.decisions)}

    def test_every_fulfillment_method_requires_order_and_required_skip_is_refused(self):
        for action in (lambda: self.execute("two"), lambda: self.decide("two", "skipped"),
                       lambda: self.decide("two", "satisfied", {"reference": "file", "provenance": "external"})):
            with self.assertRaisesRegex(ValueError, "Waiting for Step one"):
                action()
        with self.assertRaisesRegex(ValueError, "Required Steps"):
            self.decide("one", "skipped")
        self.execute("one")
        self.assertFalse(self.projection()["three"]["eligible"])
        self.snapshot["configuration"]["protocol_plan"]["included"].remove("two")
        self.assertTrue(self.projection()["three"]["eligible"])

    def test_repeat_requires_reassessment_without_mutating_history_and_confirmation_is_not_execution(self):
        self.execute("one")
        self.execute("two")
        self.decide("three", "skipped")
        history = deepcopy(self.snapshot)
        self.execute("one")
        self.assertTrue(self.projection()["two"]["reassessment"])
        self.assertTrue(self.projection()["three"]["reassessment"])
        self.assertFalse(self.projection()["four"]["eligible"])
        with self.assertRaisesRegex(ValueError, "Waiting"):
            self.decide("three", "confirmed")
        before = deepcopy(self.snapshot)
        self.decide("two", "confirmed")
        self.assertEqual(self.snapshot, before)
        self.assertTrue(self.projection()["three"]["reassessment"])
        self.decide("three", "confirmed")
        self.assertTrue(self.projection()["four"]["eligible"])
        self.assertEqual(self.snapshot["experiments"][:2], history["experiments"])
        self.assertEqual(protocol_progression(deepcopy(self.snapshot), deepcopy(self.decisions)), list(self.projection().values()))

    def test_recording_change_clear_and_skip_undo_invalidate_only_fulfilled_downstream(self):
        self.decide("one", "satisfied", {"reference": "a", "provenance": "external"})
        self.decide("two", "skipped")
        self.decide("three", "satisfied", {"reference": "b", "provenance": "external"})
        self.decide("one", "satisfied", {"reference": "changed", "provenance": "external"})
        self.assertTrue(self.projection()["two"]["reassessment"])
        self.assertTrue(self.projection()["three"]["reassessment"])
        self.assertFalse(self.projection()["four"]["reassessment"])
        self.decide("two", "confirmed")
        self.decide("three", "confirmed")
        self.decide("two", None)
        self.assertFalse(self.projection()["two"]["fulfilled"])
        self.assertTrue(self.projection()["three"]["reassessment"])
        self.decide("two", "skipped")
        self.decide("three", "confirmed")
        self.decide("one", None)
        self.assertTrue(self.projection()["two"]["reassessment"])
        self.assertFalse(self.projection()["four"]["eligible"])

    def test_failed_repeat_preserves_fulfillment_and_free_mode_is_unchanged(self):
        self.execute("one")
        self.execute("two")
        self.execute("one", success=False)
        self.assertTrue(self.projection()["two"]["fulfilled"])
        self.snapshot["configuration"]["protocol_reference"] = None
        parameters = {"experiment_id": "free"}
        self.assertEqual(prepare_protocol_action(self.snapshot, [], "start_launched_experiment", parameters), parameters)

    def test_unconfirmed_execution_failure_does_not_fulfill_protocol_step(self):
        self.execute("one", success=False)
        self.snapshot["status"]["experiment_lifecycle_evidence"][-1]["details"] = {
            "reason": "Framework could not establish the Experiment execution outcome",
            "execution_unconfirmed": True, "cleanup_confirmed": True}
        projection = self.projection()
        self.assertFalse(projection["one"]["fulfilled"])
        self.assertFalse(projection["two"]["eligible"])
        self.execute("one")
        self.assertTrue(self.projection()["one"]["fulfilled"])
        self.assertTrue(self.projection()["two"]["eligible"])

    def test_missing_historical_applicability_is_not_replaced_by_invented_approval(self):
        self.execute("one")
        self.execute("two")
        for descriptor in self.snapshot["experiments"]:
            descriptor["details"].pop("progression_basis")
        history = deepcopy(self.snapshot)
        self.assertTrue(self.projection()["two"]["reassessment"])
        self.decide("two", "confirmed")
        self.assertTrue(self.projection()["two"]["fulfilled"])
        self.assertEqual(self.snapshot, history)
