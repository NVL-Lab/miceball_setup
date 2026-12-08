"""Participant timing demand uses real isolated transport, not Session-wide polling."""

import asyncio
from dataclasses import replace
import json
from pathlib import Path
from threading import Event, Thread
from time import monotonic, sleep
import unittest
from unittest.mock import AsyncMock, patch
from nats.js.errors import NotFoundError

from lab_sync_acquisition import (
    AcquisitionNode, DeviceManager, ExperimentConfiguration, NatsAcquisitionNodeCommunication,
    NatsCommunicationBoundary, RuntimeParticipant, ScientificOutputSelection, ServiceMaintenanceInterface,
)

from tests.nats_server_fixture import NATS_SERVER
from tests import test_distributed_synchronization as timing


@unittest.skipUnless(NATS_SERVER, "optional local nats-server unavailable")
class ActivityScopedSynchronizationTests(unittest.IsolatedAsyncioTestCase):
    async def workflow(self, *, other=False, launch_window_s=2, **settings):
        f = timing.DistributedSynchronizationTests()
        f.addCleanup, f.addAsyncCleanup = self.addCleanup, self.addAsyncCleanup
        await f.asyncSetUp()
        boundaries = await f._use_authorized_transport(assessment_interval_s=.04, **settings)
        if other:
            adapter = timing._CollectingAdapter("other-device", "fake", ("events",), True)
            adapter.initialize({})
            declaration = replace(timing.declaration(), device_id="other-device")
            node = AcquisitionNode(device_manager=DeviceManager((adapter,)), node_id="other", role="acquisition",
                synchronization_source_id="sync", default_local_storage_root=f.root / "other",
                device_declarations=(declaration,), error_evidence_location=str(f.root / "errors"))
            boundary = NatsCommunicationBoundary("acquisition_node", "other", boundaries["node"].servers)
            await boundary.connect()
            self.addAsyncCleanup(boundary.close)
            boundary.configure_controller_authority(account="LAB", bucket="AUTHORITY", key="controller", timeout_s=2)
            ServiceMaintenanceInterface(node, RuntimeParticipant("acquisition_node", "other"),
                ingestor=f.ingestor, storage_manager=f.ingestor._storage_manager, preservation_window_s=.1,
                close_resources=AsyncMock(return_value=True))
            handler = NatsAcquisitionNodeCommunication(boundary, node)
            await handler.subscribe_commands()
            f.participants += (RuntimeParticipant("acquisition_node", "other"),)
            boundaries["other"] = boundary
            f.other = node
            f.other_handler = handler

            def cleanup():
                if node.status()["is_running"]:
                    node.stop_runtime()
                if node.local_storage_manager is not None:
                    node.local_storage_manager.cleanup()

            self.addCleanup(cleanup)
            launch = f.controller.launch_session
            async def selected(*args, **kwargs):
                kwargs["result_window_s"] = launch_window_s
                return await launch({"node": (timing.declaration(),), "other": (declaration,)}, **kwargs)

            with patch.object(f.controller, "launch_session", side_effect=selected):
                await f.start()
        else:
            await f.start()
        traffic = []

        async def observe(message):
            try:
                body = json.loads(message.data)
            except (ValueError, UnicodeError):
                body = {}
            traffic.append((message.subject, len(message.data), body, message.reply))

        subscription = await boundaries["controller"]._client.subscribe(">", cb=observe)
        self.addAsyncCleanup(subscription.unsubscribe)
        await boundaries["controller"]._client.flush()
        return f, boundaries, traffic

    def reads(self, traffic):
        return [m for m in traffic if m[0].startswith("messages.")
                and not m[3].startswith("$JS.ACK.")
                and m[2].get("command_type") == "read_local_time"]

    def communication_summary(self, traffic):
        groups = {
            "core_read_requests": lambda m: m[0].startswith("runtime_read."),
            "jetstream_publications": lambda m: not m[3].startswith("$JS.ACK.") and (
                m[0].startswith("messages.") or m[0].startswith("command_results.")),
            "jetstream_deliveries": lambda m: m[3].startswith("$JS.ACK."),
            "jetstream_api_requests": lambda m: m[0].startswith("$JS.API."),
        }
        return {name: {"messages": len(selected := [m for m in traffic if predicate(m)]),
                       "payload_bytes": sum(m[1] for m in selected)} for name, predicate in groups.items()}

    async def until(self, predicate):
        async with asyncio.timeout(5):
            while not predicate():
                await asyncio.sleep(.001)

    async def synchronize(self, f, **payload):
        return await f.communication.request_runtime_command(f.participants[1],
            "assess_synchronization", f.sid, {"node_ids": ["node"], **payload}, 3)

    async def experiment(self, f, name="experiment", duration=60):
        return await f.controller.start_launched_experiment(name,
            scientific_outputs=(ScientificOutputSelection("device", "node", "events"),),
            configuration=ExperimentConfiguration(duration, {"node": 1000000}, 1000000,
                                                 participating_devices={"node": ["device"]}),
            storage_participant=f.participants[2])

    async def test_idle_session_and_isolated_assessment_do_not_poll(self):
        f, boundaries, traffic = await self.workflow()
        # This measures an interval spanning four configured assessment periods.
        await asyncio.sleep(.18)
        await boundaries["controller"]._client.flush()
        self.assertEqual(self.reads(traffic), [])
        clock = f.sync.current_session_time_s
        result = await self.synchronize(f)
        self.assertTrue(result.success, result.reason)
        self.assertGreater(f.sync.current_session_time_s, clock)
        traffic.clear()
        await asyncio.sleep(.18)
        await boundaries["controller"]._client.flush()
        self.assertEqual(self.reads(traffic), [])

    async def test_only_participants_are_measured_and_confirmed_stop_retires_interval(self):
        f, boundaries, traffic = await self.workflow(other=True)
        self.assertTrue((result := await self.experiment(f)).succeeded, result.error)
        traffic.clear()
        await self.until(lambda: len(self.reads(traffic)) >= 3)
        self.assertEqual({m[2]["target_id"] for m in self.reads(traffic)}, {"node"})
        self.assertTrue((await f.communication.request_runtime_command(RuntimeParticipant("acquisition_node", "node"),
            "run_one_iteration", f.sid, {}, 3)).success)
        self.assertTrue((stopped := await f.controller.stop_launched_experiment("experiment")).succeeded, stopped.error)
        saved = f.node.local_storage_manager.manifests[0]
        self.assertEqual(json.loads(Path(saved.local_storage_path).read_text())["timestamp_status"], "runtime_timestamped")
        await boundaries["controller"]._client.flush()
        traffic.clear()
        await asyncio.sleep(.18)
        self.assertEqual(self.reads(traffic), [])
        self.assertTrue((result := await self.experiment(f, "repeat")).succeeded, result.error)
        traffic.clear()
        await self.until(lambda: bool(self.reads(traffic)))
        # A delayed retirement of the old interval cannot remove the new interval.
        old_start = next(e.session_time_s for e in f.controller.get_status()["experiment_lifecycle_evidence"]
                         if e.experiment_id == "experiment" and e.event_type == "experiment_start")
        self.assertTrue((await self.synchronize(f, retire_measurements_started_at_s=old_start)).success)
        traffic.clear()
        await self.until(lambda: bool(self.reads(traffic)))
        self.assertTrue((await f.controller.stop_launched_experiment("repeat")).succeeded)

    async def test_idle_expiry_refreshes_at_activation_after_preparation(self):
        f, _, traffic = await self.workflow(max_mapping_age_s=3)
        original = f.node.status()["active_synchronization_mapping"]
        await asyncio.sleep(3.1)
        self.assertTrue(f.node.check_node_readiness().ready)
        prepared = asyncio.Event()
        prepare = f.node.prepare_experiment_scientific_outputs

        def inspect(*args, **kwargs):
            self.assertEqual(self.reads(traffic), [])
            prepared.set()
            return prepare(*args, **kwargs)

        with patch.object(f.node, "prepare_experiment_scientific_outputs", side_effect=inspect):
            result = await self.experiment(f)
        self.assertTrue(prepared.is_set())
        self.assertTrue(result.succeeded, result.error)
        self.assertNotEqual(original, f.node.status()["active_synchronization_mapping"])
        self.assertTrue((await f.controller.stop_launched_experiment("experiment")).succeeded)

    async def test_failed_preparation_never_arms_periodic_measurements(self):
        f, _, traffic = await self.workflow()
        with patch.object(f.node, "prepare_experiment_scientific_outputs", side_effect=OSError("stream unavailable")):
            result = await self.experiment(f)
        self.assertFalse(result.succeeded)
        await asyncio.sleep(.18)
        self.assertEqual(self.reads(traffic), [])

    async def test_bound_is_mapping_projection_for_each_node_and_ignores_late_work(self):
        f, _, traffic = await self.workflow(other=True)
        result = await self.synchronize(f, node_ids=["node", "other"], measurement_duration_s=.24)
        self.assertTrue(result.success, result.reason)
        bounds = result.payload["measurement_end_session_time_s"]
        self.assertEqual(set(bounds), {"node", "other"})
        for q in result.payload["qualities"]:
            m = q["mapping"]
            d = m["local_time_anchor_s"] + (result.payload["session_time_s"] + .24
                - m["session_time_anchor_s"]) / m["scale"]
            delta = d - q["measured_local_time_s"]
            c = m["session_time_anchor_s"] + m["scale"] * (q["measured_local_time_s"] - m["local_time_anchor_s"])
            config = q["configuration"]
            expected = c + q["uncertainty_s"] + max(
                (config["initial_scale"] - config["clock_rate_error_bound"]) * delta,
                (config["initial_scale"] + config["clock_rate_error_bound"]) * delta)
            self.assertGreaterEqual(bounds[q["acquisition_node_id"]], expected)
            self.assertAlmostEqual(bounds[q["acquisition_node_id"]], expected, places=8)
        # No activation or completion notification follows; Controller disappears.
        await self.until(lambda: f.sync.current_session_time_s > max(bounds.values()) + .08)
        traffic.clear()
        await asyncio.sleep(.18)
        self.assertEqual(self.reads(traffic), [])
        self.assertTrue(f.sync.is_running)

    async def test_mapping_changed_before_activation_cannot_enable_acquisition(self):
        f, _, _ = await self.workflow()
        request = f.controller._request_launched_runtime

        async def renew_before_activation(participant, operation, payload):
            if operation == "activate_experiment_runtime":
                renewed = await f.communication.request_runtime_command(f.participants[1], "resynchronize",
                    f.sid, {"node_ids": ["node"]}, 3)
                self.assertTrue(renewed.success, renewed.reason)
            return await request(participant, operation, payload)

        with patch.object(f.controller, "_request_launched_runtime", side_effect=renew_before_activation):
            result = await self.experiment(f)
        self.assertFalse(result.succeeded)
        self.assertIn("authorized synchronization mapping", result.error)
        self.assertFalse(f.node.experiment_runtime_active)
        self.assertTrue(all(Path(m.local_storage_path).read_text() == ""
                            for m in f.node.local_storage_manager.manifests))

    async def test_unconfirmed_activation_and_cleanup_cannot_leave_unbounded_measurements(self):
        f, _, traffic = await self.workflow()
        request = f.controller._request_launched_runtime

        async def lose_activation_response(participant, operation, payload):
            result = await request(participant, operation, payload)
            if operation == "activate_experiment_runtime":
                raise ConnectionError("Activation reply lost")
            return result

        with patch.object(f.controller, "_request_launched_runtime", side_effect=lose_activation_response), patch.object(
                f.node, "finalize_experiment_scientific_outputs", side_effect=OSError("cleanup unavailable")):
            result = await self.experiment(f, duration=.25)
            self.assertFalse(result.succeeded)
            self.assertTrue(f.node.experiment_runtime_active)
            await asyncio.sleep(.5)
            traffic.clear()
            await asyncio.sleep(.18)
            self.assertEqual(self.reads(traffic), [])
            self.assertTrue(f.node.experiment_runtime_active)
        # Test disposal is not a claim that uncertain cleanup succeeded earlier.
        f.node.finalize_experiment_scientific_outputs("experiment")

    async def test_pending_publication_recovers_after_measurement_retirement(self):
        f, boundaries, traffic = await self.workflow()
        publish = boundaries["sync"].publish_evidence
        attempted, release, recovered = asyncio.Event(), asyncio.Event(), asyncio.Event()
        retained = []

        async def unavailable(message):
            if message.evidence_type == "timing_quality_observation":
                if not retained:
                    retained.append(message)
                if message.evidence_id == retained[0].evidence_id:
                    attempted.set()
                    if not release.is_set():
                        raise ConnectionError("Durable publication unavailable")
                    self.assertEqual(message, retained[0])
                    await publish(message)
                    recovered.set()
                    return
            await publish(message)

        with patch.object(boundaries["sync"], "publish_evidence", side_effect=unavailable):
            # A failed isolated assessment creates no demand but must still retry its evidence.
            result = await self.synchronize(f)
            self.assertFalse(result.success)
            await asyncio.wait_for(attempted.wait(), 3)
            traffic.clear()
            release.set()
            await asyncio.wait_for(recovered.wait(), 3)
            await self.until(lambda: f.ingestor.has_durable_runtime_evidence(retained[0]))
            await asyncio.sleep(.12)
            self.assertEqual(self.reads(traffic), [])
        evidence = f.sync.session_timing_evidence(f.sid, "sync")
        self.assertTrue(all(f.ingestor.has_durable_runtime_evidence(m) for m in evidence))
        self.assertEqual(sum(m.evidence_id == retained[0].evidence_id for m in f.ingestor.accepted_runtime_evidence), 1)

    async def test_started_collection_keeps_late_observation_after_measurements_retire(self):
        f, boundaries, traffic = await self.workflow()
        await boundaries["node"].close()
        ready, stop = Event(), Event()
        errors = []

        async def remote_node():
            boundary = NatsCommunicationBoundary("acquisition_node", "node", boundaries["node"].servers)
            try:
                await boundary.connect()
                boundary.configure_controller_authority(account="LAB", bucket="AUTHORITY", key="controller", timeout_s=2)
                await NatsAcquisitionNodeCommunication(boundary, f.node).subscribe_commands()
                ready.set()
                while not stop.is_set():
                    await asyncio.sleep(.01)
            except Exception as error:
                errors.append(error)
                ready.set()
            finally:
                await boundary.close()

        worker = Thread(target=lambda: asyncio.run(remote_node()))
        worker.start()

        async def cleanup_worker():
            stop.set()
            await asyncio.to_thread(worker.join, 10)
            self.assertFalse(worker.is_alive())

        self.addAsyncCleanup(cleanup_worker)
        await self.until(ready.is_set)
        self.assertEqual(errors, [])
        self.assertTrue((result := await self.experiment(f, duration=2)).succeeded, result.error)
        adapter, = f.node._runtime_device_manager.adapters
        entered, release = Event(), Event()
        self.addCleanup(release.set)
        returned = []

        def collect(products, **context):
            entered.set()
            if not release.wait(5):
                raise TimeoutError("Test did not release its in-flight read")
            local = monotonic()
            returned.append(local)
            return {"scientific_products": {p.data_product_id: [
                {"value": 9, "acquisition_node_local_time_s": local}] for p in products}, "operational_evidence": ()}

        # The node has its own event loop, as on a remote deployment. Its actual
        # synchronous acquisition callback may block without blocking the clock owner.
        with patch.object(adapter, "collect_products", side_effect=collect):
            iteration = asyncio.create_task(f.communication.request_runtime_command(
                RuntimeParticipant("acquisition_node", "node"), "run_one_iteration", f.sid, {}, 5))
            try:
                await self.until(entered.is_set)
                await asyncio.sleep(2.2)
                traffic.clear()
                await asyncio.sleep(.18)
                self.assertEqual(self.reads(traffic), [])
                self.assertFalse(iteration.done())
            finally:
                release.set()
                completed = await iteration
                self.assertIsNotNone(completed)
                self.assertTrue(completed.success, completed.reason)
        expiry = f.node.read_experiment_expiry("experiment")
        self.assertIsNone(expiry, "Measurement retirement is not scientific finalization")
        self.assertTrue(f.node.experiment_runtime_active)
        f.node.expire_experiment_if_due()
        manifest, = f.node.local_storage_manager.manifests
        row = json.loads(Path(manifest.local_storage_path).read_text())
        self.assertEqual(row["acquisition_node_local_time_s"], returned[0])
        self.assertEqual(row["value"], 9)
        start = next(e.session_time_s for e in f.controller.get_status()["experiment_lifecycle_evidence"]
                     if e.event_type == "experiment_start")
        self.assertGreater(row["session_time_s"], start + 2)
        self.assertIn(row["timestamp_status"], {"runtime_timestamped", "synchronization_degraded"})

    async def test_actual_idle_active_and_retired_communication(self):
        f, boundaries, traffic = await self.workflow()
        await asyncio.sleep(.35)
        idle = self.communication_summary(list(traffic))
        print("D464 idle 0.35s:", json.dumps(idle, sort_keys=True), flush=True)
        self.assertEqual(self.reads(traffic), [])
        self.assertFalse(any(m[0].startswith("runtime_read.") for m in traffic))
        self.assertTrue((result := await self.experiment(f)).succeeded, result.error)
        traffic.clear()
        await asyncio.sleep(.35)
        active = self.communication_summary(list(traffic))
        print("D464 active 0.35s:", json.dumps(active, sort_keys=True), flush=True)
        self.assertTrue(self.reads(traffic))
        self.assertTrue((await f.controller.stop_launched_experiment("experiment")).succeeded)
        await boundaries["controller"]._client.flush()
        traffic.clear()
        await asyncio.sleep(.35)
        print("D464 retired 0.35s:", json.dumps(self.communication_summary(list(traffic)), sort_keys=True), flush=True)
        self.assertEqual(self.reads(traffic), [])
        self.assertFalse(any(m[0].startswith("runtime_read.") for m in traffic))

    async def test_invalid_or_unconfirmed_demand_cannot_activate_experiment(self):
        f, _, traffic = await self.workflow()
        for duration in (None, True, 0, -1, float("inf")):
            result = await self.synchronize(f, measurement_duration_s=duration)
            self.assertFalse(result.success)
        result = await self.synchronize(f, measurement_duration_s=1, retire_measurements_started_at_s=0)
        self.assertFalse(result.success)
        self.assertEqual(self.reads(traffic), [])
        request = f.controller._launch_communication.request_runtime_command

        async def lose_bound(participant, operation, *args, **kwargs):
            result = await request(participant, operation, *args, **kwargs)
            if operation == "assess_synchronization" and result and "qualities" in result.payload:
                return replace(result, payload={k: v for k, v in result.payload.items()
                                                if k != "measurement_end_session_time_s"})
            return result

        with patch.object(f.controller._launch_communication, "request_runtime_command", side_effect=lose_bound):
            result = await self.experiment(f)
        self.assertFalse(result.succeeded)
        self.assertIn("measurement admission is unconfirmed", result.error)
        self.assertFalse(f.node.experiment_runtime_active)

    async def test_delayed_exchange_does_not_start_another_read_after_bound(self):
        f, boundaries, traffic = await self.workflow()
        result = await self.synchronize(f, measurement_duration_s=.3)
        self.assertTrue(result.success, result.reason)
        end = result.payload["measurement_end_session_time_s"]["node"]
        entered, release = asyncio.Event(), asyncio.Event()
        publish = boundaries["node"].publish_command_result

        async def delay(result, operation):
            if operation == "read_local_time":
                entered.set()
                await release.wait()
            await publish(result, operation)

        traffic.clear()
        with patch.object(boundaries["node"], "publish_command_result", side_effect=delay):
            try:
                await asyncio.wait_for(entered.wait(), 3)
                await self.until(lambda: f.sync.current_session_time_s > end + .05)
            finally:
                release.set()
            await self.until(lambda: any("interval ended" in m.payload.get("reason", "")
                for m in f.sync.session_timing_evidence(f.sid, "sync")))
        await asyncio.sleep(.12)
        self.assertEqual(len(self.reads(traffic)), 1)
        partial, = [m for m in f.sync.session_timing_evidence(f.sid, "sync")
                    if "interval ended" in m.payload.get("reason", "")]
        self.assertEqual(len(partial.payload["exchanges"]), 1)
        await self.until(lambda: f.ingestor.has_durable_runtime_evidence(partial))

    async def test_sustained_acquisition_and_preservation_across_experiments_and_sessions(self):
        f, _, _ = await self.workflow()
        transport = f.transport_handler
        await transport.start_acquisition_execution()

        async def cleanup_execution():
            await transport.stop_acquisition_execution()
            if transport._publication_task is not None:
                transport._publication_task.cancel()
                await asyncio.gather(transport._publication_task, return_exceptions=True)

        self.addAsyncCleanup(cleanup_execution)
        paths = []
        for identity in ("first", "repeat"):
            result = await self.experiment(f, identity)
            self.assertTrue(result.succeeded, result.error)
            await self.until(lambda: any(m.experiment_id == identity and Path(m.local_storage_path).stat().st_size
                                        for m in f.node.local_storage_manager.manifests))
            result = await f.controller.stop_launched_experiment(identity)
            self.assertTrue(result.succeeded, result.error)
            self.assertFalse(transport.acquisition_execution_active)
            manifest, = [m for m in f.node.local_storage_manager.manifests if m.experiment_id == identity]
            path = Path(manifest.local_storage_path)
            data = path.read_bytes()
            self.assertTrue(data)
            self.assertTrue(all(json.loads(line)["experiment_id"] == identity for line in data.splitlines()))
            paths.append((path, data))
        retained = f.sync.session_timing_evidence(f.sid, "sync")
        result = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=f.participants[2], result_window_s=5)
        self.assertTrue(result.succeeded, result.error)
        self.assertTrue(all(f.ingestor.has_durable_runtime_evidence(m) for m in retained))
        self.assertIsNone(f.node.status()["session_id"])
        released = await f.controller.release_session(communication=f.communication, result_window_s=3)
        self.assertTrue(released.succeeded, released.error)
        await f.start()
        result = await self.experiment(f, "next-session")
        self.assertTrue(result.succeeded, result.error)
        result = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=f.participants[2], result_window_s=5)
        self.assertTrue(result.succeeded, result.error)
        self.assertTrue(all(path.read_bytes() == data for path, data in paths))


