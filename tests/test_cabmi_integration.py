"""Independent devices use actual Experiment, occurrence and native-file ownership paths."""

import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from threading import Event, Thread
from time import monotonic
from types import SimpleNamespace
from unittest.mock import patch
import unittest

from lab_sync_acquisition import (
    AcquisitionNode, Controller, DeviceDeclaration, DeviceManager, ExperimentConfiguration,
    InMemoryIngestor, LocalStorageManager, PersistentStorageManager, ScientificOutputSelection,
    ScientificProductDeclaration, SessionConfig, SynchronizationManager,
    ServiceMaintenanceInterface, RuntimeParticipant,
    NatsCommunicationBoundary, NatsAcquisitionNodeCommunication,
)
from tests.nats_server_fixture import acquire_test_controller_authority, NATS_SERVER
from lab_sync_acquisition.cabmi_devices import (
    MicroscopeDeviceAdapter, CaBMIDeviceAdapter, SpeakerDeviceAdapter, WaterPumpDeviceAdapter,
    LickometerDeviceAdapter, SimulatedCaBMIDevice,
)


def scientific_devices(node="node", *, injected=True):
    adapters, declarations, settings, outputs = [], [], {}, []
    for identity, cls in (("microscope", MicroscopeDeviceAdapter), ("cabmi", CaBMIDeviceAdapter),
                          ("speaker", SpeakerDeviceAdapter), ("pump", WaterPumpDeviceAdapter),
                          ("lick", LickometerDeviceAdapter)):
        products = (ScientificProductDeclaration("events", "closed_loop_events", {}, "jsonl"),)
        if identity in {"microscope", "cabmi"}:
            products += (ScientificProductDeclaration("native", "native_recording", {}, "native"),)
        declaration = DeviceDeclaration(identity, identity, True, True, (identity,), products)
        adapter = cls(identity, identity, (identity,), True,
                      implementation=SimulatedCaBMIDevice() if injected else None)
        config = {"implementation": "external" if injected else "simulated"}
        if identity == "cabmi":
            config["microscope_device"] = "microscope"
        if identity in {"speaker", "pump"}:
            config.update(source_node=node, source_device="cabmi",
                          source_kind="frequency" if identity == "speaker" else "reward")
        adapter.initialize(config)
        adapters.append(adapter)
        declarations.append(declaration)
        settings[identity] = config
        outputs.extend(ScientificOutputSelection(identity, node, p.data_product_id) for p in products)
    return adapters, declarations, settings, tuple(outputs)


@asynccontextmanager
async def laboratory(test, *, inherited_input=None, injected=True):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        adapters, declarations, settings, outputs = scientific_devices(injected=injected)
        if inherited_input is not None:
            settings["cabmi"]["input_path"] = str(inherited_input)
            adapter = next(a for a in adapters if a.device_id == "cabmi")
            adapter.shutdown()
            adapter.initialize(settings["cabmi"])
        sync = SynchronizationManager()
        storage = PersistentStorageManager(root / "global", global_artifact_root=root / "artifacts")
        ingestor = InMemoryIngestor(storage_manager=storage)
        node = AcquisitionNode("session", DeviceManager(adapters), sync, ingestor, node_id="node",
            device_declarations=declarations, error_evidence_location=str(root / "errors"),
            default_local_storage_root=root / "science")
        controller = Controller(node, ingestor, storage, root / "session.json", synchronization_manager=sync)
        maintenance = ServiceMaintenanceInterface(controller, RuntimeParticipant("controller", "controller"),
            ingestor=ingestor, storage_manager=storage, preservation_window_s=2,
            close_resources=lambda: None)
        authority = await acquire_test_controller_authority(test, maintenance)
        config = SessionConfig(selected_devices=declarations, storage_location=str(root / "record.json"),
            protocol_plan={}, error_evidence_location=str(root / "errors"), session_id="session")
        assert controller.create_session(config).succeeded
        report = node.check_ready()
        result = controller.initialize_session(report["device_readiness"], report["service_readiness"])
        assert result.succeeded, result.error
        result = controller.start_session()
        assert result.succeeded, result.error
        configuration = ExperimentConfiguration(30, {"node": 10000000}, 10000000,
            None if inherited_input is not None else {"node": settings},
            {"node": [d.device_id for d in declarations]})
        result = controller.start_experiment("experiment", scientific_outputs=outputs, configuration=configuration)
        assert result.succeeded, result.error
        for identity in ("microscope", "cabmi"):
            original = root / "science" / f"simulated-{identity}.native"
            original.write_bytes(b"explicit software-only recording fixture")
            node.register_native_artifact(source_device_id=identity, data_product_id="native", path=original,
                details={"recording_id": "simulated-fixture", "capture_id": "capture-actual"}, finalization_confirmed=True)
        try:
            yield root, controller, node, {a.device_id: a for a in adapters}, authority
        finally:
            node.stop_runtime()
            node.local_storage_manager.cleanup()


