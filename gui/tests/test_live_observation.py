"""Live passive browsers observe real owner transitions without control or polling."""
import asyncio
import os
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

from gui.tests import test_backend as fixtures


@unittest.skipUnless(fixtures.NATS_SERVER, 'optional local nats-server unavailable')
class LiveObservationTests(unittest.IsolatedAsyncioTestCase):
    backend = fixtures.GUIIntegrationTests.backend
    cleanup_node = fixtures.GUIIntegrationTests.cleanup_node
    deliver_marker_boundary = fixtures.GUIIntegrationTests.deliver_marker_boundary

    async def asyncSetUp(self):
        async with asyncio.timeout(45):
            await fixtures.GUIIntegrationTests.asyncSetUp(self)

    async def test_observers_follow_lifecycle_without_control_or_idle_requests(self):
        from miceball_gui.catalog_store import CatalogStore
        store = CatalogStore(self.root / 'gui-catalog.sqlite3')
        for collection, record in (
                ('experimenters', {'id': 'scientist', 'name': 'Scientist'}),
                ('projects', {'id': 'project', 'name': 'Study', 'primary_experimenter': 'scientist'}),
                ('animals', {'id': 'animal', 'projectId': 'project', 'animal_id': 'Animal'})):
            store.put(collection, record, actor='scientist', expected_revision=store.read()['revision'])
        node = shutil.which('node')
        if not node:
            self.skipTest('Node and Playwright required')
        process = await asyncio.create_subprocess_exec(node, str(Path(__file__).with_suffix('.mjs')),
            env={**os.environ, 'MICEBALL_OBSERVATION_ORIGIN': self.origin},
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)

        async def dispose():
            if process.returncode is None:
                process.terminate()
            await process.wait()
        self.addAsyncCleanup(dispose)

        async def drive():
            idle = None
            while line := await process.stdout.readline():
                text = line.decode().strip()
                if text in {'IDLE BEGIN', 'IDLE END'}:
                    js = self.communication._boundary._require_jetstream()
                    observed = {name: (await js.stream_info(name)).state.last_seq
                                for name in ('LAB_COMMANDS', 'LAB_COMMAND_RESULTS', 'LAB_EVIDENCE')}
                    observed['timing_evidence'] = len(self.clock.session_timing_evidence(
                        self.controller.get_status()['session_id'], 'sync'))
                    if text == 'IDLE BEGIN':
                        idle = observed
                    else:
                        self.assertEqual(observed, idle, 'Monitoring/readiness must not publish durable messages or create timing observations')
                        print('PASS: idle durable stream sequences and timing evidence unchanged:', observed, flush=True)
                    process.stdin.write(b'idle measured\n')
                    await process.stdin.drain()
                elif text == 'INJECT SCIENTIFIC FAILURE':
                    with patch.object(self.adapter, 'collect_products', side_effect=OSError('Controlled scientific failure')):
                        async with asyncio.timeout(15):
                            while self.controller.get_status()['active_experiment_id'] is not None:
                                await asyncio.sleep(.01)
                            while not await self.communication.confirm_session_health_processing(
                                    self.controller.get_status()['session_id'], self.controller):
                                await asyncio.sleep(.01)
                    process.stdin.write(b'failure accepted\n')
                    await process.stdin.drain()
                else:
                    print(text, flush=True)
            return await process.wait()

        # Drain stderr concurrently so diagnostic output cannot block the child.
        errors = asyncio.create_task(process.stderr.read())
        try:
            async with asyncio.timeout(180):
                status = await drive()
            self.assertEqual(status, 0, (await errors).decode())
        finally:
            await dispose()
            await errors
        self.assertIsNone(self.controller.get_status()['session_id'])