@unittest.skipUnless(NATS_SERVER, "optional local nats-server unavailable")
class UnconfirmedActivationTests(unittest.IsolatedAsyncioTestCase):
    until = ActivityScopedSynchronizationTests.until
    experiment = ActivityScopedSynchronizationTests.experiment

    async def workflow(self, *, sustained=True, **settings):
        if settings.get("other"):
            settings["launch_window_s"] = 8
        f, boundaries, traffic = await ActivityScopedSynchronizationTests.workflow(self, **settings)
        for handler in (f.transport_handler, *((f.other_handler,) if hasattr(f, "other_handler") else ())):
            adapter, = handler._acquisition_node._runtime_device_manager.adapters
            collect = adapter.collect_products

            def simulated_device(products, _collect=collect, **context):
                sleep(.01)
                return _collect(products, **context)

            self.enterContext(patch.object(adapter, "collect_products", side_effect=simulated_device))
            if sustained:
                await handler.start_acquisition_execution()

            async def cleanup(handler=handler):
                await handler.stop_acquisition_execution()
                if handler._publication_task is not None:
                    handler._publication_task.cancel()
                    await asyncio.gather(handler._publication_task, return_exceptions=True)

            self.addAsyncCleanup(cleanup)
        return f, boundaries, traffic

    def lose_activation_reply(self, boundary):
        publish = boundary.publish_command_result

        async def withheld(result, operation):
            if operation != "activate_experiment_runtime" or not result.success:
                await publish(result, operation)

        return patch.object(boundary, "publish_command_result", side_effect=withheld)

    async def test_unconfirmed_execution_with_confirmed_cleanup_allows_next_experiment(self):
        f, boundaries, _ = await self.workflow(sustained=False)
        with self.lose_activation_reply(boundaries["node"]):
            result = await self.experiment(f)
        self.assertFalse(result.succeeded)
        self.assertEqual(result.details["outcome"], "unconfirmed")
        terminal = f.controller.get_status()["experiment_lifecycle_evidence"][-1]
        self.assertEqual(terminal.event_type, "experiment_fail")
        self.assertTrue(terminal.details["execution_unconfirmed"])
        self.assertTrue(terminal.details["cleanup_confirmed"])
        self.assertIn("Framework", terminal.details["reason"])
        self.assertFalse(await f.controller.reconcile_launched_experiment_expiry("experiment"))
        self.assertTrue((await self.experiment(f, name="next")).succeeded)
        self.assertTrue((await f.controller.stop_launched_experiment("next")).succeeded)

    async def test_unresolved_cleanup_retains_context_until_explicit_stop(self):
        f, boundaries, _ = await self.workflow(sustained=False)
        request = f.communication.request_runtime_command

        async def blocked(participant, operation, *args, **kwargs):
            if operation == "finalize_experiment_scientific_outputs":
                raise ConnectionError("cleanup delivery unavailable")
            return await request(participant, operation, *args, **kwargs)

        with self.lose_activation_reply(boundaries["node"]), patch.object(
                f.communication, "request_runtime_command", side_effect=blocked):
            self.assertFalse((await self.experiment(f)).succeeded)
            self.assertEqual(f.controller.get_status()["active_experiment_id"], "experiment")
            self.assertFalse((await self.experiment(f, name="overlap")).succeeded)
            self.assertFalse((await f.controller.stop_launched_experiment("experiment")).succeeded)
        self.assertTrue((await f.controller.stop_launched_experiment("experiment")).succeeded)
        terminal = f.controller.get_status()["experiment_lifecycle_evidence"][-1]
        self.assertEqual(terminal.event_type, "experiment_fail")
        self.assertTrue(terminal.details["execution_unconfirmed"])
        self.assertTrue((await self.experiment(f, name="next")).succeeded)
        self.assertTrue((await f.controller.stop_launched_experiment("next")).succeeded)

    async def test_normal_stop_resolves_unknown_execution_as_framework_failure(self):
        f, boundaries, _ = await self.workflow(sustained=False)
        request = f.communication.request_runtime_command

        async def blocked(participant, operation, *args, **kwargs):
            if operation in {"finalize_experiment_scientific_outputs", "stop_runtime"}:
                raise ConnectionError("cleanup delivery unavailable")
            return await request(participant, operation, *args, **kwargs)

        with self.lose_activation_reply(boundaries["node"]), patch.object(
                f.communication, "request_runtime_command", side_effect=blocked):
            self.assertFalse((await self.experiment(f)).succeeded)
            self.assertFalse((await f.controller.stop_launched_session()).succeeded)
            self.assertEqual(f.controller.get_status()["active_experiment_id"], "experiment")
            self.assertEqual(f.controller.get_status()["session_state"], "running")
        result = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=f.participants[2], result_window_s=5)
        self.assertTrue(result.succeeded, result.error)
        terminal = f.controller.get_status()["experiment_lifecycle_evidence"][-1]
        self.assertEqual(terminal.event_type, "experiment_fail")
        self.assertTrue(terminal.details["execution_unconfirmed"])
        self.assertTrue((await f.controller.release_session(communication=f.communication, result_window_s=5)).succeeded)

    async def test_lost_activation_reply_accepts_expiry_and_releases_session(self):
        f, boundaries, _ = await self.workflow()
        withheld = asyncio.Event()
        publish = boundaries["node"].publish_command_result
        request = f.communication.request_runtime_command

        async def lose_reply(result, operation):
            if operation == "activate_experiment_runtime" and result.success:
                withheld.set()
                return
            await publish(result, operation)

        async def cleanup_unreachable(participant, operation, *args, **kwargs):
            if operation == "finalize_experiment_scientific_outputs":
                raise ConnectionError("Cleanup request did not reach the node")
            return await request(participant, operation, *args, **kwargs)

        with patch.object(boundaries["node"], "publish_command_result", side_effect=lose_reply), patch.object(
                f.communication, "request_runtime_command", side_effect=cleanup_unreachable):
            result = await self.experiment(f, duration=1)
            self.assertTrue(withheld.is_set())
            await self.until(lambda: f.node.read_experiment_expiry("experiment") is not None)
        expiry = f.node.read_experiment_expiry("experiment")
        self.assertTrue(expiry.payload["finalization_confirmed"])
        await self.until(lambda: f.ingestor.has_durable_runtime_evidence(expiry))
        expiry_subscription, = [s for s in f.controller._launch_subscriptions
            if hasattr(s, "_session_responsibility")
            and (await s.consumer_info()).config.metadata.get("purpose") == "expiry"]
        info = await expiry_subscription.consumer_info()
        events = f.controller.get_status()["experiment_lifecycle_evidence"]
        print("D466 lost reply:", {"request_succeeded": result.succeeded,
            "canonical_events": [e.event_type for e in events], "expiry_ack_pending": info.num_ack_pending,
            "authorization_retained": (f.sid, "experiment", "node") in f.controller._experiment_deadlines}, flush=True)
        self.assertEqual([e.event_type for e in events], ["experiment_start", "experiment_stop"])
        await self.until(lambda: "experiment" != f.controller.get_status()["active_experiment_id"])
        async with asyncio.timeout(5):
            while (info := await expiry_subscription.consumer_info()).num_ack_pending or info.num_pending:
                await asyncio.sleep(.01)
        manifest, = f.node.local_storage_manager.manifests
        original = Path(manifest.local_storage_path).read_bytes()
        self.assertTrue(original)
        stopped = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=f.participants[2], result_window_s=5)
        self.assertTrue(stopped.succeeded, stopped.error)
        confirmation = f.ingestor._storage_manager.get_persisted_session_preservation_confirmation(f.sid)
        self.assertIsNotNone(confirmation)
        self.assertIn(expiry.to_dict(), confirmation["runtime_evidence"])
        released = await f.controller.release_session(communication=f.communication, result_window_s=5)
        self.assertTrue(released.succeeded, released.error)
        js, stream, consumer = expiry_subscription._session_responsibility
        with self.assertRaises(NotFoundError):
            await js.consumer_info(stream, consumer)
        self.assertEqual(Path(manifest.local_storage_path).read_bytes(), original)

    async def test_delayed_expiry_is_acknowledged_without_rewriting_failure_or_next_experiment(self):
        f, boundaries, _ = await self.workflow()
        subscription, = [s for s in f.controller._launch_subscriptions
            if hasattr(s, "_session_responsibility")
            and (await s.consumer_info()).config.metadata.get("purpose") == "expiry"]
        receive = subscription._sub._cb
        request = f.communication.request_runtime_command
        waiting, release = asyncio.Event(), asyncio.Event()
        self.addCleanup(release.set)

        async def delayed(message):
            waiting.set()
            await release.wait()
            await receive(message)

        async def blocked(participant, operation, *args, **kwargs):
            if operation == "finalize_experiment_scientific_outputs":
                raise ConnectionError("cleanup delivery unavailable")
            return await request(participant, operation, *args, **kwargs)

        with patch.object(subscription._sub, "_cb", side_effect=delayed):
            with self.lose_activation_reply(boundaries["node"]), patch.object(
                    f.communication, "request_runtime_command", side_effect=blocked):
                result = await self.experiment(f, duration=.3)
            self.assertFalse(result.succeeded)
            await asyncio.wait_for(waiting.wait(), 5)
            result = await f.controller.stop_launched_experiment("experiment")
            self.assertTrue(result.succeeded, result.error)
            history = f.controller.get_status()["experiment_lifecycle_evidence"]
            self.assertEqual(history[-1].event_type, "experiment_fail")
            self.assertTrue((await self.experiment(f, name="next")).succeeded)
            release.set()
            expiry = f.node.read_experiment_expiry("experiment")
            await self.until(lambda: f.ingestor.has_durable_runtime_evidence(expiry))
            async with asyncio.timeout(5):
                while (info := await subscription.consumer_info()).num_pending or info.num_ack_pending:
                    await asyncio.sleep(.01)
            self.assertEqual(f.controller.get_status()["active_experiment_id"], "next")
            self.assertEqual(f.controller.get_status()["experiment_lifecycle_evidence"][:-1], history)
            self.assertTrue(await f.controller.reconcile_launched_experiment_expiry("experiment"))
            self.assertFalse(f.controller.accept_experiment_expiry(expiry))
            for message in (
                    replace(expiry, session_id="wrong-session"), replace(expiry, source_id="wrong-node"),
                    replace(expiry, payload={**expiry.payload, "experiment_id": "wrong-experiment"}),
                    replace(expiry, payload={**expiry.payload, "local_deadline_s": -1}),
                    replace(expiry, payload={**expiry.payload, "mapping": {}}),
                    replace(expiry, payload={**expiry.payload, "artifact_manifest_ids": []}),
                    replace(expiry, evidence_id="conflicting-expiry")):
                with self.assertRaises((ValueError, RuntimeError)):
                    f.controller.accept_experiment_expiry(message)
            self.assertEqual(f.controller.get_status()["active_experiment_id"], "next")
        result = await f.controller.stop_launched_experiment("next")
        self.assertTrue(result.succeeded, result.error)
        stopped = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=f.participants[2], result_window_s=5)
        self.assertTrue(stopped.succeeded, stopped.error)
        self.assertTrue((await f.controller.release_session(communication=f.communication, result_window_s=5)).succeeded)

    async def test_mixed_activation_requires_all_participant_completion_proofs(self):
        f, boundaries, _ = await self.workflow(other=True)
        publish = boundaries["other"].publish_evidence
        waiting, release = asyncio.Event(), asyncio.Event()
        self.addCleanup(release.set)

        async def delayed(message):
            if message.evidence_type == "experiment_duration_expired":
                waiting.set()
                await release.wait()
            await publish(message)

        with self.lose_activation_reply(boundaries["other"]), patch.object(
                boundaries["other"], "publish_evidence", side_effect=delayed):
            task = asyncio.create_task(f.controller.start_launched_experiment("both",
                scientific_outputs=(ScientificOutputSelection("device", "node", "events"),
                                    ScientificOutputSelection("other-device", "other", "events")),
                configuration=ExperimentConfiguration(3, {"node": 1000000, "other": 1000000}, 1000000,
                    participating_devices={"node": ["device"], "other": ["other-device"]}),
                storage_participant=f.participants[2]))
            async def finish():
                release.set()
                if not task.done():
                    task.cancel()
                await asyncio.gather(task, return_exceptions=True)

            self.addAsyncCleanup(finish)
            try:
                await asyncio.wait_for(waiting.wait(), 15)
            except TimeoutError:
                self.fail(f"No other-node expiry: {task.result() if task.done() else 'activation pending'}")
            await self.until(lambda: f.node.read_experiment_expiry("both") is not None)
            await self.until(lambda: (f.sid, "both", "node") in f.controller._experiment_expiry_evidence)
            self.assertEqual(f.controller.get_status()["active_experiment_id"], "both")
            self.assertEqual([e.event_type for e in f.controller.get_status()["experiment_lifecycle_evidence"]],
                             ["experiment_start"])
            release.set()
            self.assertFalse((await task).succeeded)
            self.assertTrue(await f.controller.reconcile_launched_experiment_expiry("both"))
            events = f.controller.get_status()["experiment_lifecycle_evidence"]
            self.assertEqual([e.event_type for e in events], ["experiment_start", "experiment_stop"])
            self.assertEqual(len(events[-1].details["expiry_evidence_ids"]), 2)

    async def test_partial_cleanup_and_completion_do_not_release_execution_context(self):
        f, boundaries, _ = await self.workflow(other=True, sustained=False)
        request = f.communication.request_runtime_command

        async def blocked(participant, operation, *args, **kwargs):
            if participant.component_id == "other" and operation == "finalize_experiment_scientific_outputs":
                raise ConnectionError("other cleanup unavailable")
            return await request(participant, operation, *args, **kwargs)

        with self.lose_activation_reply(boundaries["other"]), patch.object(
                f.communication, "request_runtime_command", side_effect=blocked):
            result = await f.controller.start_launched_experiment("both",
                scientific_outputs=(ScientificOutputSelection("device", "node", "events"),),
                configuration=ExperimentConfiguration(60, {"node": 1000000, "other": 1000000}, 1000000,
                    participating_devices={"node": ["device"], "other": ["other-device"]}),
                storage_participant=f.participants[2])
            self.assertFalse(result.succeeded)
            self.assertEqual(f.controller.get_status()["active_experiment_id"], "both")
            self.assertFalse(f.node.experiment_runtime_active)
            self.assertTrue(f.other.experiment_runtime_active)
        self.assertTrue((await f.controller.stop_launched_experiment("both")).succeeded)
        self.assertEqual(f.controller.get_status()["experiment_lifecycle_evidence"][-1].event_type, "experiment_fail")

    async def test_queued_scientific_failure_precedes_successful_expiry(self):
        f, boundaries, _ = await self.workflow()
        adapter, = f.node._runtime_device_manager.adapters
        collect = adapter.collect_products
        calls = 0
        request = f.communication.request_runtime_command

        async def queued_proofs(participant, operation, *args, **kwargs):
            result = await request(participant, operation, *args, **kwargs)
            if operation == "activate_experiment_runtime":
                await self.until(lambda: (f.sid, "experiment", "node") in f.controller._experiment_expiry_evidence
                                 and bool(f.controller.controller_action_decisions))
                self.assertTrue(f.controller._experiment_operation_lock.locked())
            return result

        def fails_after_partial_recording(products, **context):
            nonlocal calls
            calls += 1
            if calls >= 3:
                raise OSError("simulated confirmed collection failure")
            return collect(products, **context)

        with patch.object(adapter, "collect_products", side_effect=fails_after_partial_recording), self.lose_activation_reply(
                boundaries["node"]), patch.object(f.communication, "request_runtime_command", side_effect=queued_proofs):
            result = await self.experiment(f, duration=3)
        self.assertFalse(result.succeeded)
        self.assertGreaterEqual(calls, 3)
        await self.until(lambda: f.controller.get_status()["active_experiment_id"] is None)
        events = f.controller.get_status()["experiment_lifecycle_evidence"]
        self.assertEqual([e.event_type for e in events], ["experiment_start", "experiment_fail"])
        self.assertEqual(events[-1].details["acquisition_health_policy"], "decision_458")
        self.assertNotIn("execution_unconfirmed", events[-1].details)
        self.assertEqual(f.controller.get_status()["session_state"], "running")
        self.assertTrue(f.controller.controller_action_decisions)
        manifest, = f.node.local_storage_manager.manifests
        self.assertEqual(len(Path(manifest.local_storage_path).read_text().splitlines()), 2)
        expiry = f.node.read_experiment_expiry("experiment")
        self.assertIsNotNone(expiry)
        self.assertTrue(expiry.payload["finalization_confirmed"])
        self.assertFalse(f.controller.accept_experiment_expiry(expiry))
        self.assertEqual(f.controller.get_status()["experiment_lifecycle_evidence"], events)


if __name__ == "__main__":
    unittest.main()
