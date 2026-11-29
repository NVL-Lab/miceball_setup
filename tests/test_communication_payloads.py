"""Operational confirmations do not transport the scientific archive."""

import asyncio
from copy import deepcopy
from dataclasses import replace
import json
import unittest

from lab_sync_acquisition import (InMemoryIngestor, NatsCommunicationBoundary,
    NatsControllerCommunication, RuntimeEvidenceMessage, RuntimeParticipant,
    ServiceMaintenanceInterface, SynchronizationManager)
from tests import test_sustained_acquisition as acquisition_fixture


class CommunicationPayloadTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.workflow = acquisition_fixture.SustainedAcquisitionTests()
        self.workflow.addCleanup = self.addCleanup
        self.workflow.addAsyncCleanup = self.addAsyncCleanup
        async def route_current_reads(workflow):
            if not getattr(self, "real_transport", False):
                workflow.pc._require_client = lambda: workflow.broker
                return
            client = workflow.pc._client
            workflow.pc._require_jetstream = client.jetstream
            await workflow.pc.ensure_streams()
            for handler in (workflow.storage_handler, workflow.intake, workflow.sync, workflow.handler):
                boundary = handler._boundary
                boundary._require_client = lambda: client
                boundary._require_jetstream = client.jetstream
                boundary._participant_command_subscriptions.clear()
                boundary._core_read_subscription = None
                await handler.subscribe_commands()
            await workflow.intake.subscribe_evidence(None)
        self.workflow.before_launch = route_current_reads
        await self.workflow.asyncSetUp()
        self.addAsyncCleanup(self.workflow.asyncTearDown)

    async def history(self):
        f = self.workflow
        for index in range(64):
            await f.handler.publish_evidence(RuntimeEvidenceMessage(
                f"observation-{index}", f.sid, "event", "node",
                {"observation": index, "details": "x" * 10000}, True))
        return f

    async def test_large_scientific_history_can_stop_and_release(self):
        f = await self.history()
        sizes = []
        publish = f.broker.publish

        async def bounded(subject, data, stream=None, reply=""):
            if stream == "LAB_COMMAND_RESULTS":
                sizes.append(len(data))
                if len(data) > 1048576:
                    raise ConnectionError("Isolated broker payload limit exceeded")
            return await publish(subject, data, stream, reply=reply)

        f.broker.publish = bounded
        result = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=RuntimeParticipant("storage_manager", "storage"), result_window_s=2)
        self.assertTrue(result.succeeded, result.error)
        archive = f.ingestor.read_session_closeout(f.sid)
        evidence = archive["runtime_evidence"]
        self.assertEqual(sum(m["evidence_id"].startswith("observation-") for m in evidence), 64)
        self.assertGreater(len(json.dumps(archive).encode()), 1048576)
        self.assertLess(max(sizes), 1048576)
        released = await f.controller.release_session(communication=f.communication, result_window_s=2)
        self.assertTrue(released.succeeded, released.error)
        self.assertEqual(f.ingestor.read_session_closeout(f.sid)["runtime_evidence"], evidence)

    async def test_closeout_expectations_reject_changed_configuration_and_lifecycle(self):
        f = self.workflow
        stopped = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=RuntimeParticipant("storage_manager", "storage"), result_window_s=2)
        self.assertTrue(stopped.succeeded, stopped.error)
        expected = {"accepted_session_config": f.controller._session.configuration.to_dict(),
                    "final_session_status": deepcopy(f.controller._session.final_status),
                    "session_lifecycle_evidence": [e.to_dict() for e in f.controller._session.transition_history],
                    "controller_evidence": []}
        for key in ("accepted_session_config", "final_session_status", "session_lifecycle_evidence"):
            changed = deepcopy(expected)
            changed[key] = {} if key != "session_lifecycle_evidence" else []
            result = await f.communication.request_persistence_command(
                RuntimeParticipant("ingestor", "ingestor"), "read_session_closeout", f.sid,
                {"expected": changed}, 2, command_id=json.dumps([f.sid, "read_session_closeout"], separators=(",", ":")))
            self.assertFalse(result.success)
            self.assertIn("conflicts", result.reason)
        expected["controller_evidence"] = [RuntimeEvidenceMessage(
            "missing-controller-evidence", f.sid, "event", "controller", {}, True).to_dict()]
        result = await f.communication.request_persistence_command(
            RuntimeParticipant("ingestor", "ingestor"), "read_session_closeout", f.sid,
            {"expected": expected}, 2, command_id=json.dumps([f.sid, "read_session_closeout"], separators=(",", ":")))
        self.assertTrue(result.success, result.reason)
        self.assertFalse(result.payload["controller_evidence_confirmed"])

    async def test_current_timing_and_saved_session_listing_do_not_return_histories(self):
        f = self.workflow
        before = f.clock.read_synchronization_status(f.sid)
        history = f.clock.session_timing_evidence(f.sid, "sync")
        f.clock._distributed_evidence.extend(history * 100)
        after = f.clock.read_synchronization_status(f.sid)
        encode = NatsCommunicationBoundary._encode
        print("Timing payload bytes: full history", len(encode({"timing_evidence": [m.to_dict() for m in f.clock.session_timing_evidence(f.sid, "sync")]})),
              "current status", len(encode(after)))
        before.pop("session_time_s")
        after.pop("session_time_s")
        self.assertEqual(before, after)
        listed = f.storage.list_storage_sessions()["sessions"]
        self.assertEqual(len(listed), 1)
        self.assertNotIn("accepted_session_config", listed[0])
        self.assertNotIn("collection_history", listed[0])
        detail = f.storage.read_storage_session(f.sid)
        print("Storage enumeration entry bytes: previous detail", len(encode(detail)), "summary", len(encode(listed[0])))
        self.assertEqual(detail["accepted_session_config"],
                         f.controller._session.configuration.to_dict())
        for index in range(16):
            f.controller.process_timing_quality_interpretation(RuntimeEvidenceMessage(
                f"quality-{index}", f.sid, "timing_quality_interpretation", "node",
                {"interpretation_label": "warning", "quality": {"details": "x" * 10000}}, True))
        snapshot = f.controller.read_controller_state(instance_id="current", control=None).details
        self.assertEqual(len(snapshot["timing"]), 1)
        self.assertEqual(snapshot["timing"][0]["originating_observation_id"], "quality-15")
        self.assertNotIn("interpretation", snapshot["timing"][0])
        self.assertNotIn("details", snapshot["status"]["last_command"])
        f.clock.mark_synchronization_unavailable(f.sid, "node", "sync", "Exchange unavailable")
        unavailable = f.clock.read_synchronization_status(f.sid)["qualities"][0]
        self.assertFalse(unavailable["measurement_valid"])
        self.assertEqual(unavailable["reason"], "Exchange unavailable")

    async def test_invalid_owner_confirmation_cannot_complete_and_explicit_retry_recovers(self):
        f = self.workflow
        publish = f.intake._boundary.publish_command_result
        injected = False
        async def invalid(result, operation):
            nonlocal injected
            if operation == "preserve_session_acquisition" and result.success and not injected:
                injected = True
                payload = deepcopy(result.payload)
                payload["finalized_intake"]["marker"]["evidence_id"] = "another-boundary"
                result = replace(result, payload=payload)
            await publish(result, operation)
        f.intake._boundary.publish_command_result = invalid
        failed = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=RuntimeParticipant("storage_manager", "storage"), result_window_s=2)
        self.assertFalse(failed.succeeded)
        self.assertEqual(f.controller.get_status()["session_state"], "stopping")
        preserved = f.ingestor.read_session_closeout(f.sid)["runtime_evidence"]
        recovered = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=RuntimeParticipant("storage_manager", "storage"), result_window_s=2)
        self.assertTrue(recovered.succeeded, recovered.error)
        self.assertEqual(f.ingestor.read_session_closeout(f.sid)["runtime_evidence"], preserved)