def decision(kind="reward", sequence=1, event="reward-1"):
    return {"kind": kind, "sequence": sequence, "event_id": event,
            "decision_local_time_s": monotonic(), "frame": {"capture_id": "capture-actual", "frame_index": 42},
            "frequency_hz": 7000 if kind == "frequency" else None}


@unittest.skipUnless(NATS_SERVER, "isolated nats-server unavailable")
class CaBMIIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_framework_reconfiguration_cannot_start_missing_external_pump(self):
        async with laboratory(self, injected=False) as (_, controller, node, adapters, _):
            self.assertTrue(controller.stop_experiment("experiment").succeeded)
            config = ExperimentConfiguration(30, {"node": 10000000}, 10000000,
                {"node": {"pump": {"implementation": "external"}}}, {"node": list(adapters)})
            result = controller.start_experiment("unavailable", scientific_outputs=scientific_devices()[3],
                                                 configuration=config)
            self.assertFalse(result.succeeded)
            self.assertIsNone(adapters["pump"].implementation)
            self.assertEqual(adapters["pump"].initialization_config["implementation"], "external")
            self.assertFalse(adapters["pump"].check_ready().ready)
            self.assertFalse(node.experiment_runtime_active)

    async def test_resolved_inputs_survive_successive_experiments_and_late_native_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "first.npy", Path(directory) / "second.npy"
            first.write_bytes(b"first scientific input")
            second.write_bytes(b"second scientific input")
            async with laboratory(self, inherited_input=first) as (root, controller, node, adapters, _):
                self.assertEqual(adapters["cabmi"].implementation.configuration["input_path"], str(first))
                original = next(m for m in node.local_storage_manager.manifests
                                if m.source_component_id == "cabmi" and m.external_artifact_path)
                self.assertEqual(original.details["resolved_device_configuration"]["input_path"], str(first))
                self.assertIsNone(original.details["experiment_configuration"]["device_configurations"])
                self.assertTrue(controller.stop_experiment("experiment").succeeded)
                outputs = scientific_devices()[3]
                config = ExperimentConfiguration(30, {"node": 10000000}, 10000000,
                    {"node": {"cabmi": {"input_path": str(second)}}}, {"node": list(adapters)})
                started = controller.start_experiment("second", scientific_outputs=outputs, configuration=config)
                self.assertTrue(started.succeeded, started.error)
                self.assertEqual(adapters["cabmi"].implementation.configuration["input_path"], str(second))
                late = root / "science" / "late-first.native"
                late.write_bytes(b"unchanged late original")
                arguments = dict(source_device_id="cabmi", data_product_id="native", path=late,
                    details={"recording_id": "first", "capture_id": "capture-actual"}, experiment_id="experiment")
                registered = node.register_native_artifact(**arguments)
                confirmed = node.register_native_artifact(**arguments, finalization_confirmed=True)
                self.assertEqual(confirmed.storage_id, registered.storage_id)
                self.assertEqual(confirmed.details["resolved_device_configuration"]["input_path"], str(first))
                for identity in ("microscope", "cabmi"):
                    path = root / "science" / f"second-{identity}.native"
                    path.write_bytes(b"second original")
                    manifest = node.register_native_artifact(source_device_id=identity, data_product_id="native",
                        path=path, details={"recording_id": "second"}, finalization_confirmed=True)
                    if identity == "cabmi":
                        self.assertEqual(manifest.details["resolved_device_configuration"]["input_path"], str(second))
                self.assertTrue(controller.stop_experiment("second").succeeded)
                history = LocalStorageManager.read_historical_artifacts(root / "science", "node")
                first_products = [entry for entry in history["artifacts"]
                    if entry.get("manifest", {}).get("experiment_id") == "experiment"
                    and entry["manifest"].get("source_component_id") == "cabmi"]
                self.assertGreaterEqual(len(first_products), 3)
                for entry in first_products:
                    self.assertTrue(entry["identity_confirmed"], entry)
                    self.assertEqual(entry["metadata"]["details"]["resolved_device_configuration"]["input_path"], str(first))
                self.assertEqual(late.read_bytes(), b"unchanged late original")
                from tests.test_artifact_retrieval import ArtifactRetrievalTests, SftpDouble
                retrieval = ArtifactRetrievalTests()
                owner = retrieval.storage(root / "collection")
                handoff = retrieval.handoff(confirmed)
                owner.write_artifact_collection_handoff("session", handoff)
                reopened = retrieval.storage(root / "collection")
                saved = reopened.read_artifact_collection_handoff("session")
                self.assertEqual(saved, handoff)
                ssh, _ = retrieval.ssh(SftpDouble({confirmed.external_artifact_path: late.read_bytes()}))
                with ssh:
                    result = reopened.collect_artifacts(saved)
                copied, = result.artifact_results
                self.assertEqual(copied.outcome, "success", copied.to_dict())
                self.assertEqual(copied.verification_outcome, "copied_unverified")
                self.assertFalse(result.succeeded)
                self.assertEqual(saved["artifacts"][0]["artifact_manifest"]["details"]
                                 ["resolved_device_configuration"]["input_path"], str(first))
                self.assertEqual(Path(copied.global_destination).read_bytes(), late.read_bytes())

    async def test_known_recipient_transport_loss_and_restoration_are_scientifically_recorded(self):
        async with laboratory(self) as (_, controller, node, _, authority):
            boundary = NatsCommunicationBoundary("acquisition_node", "node", authority.servers)
            await boundary.connect()
            self.addAsyncCleanup(boundary.close)
            NatsAcquisitionNodeCommunication(boundary, node)
            client = boundary._require_client()
            restored = asyncio.Event()
            original = client._reconnected_cb
            async def reconnected():
                await original()
                restored.set()
            client._reconnected_cb = reconnected
            client.options["reconnect_time_wait"] = .01
            client._transport.close()
            await asyncio.wait_for(restored.wait(), 5)
            self.assertTrue(node.experiment_runtime_active)
            self.assertTrue(controller.stop_experiment("experiment").succeeded)
            pump = next(m for m in node.local_storage_manager.manifests if m.source_component_id == "pump")
            rows = [json.loads(line) for line in Path(pump.local_storage_path).read_text().splitlines()]
            states = [row["connected"] for row in rows if row.get("outcome") == "transport_connection"]
            self.assertEqual(states, [True, False, True])
            self.assertTrue(all(row["channels"] for row in rows if row.get("outcome") == "transport_connection"))

    async def test_uncertain_physical_reward_is_not_replayed(self):
        async with laboratory(self) as (_, controller, node, adapters, _):
            calls = []

            def unavailable(message):
                calls.append(message["event_id"])
                raise OSError("Physical initiation result is unavailable")

            adapters["pump"].implementation.execute = unavailable
            node.queue_closed_loop_decision("cabmi", decision())
            message = node._closed_loop_outbox[-1]
            with self.assertRaises(OSError):
                node.execute_closed_loop(message)
            self.assertFalse(node.execute_closed_loop(message)["accepted"])
            self.assertEqual(calls, ["reward-1"])
            self.assertTrue(controller.run_one_iteration().succeeded)

    async def test_writer_finality_can_be_confirmed_after_unconfirmed_experiment_stop(self):
        async with laboratory(self) as (root, controller, node, _, _):
            path = root / "science" / "still-open.native"
            path.write_bytes(b"partial preserved data")
            arguments = dict(source_device_id="microscope", data_product_id="native", path=path,
                             details={"recording_id": "partial", "capture_id": "capture-actual"})
            manifest = node.register_native_artifact(**arguments)
            self.assertEqual(manifest.lifecycle_state, "open")
            self.assertFalse(controller.stop_experiment("experiment").succeeded)
            finalized = node.register_native_artifact(**arguments, experiment_id="experiment", finalization_confirmed=True)
            self.assertEqual(finalized.storage_id, manifest.storage_id)
            self.assertEqual(finalized.lifecycle_state, "finalized")
            self.assertEqual(path.read_bytes(), b"partial preserved data")

    async def test_separate_nodes_use_controller_authorized_core_channel_and_native_registration(self):
        from tests.test_distributed_synchronization import DistributedSynchronizationTests
        fixture = DistributedSynchronizationTests("runTest")
        fixture.addCleanup, fixture.addAsyncCleanup = self.addCleanup, self.addAsyncCleanup
        fixture.enterAsyncContext = self.enterAsyncContext
        await fixture.asyncSetUp()
        source_adapters, source_declarations, source_settings, source_outputs = scientific_devices("node")
        fixture.node = AcquisitionNode(device_manager=DeviceManager(source_adapters[:2]), node_id="node",
            role="acquisition", synchronization_source_id="sync", device_declarations=source_declarations[:2],
            default_local_storage_root=fixture.root / "local", error_evidence_location=str(fixture.root / "errors"))
        # Model a qualified fine-resolution source clock; this is not physical timing validation.
        clock = SimpleNamespace(resolution=0.000001)
        self.enterContext(patch("lab_sync_acquisition.nats_communication.get_clock_info", return_value=clock))
        self.enterContext(patch("lab_sync_acquisition.synchronization.get_clock_info", return_value=clock))
        boundaries = await fixture._use_authorized_transport()
        admissions = []
        publish = boundaries["storage"].publish_command_result

        async def observe_admission(result, operation):
            if operation == "admit_session_artifact_destination":
                admissions.append(result.to_dict())
            await publish(result, operation)

        boundaries["storage"].publish_command_result = observe_admission
        target_adapters, target_declarations, target_settings, target_outputs = scientific_devices("jetson")
        for identity in ("speaker", "pump"):
            target_settings[identity]["source_node"] = "node"
            adapter = next(a for a in target_adapters if a.device_id == identity)
            adapter.shutdown()
            adapter.initialize(target_settings[identity])
        target = AcquisitionNode(device_manager=DeviceManager(target_adapters[2:]), node_id="jetson",
            role="acquisition", synchronization_source_id="sync", device_declarations=target_declarations[2:],
            default_local_storage_root=fixture.root / "jetson", error_evidence_location=str(fixture.root / "jetson-errors"))
        boundary = NatsCommunicationBoundary("acquisition_node", "jetson", boundaries["node"].servers)
        await boundary.connect()
        self.addAsyncCleanup(boundary.close)
        boundary.configure_controller_authority(account="LAB", bucket="AUTHORITY", key="controller", timeout_s=2)
        ServiceMaintenanceInterface(target, RuntimeParticipant("acquisition_node", "jetson"),
            ingestor=fixture.ingestor, storage_manager=fixture.ingestor._storage_manager,
            preservation_window_s=.1, close_resources=lambda: None)
        target_handler = NatsAcquisitionNodeCommunication(boundary, target)
        await target_handler.subscribe_commands()
        self.addCleanup(lambda: target.local_storage_manager.cleanup() if target.local_storage_manager else None)
        self.addCleanup(lambda: target.stop_runtime() if target.status()["is_running"] else None)
        launched = await fixture.controller.launch_session({"node": tuple(source_declarations[:2]),
            "jetson": tuple(target_declarations[2:])}, communication=fixture.communication,
            participants=(*fixture.participants, RuntimeParticipant("acquisition_node", "jetson")),
            config_parameters=fixture.config, result_window_s=2)
        self.assertTrue(launched.succeeded, (launched.error, admissions))
        running = await fixture.controller.start_launched_session()
        self.assertTrue(running.succeeded, running.error)
        selected = tuple(o for o in source_outputs if o.source_device_id in {"microscope", "cabmi"}) + tuple(
            o for o in target_outputs if o.source_device_id in {"speaker", "pump", "lick"})
        configuration = ExperimentConfiguration(30, {"node": 10000000, "jetson": 10000000}, 20000000,
            participating_devices={"node": ["microscope", "cabmi"], "jetson": ["speaker", "pump", "lick"]})
        started = await fixture.controller.start_launched_experiment("distributed", scientific_outputs=selected,
            configuration=configuration, storage_participant=RuntimeParticipant("storage_manager", "storage"))
        self.assertTrue(started.succeeded, started.error)
        for identity in ("microscope", "cabmi"):
            path = fixture.root / "local" / f"{identity}.native"
            path.write_bytes(b"simulated native recording")
            registered = await fixture.controller.register_native_artifact("node", experiment_id="distributed",
                source_device_id=identity, data_product_id="native", path=str(path),
                details={"recording_id": "r", "capture_id": "capture-actual"}, finalization_confirmed=True)
            self.assertTrue(registered.succeeded)
            self.assertEqual(registered.details["manifest"]["lifecycle_state"], "finalized")
        received = asyncio.Event()
        pump = next(a for a in target_adapters if a.device_id == "pump")
        original = pump.implementation.execute

        def execute(message):
            result = original(message)
            received.set()
            return result

        pump.implementation.execute = execute
        await fixture.transport_handler._publish_acquisition_evidence()
        source_adapters[1].implementation.collections.append({"scientific_products": {},
            "closed_loop_decisions": [decision()]})
        try:
            await fixture.transport_handler.start_acquisition_execution()
            try:
                await asyncio.wait_for(received.wait(), 2)
            except TimeoutError:
                manifest = next(m for m in target.local_storage_manager.manifests if m.source_component_id == "pump")
                target.local_storage_manager.flush(manifest.storage_id)
                self.fail("No reward execution; actual recipient records: " + Path(manifest.local_storage_path).read_text())
        finally:
            await fixture.transport_handler.stop_acquisition_execution()
            await fixture.transport_handler._finish_evidence_publication()
        self.assertEqual(pump.implementation.executions[0]["frame"]["frame_index"], 42)
        sid = launched.details["session_id"]
        quality = fixture.sync.mark_synchronization_unavailable(sid, "node", "sync", "controlled timing outage")
        fixture.node.accept_synchronization_quality(sid, "sync", quality)
        source_adapters[1].implementation.collections.append({"scientific_products": {"events": [
            {"cursor": 1.5, "acquisition_node_local_time_s": monotonic()}]},
            "closed_loop_decisions": [decision(sequence=2, event="timing-unconfirmed")]})
        fixture.node.run_one_iteration()
        self.assertTrue(fixture.node.experiment_runtime_active)
        self.assertFalse(fixture.node._closed_loop_outbox)
        self.assertFalse(fixture.node._failed_scientific_devices("distributed"))
        stopped = await fixture.controller.stop_launched_experiment("distributed")
        self.assertTrue(stopped.succeeded, stopped.error)
        self.assertFalse(target_handler._closed_loop_subscriptions)
        events = next(m for m in fixture.node.local_storage_manager.manifests
                      if m.source_component_id == "cabmi" and not m.external_artifact_path)
        rows = [json.loads(line) for line in Path(events.local_storage_path).read_text().splitlines()]
        self.assertTrue(any(row.get("cursor") == 1.5 for row in rows))
        self.assertTrue(any(row.get("outcome") == "timing_unconfirmed" for row in rows))

    async def test_core_delivery_disconnect_recording_and_duplicate_reward_after_reconnect(self):
        async with laboratory(self) as (_, controller, node, adapters, authority):
            boundary = NatsCommunicationBoundary("acquisition_node", "node", authority.servers)
            await boundary.connect()
            self.addAsyncCleanup(boundary.close)
            handler = NatsAcquisitionNodeCommunication(boundary, node)
            await handler._refresh_closed_loop_subscriptions()
            executed = asyncio.Event()
            original_execute = adapters["pump"].implementation.execute

            def execute(message):
                result = original_execute(message)
                executed.set()
                return result

            adapters["pump"].implementation.execute = execute
            node.queue_closed_loop_decision("cabmi", decision())
            first = deepcopy(node._closed_loop_outbox[-1])
            await handler.publish_closed_loop_decisions()
            await boundary.flush()
            await asyncio.wait_for(executed.wait(), 2)
            self.assertEqual(len(adapters["pump"].implementation.executions), 1)
            await boundary.close()
            # Scientific acquisition remains independent of the closed connection.
            adapters["lick"].implementation.collections.append({"scientific_products": {
                "events": [{"event": "lick", "acquisition_node_local_time_s": monotonic()}]}})
            node.queue_closed_loop_decision("cabmi", decision(event="missed"))
            self.assertTrue(controller.run_one_iteration().succeeded)
            await handler.publish_closed_loop_decisions()
            self.assertFalse(node._closed_loop_outbox)
            replacement = NatsCommunicationBoundary("acquisition_node", "node", authority.servers)
            await replacement.connect()
            self.addAsyncCleanup(replacement.close)
            resumed = NatsAcquisitionNodeCommunication(replacement, node)
            await resumed._refresh_closed_loop_subscriptions()
            from lab_sync_acquisition.closed_loop import closed_loop_subject
            await replacement._require_client().publish(closed_loop_subject("session", "experiment", first),
                                                        replacement._encode(first))
            await replacement.flush()
            # A subsequent fresh decision proves the receiver progressed beyond the retry.
            executed.clear()
            node.queue_closed_loop_decision("cabmi", decision(sequence=2, event="fresh"))
            await resumed.publish_closed_loop_decisions()
            await replacement.flush()
            await asyncio.wait_for(executed.wait(), 2)
            self.assertEqual([m["event_id"] for m in adapters["pump"].implementation.executions],
                             ["reward-1", "fresh"])
            self.assertTrue(controller.stop_experiment("experiment").succeeded)
            await resumed._refresh_closed_loop_subscriptions()
            self.assertFalse(resumed._closed_loop_subscriptions)
            lick = next(m for m in node.local_storage_manager.manifests if m.source_component_id == "lick")
            self.assertIn('"event": "lick"', Path(lick.local_storage_path).read_text())

    async def test_scientific_decisions_are_recorded_and_rewards_cannot_repeat(self):
        async with laboratory(self) as (root, controller, node, adapters, _):
            adapters["cabmi"].implementation.collections.append({"scientific_products": {},
                "operational_evidence": (), "closed_loop_decisions": [decision()]})
            self.assertTrue(controller.run_one_iteration().succeeded)
            message, = node._closed_loop_outbox
            self.assertTrue(node.execute_closed_loop(message)["accepted"])
            self.assertFalse(node.execute_closed_loop(message)["accepted"])
            self.assertEqual(len(adapters["pump"].implementation.executions), 1)
            self.assertTrue(controller.stop_experiment("experiment").succeeded)
            self.assertFalse(node.execute_closed_loop(message)["accepted"])
            restarted = AcquisitionNode(node_id="node", role="acquisition",
                                        device_manager=DeviceManager([WaterPumpDeviceAdapter("pump", "pump", (), True)]),
                                        synchronization_source_id="sync")
            self.assertFalse(restarted.execute_closed_loop(message)["accepted"])
            originals = node.local_storage_manager.read_historical_artifacts(root / "science", "node")
            self.assertTrue(all(a["identity_confirmed"] for a in originals["artifacts"]))
            pump = next(m for m in node.local_storage_manager.manifests if m.source_component_id == "pump")
            rows = [json.loads(line) for line in Path(pump.local_storage_path).read_text().splitlines()]
            self.assertEqual([r["outcome"] for r in rows], ["requested", "execution_report", "rejected"])
            self.assertEqual(rows[1]["frame"]["frame_index"], 42)
            self.assertTrue(rows[1]["execution"]["simulated"])

    async def test_stale_reordered_wrong_source_and_expired_decisions_do_not_actuate(self):
        async with laboratory(self) as (_, controller, node, adapters, _):
            with patch("time.get_clock_info", return_value=SimpleNamespace(resolution=0.000001)):
                for sequence in (1, 2, 3):
                    node.queue_closed_loop_decision("cabmi", decision("frequency", sequence, f"f{sequence}"))
                node.queue_closed_loop_decision("cabmi", decision("frequency", 2, "out-of-order"))
                self.assertEqual(len(node._closed_loop_outbox), 1)
                first = deepcopy(node._closed_loop_outbox[-1])
                self.assertEqual(first["sequence"], 3)
                with patch("lab_sync_acquisition.acquisition_node.monotonic", return_value=first["decision_local_time_s"]):
                    result = node.execute_closed_loop(first)
                    self.assertTrue(result["accepted"], result)
            self.assertFalse(node.execute_closed_loop(first)["accepted"])
            wrong = {**first, "source_device": "microscope", "sequence": 2}
            self.assertFalse(node.execute_closed_loop(wrong)["accepted"])
            stale = {**first, "decision_session_time_s": first["decision_session_time_s"] - 1, "sequence": 3}
            self.assertFalse(node.execute_closed_loop(stale)["accepted"])
            node._experiment_deadline["local_deadline_s"] = monotonic() - 1
            self.assertFalse(node.execute_closed_loop({**first, "sequence": 4})["accepted"])
            self.assertEqual(len(adapters["speaker"].implementation.executions), 1)

    async def test_native_originals_are_separate_immutable_products_without_copying(self):
        async with laboratory(self) as (root, controller, node, adapters, _):
            paths = [root / "science" / "imaging.npy", root / "science" / "cabmi.npz"]
            for identity, path in zip(("microscope", "cabmi"), paths):
                path.write_bytes(b"native original " + identity.encode())
                adapters[identity].implementation.collections.append({"scientific_products": {},
                    "operational_evidence": (), "native_artifacts": [{"data_product_id": "native",
                        "path": str(path), "details": {"recording_id": "recording", "frame_index": 42},
                        "finalization_confirmed": True}]})
            self.assertTrue(controller.run_one_iteration().succeeded)
            native = [m for m in node.local_storage_manager.manifests if m.external_artifact_path]
            self.assertEqual({m.source_component_id for m in native}, {"microscope", "cabmi"})
            self.assertTrue(controller.stop_experiment("experiment").succeeded)
            self.assertTrue(all(Path(m.external_artifact_path).exists() for m in native))
            node.local_storage_manager.cleanup()
            inventory = LocalStorageManager.read_historical_artifacts(root / "science", "node")
            self.assertTrue(all(a["identity_confirmed"] for a in inventory["artifacts"]))
            original_stat = paths[0].stat()
            original_bytes = paths[0].read_bytes()
            paths[0].write_bytes(b"changed")
            inventory = LocalStorageManager.read_historical_artifacts(root / "science", "node")
            original = next(a for a in inventory["artifacts"]
                            if a.get("manifest", {}).get("external_artifact_path") == str(paths[0].resolve()))
            self.assertFalse(original["identity_confirmed"])
            import os
            paths[0].write_bytes(original_bytes)
            os.utime(paths[0], ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))

    async def test_stop_serializes_with_actual_output_initiation(self):
        async with laboratory(self) as (_, controller, node, adapters, _):
            node.queue_closed_loop_decision("cabmi", decision())
            message = node._closed_loop_outbox[-1]
            entered, release, stopped = Event(), Event(), Event()
            execute = adapters["pump"].implementation.execute

            def blocked(message):
                entered.set()
                if not release.wait(2):
                    raise TimeoutError("test release")
                return execute(message)

            adapters["pump"].implementation.execute = blocked
            results = []
            worker = Thread(target=lambda: results.append(node.execute_closed_loop(message)))
            worker.start()
            self.assertTrue(entered.wait(2))
            stop = Thread(target=lambda: (controller.stop_experiment("experiment"), stopped.set()))
            stop.start()
            try:
                self.assertFalse(stopped.wait(.01))
            finally:
                release.set()
                worker.join(2)
                stop.join(2)
            self.assertTrue(stopped.is_set())
            self.assertFalse(node.execute_closed_loop(message)["accepted"])


