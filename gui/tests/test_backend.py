"""Public browser -> web backend -> restricted NATS -> real framework workflows."""
import asyncio
from dataclasses import replace
from pathlib import Path
import socket
import sys
import unittest
from uuid import uuid4
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from miceball_gui.backend import create_gui_app
from lab_sync_acquisition import (ExternalControllerRequest, NatsCommunicationBoundary, NatsControllerCommunication,
    NatsIngestorCommunication, NatsStorageManagerCommunication, NatsAcquisitionNodeCommunication,
    NatsSynchronizationManagerCommunication, ServiceMaintenanceInterface, RuntimeParticipant)
from tests import test_external_controller_lifecycle as lifecycle
from tests.nats_server_fixture import acquire_test_controller_authority, NATS_SERVER


class BackendOfflineTests(unittest.IsolatedAsyncioTestCase):
    def test_backend_cli_uses_file_credentials_without_secret_arguments(self):
        import json
        import tempfile
        from miceball_gui.backend import main
        auth = {"nats_username": uuid4().hex, "nats_password": uuid4().hex + "@%40\u03bb "}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'controller.json'
            path.write_text(json.dumps({"servers": ["nats://example.invalid:4222"], **auth}), encoding='utf-8')
            argv = ['miceball-gui', '--deployment-config', str(path), '--controller', 'control', '--client', 'gui',
                    '--origin', 'http://127.0.0.1:8043', '--host', '127.0.0.1', '--port', '8043', '--timeout', '1',
                    '--catalog-path', str(Path(directory) / 'catalog.sqlite3')]
            with patch.object(sys, 'argv', argv), patch('miceball_gui.backend.web.run_app'), patch(
                    'miceball_gui.backend.create_gui_app') as create:
                main()
                for key, value in auth.items():
                    self.assertEqual(create.call_args.kwargs[key], value)
                    self.assertNotIn(value, str(argv))

    async def test_explicit_credentials_are_forwarded_and_never_returned_in_transport_errors(self):
        password, username = uuid4().hex + " @%40\r\n\t\u03bb ", uuid4().hex
        with socket.socket() as candidate:
            candidate.bind(("127.0.0.1", 0))
            port = candidate.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        actual_boundary = NatsCommunicationBoundary
        boundaries = []
        def boundary(*args, **settings):
            self.assertEqual(settings, {"nats_username": username, "nats_password": password})
            value = actual_boundary(*args, **settings)
            boundaries.append(value)
            return value
        with patch("miceball_gui.backend.NatsCommunicationBoundary", side_effect=boundary):
            app = create_gui_app(servers=["nats://example.invalid:4222"], controller_id="control", client_id="gui",
                origin=origin, timeout_s=1, nats_username=username, nats_password=password)
        from types import SimpleNamespace
        client = SimpleNamespace(connect=AsyncMock(side_effect=OSError(password)), options={},
            is_connected=False, is_closed=False, close=AsyncMock())
        web = TestClient(TestServer(app, port=port))
        await web.start_server()
        self.addAsyncCleanup(web.close)
        with patch("lab_sync_acquisition.nats_communication.NATS", return_value=client):
            ws = await web.ws_connect("/ws", headers={"Origin": origin})
            greeting = await ws.receive_json()
            await ws.send_json({"id": "read", "operation": "read_controller_state", "session_id": None, "parameters": {}})
            reply = await asyncio.wait_for(ws.receive_json(), 3)
            self.assertEqual(reply["status"], "uncertain")
            for value in (username, password):
                self.assertNotIn(value, str(reply) + str(greeting))
            await ws.close()

    async def test_page_and_bounded_uncertainty_without_operational_broker(self):
        with socket.socket() as candidate:
            candidate.bind(("127.0.0.1", 0))
            port = candidate.getsockname()[1]
        with socket.socket() as candidate:
            candidate.bind(("127.0.0.1", 0))
            broker_port = candidate.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        web = TestClient(TestServer(create_gui_app(servers=[f"nats://127.0.0.1:{broker_port}"],
            controller_id="offline", client_id="gui", origin=origin, timeout_s=.1), port=port))
        await web.start_server()
        self.addAsyncCleanup(web.close)
        response = await web.get("/")
        self.assertEqual(response.status, 200)
        page = await response.text()
        self.assertIn('src="connected.js"', page)
        self.assertIn('src="session-view.js"', page)
        ws = await web.ws_connect("/ws", headers={"Origin": origin})
        await ws.receive_json()
        await ws.send_json({"id": "read", "operation": "read_controller_state", "session_id": None, "parameters": {}})
        reply = await asyncio.wait_for(ws.receive_json(), 3)
        self.assertEqual(reply["id"], "read")
        self.assertEqual(reply["status"], "uncertain")
        await ws.close()


