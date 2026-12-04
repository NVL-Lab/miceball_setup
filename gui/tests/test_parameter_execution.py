"""Decision 465 captured GUI values through real NATS, owners and HDF5 recording."""
import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

from gui.tests import test_backend


class ParameterExecutionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = test_backend.GUIIntegrationTests.asyncSetUp
    backend = test_backend.GUIIntegrationTests.backend
    cleanup_node = test_backend.GUIIntegrationTests.cleanup_node
    deliver_marker_boundary = test_backend.GUIIntegrationTests.deliver_marker_boundary

    async def test_pending_and_running_edits_do_not_change_execution(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node required')
        entered, proceed = asyncio.Event(), asyncio.Event()
        original = self.controller.start_launched_experiment
        captured = []
        async def delayed(*args, **kwargs):
            captured.append(deepcopy(kwargs))
            if len(captured) == 1:
                entered.set()
                await proceed.wait()
            return await original(*args, **kwargs)
        applied = []
        configured = asyncio.Event()
        loop = asyncio.get_running_loop()
        native_open = self.camera.VideoCapture
        def open_camera(*args):
            capture = native_open(*args)
            native_set = capture.set
            def set_property(key, value):
                applied.append((key, value))
                if key == self.camera.CAP_PROP_FPS and value == 30:
                    loop.call_soon_threadsafe(configured.set)
                return native_set(key, value)
            capture.set = set_property
            return capture
        self.camera.VideoCapture = open_camera
        environment = {**os.environ, 'MICEBALL_BROWSER_ORIGIN': self.origin,
            'MICEBALL_BROWSER_CONFIGURATION': json.dumps({'errors': str(self.root / 'errors')})}
        with patch.object(self.controller, 'start_launched_experiment', side_effect=delayed):
            process = await asyncio.create_subprocess_exec(node,
                str(Path(__file__).with_name('parameter_execution.mjs')), env=environment,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            async def finish_process():
                proceed.set()
                if process.returncode is None:
                    process.kill()
                    await process.wait()
            self.addAsyncCleanup(finish_process)
            async with asyncio.timeout(90):
                arrival = asyncio.create_task(entered.wait())
                exited = asyncio.create_task(process.wait())
                done, _ = await asyncio.wait([arrival, exited], return_when=asyncio.FIRST_COMPLETED)
                if exited in done:
                    stdout, stderr = await process.communicate()
                    self.fail(stdout.decode())
                exited.cancel()
                line = (await process.stdout.readline()).decode().strip()
                if line != 'pending-edited':
                    proceed.set()
                    stdout, stderr = await process.communicate()
                    self.fail(line + stdout.decode())
                proceed.set()
                print('Captured pending configuration:', captured[0]['configuration'].to_dict(), flush=True)
                self.assertEqual(captured[0]['configuration'].device_configurations, {'node': {'device': {'fps': 30}}})
                line = (await process.stdout.readline()).decode().strip()
                self.assertEqual(line, 'active-edited')
                await configured.wait()
                self.assertIn((self.camera.CAP_PROP_FPS, 30), applied)
                self.assertNotIn((self.camera.CAP_PROP_FPS, 60), applied)
                self.assertNotIn((self.camera.CAP_PROP_FPS, 90), applied)
                stdout, stderr = await process.communicate()
                self.assertEqual(process.returncode, 0, stdout.decode())
        state = self.controller.read_controller_state(instance_id='test', control=None).details
        self.assertEqual([item['experiment_id'] for item in state['experiments']], ['baseline', 'baseline_repeat'])
        self.assertEqual([item['configuration']['device_configurations']['node']['device']['fps']
                          for item in state['experiments']], [30, 90])
        self.assertIn((self.camera.CAP_PROP_FPS, 90), applied)
        self.assertNotIn((self.camera.CAP_PROP_FPS, 45), applied, 'Configuring a future Step must not configure hardware')
        self.assertEqual(state['configuration']['protocol_plan']['initial_configurations']['one']['values'][json.dumps(['node', 'device', 'fps'], separators=(',', ':'))], 30)
        self.assertEqual(state['configuration']['protocol_plan']['initial_configurations']['two']['values'], {})
        manifests = self.node.local_storage_manager.manifests
        self.assertEqual(len(manifests), 2)
        import h5py
        for manifest in manifests:
            self.assertEqual(manifest.lifecycle_state, 'finalized')
            with h5py.File(manifest.local_storage_path, 'r') as recording:
                self.assertTrue(any(value.size > 0 for value in recording.values() if isinstance(value, h5py.Dataset)))
        print('PASS: pending request capture, actual camera configuration, immutable Session/Experiment history, current-value repetition and finalized HDF5 files')