class NativeFileOwnershipTests(unittest.TestCase):
    def test_adapter_modes_select_the_requested_collaborator_across_reconfiguration(self):
        from lab_sync_acquisition.deployment_configuration import create_installed_adapter
        for name in ("cabmi", "slidebook_microscope", "speaker", "water_pump", "lickometer"):
            with self.subTest(adapter=name):
                adapter = create_installed_adapter(name, DeviceDeclaration(name, name, True, True, ()))
                adapter.initialize({"implementation": "simulated"})
                self.assertTrue(adapter.check_ready().ready)
                adapter.shutdown()
                adapter.initialize({"implementation": "external"})
                self.assertIsNone(adapter.implementation)
                self.assertFalse(adapter.check_ready().ready)
                adapter.shutdown()
                adapter.initialize({"implementation": "simulated"})
                self.assertTrue(adapter.check_ready().ready)
                adapter.shutdown()
                external = SimulatedCaBMIDevice()  # Explicit injected collaborator, not an actual hardware claim.
                adapter = type(adapter)(name, name, (), True, implementation=external)
                for mode in ("external", "simulated", "simulated", "external", "external"):
                    adapter.initialize({"implementation": mode, "input_path": mode})
                    self.assertEqual(adapter.implementation is external, mode == "external")
                    self.assertTrue(adapter.check_ready().ready)
                    adapter.shutdown()

    def test_native_registration_and_finality_verify_the_concrete_required_filesystem(self):
        from tests.test_acquisition_filesystem import RequiredAcquisitionFilesystemTests
        fixture = RequiredAcquisitionFilesystemTests()
        fixture.addCleanup = self.addCleanup
        fixture.setUp()
        fixture.data.mkdir()
        nested = fixture.data / "capture"
        nested.mkdir()
        fixture.backing_overrides[nested] = "foreign-filesystem"
        arguments = dict(experiment_id="experiment", source_component_id="microscope", data_product_id="native",
            artifact_type="native_recording", path=nested / "not-created.native", schema={}, details={"recording_id": "r"})
        with fixture.operating_system():
            local = LocalStorageManager(fixture.data, "session", "node")
            local.require_filesystem(fixture.declaration)
            with self.assertRaises(OSError):
                local.register_native_artifact(**arguments)
            self.assertFalse((fixture.data / "session").exists())
            self.assertFalse(Path(arguments["path"]).exists())
            fixture.backing_overrides.clear()
            original = nested / "original.native"
            original.write_bytes(b"original scientific data")
            manifest = local.register_native_artifact(**{**arguments, "path": original})
            fixture.backing_overrides[nested] = "foreign-filesystem"
            with self.assertRaises(OSError):
                local.confirm_native_finalization(manifest.storage_id, finalization_confirmed=True)
            self.assertEqual(local.manifests[0].lifecycle_state, "open")
            self.assertEqual(original.read_bytes(), b"original scientific data")
            self.assertEqual(fixture.mounts, 0)

    def test_installed_roles_require_explicit_implementation_and_do_not_claim_hardware(self):
        from lab_sync_acquisition.deployment_configuration import create_installed_adapter
        for name in ("cabmi", "slidebook_microscope", "speaker", "water_pump", "lickometer"):
            with self.subTest(adapter=name):
                adapter = create_installed_adapter(name, DeviceDeclaration(name, name, True, True, ()))
                with self.assertRaises(ValueError):
                    adapter.initialize({})
                adapter.initialize({"implementation": "external"})
                self.assertFalse(adapter.check_ready().ready)
                adapter.shutdown()
                adapter.initialize({"implementation": "simulated"})
                self.assertTrue(adapter.check_ready().ready)

    def test_registered_original_collects_without_claiming_format_verification(self):
        from tests.test_artifact_retrieval import ArtifactRetrievalTests, SftpDouble
        fixture = ArtifactRetrievalTests()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "native.npz"
            path.write_bytes(b"native scientific original")
            local = LocalStorageManager(root, "session", "node")
            manifest = local.register_native_artifact(experiment_id="experiment", source_component_id="cabmi",
                data_product_id="native", artifact_type="native_recording", path=path, schema={},
                details={"recording_id": "recording", "capture_id": "microscope-original"})
            manifest = local.confirm_native_finalization(manifest.storage_id, finalization_confirmed=True)
            ssh, _ = fixture.ssh(SftpDouble({manifest.external_artifact_path: path.read_bytes()}))
            with ssh:
                result = fixture.storage(root / "global").collect_artifacts(fixture.handoff(manifest))
            self.assertFalse(result.succeeded)
            copied, = result.artifact_results
            self.assertEqual(copied.outcome, "success", copied.to_dict())
            self.assertEqual(copied.verification_outcome, "copied_unverified")
            self.assertEqual(Path(copied.global_destination).read_bytes(), path.read_bytes())
            self.assertEqual(path.read_bytes(), b"native scientific original")

    def test_unconfirmed_finality_and_conflicting_owners_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "original.npy"
            path.write_bytes(b"partial")
            manager = LocalStorageManager(root, "session", "node")
            arguments = dict(experiment_id="experiment", source_component_id="microscope",
                             data_product_id="native", artifact_type="imaging", path=path,
                             schema={}, details={"recording_id": "r"})
            manifest = manager.register_native_artifact(**arguments)
            with self.assertRaisesRegex(RuntimeError, "unconfirmed"):
                manager.finalize_stream(manifest.storage_id)
            with self.assertRaises(ValueError):
                manager.confirm_native_finalization(manifest.storage_id, finalization_confirmed=False)
            with self.assertRaisesRegex(ValueError, "owner"):
                manager.register_native_artifact(**{**arguments, "source_component_id": "cabmi"})
            final = manager.confirm_native_finalization(manifest.storage_id, finalization_confirmed=True)
            self.assertEqual(final.lifecycle_state, "finalized")
            self.assertEqual(path.read_bytes(), b"partial")
            replacement = LocalStorageManager(root, "later", "node")
            with self.assertRaisesRegex(ValueError, "owner"):
                replacement.register_native_artifact(**arguments)