@unittest.skipUnless(NATS_SERVER, "optional local nats-server unavailable")
class GUIIntegrationTests(unittest.IsolatedAsyncioTestCase):
    cleanup_node = lifecycle.ExternalLifecycleTests.cleanup_node
    deliver_marker_boundary = lifecycle.ExternalLifecycleTests.deliver_marker_boundary

    async def asyncSetUp(self):
        await lifecycle.ExternalLifecycleTests.asyncSetUp(self)
        (self.root / "global").mkdir(exist_ok=True)
        authority = await acquire_test_controller_authority(self, self.maintenance)
        await authority.ensure_streams()
        await self.handler.stop_acquisition_execution()
        await self.sync.close()
        self.communication = NatsControllerCommunication(authority)
        self.receiver._communication = self.communication
        for role, identity, owner, handler_type in (
                ("ingestor", "ingestor", self.ingestor, NatsIngestorCommunication),
                ("storage_manager", "storage", self.storage, NatsStorageManagerCommunication),
                ("synchronization_manager", "sync", self.clock, NatsSynchronizationManagerCommunication),
                ("acquisition_node", "node", self.node, NatsAcquisitionNodeCommunication)):
            ServiceMaintenanceInterface(owner, RuntimeParticipant(role, identity), ingestor=self.ingestor,
                storage_manager=self.storage, preservation_window_s=1, close_resources=AsyncMock(return_value=True))
            boundary = NatsCommunicationBoundary(role, identity, authority.servers)
            await boundary.connect()
            self.addAsyncCleanup(boundary.close)
            boundary.configure_controller_authority(account="LAB", bucket="AUTHORITY", key="controller", timeout_s=2)
            handler = handler_type(boundary, owner)
            await handler.subscribe_commands()
            if role == "ingestor":
                await handler.subscribe_evidence(None)
                self.intake = handler
            elif role == "synchronization_manager":
                self.sync = handler
                self.addAsyncCleanup(handler.close)
            elif role == "acquisition_node":
                self.handler = handler
                await handler.start_acquisition_execution()
                self.addAsyncCleanup(handler.stop_acquisition_execution)
        self.receiver._browser_control_required = True
        self.receiver._window = 10
        self.web, self.origin = await self.backend()

    async def backend(self):
        with socket.socket() as candidate:
            candidate.bind(("127.0.0.1", 0))
            port = candidate.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        client = TestClient(TestServer(create_gui_app(servers=self.client_boundary.servers,
            controller_id="controller", client_id="tester", origin=origin, timeout_s=2,
            catalog_path=self.root / 'gui-catalog.sqlite3'), port=port))
        await client.start_server()
        self.addAsyncCleanup(client.close)
        return client, origin

    async def browser(self, client=None, origin=None):
        ws = await (client or self.web).ws_connect("/ws", headers={"Origin": origin or self.origin})
        hello = await ws.receive_json()
        self.assertEqual(hello["type"], "connected")
        self.addAsyncCleanup(ws.close)
        await self.message(ws, "read_controller_state")
        return ws, hello["browser_id"]

    async def message(self, ws, operation, parameters=None, sid=None, identifier=None):
        identifier = identifier or uuid4().hex
        await ws.send_json({"id": identifier, "operation": operation, "session_id": sid,
                            "parameters": parameters or {}})
        reply = await asyncio.wait_for(ws.receive_json(), 6)
        while reply.get("type") == "controller_change":
            reply = await asyncio.wait_for(ws.receive_json(), 6)
        self.assertEqual(reply["id"], identifier)
        return reply

    async def completed(self, ws, operation, parameters=None, sid=None, identifier=None):
        reply = await self.message(ws, operation, parameters, sid, identifier)
        if reply.get("result", {}).get("status") != "pending":
            return reply.get("result", reply)
        target = reply["result"]["request_id"]
        for _ in range(100):
            lookup = await self.message(ws, "read_operation_outcome",
                {"target_request_id": target, "instance_id": reply["instance_id"]})
            details = lookup["result"].get("outcome", {}).get("details", {})
            if details.get("result"):
                return details["result"]
            await asyncio.sleep(.01)
        self.fail("Admitted browser operation remained pending")

    async def take(self, ws):
        result = await self.completed(ws, "take_browser_control")
        self.assertEqual(result["status"], "succeeded", result)
        await self.message(ws, "read_controller_state")

    def launch_parameters(self):
        return {"selections": {"node": [self.declaration.to_dict()]},
            "config_parameters": {"storage_location": "default", "protocol_plan": {},
                "synchronization_configuration": lifecycle.configuration()},
            "scientific_outputs": []}

    async def test_protocol_progression_survives_backend_restart_without_controller_copy(self):
        browser, _ = await self.browser()
        await self.take(browser)
        parameters = self.launch_parameters()
        plan = {"protocol_id": "protocol", "template_id": None, "included": ["one"],
                "steps": [{"id": "one", "name": "Acquire", "operation": "acquisition",
                           "mandatory": False, "required": [], "optional": []}]}
        parameters["config_parameters"].update(protocol_plan=plan, protocol_reference="Procedure")
        launch = await self.completed(browser, "launch_session", parameters)
        self.assertEqual(launch["status"], "succeeded", launch)
        sid = launch["outcome"]["details"]["session_id"]
        self.assertEqual((await self.completed(browser, "start_launched_session", sid=sid))["status"], "succeeded")
        observer, _ = await self.browser()
        decision = {"occurrence_id": "one", "decision_id": "skip", "outcome": "skipped", "input": None}
        refused = await self.completed(observer, "submit_application_progression", {"decision": decision}, sid)
        self.assertEqual(refused["status"], "rejected", refused)
        accepted = await self.completed(browser, "submit_application_progression", {"decision": decision}, sid)
        self.assertEqual(accepted["status"], "succeeded", accepted)
        self.assertNotIn("decisions", accepted["outcome"]["details"])
        reduced = self.controller.read_controller_state(instance_id="test", control=None, known_session_id=sid).details
        self.assertNotIn("protocol_plan", reduced["configuration"])
        self.assertNotIn("application_progression", reduced)
        await browser.close()
        await observer.close()
        await self.web.close()
        self.web, self.origin = await self.backend()
        connected, _ = await self.browser()
        state = (await self.completed(connected, "read_controller_state"))["outcome"]["details"]
        self.assertEqual(state["configuration"]["protocol_plan"], plan)
        self.assertIsNone(state["status"]["active_experiment_id"])
        result = await self.completed(connected, "read_application_progression", sid=sid)
        self.assertEqual(result["outcome"]["details"]["session_id"], sid)
        accepted_decision = result["outcome"]["details"]["decisions"][0]
        self.assertEqual({key: accepted_decision[key] for key in decision}, decision)
        self.assertTrue(result["outcome"]["details"]["steps"][0]["fulfilled"])
        await self.take(connected)
        clear = {**decision, "decision_id": "clear", "outcome": None}
        self.assertEqual((await self.completed(connected, "submit_application_progression", {"decision": clear}, sid))["status"], "succeeded")
        self.assertEqual((await self.completed(connected, "submit_application_progression", {"decision": decision}, sid))["status"], "succeeded")
        result = await self.completed(connected, "read_application_progression", sid=sid)
        self.assertEqual([item["outcome"] for item in result["outcome"]["details"]["decisions"]], [None])
        self.assertFalse(result["outcome"]["details"]["steps"][0]["fulfilled"])

    async def test_progression_conflicts_are_rejected_and_unavailable_reads_remain_uncertain(self):
        from copy import deepcopy
        ws, _ = await self.browser()
        await self.take(ws)
        parameters = self.launch_parameters()
        parameters['config_parameters'].update(protocol_reference='Procedure', protocol_plan={
            'protocol_id': 'procedure', 'included': ['one'], 'steps': [
                {'id': 'one', 'name': 'Acquire', 'operation': 'acquisition', 'mandatory': False,
                 'required': ['camera_frames'], 'optional': []}]})
        launch = await self.completed(ws, 'launch_session', parameters)
        self.assertEqual(launch['status'], 'succeeded', launch)
        sid = launch['outcome']['details']['session_id']
        self.assertEqual((await self.completed(ws, 'start_launched_session', sid=sid))['status'], 'succeeded')
        executed = await self.completed(ws, 'start_launched_experiment', {
            'experiment_id': 'actual', 'details': {'protocol_occurrence_id': 'one'},
            'configuration': {'duration_s': .1, 'recording_budgets': {'node': 1000000},
                'preservation_budget_bytes': 1000000, 'participating_devices': {'node': ['device']}},
            'scientific_outputs': [{'source_node_id': 'node', 'source_device_id': 'device', 'data_product_id': 'frames'}]}, sid)
        self.assertEqual(executed['status'], 'succeeded', executed)
        async with asyncio.timeout(10):
            while not any(event.event_type == 'experiment_stop' and event.experiment_id == 'actual'
                          for event in self.controller.get_status()['experiment_lifecycle_evidence']):
                await asyncio.sleep(.01)
        original = {'occurrence_id': 'one', 'decision_id': 'recording', 'outcome': 'satisfied',
                    'input': {'reference': 'recording-a', 'provenance': 'operator-selected'}}
        async def submit(decision, browser=ws):
            return await self.completed(browser, 'submit_application_progression', {'decision': decision}, sid)
        self.assertEqual((await submit(original))['status'], 'succeeded')
        baseline = await self.completed(ws, 'read_application_progression', sid=sid)
        history = deepcopy(self.controller.read_controller_state(instance_id='test', control=None).details['experiments'])
        self.assertEqual(len(history), 1)
        conflicting = {**original, 'input': {**original['input'], 'reference': 'recording-b'}}
        rejected = await submit(conflicting)
        self.assertEqual(rejected['status'], 'rejected', rejected)
        self.assertIn('conflicts with accepted content', rejected['error'])
        self.assertNotIn('unconfirmed', rejected['error'])
        direct = await self.completed(ws, 'read_application_progression', {'decision': conflicting}, sid)
        self.assertEqual(direct['status'], 'rejected', direct)
        self.assertIn('conflicts with accepted content', direct['error'])
        self.assertNotIn('unconfirmed', direct['error'])
        self.assertEqual((await self.completed(ws, 'read_application_progression', sid=sid))['outcome'], baseline['outcome'])
        self.assertEqual((await submit(original))['status'], 'succeeded')
        self.assertEqual((await submit({**original, 'decision_id': 'clear', 'outcome': None, 'input': None}))['status'], 'succeeded')
        superseded = await self.completed(ws, 'read_application_progression', sid=sid)
        self.assertFalse(superseded['outcome']['details']['steps'][0]['fulfilled'])
        self.assertEqual((await submit(original))['status'], 'succeeded')
        self.assertEqual((await self.completed(ws, 'read_application_progression', sid=sid))['outcome'], superseded['outcome'])
        observer, _ = await self.browser()
        self.assertEqual((await submit({**original, 'decision_id': 'observer'}, observer))['status'], 'rejected')
        owner_state = self.ingestor.read_application_progression(sid)
        for failure in (RuntimeError('Application progression is unavailable'),
                        OSError('Progression journal cannot be read')):
            with self.subTest(failure=type(failure).__name__), patch.object(
                    self.ingestor, 'read_application_progression', side_effect=failure) as attempted:
                unavailable = await submit({**original, 'decision_id': uuid4().hex})
                self.assertEqual(unavailable['status'], 'uncertain', unavailable)
                self.assertTrue(attempted.called)
                direct = await self.completed(ws, 'read_application_progression', sid=sid)
                self.assertEqual(direct['status'], 'uncertain', direct)
            self.assertEqual(self.ingestor.read_application_progression(sid), owner_state)
        from nats.errors import ConnectionClosedError
        read = self.communication._boundary._request_read
        async def lose_progression_reply(command, participant, timeout):
            response = await read(command, participant, timeout)
            if command.command_type == 'read_application_progression':
                raise ConnectionClosedError()
            return response
        with patch.object(self.communication._boundary, '_request_read', side_effect=lose_progression_reply):
            unavailable = await submit({**original, 'decision_id': 'lost-reply'})
            self.assertEqual(unavailable['status'], 'uncertain', unavailable)
        self.assertEqual(self.ingestor.read_application_progression(sid), owner_state)
        # Disconnect only this disposable owner's transport: the real broker now
        # has no progression-read responder, rather than a fabricated response.
        await self.intake._boundary.close()
        await self.communication._boundary.flush()
        unavailable = await submit({**original, 'decision_id': 'no-responder'})
        self.assertEqual(unavailable['status'], 'uncertain', unavailable)
        self.assertEqual(self.ingestor.read_application_progression(sid), owner_state)
        self.assertEqual(self.controller.read_controller_state(instance_id='test', control=None).details['experiments'], history)

    async def test_ordered_protocol_reassessment_is_enforced_and_preserved(self):
        import json
        ws, _ = await self.browser()
        await self.take(ws)
        self.assertEqual((await self.completed(ws, "start_launched_experiment", {"experiment_id": "no-session"}))["status"], "rejected")
        parameters = self.launch_parameters()
        plan = {"protocol_id": "ordered", "template_id": None, "included": ["one", "two", "three", "four"],
            "steps": [{"id": key, "name": key, "operation": "acquisition", "mandatory": key == "one",
                       "required": [], "optional": []} for key in ("one", "two", "three", "four")]}
        parameters["config_parameters"].update(protocol_plan=plan, protocol_reference="Ordered")
        launched = await self.completed(ws, "launch_session", parameters)
        self.assertEqual(launched["status"], "succeeded", launched)
        sid = launched["outcome"]["details"]["session_id"]
        self.assertEqual((await self.completed(ws, "start_launched_session", sid=sid))["status"], "succeeded")
        async def decide(key, outcome, identity=None):
            decision = {"occurrence_id": key, "decision_id": identity or uuid4().hex, "outcome": outcome,
                "input": {"reference": "external-recording", "provenance": "operator-selected"} if outcome == "satisfied" else None}
            return await self.completed(ws, "submit_application_progression", {"decision": decision}, sid)
        async def projection():
            result = await self.completed(ws, "read_application_progression", sid=sid)
            self.assertEqual(result["status"], "succeeded", result)
            return result["outcome"]["details"]
        configuration = {"duration_s": .1, "recording_budgets": {"node": 1000000},
            "preservation_budget_bytes": 1000000, "participating_devices": {"node": ["device"]}}
        async def execute(key, identity):
            return await self.completed(ws, "start_launched_experiment", {"experiment_id": identity,
                "configuration": configuration, "scientific_outputs": [{"source_node_id": "node",
                    "source_device_id": "device", "data_product_id": "frames"}],
                "details": {"protocol_occurrence_id": key}}, sid)
        async def wait_completion(identity):
            async with asyncio.timeout(10):
                while not any(e.event_type == "experiment_stop" and e.experiment_id == identity
                              for e in self.controller.get_status()["experiment_lifecycle_evidence"]):
                    await asyncio.sleep(.01)
        self.assertEqual((await execute("two", "blocked"))["status"], "rejected")
        self.assertEqual((await decide("two", "skipped"))["status"], "rejected")
        self.assertEqual((await decide("two", "satisfied"))["status"], "rejected")
        self.assertEqual((await decide("one", "skipped"))["status"], "rejected")
        self.assertEqual((await execute("one", "first"))["status"], "succeeded")
        await wait_completion("first")
        self.assertEqual((await decide("two", "satisfied", "recording-two"))["status"], "succeeded")
        self.assertEqual((await decide("three", "skipped"))["status"], "succeeded")
        self.assertEqual((await execute("one", "repeat"))["status"], "succeeded")
        await wait_completion("repeat")
        projected = {item["occurrence_id"]: item for item in (await projection())["steps"]}
        self.assertTrue(projected["two"]["reassessment"])
        self.assertTrue(projected["three"]["reassessment"])
        self.assertFalse(projected["four"]["reassessment"])
        self.assertEqual((await decide("two", "satisfied", "recording-two"))["status"], "succeeded")
        self.assertTrue({item["occurrence_id"]: item for item in (await projection())["steps"]}["two"]["reassessment"])
        self.assertEqual((await decide("three", "confirmed"))["status"], "rejected")
        import os
        import shutil
        import subprocess
        node = shutil.which('node')
        if node and os.environ.get('LAB_SYNC_PLAYWRIGHT_MODULE'):
            rendered = await asyncio.to_thread(subprocess.run, [node,
                str(Path(__file__).with_name('protocol_ordered_workflow.mjs'))],
                env={**os.environ, 'MICEBALL_RECONSTRUCTION_ORIGIN': self.origin}, capture_output=True,
                text=True, encoding='utf-8', timeout=60)
            self.assertEqual(rendered.returncode, 0, rendered.stdout + rendered.stderr)
            print(rendered.stdout)
            await self.take(ws)
        else:
            print('NOT TESTED: rendered ordered Protocol controls require Node and LAB_SYNC_PLAYWRIGHT_MODULE')
            self.assertEqual((await decide("two", "confirmed"))["status"], "succeeded")
            self.assertEqual((await decide("three", "confirmed"))["status"], "succeeded")
        retained = await projection()
        confirmation_id = next(item['decision_id'] for item in retained['decisions'] if item['occurrence_id'] == 'two')
        await ws.close()
        await self.web.close()
        self.web, self.origin = await self.backend()
        ws, _ = await self.browser()
        self.assertEqual(await projection(), retained)
        self.assertEqual((await decide("two", None))["status"], "rejected")
        await self.take(ws)
        self.assertEqual((await decide("two", None))["status"], "succeeded")
        self.assertEqual((await decide("two", "confirmed", confirmation_id))["status"], "succeeded")
        self.assertFalse(next(item for item in (await projection())['steps'] if item['occurrence_id'] == 'two')['fulfilled'])
        self.assertEqual((await decide("three", "confirmed"))["status"], "rejected")
        self.assertEqual((await decide("two", "satisfied"))["status"], "succeeded")
        self.assertEqual((await decide("three", "confirmed"))["status"], "succeeded")
        retained = await projection()
        self.assertEqual(len(self.controller.read_controller_state(instance_id="test", control=None).details["experiments"]), 2)
        self.assertEqual((await self.completed(ws, "normal_stop_session", sid=sid))["status"], "succeeded")
        self.assertEqual((await self.completed(ws, "release_session", sid=sid))["status"], "succeeded")
        final_path = next(path for path in self.storage.storage_root.rglob("session_record_final.json")
                          if json.loads(path.read_text())["accepted_session_config"]["session_id"] == sid)
        final = json.loads(final_path.read_text())
        self.assertEqual(final["application_progression"], retained["decisions"])
        self.assertEqual(final["accepted_session_config"]["protocol_plan"], plan)
        self.assertEqual([item["experiment_id"] for item in final["experiment_descriptors"]], ["first", "repeat"])

    async def test_node_local_browsing_is_read_only_and_session_authorized(self):
        import os
        from itertools import repeat
        from lab_sync_acquisition import AcquisitionNode, DeviceManager
        camera = lifecycle.FakeCV2(repeat(self.frame), {0: 12.5})
        def reopen(source, api):
            if camera.capture.released:
                camera.capture = lifecycle.FakeCapture(repeat(self.frame), {0: 12.5})
            return camera.capture
        camera.VideoCapture = reopen
        declaration = replace(self.declaration, device_id='device-two')
        adapter = type(self.adapter)('device-two', 'opencv', ('camera_frames',), True, cv2_module=camera)
        second = AcquisitionNode(device_manager=DeviceManager((adapter,)), node_id='node-two', role='acquisition',
            synchronization_source_id='sync', default_local_storage_root=self.root / 'local-two',
            error_evidence_location=str(self.root / 'errors-two'), device_declarations=(declaration,),
            deployment_device_configurations={'device-two': lifecycle.OpenCVCameraConfig(0, 0, 1)})
        participant = RuntimeParticipant('acquisition_node', 'node-two')
        ServiceMaintenanceInterface(second, participant, ingestor=self.ingestor, storage_manager=self.storage,
                                    preservation_window_s=1, close_resources=AsyncMock(return_value=True))
        boundary = NatsCommunicationBoundary('acquisition_node', 'node-two', self.communication._boundary.servers)
        await boundary.connect()
        self.addAsyncCleanup(boundary.close)
        boundary.configure_controller_authority(account='LAB', bucket='AUTHORITY', key='controller', timeout_s=2)
        handler = NatsAcquisitionNodeCommunication(boundary, second)
        await handler.subscribe_commands()
        await handler.start_acquisition_execution()
        self.addAsyncCleanup(handler.stop_acquisition_execution)
        self.receiver._participants = (*self.receiver._participants, participant)
        ws, _ = await self.browser()
        observer, _ = await self.browser()
        await self.take(ws)
        parameters = self.launch_parameters()
        parameters['selections']['node-two'] = [declaration.to_dict()]
        launched = await self.completed(ws, 'launch_session', parameters)
        sid = launched['outcome']['details']['session_id']
        self.assertEqual((await self.completed(ws, 'start_launched_session', sid=sid))['status'], 'succeeded')
        external = self.root / 'external'
        external.mkdir()
        source = external / 'previous recording.bin'
        source.write_bytes(b'scientific-content-must-not-enter-nats-462')
        pages = external / 'pages'
        pages.mkdir()
        for number in range(101):
            (pages / f'{number:03d}.bin').touch()
        before = source.read_bytes(), source.stat().st_mtime_ns
        messages = []
        async def observed(message):
            messages.append(message.data)
        subscription = await self.service_boundary._require_client().subscribe('>', cb=observed)
        await self.service_boundary.flush()
        try:
            denied = await self.completed(observer, 'browse_scientific_inputs', {'node_id': 'node'}, sid)
            self.assertEqual(denied['status'], 'rejected', denied)
            root = await self.completed(ws, 'browse_scientific_inputs', {'node_id': 'node'}, sid)
            self.assertEqual(root['status'], 'succeeded', root)
            self.assertEqual(root['outcome']['details']['path'], str((self.root / 'local').resolve()))
            second_root = await self.completed(ws, 'browse_scientific_inputs', {'node_id': 'node-two'}, sid)
            self.assertEqual(second_root['status'], 'succeeded', second_root)
            self.assertEqual(second_root['outcome']['details']['node_id'], 'node-two')
            self.assertEqual(second_root['outcome']['details']['path'], str((self.root / 'local-two').resolve()))
            listing = await self.completed(ws, 'browse_scientific_inputs',
                {'node_id': 'node', 'path': str(external)}, sid)
            self.assertEqual(listing['status'], 'succeeded', listing)
            self.assertIn(source.name, [entry['name'] for entry in listing['outcome']['details']['entries']])
            first_page = await self.completed(ws, 'browse_scientific_inputs', {'node_id': 'node', 'path': str(pages)}, sid)
            self.assertEqual(len(first_page['outcome']['details']['entries']), 100)
            last_page = await self.completed(ws, 'browse_scientific_inputs', {'node_id': 'node', 'path': str(pages), 'offset': 100}, sid)
            self.assertEqual(len(last_page['outcome']['details']['entries']), 1)
            direct = await NatsControllerCommunication(self.client_boundary).request_runtime_command(
                RuntimeParticipant('acquisition_node', 'node'), 'browse_scientific_inputs', sid, {}, 2)
            self.assertTrue(direct is None or not direct.success, direct)
            selected = await self.completed(ws, 'browse_scientific_inputs',
                {'node_id': 'node', 'path': str(source)}, sid)
            self.assertEqual(selected['status'], 'succeeded', selected)
            self.assertEqual(selected['outcome']['details']['kind'], 'file')
            wrong = await self.completed(ws, 'browse_scientific_inputs', {'node_id': 'other'}, sid)
            self.assertEqual(wrong['status'], 'rejected', wrong)
            missing = await self.completed(ws, 'browse_scientific_inputs',
                {'node_id': 'node', 'path': str(external / 'missing')}, sid)
            self.assertNotEqual(missing['status'], 'succeeded', missing)
            scandir = os.scandir
            def unavailable(path):
                if Path(path) == external:
                    raise PermissionError('Controlled inaccessible directory')
                return scandir(path)
            with patch('lab_sync_acquisition.acquisition_node.os.scandir', side_effect=unavailable):
                denied_directory = await self.completed(ws, 'browse_scientific_inputs',
                    {'node_id': 'node', 'path': str(external)}, sid)
                self.assertNotEqual(denied_directory['status'], 'succeeded', denied_directory)
            self.assertEqual((source.read_bytes(), source.stat().st_mtime_ns), before)
            self.assertFalse(self.controller.read_controller_state(instance_id='test', control=None).details['experiments'])
            self.assertFalse(self.ingestor.read_application_progression(sid)['decisions'])
            self.assertFalse(any(before[0] in data for data in messages))
            self.assertEqual((await self.completed(ws, 'normal_stop_session', sid=sid))['status'], 'succeeded')
            self.assertEqual((await self.completed(ws, 'release_session', sid=sid))['status'], 'succeeded')
            stale = await self.completed(ws, 'browse_scientific_inputs', {'node_id': 'node'}, sid)
            self.assertEqual(stale['status'], 'rejected', stale)
        finally:
            await subscription.unsubscribe()

    async def test_active_protocol_inventory_reconstructs_in_connected_browsers(self):
        import json
        import os
        import shutil
        import subprocess
        from contextlib import nullcontext
        from miceball_gui.catalog_store import CatalogStore
        node = shutil.which('node')
        module = os.environ.get('LAB_SYNC_PLAYWRIGHT_MODULE', 'playwright')
        if not node or subprocess.run([node, '-e', 'require(process.argv[1])', module], capture_output=True).returncode:
            self.skipTest('Node and Playwright required')
        ws, _ = await self.browser()
        await self.take(ws)
        parameters = self.launch_parameters()
        plan = {'protocol_id': 'procedure', 'template_id': None, 'included': ['one', 'two', 'three'],
            'steps': [{'id': identity, 'name': identity, 'operation': 'acquisition',
                       'mandatory': identity != 'three', 'required': ['camera_frames'], 'optional': []}
                      for identity in ('one', 'two', 'three')]}
        plan['initial_configurations'] = {step['id']: {
            'durationSeconds': .2, 'participants': ['["node","device"]'], 'values': {},
            'recordingBudgets': {'node': 1000000}, 'preservationBudget': 1000000,
            'outputs': [dict(source_node_id='node', source_device_id='device', data_product_id='frames')]}
            for step in plan['steps']}
        parameters['config_parameters'].update(protocol_reference='Fixed procedure', protocol_plan=plan,
            session_parameters={'experimenter': 'Scientist', 'catalog_experimenter_id': 'scientist'})
        launched = await self.completed(ws, 'launch_session', parameters)
        self.assertEqual(launched['status'], 'succeeded', launched)
        sid = launched['outcome']['details']['session_id']
        self.assertEqual((await self.completed(ws, 'start_launched_session', sid=sid))['status'], 'succeeded')
        outputs = [dict(source_node_id='node', source_device_id='device', data_product_id='frames')]
        started = await self.completed(ws, 'start_launched_experiment', {'experiment_id': 'first',
            'configuration': {'duration_s': .1, 'recording_budgets': {'node': 1000000},
                'preservation_budget_bytes': 1000000, 'participating_devices': {'node': ['device']}},
            'scientific_outputs': outputs, 'details': {'protocol_occurrence_id': 'one'}}, sid)
        self.assertEqual(started['status'], 'succeeded', started)
        async with asyncio.timeout(10):
            while not any(e.event_type == 'experiment_stop' for e in self.controller.get_status()['experiment_lifecycle_evidence']):
                await asyncio.sleep(.01)
        prerequisite = {'occurrence_id': 'two', 'decision_id': 'prior-recording', 'outcome': 'satisfied',
                        'input': {'reference': 'prior-recording', 'provenance': 'operator-selected'}}
        self.assertEqual((await self.completed(ws, 'submit_application_progression', {'decision': prerequisite}, sid))['status'], 'succeeded')
        decision = {'occurrence_id': 'three', 'decision_id': 'skip', 'outcome': 'skipped', 'input': None}
        self.assertEqual((await self.completed(ws, 'submit_application_progression', {'decision': decision}, sid))['status'], 'succeeded')
        await ws.close()
        catalog = CatalogStore(self.root / 'gui-catalog.sqlite3')
        catalog.put('experimenters', {'id': 'scientist', 'name': 'Scientist'}, actor='scientist', expected_revision=catalog.read()['revision'])
        catalog.put('projects', {'id': 'project', 'name': 'Project', 'primary_experimenter': 'scientist'},
                    actor='scientist', expected_revision=catalog.read()['revision'])
        procedure = {'id': 'procedure', 'name': 'Reusable procedure', 'owner': 'scientist',
                     'projectId': 'project', 'protected': False, 'steps': plan['steps']}
        catalog.put('protocols', procedure, actor='scientist', expected_revision=catalog.read()['revision'])
        external = self.root / 'external inputs'
        external.mkdir()
        originals = {external / name: content for name, content in (
            ('recording-one.bin', b'original-external-scientific-content-one-462'),
            ('recording-two.bin', b'original-external-scientific-content-two-462'))}
        for path, content in originals.items():
            path.write_bytes(content)
        untouched = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in originals}
        wire = []
        async def observe_input_wire(message):
            wire.append(message.data)
        subscription = await self.service_boundary._require_client().subscribe('>', cb=observe_input_wire)
        self.addAsyncCleanup(subscription.unsubscribe)
        async def check_browser(phase):
            failure = (patch.object(self.node, 'get_inventory', side_effect=RuntimeError('Controlled inventory unavailable'))
                       if phase == 'unavailable' else nullcontext())
            with failure:
                result = await asyncio.to_thread(subprocess.run,
                    [node, str(Path(__file__).with_name('protocol_inventory_workflow.mjs'))],
                    env={**os.environ, 'MICEBALL_RECONSTRUCTION_ORIGIN': self.origin,
                         'MICEBALL_RECONSTRUCTION_PHASE': phase, 'MICEBALL_RECONSTRUCTION_PLAN': json.dumps(plan),
                         'MICEBALL_RECONSTRUCTION_EXTERNAL': str(external),
                         'MICEBALL_RECONSTRUCTION_RECORDING': (str(next(iter(self.node.local_storage_manager.manifests)).local_storage_path)
                                                              if phase == 'recordings' else '')},
                    capture_output=True, text=True, encoding='utf-8', timeout=90)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(result.stdout.strip())
        for phase in ('repeat', 'restart', 'unavailable', 'recordings', 'recording-reconnect'):
            await check_browser(phase)
            if phase == 'repeat':
                catalog.put('protocols', {**procedure, 'name': 'Changed catalog', 'steps': []},
                    actor='scientist', expected_revision=catalog.read()['revision'])
            if phase in ('repeat', 'recordings'):
                await self.web.close()
                self.web, self.origin = await self.backend()
        state = self.controller.read_controller_state(instance_id='test', control=None).details
        self.assertEqual(state['configuration']['protocol_plan'], plan)
        self.assertEqual([d['experiment_id'] for d in state['experiments']], ['first', 'one_repeat'])
        self.assertEqual([d['details']['protocol_occurrence_id'] for d in state['experiments']], ['one', 'one'])
        self.assertTrue(all(d['scientific_outputs'] == outputs for d in state['experiments']))
        self.assertEqual(untouched, {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in originals})
        self.assertFalse(any(content in data for content in originals.values() for data in wire))
        ws, _ = await self.browser()
        await self.take(ws)
        self.assertEqual((await self.completed(ws, 'normal_stop_session', sid=sid))['status'], 'succeeded')
        self.assertEqual((await self.completed(ws, 'release_session', sid=sid))['status'], 'succeeded')
        final_path = next(path for path in self.storage.storage_root.rglob('session_record_final.json')
                          if json.loads(path.read_text())['accepted_session_config']['session_id'] == sid)
        final_record = json.loads(final_path.read_text())
        self.assertEqual(final_record['accepted_session_config']['protocol_plan'], plan)
        self.assertEqual(final_record['experiment_descriptors'], state['experiments'])
        self.assertEqual({d['occurrence_id'] for d in final_record['application_progression']}, {'two', 'three'})
        fresh = await self.completed(ws, 'launch_session', self.launch_parameters())
        self.assertEqual(fresh['status'], 'succeeded', fresh)
        fresh_id = fresh['outcome']['details']['session_id']
        self.assertEqual((await self.completed(ws, 'start_launched_session', sid=fresh_id))['status'], 'succeeded')
        self.assertEqual((await self.completed(ws, 'normal_stop_session', sid=fresh_id))['status'], 'succeeded')
        self.assertEqual((await self.completed(ws, 'release_session', sid=fresh_id))['status'], 'succeeded')
        await ws.close()
        catalog.put('protocols', {**procedure, 'name': 'Fresh procedure'},
            actor='scientist', expected_revision=catalog.read()['revision'])
        catalog.put('templates', {'id': 'required-only', 'name': 'Required only', 'owner': 'scientist',
            'projectId': 'project', 'protocol': 'procedure', 'included': ['one', 'two'], 'devices': []},
            actor='scientist', expected_revision=catalog.read()['revision'])
        await check_browser('capabilities')

    async def test_administrative_device_save_uses_current_browser_authority_and_owner_persistence(self):
        import json
        from lab_sync_acquisition.service_startup import load_acquisition_node
        document = {'node_id': 'node', 'role': 'acquisition', 'local_storage_root': 'local',
            'error_evidence_location': 'errors', 'devices': [{'adapter': 'seeed_imx219_opencv',
                'declaration': self.declaration.to_dict(), 'configuration': {
                    'camera_source': 0, 'api_preference': 0, 'frames_per_collect': 1}}]}
        path = self.root / 'hardware.json'
        path.write_text(json.dumps(document))
        await self.handler.stop_acquisition_execution()
        self.node = load_acquisition_node(path, 'sync')
        self.handler._acquisition_node = self.node
        ServiceMaintenanceInterface(self.node, RuntimeParticipant('acquisition_node', 'node'),
            ingestor=self.ingestor, storage_manager=self.storage, preservation_window_s=1,
            close_resources=AsyncMock(return_value=True))
        one, _ = await self.browser()
        two, _ = await self.browser()
        report = (await self.completed(one, 'get_node_inventory', {'node_id': 'node'}))['outcome']['details']['administrative_configuration']
        parameters = dict(node_id='node', device_id='device', parameters={'frames_per_collect': 3},
            expected_revision=report['revision'], administrator_id='Operator', authorized=True)
        self.assertEqual((await self.completed(one, 'update_device_configuration', parameters))['status'], 'rejected')
        await self.take(one)
        invalid = await self.completed(one, 'update_device_configuration', {**parameters, 'authorized': False})
        self.assertIn(invalid['status'], ('rejected', 'failed'))
        saved = await self.completed(one, 'update_device_configuration', parameters)
        self.assertEqual(saved['status'], 'succeeded', saved)
        self.assertEqual(json.loads(path.read_bytes())['devices'][0]['configuration']['frames_per_collect'], 3)
        readback = (await self.completed(two, 'get_node_inventory', {'node_id': 'node'}))['outcome']['details']['administrative_configuration']
        self.assertEqual(readback['loaded']['device']['frames_per_collect'], 1)
        self.assertEqual(readback['saved']['device']['frames_per_collect'], 3)
        await self.take(two)
        parameters.update(expected_revision=readback['revision'], parameters={'frames_per_collect': 4})
        self.assertEqual((await self.completed(one, 'update_device_configuration', parameters))['status'], 'rejected')
        self.assertEqual((await self.completed(two, 'update_device_configuration', parameters))['status'], 'succeeded')

    async def test_browser_session_workflow_and_takeover(self):
        import json
        import nats

        one, first = await self.browser()
        two, second = await self.browser()
        self.assertNotEqual(first, second)
        denied = await self.completed(two, "launch_session", self.launch_parameters())
        self.assertEqual(denied["status"], "rejected")
        await self.take(one)
        observer = await nats.connect(list(self.service_boundary.servers))
        self.addAsyncCleanup(observer.close)
        launches = await observer.subscribe('controller_external.controller.tester.launch_session')
        await observer.flush()
        before = self.controller.get_status()
        parameters = self.launch_parameters()
        empty = await self.message(one, 'launch_session', {**parameters, 'selections': {}})
        self.assertEqual(empty['status'], 'rejected', empty)
        self.assertEqual(empty['error'], 'Launch requires explicit node selections')
        with self.assertRaises(nats.errors.TimeoutError):
            await launches.next_msg(timeout=.1)
        self.assertEqual(self.controller.get_status(), before)
        launched = await self.completed(one, "launch_session", parameters)
        self.assertEqual(launched["status"], "succeeded", launched)
        submitted = json.loads((await launches.next_msg(timeout=1)).data)
        self.assertEqual(submitted['selections'], parameters['selections'])
        self.assertEqual(submitted['request_id'], launched['request_id'])
        sid = launched["outcome"]["details"]["session_id"]
        state = (await self.message(two, "read_controller_state"))["result"]["outcome"]["details"]
        self.assertEqual(state["status"]["session_id"], sid)
        state["configuration"]["storage_location"] = "changed"
        await self.take(two)
        denied = await self.completed(one, "start_launched_session", sid=sid)
        self.assertEqual(denied["status"], "rejected")
        started = await self.completed(two, "start_launched_session", sid=sid)
        self.assertEqual(started["status"], "succeeded", started)
        await one.close()
        state = (await self.message(two, "read_controller_state"))["result"]["outcome"]["details"]
        self.assertNotEqual(state["configuration"]["storage_location"], "changed")
        self.assertEqual(state["status"]["session_state"], "running")
        self.assertEqual((await self.completed(two, "normal_stop_session", sid=sid))["status"], "succeeded")
        self.assertEqual((await self.completed(two, "release_session", sid=sid))["status"], "succeeded")
        self.assertEqual((await self.completed(two, "launch_session", self.launch_parameters()))["status"], "succeeded")

    async def test_failure_evidence_preserved_without_session_destination_or_browser(self):
        import json
        ws, _ = await self.browser()
        await self.take(ws)
        launch = await self.completed(ws, 'launch_session', self.launch_parameters())
        self.assertEqual(launch['status'], 'succeeded', launch)
        sid = launch['outcome']['details']['session_id']
        self.assertNotIn('error_evidence_location', launch['outcome']['details']['configuration'])
        self.assertEqual((await self.completed(ws, 'start_launched_session', sid=sid))['status'], 'succeeded')
        started = await self.completed(ws, 'start_launched_experiment', {
            'experiment_id': 'failure', 'configuration': {'duration_s': 60,
                'recording_budgets': {'node': 1000000}, 'preservation_budget_bytes': 1000000,
                'participating_devices': {'node': ['device']}},
            'scientific_outputs': [dict(source_device_id='device', source_node_id='node', data_product_id='frames')]}, sid)
        self.assertEqual(started['status'], 'succeeded', started)
        await ws.close()
        with patch.object(self.adapter, 'collect_products', side_effect=OSError('controlled scientific failure')):
            async with asyncio.timeout(10):
                while self.controller.get_status()['active_experiment_id'] is not None:
                    await asyncio.sleep(0)
            async with asyncio.timeout(10):
                while not await self.communication.confirm_session_health_processing(sid, self.controller):
                    await asyncio.sleep(0)
        self.assertEqual(self.controller.get_status()['session_state'], 'running')
        stopped = await self.controller.normal_stop_session(communication=self.communication, result_window_s=10,
            storage_participant=RuntimeParticipant('storage_manager', 'storage'))
        self.assertTrue(stopped.succeeded, stopped.error)
        preserved = self.storage.get_persisted_session_preservation_confirmation(sid)
        self.assertIsNotNone(preserved)
        failures = [item for item in preserved['runtime_evidence'] if item['evidence_type'] == 'health_interpretation'
                    and item['payload']['observation_type'] == 'scientific_collection_failed']
        self.assertTrue(failures)
        archived = self.storage.storage_root / f'session_{sid}' / 'evidence' / 'runtime_evidence.jsonl'
        self.assertTrue(all(item in [json.loads(line) for line in archived.read_text().splitlines()] for item in failures))
        self.assertTrue((self.root / 'errors').is_dir())

    async def test_transient_notifications_follow_authoritative_changes_not_reads(self):
        import json
        import nats
        subscription = await self.service_boundary._require_client().subscribe('controller_updates.controller.tester')
        self.addAsyncCleanup(subscription.unsubscribe)
        await self.service_boundary.flush()
        ws, _ = await self.browser()
        await self.take(ws)
        notices = []
        async def drain():
            while True:
                try:
                    notices.append(json.loads((await subscription.next_msg(timeout=.05)).data))
                except nats.errors.TimeoutError:
                    return
        await drain()
        self.assertTrue(any(item['kind'] == 'control' for item in notices))
        notices.clear()
        await self.message(ws, 'read_controller_state')
        await self.message(ws, 'read_controller_state')
        await drain()
        self.assertEqual(notices, [], 'Read-only state retrieval must not generate no-change notifications')
        gate = asyncio.Event()
        native = self.controller.launch_session
        async def delayed(*args, **kwargs):
            await gate.wait()
            return await native(*args, **kwargs)
        with patch.object(self.controller, 'launch_session', side_effect=delayed):
            pending = await self.message(ws, 'launch_session', self.launch_parameters())
            self.assertEqual(pending['result']['status'], 'pending')
            gate.set()
            async with asyncio.timeout(10):
                while not any(item.get('request_id') == pending['result']['request_id'] for item in notices):
                    notices.append(json.loads((await subscription.next_msg(timeout=5)).data))
        notice = next(item for item in notices if item.get('request_id') == pending['result']['request_id'])
        self.assertEqual(notice['operation'], 'launch_session')
        self.assertLessEqual(set(notice), {'controller_id', 'instance_id', 'session_id', 'kind', 'generation', 'holder', 'request_id', 'operation'})
        outcome = await self.completed(ws, 'read_operation_outcome', {
            'target_request_id': notice['request_id'], 'instance_id': notice['instance_id']})
        self.assertEqual(outcome['outcome']['details']['status'], 'succeeded')
        sid = notice['session_id']
        self.assertEqual((await self.completed(ws, 'start_launched_session', sid=sid))['status'], 'succeeded')
        started = await self.completed(ws, 'start_launched_experiment', {
            'experiment_id': 'autonomous', 'configuration': {'duration_s': 1,
                'recording_budgets': {'node': 1000000}, 'preservation_budget_bytes': 1000000,
                'participating_devices': {'node': ['device']}},
            'scientific_outputs': [dict(source_device_id='device', source_node_id='node', data_product_id='frames')]}, sid)
        self.assertEqual(started['status'], 'succeeded', started)
        await ws.close()
        async with asyncio.timeout(10):
            while self.controller.get_status()['active_experiment_id'] is not None:
                await asyncio.sleep(0)
        await drain()
        self.assertTrue(any(item['kind'] == 'state' and item['session_id'] == sid for item in notices))
        self.assertTrue(any(event.event_type == 'experiment_stop' for event in self.controller.get_status()['experiment_lifecycle_evidence']))
        streams = await self.service_boundary._require_jetstream().streams_info()
        self.assertTrue(all(not any('controller_updates' in subject for subject in info.config.subjects) for info in streams))

    async def test_sdk_reconnection_notifies_existing_browser_without_monitoring(self):
        boundaries = []
        def construct(*args, **kwargs):
            boundary = NatsCommunicationBoundary(*args, **kwargs)
            boundaries.append(boundary)
            return boundary
        with patch('miceball_gui.backend.NatsCommunicationBoundary', side_effect=construct):
            backend, origin = await self.backend()
        ws, _ = await self.browser(backend, origin)
        await boundaries[0]._require_client().force_reconnect()
        async with asyncio.timeout(10):
            while (await ws.receive_json()).get('type') != 'transport_reconnected':
                pass
        state = (await self.message(ws, 'read_controller_state'))['result']['outcome']['details']
        self.assertFalse(state['control']['controlling'])
        await self.take(ws)

    async def test_services_readback_membership_and_maintenance_fencing(self):
        observer, _ = await self.browser()
        target = {"component_type": "acquisition_node", "component_id": "node"}
        state = (await self.completed(observer, "read_controller_state"))["outcome"]["details"]
        self.assertIn(target, state["configured_services"])
        report = await self.completed(observer, "read_service_status", {"participant": target})
        self.assertEqual(report["status"], "succeeded", report)
        self.assertTrue(report["outcome"]["details"]["current"])
        self.assertEqual(report["outcome"]["details"]["report"]["component_id"], "node")
        admin = {"participant": target, "administrator_id": "operator", "authorized": True}
        self.assertEqual((await self.completed(observer, "stop_service", admin))["status"], "rejected")
        await self.take(observer)
        bad = {**admin, "participant": {**target, "component_id": "unconfigured"}}
        self.assertEqual((await self.completed(observer, "stop_service", bad))["status"], "rejected")
        self.assertEqual((await self.completed(observer, "stop_service", {**admin, "authorized": False}))["status"], "rejected")
        unknown = await self.completed(observer, "kill_service", {**admin, "stop_attempt_id": "unknown"})
        self.assertNotEqual(unknown["status"], "succeeded")
        first = await self.completed(observer, "stop_service", admin, identifier="stop-node")
        self.assertEqual(first["status"], "succeeded", first)
        duplicate = await self.completed(observer, "stop_service", admin, identifier="stop-node")
        self.assertEqual(first, duplicate)
        self.assertTrue(first["outcome"]["details"]["termination_confirmed"])

    async def test_service_failed_check_is_unknown_and_retains_configured_membership(self):
        ws, _ = await self.browser()
        target = {"component_type": "acquisition_node", "component_id": "node"}
        good = await self.completed(ws, "read_service_status", {"participant": target})
        self.assertTrue(good["outcome"]["details"]["current"])
        with patch.object(self.receiver._communication, "request_runtime_command", return_value=None):
            unknown = await self.completed(ws, "read_service_status", {"participant": target})
        self.assertFalse(unknown["outcome"]["details"]["current"])
        self.assertIsNone(unknown["outcome"]["details"]["report"])
        snapshot = (await self.completed(ws, "read_controller_state"))["outcome"]["details"]
        self.assertIn(target, snapshot["configured_services"])
        self.assertIn("node", snapshot["configured_nodes"])

    async def test_owner_check_failure_reason_reaches_browser_without_confirming_readiness(self):
        from types import SimpleNamespace
        ws, _ = await self.browser()
        reason = "Dependency readiness is unknown: ingestor/intake"
        failure = SimpleNamespace(success=False, reason=reason, payload={})
        with patch.object(self.receiver._communication, "request_runtime_command", return_value=failure):
            reply = await self.completed(ws, "read_service_status", {
                "participant": {"component_type": "acquisition_node", "component_id": "node"}})
        details = reply["outcome"]["details"]
        self.assertEqual(details["reason"], reason)
        self.assertFalse(details["current"])
        self.assertIsNone(details["report"])

    async def test_session_kill_uses_accepted_owner_contract_and_current_binding(self):
        ws, _ = await self.browser()
        await self.take(ws)
        launch = await self.completed(ws, "launch_session", self.launch_parameters())
        sid = launch["outcome"]["details"]["session_id"]
        self.assertEqual((await self.completed(ws, "start_launched_session", sid=sid))["status"], "succeeded")
        self.assertEqual((await self.completed(ws, "kill_session", {"operator_authorized": False}, sid))["status"], "rejected")
        self.assertEqual((await self.completed(ws, "kill_session", {"operator_authorized": True}, "wrong-session"))["status"], "rejected")
        killed = await self.completed(ws, "kill_session", {"operator_authorized": True}, sid)
        self.assertEqual(killed["status"], "succeeded", killed)
        self.assertEqual(self.controller.get_status()["session_state"], "aborted")
        snapshot = (await self.completed(ws, "read_controller_state"))["outcome"]["details"]
        self.assertTrue(snapshot["closeout"]["cleanup_confirmed"])
        self.assertEqual(snapshot["configuration"]["session_id"], sid)

    async def test_blocked_service_attempt_readback_cancel_and_unknown_reply(self):
        ws, _ = await self.browser()
        await self.take(ws)
        launch = await self.completed(ws, "launch_session", self.launch_parameters())
        sid = launch["outcome"]["details"]["session_id"]
        admin = {"participant": {"component_type": "acquisition_node", "component_id": "node"},
                 "administrator_id": "operator", "authorized": True}
        blocked = await self.completed(ws, "stop_service", admin)
        self.assertEqual(blocked["status"], "failed", blocked)
        self.assertEqual(blocked["outcome"]["details"]["outcome"], "blocked")
        attempt = blocked["outcome"]["details"]["attempt"]
        report = await self.completed(ws, "read_service_status", {"participant": admin["participant"]})
        self.assertEqual(report["outcome"]["details"]["details"]["maintenance_attempt"]["stop_attempt_id"], attempt["stop_attempt_id"])
        cancelled = await self.completed(ws, "cancel_service", {**admin, "stop_attempt_id": attempt["stop_attempt_id"]})
        self.assertEqual(cancelled["status"], "failed", cancelled)
        self.assertEqual(cancelled["outcome"]["details"]["attempt"]["outcome"], "failed")
        self.assertEqual(self.controller.get_status()["session_id"], sid)
        with patch.object(self.receiver._communication, "request_runtime_command", return_value=None):
            uncertain = await self.completed(ws, "stop_service", admin)
        self.assertEqual(uncertain["status"], "uncertain", uncertain)
        self.assertIsNone(uncertain["outcome"])

    async def test_storage_estimation_is_read_only_before_and_after_session_admission(self):
        configuration = {"duration_s": 2, "recording_budgets": None,
            "preservation_budget_bytes": None, "device_configurations": None,
            "participating_devices": {"node": [self.declaration.device_id]}}
        parameters = {"configuration": configuration, "scientific_outputs": [], "storage_location": "default"}
        ws, _ = await self.browser()
        before = self.controller.get_status()
        result = await self.completed(ws, "estimate_experiment_storage", parameters)
        self.assertEqual(result['status'], 'succeeded', result)
        details = result['outcome']['details']
        self.assertEqual(details['configuration'], configuration)
        self.assertEqual(details['expected_bytes'], 0)
        self.assertTrue(details['preservation']['available'])
        self.assertEqual(self.controller.get_status(), before)
        self.assertIsNone(self.node.local_storage_manager)
        await self.take(ws)
        launch = await self.completed(ws, "launch_session", self.launch_parameters())
        sid = launch['outcome']['details']['session_id']
        result = await self.completed(ws, "estimate_experiment_storage", parameters, sid=sid)
        self.assertEqual(result['status'], 'succeeded', result)
        self.assertEqual(result['outcome']['details']['session_id'], sid)
        self.assertEqual(result['outcome']['details']['expected_bytes'], 0)
        self.assertEqual(self.node.local_storage_manager.manifests, ())
        wrong = await self.completed(ws, 'estimate_experiment_storage', parameters, sid='other')
        self.assertEqual(wrong['status'], 'failed', wrong)

    async def test_live_timing_readback_is_session_scoped_and_does_not_assess(self):
        ws, _ = await self.browser()
        await self.take(ws)
        launch = await self.completed(ws, "launch_session", self.launch_parameters())
        sid = launch["outcome"]["details"]["session_id"]
        before = await self.completed(ws, "read_synchronization_status", sid=sid)
        self.assertFalse(before["outcome"]["details"]["current"])
        self.assertEqual((await self.completed(ws, "start_launched_session", sid=sid))["status"], "succeeded")
        evidence = self.clock.session_timing_evidence(sid, "sync")
        report = await self.completed(ws, "read_synchronization_status", sid=sid)
        self.assertTrue(report["outcome"]["details"]["current"], report)
        self.assertEqual(report["outcome"]["details"]["timing"]["session_id"], sid)
        timing = report["outcome"]["details"]["timing"]
        self.assertNotIn("timing_evidence", timing)
        self.assertTrue(timing["qualities"])
        self.assertEqual(self.clock.session_timing_evidence(sid, "sync"), evidence)
        bad = await self.completed(ws, "read_synchronization_status", sid="another-session")
        self.assertEqual(bad["status"], "rejected")

    async def test_fresh_browser_receives_executed_configuration_without_owner_archives(self):
        ws, _ = await self.browser()
        await self.take(ws)
        launched = await self.completed(ws, "launch_session", self.launch_parameters())
        sid = launched["outcome"]["details"]["session_id"]
        self.assertEqual((await self.completed(ws, "start_launched_session", sid=sid))["status"], "succeeded")
        configuration = {"duration_s": 10., "recording_budgets": {"node": 1000000},
            "preservation_budget_bytes": 1000000, "participating_devices": {"node": ["device"]}}
        started = await self.completed(ws, "start_launched_experiment", {"experiment_id": "executed",
            "configuration": configuration, "scientific_outputs": []}, sid)
        self.assertEqual(started["status"], "succeeded", started)
        self.assertEqual((await self.completed(ws, "stop_launched_experiment", {"experiment_id": "executed"}, sid))["status"], "succeeded")
        observer, _ = await self.browser()
        state = (await self.completed(observer, "read_controller_state"))["outcome"]["details"]
        self.assertEqual(state["configuration"], self.controller._session.configuration.to_dict())
        descriptor, = state["experiments"]
        self.assertEqual(descriptor["experiment_id"], "executed")
        for key, value in configuration.items():
            self.assertEqual(descriptor["configuration"][key], value)
        self.assertTrue(state["status"]["experiment_lifecycle_evidence"])
        self.assertNotIn("details", state["status"]["last_command"])
        self.assertNotIn("runtime_evidence", state)

    async def test_collection_and_deletion_keep_exact_owner_preservation(self):
        ws, _ = await self.browser()
        await self.take(ws)
        parameters = self.launch_parameters()
        parameters["config_parameters"]["session_parameters"] = {"experimenter": "Scientist"}
        launched = await self.completed(ws, "launch_session", parameters)
        sid = launched["outcome"]["details"]["session_id"]
        self.assertEqual((await self.completed(ws, "start_launched_session", sid=sid))["status"], "succeeded")
        started = await self.completed(ws, "start_launched_experiment", {"experiment_id": "originals",
            "configuration": {"duration_s": 10., "recording_budgets": {"node": 1000000},
                "preservation_budget_bytes": 1000000, "participating_devices": {"node": ["device"]}},
            "scientific_outputs": [dict(source_device_id="device", source_node_id="node", data_product_id="frames")]}, sid)
        self.assertEqual(started["status"], "succeeded", started)
        async with asyncio.timeout(10):
            while not self.node.status()["iteration_count"]:
                await asyncio.sleep(0)
        self.assertEqual((await self.completed(ws, "stop_launched_experiment", {"experiment_id": "originals"}, sid))["status"], "succeeded")
        manifest, = self.node.local_storage_manager.manifests
        original = Path(manifest.local_storage_path)
        contents = original.read_bytes()
        self.assertEqual((await self.completed(ws, "normal_stop_session", sid=sid))["status"], "succeeded")
        self.assertEqual((await self.completed(ws, "release_session", sid=sid))["status"], "succeeded")
        from tests.test_artifact_retrieval import ArtifactRetrievalTests, SftpDouble
        transfer, _ = ArtifactRetrievalTests().ssh(SftpDouble({
            manifest.external_artifact_path or manifest.local_storage_path: contents}))
        with transfer:
            collected = await self.completed(ws, "collect_saved_session_artifacts_remote", {
                "experimenter_name": "Scientist", "administrator_mode": False, "evidence_id": "collected-originals",
                "deletion": {"operation_id": "delete-collected-originals", "experiment_ids": None,
                             "confirmed": True, "warning_acknowledged": True}}, sid)
        self.assertEqual(collected["status"], "succeeded", collected)
        outcome = collected["outcome"]["details"]["collection_outcome"]
        self.assertNotIn("artifact_collection_result", outcome)
        artifact, = outcome["collection_evidence"]["payload"]["artifact_results"]
        self.assertEqual(Path(artifact["global_artifact_locator"]).read_bytes(), contents)
        self.assertFalse(original.exists())
        self.assertTrue(collected["outcome"]["details"]["deletion"]["succeeded"])

    async def test_storage_browser_collects_and_deletes_sessions_through_real_owners(self):
        import os
        import shutil
        import subprocess
        from miceball_gui.catalog_store import CatalogStore
        node = shutil.which('node')
        module = os.environ.get('LAB_SYNC_PLAYWRIGHT_MODULE', 'playwright')
        if not node or subprocess.run([node, '-e', 'require(process.argv[1])', module], capture_output=True).returncode:
            self.skipTest('Node and Playwright required')
        ws, _ = await self.browser()
        await self.take(ws)
        sessions, originals, artifact_contents = [], [], {}
        for number in range(3):
            parameters = self.launch_parameters()
            parameters['config_parameters']['session_parameters'] = {'experimenter': 'Scientist', 'name': f'Storage {number}'}
            launch = await self.completed(ws, 'launch_session', parameters)
            self.assertEqual(launch['status'], 'succeeded', launch)
            sid = launch['outcome']['details']['session_id']
            sessions.append(sid)
            self.assertEqual((await self.completed(ws, 'start_launched_session', sid=sid))['status'], 'succeeded')
            start = await self.completed(ws, 'start_launched_experiment', {'experiment_id': 'original',
                'configuration': {'duration_s': 30, 'recording_budgets': {'node': 1000000},
                    'preservation_budget_bytes': 1000000, 'participating_devices': {'node': ['device']}},
                'scientific_outputs': [dict(source_device_id='device', source_node_id='node', data_product_id='frames')]}, sid)
            self.assertEqual(start['status'], 'succeeded', start)
            async with asyncio.timeout(10):
                while not self.node.status()['iteration_count']:
                    await asyncio.sleep(0)
            self.assertEqual((await self.completed(ws, 'stop_launched_experiment', {'experiment_id': 'original'}, sid))['status'], 'succeeded')
            originals.extend(Path(m.local_storage_path) for m in self.node.local_storage_manager.manifests if m.session_id == sid)
            artifact_contents.update({m.artifact_manifest_id: Path(m.local_storage_path).read_bytes()
                for m in self.node.local_storage_manager.manifests if m.session_id == sid})
            self.assertEqual((await self.completed(ws, 'normal_stop_session', sid=sid))['status'], 'succeeded')
            self.assertEqual((await self.completed(ws, 'release_session', sid=sid))['status'], 'succeeded')
        await ws.close()
        records = {p: p.read_bytes() for p in self.storage.storage_root.rglob('session_record_*.json')}
        store = CatalogStore(self.root / 'gui-catalog.sqlite3')
        store.put('experimenters', {'id': 'scientist', 'name': 'Scientist'}, actor='scientist', expected_revision=store.read()['revision'])
        from tests.test_artifact_retrieval import ArtifactRetrievalTests, SftpDouble
        contents = {str(path): path.read_bytes() for path in originals}
        transfer, _ = ArtifactRetrievalTests().ssh(SftpDouble(contents))
        with transfer:
            result = await asyncio.to_thread(subprocess.run, [node, str(Path(__file__).with_name('storage_real_workflow.mjs'))],
                env={**os.environ, 'MICEBALL_STORAGE_ORIGIN': self.origin, 'MICEBALL_STORAGE_SESSIONS': ','.join(sessions)},
                capture_output=True, text=True, encoding='utf-8', timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(originals)
        self.assertEqual([str(p) for p in originals if p.exists()], [], {
            'remaining': [str(p) for p in originals if p.exists()],
            'browser': result.stdout,
            'inventory': [self.node.read_storage_history(session_id=sid) for sid in sessions]})
        self.assertEqual(records, {p: p.read_bytes() for p in records})
        for sid in sessions:
            history = self.storage.read_storage_session(sid)
            self.assertTrue(history['deletion_history_confirmed'])
            self.assertTrue(history['deletion_history'])
            if sid in sessions[:2]:
                self.assertTrue(history['collection_progress']['outcome_archived'])
                evidence = history['collection_history'][-1]
                for artifact in evidence['payload']['artifact_results']:
                    self.assertEqual(Path(artifact['global_artifact_locator']).read_bytes(),
                                     artifact_contents[artifact['artifact_manifest_id']])

    async def test_selected_experiment_deletion_preserves_other_scientific_originals(self):
        ws, _ = await self.browser()
        await self.take(ws)
        parameters = self.launch_parameters()
        parameters['config_parameters']['session_parameters'] = {'experimenter': 'Scientist'}
        launch = await self.completed(ws, 'launch_session', parameters)
        sid = launch['outcome']['details']['session_id']
        self.assertEqual((await self.completed(ws, 'start_launched_session', sid=sid))['status'], 'succeeded')
        for identity in ('selected', 'retained'):
            start = await self.completed(ws, 'start_launched_experiment', {'experiment_id': identity,
                'configuration': {'duration_s': 30, 'recording_budgets': {'node': 1000000},
                    'preservation_budget_bytes': 1000000, 'participating_devices': {'node': ['device']}},
                'scientific_outputs': [dict(source_device_id='device', source_node_id='node', data_product_id='frames')]}, sid)
            self.assertEqual(start['status'], 'succeeded', start)
            self.assertEqual((await self.completed(ws, 'stop_launched_experiment', {'experiment_id': identity}, sid))['status'], 'succeeded')
        originals = {m.experiment_id: Path(m.local_storage_path) for m in self.node.local_storage_manager.manifests}
        self.assertEqual((await self.completed(ws, 'normal_stop_session', sid=sid))['status'], 'succeeded')
        self.assertEqual((await self.completed(ws, 'release_session', sid=sid))['status'], 'succeeded')
        records = {p: p.read_bytes() for p in self.storage.storage_root.rglob('session_record_*.json')}
        result = await self.completed(ws, 'delete_original_artifacts', {'experimenter_name': 'Scientist',
            'administrator_mode': False, 'operation_id': 'selected-deletion', 'experiment_ids': ['selected'],
            'confirmed': True, 'warning_acknowledged': True}, sid)
        self.assertEqual(result['status'], 'succeeded', result)
        self.assertFalse(originals['selected'].exists())
        self.assertTrue(originals['retained'].exists())
        self.assertEqual(records, {p: p.read_bytes() for p in records})

    async def test_framework_shutdown_delegates_exact_configured_scope_without_force(self):
        from lab_sync_acquisition.controller import ControllerCommandResult
        ws, _ = await self.browser()
        await self.take(ws)
        with patch.object(self.controller, "shutdown_framework", new=AsyncMock(
                return_value=ControllerCommandResult("shutdown_framework", False, {"outcome": "failed"}, "blocked"))) as shutdown:
            result = await self.completed(ws, "shutdown_framework", {"administrator_id": "operator", "authorized": True})
        self.assertEqual(result["status"], "failed", result)
        self.assertEqual(set(shutdown.call_args.args[0]), {*self.participants, RuntimeParticipant("controller", "controller")})
        self.assertNotIn("authorize_kill", shutdown.call_args.kwargs)
        self.assertEqual(shutdown.call_args.kwargs["administrator_id"], "operator")

    async def test_controller_stop_can_close_its_issuing_receiver_without_self_join(self):
        from lab_sync_acquisition import NatsServiceMaintenanceCommunication
        self.maintenance.ingestor = self.ingestor
        self.maintenance.storage_manager = self.storage
        transport = NatsServiceMaintenanceCommunication(self.communication._boundary, self.maintenance)
        await transport.subscribe_commands()
        async def cleaned(force):
            commands = self.maintenance._attempt["commands"]
            await self.receiver.close(retiring_command_id=commands[-1]["command_id"])
            return True
        self.maintenance.close_resources = cleaned
        ws, _ = await self.browser()
        await self.take(ws)
        reply = await self.message(ws, "stop_service", {"participant": {
            "component_type": "controller", "component_id": "controller"},
            "administrator_id": "operator", "authorized": True})
        self.assertIn(reply["result"]["status"], {"pending", "succeeded"})
        async def retired():
            while not self.maintenance.terminated:
                await asyncio.sleep(.01)
        try:
            await asyncio.wait_for(retired(), 5)
        except TimeoutError:
            self.fail(str([r.to_dict() for r in self.maintenance.command_results]))
        self.assertTrue(any(r.payload.get("termination_confirmed") is True for r in self.maintenance.command_results))

    async def test_receiver_close_still_joins_unrelated_admitted_session_work(self):
        ws, _ = await self.browser()
        await self.take(ws)
        launch = await self.completed(ws, "launch_session", self.launch_parameters())
        sid = launch["outcome"]["details"]["session_id"]
        entered, resume = asyncio.Event(), asyncio.Event()
        original = self.controller.start_launched_session
        async def paused(**kwargs):
            entered.set()
            await resume.wait()
            return await original(**kwargs)
        with patch.object(self.controller, "start_launched_session", side_effect=paused):
            reply = await self.message(ws, "start_launched_session", sid=sid)
            self.assertEqual(reply["result"]["status"], "pending")
            await asyncio.wait_for(entered.wait(), 2)
            closing = asyncio.create_task(self.receiver.close(retiring_command_id=reply["result"]["request_id"]))
            try:
                await asyncio.sleep(.05)
                self.assertFalse(closing.done())
                resume.set()
                await asyncio.wait_for(closing, 5)
            finally:
                resume.set()
                await closing
        self.assertEqual(self.controller.get_status()["session_state"], "running")

    async def test_framework_shutdown_runs_existing_owners_over_nats(self):
        from lab_sync_acquisition import NatsServiceMaintenanceCommunication
        self.maintenance.ingestor = self.ingestor
        self.maintenance.storage_manager = self.storage
        self.controller._ingestor = self.ingestor
        self.controller._storage_manager = self.storage
        transport = NatsServiceMaintenanceCommunication(self.communication._boundary, self.maintenance)
        await transport.subscribe_commands()
        async def cleaned(force):
            commands = self.maintenance._attempt["commands"]
            await self.receiver.close(retiring_command_id=commands[-1]["command_id"])
            return True
        self.maintenance.close_resources = cleaned
        ws, _ = await self.browser()
        await self.take(ws)
        await self.message(ws, "shutdown_framework", {"administrator_id": "operator", "authorized": True})
        async def completed_shutdown():
            while True:
                result = self.controller.get_status()["last_command"]
                if result is not None and result.command == "shutdown_framework":
                    return result
                await asyncio.sleep(.01)
        result = await asyncio.wait_for(completed_shutdown(), 15)
        self.assertTrue(result.succeeded, result.to_dict())
        for owner in (self.controller, self.node, self.clock, self.ingestor, self.storage):
            self.assertTrue(owner._maintenance.terminated)

    async def test_blocked_service_kill_requires_current_control_and_exact_attempt(self):
        first, _ = await self.browser()
        second, _ = await self.browser()
        await self.take(first)
        launch = await self.completed(first, "launch_session", self.launch_parameters())
        sid = launch["outcome"]["details"]["session_id"]
        admin = {"participant": {"component_type": "acquisition_node", "component_id": "node"},
                 "administrator_id": "operator", "authorized": True}
        stopped = await self.completed(first, "stop_service", admin)
        self.assertEqual(stopped["outcome"]["details"]["outcome"], "blocked", stopped)
        attempt_id = stopped["outcome"]["details"]["attempt"]["stop_attempt_id"]
        await self.take(second)
        revoked = await self.completed(first, "kill_service", {**admin, "stop_attempt_id": attempt_id})
        self.assertEqual(revoked["status"], "rejected")
        killed = await self.completed(second, "kill_service", {**admin, "stop_attempt_id": attempt_id})
        self.assertEqual(killed["status"], "succeeded", killed)
        self.assertTrue(killed["outcome"]["details"]["termination_confirmed"])
        self.assertEqual(self.controller.get_status()["session_id"], sid)

    async def test_existing_durable_recovery_authorization_is_required_and_scope_is_preserved(self):
        owner = self.storage._maintenance
        sid = "recovery-session"
        evidence = {"accepted_session_config": {"session_id": sid}, "lifecycle_evidence": [],
            "readiness_evidence": [], "device_readiness_evidence": [], "service_readiness_evidence": [],
            "final_session_status": None, "cleanup_evidence": {}}
        with patch("lab_sync_acquisition.storage.os.fsync", side_effect=OSError("interrupted write")):
            with self.assertRaises(OSError):
                self.storage.write_initial_session_record(sid, **evidence)
        obligation = {"session_id": sid, "record_kind": "initial"}
        authorization = await owner.record_administrator_decision("operator", "resume", {
            "operation": "recover_session_record_write", "obligation": obligation, "command_id": "exact-recovery"})
        parameters = {"participant": {"component_type": "storage_manager", "component_id": "storage"},
            "administrator_id": "operator", "authorized": True, "recovery_command_id": "exact-recovery",
            "authorization_evidence_id": authorization["evidence"]["evidence_id"], "obligation": obligation}
        ws, _ = await self.browser()
        denied = await self.completed(ws, "recover_session_record_write", parameters)
        self.assertEqual(denied["status"], "rejected")
        await self.take(ws)
        readback = await self.completed(ws, "read_service_status", {"participant": parameters["participant"]})
        self.assertIn(authorization["evidence"], readback["outcome"]["details"]["details"]["recovery_authorizations"])
        recovered = await self.completed(ws, "recover_session_record_write", parameters, identifier="recover-once")
        self.assertEqual(recovered["status"], "succeeded", recovered)
        self.assertEqual(recovered["outcome"]["details"]["obligation"], obligation)
        path = Path(recovered["outcome"]["details"]["confirmation"]["path"])
        self.assertEqual(self.storage.read_session_record(path)["accepted_session_config"], evidence["accepted_session_config"])
        before = path.read_bytes(), path.stat().st_mtime_ns
        duplicate = await self.completed(ws, "recover_session_record_write", parameters, identifier="recover-once")
        self.assertEqual(duplicate, recovered)
        self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), before)
        await owner.record_administrator_decision("operator", "drop", {"obligation": obligation})
        fresh = await self.completed(ws, "read_service_status", {"participant": parameters["participant"]})
        self.assertNotIn(authorization["evidence"], fresh["outcome"]["details"]["details"]["recovery_authorizations"])
        rejected = await self.completed(ws, "recover_session_record_write", {**parameters,
            "recovery_command_id": "different", "obligation": {"session_id": "wrong", "record_kind": "initial"}})
        self.assertEqual(rejected["status"], "failed", rejected)
        self.assertEqual(rejected["outcome"]["details"]["actual_outcome"], "refused")
        self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), before)

    async def test_identity_namespace_origin_and_nonexecuting_lookup(self):
        one, _ = await self.browser()
        two, _ = await self.browser()
        await self.take(one)
        a = await self.message(one, "read_controller_state", identifier="same")
        b = await self.message(two, "read_controller_state", identifier="same")
        self.assertNotEqual(a["result"]["request_id"], b["result"]["request_id"])
        await two.send_json({"id": "forged", "operation": "take_browser_control", "session_id": None,
                            "parameters": {}, "browser_context": {"browser_id": "victim"}})
        self.assertEqual((await two.receive_json())["status"], "rejected")
        unknown = await self.completed(two, "read_operation_outcome",
            {"target_request_id": "absent", "instance_id": self.maintenance.operational_instance_id})
        self.assertEqual(unknown["outcome"]["details"]["status"], "unknown")
        self.assertIsNone(self.controller.get_status()["session_id"])
        raw = ExternalControllerRequest("controller", "tester", "unscoped", "read_controller_state", None, {})
        self.assertEqual((await self.client.request_operation(raw, timeout_s=2)).status, "rejected")
        response = await self.web.get("/", headers={"Host": "untrusted.invalid"})
        self.assertEqual(response.status, 403)
        page = await (await self.web.get("/")).text()
        self.assertIn('src="connected.js"', page)
        self.assertIn('src="protocol-setup.js"', page)
        for module in ("session-view.js", "scientific-views.js", "parameters-view.js", "services-view.js", "storage-view.js", "setup-usability.js"):
            self.assertIn(f'src="{module}"', page)
        inventory = await self.completed(one, "get_node_inventory", {"node_id": "node"})
        self.assertEqual(inventory["status"], "succeeded", inventory)
        self.assertEqual(inventory["outcome"]["details"]["devices"][0]["device_id"], "device")
        unavailable = await self.completed(one, "get_node_inventory", {"node_id": "not-installed"})
        self.assertEqual(unavailable["status"], "rejected")
        for operation in ("delete_original_artifacts", "collect_saved_session_artifacts_remote", "kill"):
            blocked = await self.message(one, operation)
            self.assertEqual(blocked["status"], "rejected")

    async def test_concurrent_takeovers_fence_new_work_and_explicit_view_only_relinquishes(self):
        one, _ = await self.browser()
        two, _ = await self.browser()
        results = await asyncio.gather(self.completed(one, "take_browser_control"), self.completed(two, "take_browser_control"))
        self.assertTrue(all(r["status"] == "succeeded" for r in results))
        snapshots = await asyncio.gather(self.message(one, "read_controller_state"), self.message(two, "read_controller_state"))
        holders = [m["result"]["outcome"]["details"]["control"]["controlling"] for m in snapshots]
        self.assertEqual(sum(holders), 1)
        active, observer = (one, two) if holders[0] else (two, one)
        self.assertEqual((await self.completed(observer, "launch_session", self.launch_parameters()))["status"], "rejected")
        await self.completed(active, "view_only")
        self.assertEqual((await self.completed(active, "launch_session", self.launch_parameters()))["status"], "rejected")
        await self.take(active)
        invalid = self.launch_parameters()
        invalid["config_parameters"] = {}
        failed = await self.completed(active, "launch_session", invalid)
        self.assertEqual(failed["status"], "failed", failed)
        self.assertIsNone(self.controller.get_status()["session_id"])

    async def test_backend_restart_does_not_restore_control_or_replay(self):
        one, _ = await self.browser()
        await self.take(one)
        launched = await self.completed(one, "launch_session", self.launch_parameters())
        sid = launched["outcome"]["details"]["session_id"]
        await self.web.close()
        web, origin = await self.backend()
        two, _ = await self.browser(web, origin)
        state = (await self.message(two, "read_controller_state"))["result"]["outcome"]["details"]
        self.assertEqual(state["status"]["session_id"], sid)
        self.assertFalse(state["control"]["controlling"])
        self.assertEqual((await self.completed(two, "start_launched_session", sid=sid))["status"], "rejected")
        await self.take(two)
        started = await self.completed(two, "start_launched_session", sid=sid)
        self.assertEqual(started["status"], "succeeded", started)

    async def test_admitted_experiment_survives_takeover_while_waiting_for_lifecycle_lock(self):
        one, _ = await self.browser()
        two, _ = await self.browser()
        await self.take(one)
        launched = await self.completed(one, "launch_session", self.launch_parameters())
        sid = launched["outcome"]["details"]["session_id"]
        started = await self.completed(one, "start_launched_session", sid=sid)
        self.assertEqual(started["status"], "succeeded", started)
        parameters = {"experiment_id": "browser-experiment", "configuration": {
            "duration_s": 2., "recording_budgets": {"node": 1000000}, "preservation_budget_bytes": 1000000,
            "participating_devices": {"node": ["device"]}},
            "scientific_outputs": [dict(source_device_id="device", source_node_id="node", data_product_id="frames")]}
        async with self.controller._experiment_operation_lock:
            pending = await self.message(one, "start_launched_experiment", parameters, sid)
            self.assertEqual(pending["result"]["status"], "pending")
            state = (await self.completed(one, "read_controller_state"))["outcome"]["details"]
            description, = state["pending_operations"]
            self.assertEqual(set(description), {"operation", "request_id", "session_id"})
            self.assertEqual(description["operation"], "start_launched_experiment")
            self.assertEqual(description["request_id"], pending["result"]["request_id"])
            await self.take(two)
            await one.close()
        for _ in range(100):
            result = await self.completed(two, "read_operation_outcome", {
                "target_request_id": pending["result"]["request_id"], "instance_id": pending["instance_id"]})
            if result["outcome"]["details"]["result"]:
                break
            await asyncio.sleep(.05)
        self.assertEqual(result["outcome"]["details"]["status"], "succeeded", result)
        stopped = await self.completed(two, "stop_launched_experiment", {"experiment_id": "browser-experiment"}, sid)
        self.assertEqual(stopped["status"], "succeeded", stopped)
        self.assertTrue(all(Path(m.local_storage_path).exists() for m in self.node.local_storage_manager.manifests))
        duplicate = await self.completed(two, "stop_launched_experiment", {"experiment_id": "browser-experiment"}, sid, "duplicate")
        repeated = await self.completed(two, "stop_launched_experiment", {"experiment_id": "browser-experiment"}, sid, "duplicate")
        self.assertEqual(duplicate, repeated)
        conflict = await self.completed(two, "stop_launched_experiment", {"experiment_id": "different"}, sid, "duplicate")
        self.assertEqual(conflict["status"], "rejected")

    async def test_lost_reply_is_uncertain_and_lookup_does_not_repeat_launch(self):
        one, _ = await self.browser()
        await self.take(one)
        native = self.service_boundary._require_client().publish
        dropped = False
        async def publish(subject, *args, **kwargs):
            nonlocal dropped
            if not dropped and subject.startswith("_INBOX."):
                dropped = True
                return
            return await native(subject, *args, **kwargs)
        with patch.object(self.service_boundary._require_client(), "publish", side_effect=publish), \
                patch.object(self.controller, "launch_session", wraps=self.controller.launch_session) as launch:
            result = await self.message(one, "launch_session", self.launch_parameters())
            self.assertEqual(result["result"]["status"], "uncertain", result)
            self.assertTrue(dropped)
            for _ in range(100):
                lookup = await self.completed(one, "read_operation_outcome", {
                    "target_request_id": result["result"]["request_id"], "instance_id": result["instance_id"]})
                if lookup["outcome"]["details"]["status"] != "pending":
                    break
                await asyncio.sleep(.05)
            self.assertEqual(lookup["outcome"]["details"]["status"], "succeeded", lookup)
            self.assertEqual(launch.await_count, 1)

    async def test_preservation_failure_blocks_release_and_explicit_retry_reuses_cleanup(self):
        ws, _ = await self.browser()
        await self.take(ws)
        launched = await self.completed(ws, "launch_session", self.launch_parameters())
        sid = launched["outcome"]["details"]["session_id"]
        self.assertEqual((await self.completed(ws, "start_launched_session", sid=sid))["status"], "succeeded")
        started = await self.completed(ws, "start_launched_experiment", {"experiment_id": "preservation",
            "configuration": {"duration_s": 10., "recording_budgets": {"node": 1000000},
                "preservation_budget_bytes": 1000000, "participating_devices": {"node": ["device"]}},
            "scientific_outputs": [dict(source_device_id="device", source_node_id="node", data_product_id="frames")]}, sid)
        self.assertEqual(started["status"], "succeeded", started)
        for _ in range(100):
            if self.node.status()["iteration_count"]:
                break
            await asyncio.sleep(.01)
        self.assertGreater(self.node.status()["iteration_count"], 0)
        with patch.object(self.node, "stop_runtime", wraps=self.node.stop_runtime) as cleanup:
            with patch.object(self.storage, "write_acquisition_stage", side_effect=OSError("archive unavailable")):
                failed = await self.completed(ws, "normal_stop_session", sid=sid)
            self.assertEqual(failed["status"], "failed", failed)
            self.assertEqual((await self.completed(ws, "release_session", sid=sid))["status"], "failed")
            completed_cleanup = cleanup.call_count
            self.assertGreater(completed_cleanup, 0)
            recovered = await self.completed(ws, "normal_stop_session", sid=sid)
            self.assertEqual(recovered["status"], "succeeded", recovered)
            self.assertEqual(cleanup.call_count, completed_cleanup)
        self.assertEqual((await self.completed(ws, "release_session", sid=sid))["status"], "succeeded")

    async def test_historical_storage_readback_and_explicit_collection_use_existing_owners(self):
        ws, _ = await self.browser()
        await self.take(ws)
        context = {"experimenter_name": "Scientist", "administrator_mode": False}
        empty = await self.completed(ws, "read_storage_sessions", context)
        self.assertEqual(empty["status"], "succeeded", empty)
        self.assertEqual(empty["outcome"]["details"]["sessions"], [])
        parameters = self.launch_parameters()
        parameters["config_parameters"]["session_parameters"] = {"experimenter": "Scientist", "name": "Storage regression"}
        launched = await self.completed(ws, "launch_session", parameters)
        self.assertEqual(launched["status"], "succeeded", launched)
        sid = launched["outcome"]["details"]["session_id"]
        self.assertEqual((await self.completed(ws, "start_launched_session", sid=sid))["status"], "succeeded")
        self.assertEqual((await self.completed(ws, "normal_stop_session", sid=sid))["status"], "succeeded")
        self.assertEqual((await self.completed(ws, "release_session", sid=sid))["status"], "succeeded")
        observer, _ = await self.browser()
        with patch.object(self.communication, "request_runtime_command", new=AsyncMock(return_value=None)):
            listed = await self.completed(observer, "read_storage_sessions", context)
            offline_detail = await self.completed(observer, "read_storage_session", context, sid)
        self.assertEqual(offline_detail["status"], "succeeded", offline_detail)
        self.assertFalse(offline_detail["outcome"]["details"]["nodes"]["node"]["confirmed"])
        self.assertEqual(listed["status"], "succeeded", listed)
        rows = listed["outcome"]["details"]["sessions"]
        self.assertEqual([row["session_id"] for row in rows], [sid])
        self.assertFalse(rows[0]["collection_summary"]["has_outcome"], "Released is not collected")
        self.assertIn("capacity", listed["outcome"]["details"])
        detail = await self.completed(observer, "read_storage_session", context, sid)
        self.assertEqual(detail["status"], "succeeded", detail)
        forbidden = await self.completed(observer, "collect_saved_session_artifacts_remote", {**context, "evidence_id": "not-controller"}, sid)
        self.assertEqual(forbidden["status"], "rejected", forbidden)
        other = await self.completed(ws, "read_storage_sessions", {**context, "experimenter_name": "Other"})
        self.assertEqual(other["outcome"]["details"]["sessions"], [])
        before = {path: path.read_bytes() for path in self.storage.storage_root.rglob("session_record_*.json")}
        collection = {**context, "evidence_id": "explicit-empty-collection"}
        result = await self.completed(ws, "collect_saved_session_artifacts_remote", collection, sid, identifier="collect-once")
        self.assertEqual(result["status"], "succeeded", result)
        self.assertTrue(result["outcome"]["details"]["collection_outcome"]["archival_confirmed"])
        duplicate = await self.completed(ws, "collect_saved_session_artifacts_remote", collection, sid, identifier="collect-once")
        self.assertEqual(duplicate["outcome"], result["outcome"])
        self.assertEqual(before, {path: path.read_bytes() for path in before})
        read = await self.completed(ws, "read_storage_sessions", context)
        self.assertTrue(read["outcome"]["details"]["sessions"][0]["collection_progress"]["outcome_archived"])
        self.assertIsNone(self.controller.get_status()["session_id"])
        request_owner = self.communication.request_persistence_command
        async def lose_collection_response(*args, **kwargs):
            response = await request_owner(*args, **kwargs)
            return None if args[1] == "collect_saved_artifacts" else response
        with patch.object(self.communication, "request_persistence_command", side_effect=lose_collection_response):
            # completed() performs explicit owner-outcome readback after the original response is unavailable.
            uncertain = await self.completed(ws, "collect_saved_session_artifacts_remote",
                {**context, "evidence_id": "preserved-without-response"}, sid, identifier="collect-unconfirmed")
        self.assertEqual(uncertain["status"], "succeeded", uncertain)
        self.assertEqual(uncertain["session_id"], sid)
        self.assertTrue(uncertain['outcome']['details']['collection_outcome']['archival_confirmed'])
        lookup = await self.completed(ws, "read_operation_outcome", {
            "target_request_id": uncertain["request_id"], "instance_id": self.maintenance.operational_instance_id})
        recovered = lookup['outcome']['details']['result']
        self.assertEqual(recovered['status'], 'succeeded', recovered)
        self.assertEqual(recovered['request_id'], uncertain['request_id'])
        self.assertEqual(recovered['outcome']['details']['collection_outcome']['collection_evidence']['evidence_id'], 'preserved-without-response')
        history = await self.completed(ws, "read_storage_sessions", context)
        selected = await self.completed(ws, "read_storage_session", context, sid)
        latest = selected["outcome"]["details"]["collection_history"][-1]
        self.assertEqual(latest["evidence_id"], "preserved-without-response")
        self.assertEqual(uncertain["status"], "succeeded", "Exact authoritative owner history resolves the unavailable command response")
        self.assertEqual(before, {path: path.read_bytes() for path in before})

    async def test_controller_reconstruction_reports_new_lifetime_without_session_recovery(self):
        from lab_sync_acquisition import Controller, NatsExternalSessionLaunchReceiver
        one, _ = await self.browser()
        await self.take(one)
        launch = await self.completed(one, "launch_session", self.launch_parameters())
        sid = launch["outcome"]["details"]["session_id"]
        await self.receiver.close()
        owner = Controller()
        maintenance = ServiceMaintenanceInterface(owner, RuntimeParticipant("controller", "controller"),
            ingestor=None, storage_manager=None, preservation_window_s=1, close_resources=AsyncMock(return_value=True))
        authority = await acquire_test_controller_authority(self, maintenance)
        receiver = NatsExternalSessionLaunchReceiver(self.service_boundary, owner,
            communication=NatsControllerCommunication(authority), maintenance=maintenance,
            client_id="tester", participants=self.participants, result_window_s=10, browser_control_required=True)
        await receiver.start()
        self.addAsyncCleanup(receiver.close)
        state = (await self.message(one, "read_controller_state"))["result"]["outcome"]["details"]
        self.assertNotEqual(state["instance_id"], self.maintenance.operational_instance_id)
        self.assertIsNone(state["status"]["session_id"])
        self.assertFalse(state["control"]["controlling"])
        lookup = await self.completed(one, "read_operation_outcome", {
            "target_request_id": launch["request_id"], "instance_id": self.maintenance.operational_instance_id})
        self.assertEqual(lookup["outcome"]["details"]["status"], "unknown")
        path = self.storage.storage_root / f"session_{sid}" / "session_record_initial.json"
        self.assertEqual(self.storage.read_session_record(path)["accepted_session_config"]["session_id"], sid)