class RealPayloadTransportTests(CommunicationPayloadTests):
    real_transport = True

    async def test_large_scientific_history_can_stop_and_release(self):
        f = self.workflow
        await f.experiment()
        await f.until(lambda: f.camera.capture.read_count >= 3)
        self.assertTrue((await f.controller.stop_launched_experiment("experiment")).succeeded)
        frames, metadata = f.saved()
        self.assertGreaterEqual(len(frames), 3)
        await self.history()
        original = NatsCommunicationBoundary._encode
        sizes = []
        from unittest.mock import patch
        def measure(data):
            wire = original(data)
            if data.get("command_type") or data.get("result_id"):
                sizes.append((data.get("command_type") or data["result_id"], len(wire)))
            return wire
        with patch.object(NatsCommunicationBoundary, "_encode", staticmethod(measure)):
            result = await f.controller.normal_stop_session(communication=f.communication,
                storage_participant=RuntimeParticipant("storage_manager", "storage"), result_window_s=10)
            self.assertTrue(result.succeeded, result.error)
            saved = f.ingestor.read_session_closeout(f.sid)
            self.assertGreater(len(original(saved)), 1048576)
            for key, confirmation in f.intake._pending_closeout_results.items():
                command = json.loads(key)
                if command["command_type"] in {"preserve_session_acquisition", "preserve_session_terminal_record"}:
                    old = confirmation.to_dict()
                    old["payload"] = {**saved, "request_nonce": command["payload"]["request_nonce"],
                                      "request_payload": command["payload"]}
                    print("Closeout reconstructed old/current bytes", command["command_type"],
                          len(original(old)), len(original(confirmation.to_dict())))
            released = await f.controller.release_session(communication=f.communication, result_window_s=10)
            self.assertTrue(released.succeeded, released.error)
        restored = InMemoryIngestor(f.storage, recovery_journal_root=f.root / "journals",
            framework_recovery_journal_path=f.root / "framework.jsonl")
        self.assertEqual(restored.read_session_closeout(f.sid)["runtime_evidence"], saved["runtime_evidence"])
        self.assertLess(max(size for _, size in sizes), 1048576)
        remaining_frames, remaining_metadata = f.saved()
        self.assertEqual(remaining_frames.tobytes(), frames.tobytes())
        self.assertEqual(remaining_metadata, metadata)
        print("Payload bytes: previous rich readback", len(original(saved)), "largest corrected command/result", max(sizes, key=lambda item: item[1]))

    async def test_large_history_kill_retains_partial_preservation(self):
        f = await self.history()
        result = await f.controller.kill_session(communication=f.communication,
            storage_participant=RuntimeParticipant("storage_manager", "storage"), result_window_s=10,
            operator_authorized=True)
        self.assertTrue(result.succeeded, result.error)
        self.assertFalse(result.details["acquisition_preservation_eligible"])
        self.assertTrue(result.details["kill_preservation"]["preservation_confirmed"])
        self.assertFalse(result.details["kill_preservation"]["complete_receipt_confirmed"])
        self.assertEqual(sum(m["evidence_id"].startswith("observation-") for m in
            f.ingestor.read_session_closeout(f.sid)["runtime_evidence"]), 64)

    async def test_service_preservation_confirms_exact_boundary_without_echo(self):
        f = self.workflow
        boundary = NatsCommunicationBoundary("synchronization_manager", "extra", f.pc.servers)
        await boundary.connect()
        self.addAsyncCleanup(boundary.close)
        service = SynchronizationManager()
        async def close_resources(force):
            return True
        maintenance = ServiceMaintenanceInterface(service, RuntimeParticipant("synchronization_manager", "extra"),
            ingestor=None, storage_manager=None, preservation_window_s=2, close_resources=close_resources,
            evidence_publisher=boundary.publish_evidence,
            framework_communication=NatsControllerCommunication(boundary),
            framework_ingestor=RuntimeParticipant("ingestor", "ingestor"),
            framework_storage=RuntimeParticipant("storage_manager", "storage"))
        status = await maintenance.announce_readiness(startup=True)
        self.assertTrue(status["acceptance_confirmed"], status)
        message = status["evidence"]
        requests = NatsControllerCommunication(boundary)
        result = await requests.request_persistence_command(RuntimeParticipant("ingestor", "ingestor"),
            "preserve_service_evidence", None, {"evidence": [message], "acceptance_window_s": 2},
            2, command_id="same-boundary")
        self.assertTrue(result.success, result.reason)
        self.assertEqual(result.payload["accepted_evidence"], [{"session_id": None, "evidence_id": message["evidence_id"]}])
        self.assertNotIn("evidence", result.payload)
        self.assertNotIn("request_payload", result.payload)
        journal_before = (f.root / "framework.jsonl").read_bytes()
        rejection_received = asyncio.Event()
        owner_rejections = []
        async def observe(result):
            if result.command_id == "same-boundary" and not result.success:
                rejection_received.set()
        subscription = await requests.subscribe_command_results(None, callback=observe)
        try:
            payload = {"evidence": [message], "acceptance_window_s": 2,
                       "request_nonce": result.payload["request_nonce"]}
            identical = await requests.request_command(RuntimeParticipant("ingestor", "ingestor"),
                "preserve_service_evidence", None, payload, 2, command_id="same-boundary")
            self.assertIsNotNone(identical)
            self.assertTrue(identical.success, identical.reason)
            self.assertEqual(identical.payload, result.payload)

            reached, resume, published = asyncio.Event(), asyncio.Event(), asyncio.Event()
            publish_result = f.intake._boundary.publish_command_result
            publish_command = boundary.publish_command
            async def delay_rejection(response, operation):
                if operation == "preserve_service_evidence" and response.command_id == "same-boundary" and not response.success:
                    owner_rejections.append(response)
                    reached.set()
                    await resume.wait()
                await publish_result(response, operation)
            async def submitted(command, component_type):
                await publish_command(command, component_type)
                published.set()
            from unittest.mock import patch
            with patch.object(f.intake._boundary, "publish_command_result", side_effect=delay_rejection), \
                    patch.object(boundary, "publish_command", side_effect=submitted):
                task = asyncio.create_task(requests.request_command(RuntimeParticipant("ingestor", "ingestor"),
                    "preserve_service_evidence", None, {**payload, "acceptance_window_s": 2.0},
                    .1, command_id="same-boundary"))
                try:
                    await asyncio.wait_for(reached.wait(), 3)
                    await asyncio.wait_for(published.wait(), 3)
                    self.assertFalse(task.done(), "Cached success completed the conflicting submission")
                    self.assertIsNone(await asyncio.wait_for(task, 3))
                    self.assertFalse(rejection_received.is_set())
                finally:
                    resume.set()
                    if not task.done():
                        task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                await asyncio.wait_for(rejection_received.wait(), 3)
            self.assertIn("conflicts", owner_rejections[0].reason)
            self.assertTrue(any(r.success for r in requests.command_results))
            self.assertTrue(any(not r.success for r in requests.command_results))
            conflict = await requests.request_command(RuntimeParticipant("ingestor", "ingestor"),
                "preserve_service_evidence", None, {**payload, "acceptance_window_s": 2.0},
                2, command_id="same-boundary")
            self.assertIsNone(conflict, "Contradictory retained resolutions must remain unconfirmed")
        finally:
            await subscription.unsubscribe()
        changed = deepcopy(message)
        changed["payload"]["recorded_at"] += 1
        conflict = await requests.request_persistence_command(RuntimeParticipant("ingestor", "ingestor"),
            "preserve_service_evidence", None, {"evidence": [changed], "acceptance_window_s": 0},
            2, command_id="changed-boundary")
        self.assertFalse(conflict.success)
        self.assertTrue(f.ingestor.has_durable_runtime_evidence(RuntimeEvidenceMessage.from_dict(message)))
        self.assertEqual((f.root / "framework.jsonl").read_bytes(), journal_before)

    async def test_delayed_stale_confirmation_and_duplicate_retry(self):
        f = self.workflow
        publish = f.intake._boundary.publish_command_result
        reached, resume = asyncio.Event(), asyncio.Event()
        stale = True
        async def delayed(result, operation):
            nonlocal stale
            if operation == "preserve_session_acquisition" and result.success:
                if stale:
                    reached.set()
                    await resume.wait()
                    stale = False
                    result = replace(result, payload={**result.payload, "request_nonce": "previous-request"})
                else:
                    await publish(replace(result, result_id=result.result_id + "-duplicate"), operation)
            await publish(result, operation)
        f.intake._boundary.publish_command_result = delayed
        task = asyncio.create_task(f.controller.normal_stop_session(communication=f.communication,
            storage_participant=RuntimeParticipant("storage_manager", "storage"), result_window_s=2))
        try:
            await asyncio.wait_for(reached.wait(), 5)
            self.assertEqual(f.controller.get_status()["session_state"], "stopping")
            self.assertTrue(f.ingestor.read_session_closeout(f.sid)["preservation_confirmed"])
            resume.set()
            self.assertFalse((await task).succeeded)
            self.assertEqual(f.controller.get_status()["session_state"], "stopping")
        finally:
            resume.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        retry = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=RuntimeParticipant("storage_manager", "storage"), result_window_s=2)
        self.assertTrue(retry.succeeded, retry.error)
