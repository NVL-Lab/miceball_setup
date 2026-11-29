"""Preparation and autonomous lifecycle feedback through real connected owners."""
import asyncio
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from gui.tests import test_session_preparation as fixtures


class ConnectedFunctionalCorrectionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.SessionPreparationTests.asyncSetUp
    backend = fixtures.SessionPreparationTests.backend
    cleanup_node = fixtures.SessionPreparationTests.cleanup_node
    deliver_marker_boundary = fixtures.SessionPreparationTests.deliver_marker_boundary

    async def check_workflow(self, protocol):
        from miceball_gui.catalog_store import CatalogStore
        store = CatalogStore(self.root / 'gui-catalog.sqlite3')
        records = [
            ('experimenters', {'id': 'scientist', 'name': 'Scientist'}),
            ('projects', {'id': 'project', 'name': 'Study', 'primary_experimenter': 'scientist'}),
            ('animals', {'id': 'mouse', 'projectId': 'project', 'animal_id': 'Mouse', 'animal_name': '',
                'species': 'Mouse', 'sex': 'Unknown / not recorded', 'strain': 'Test', 'date_of_birth': '2026-01-01', 'notes': ''}),
        ]
        if protocol:
            records.append(('protocols', {'id': 'procedure', 'projectId': 'project', 'owner': 'scientist',
                'name': 'Procedure', 'description': '', 'protected': False, 'steps': [
                    {'id': 'one', 'name': 'Acquire', 'operation': 'acquisition', 'description': '',
                     'mandatory': True, 'required': [], 'optional': [], 'configuration': ''}]}))
        for collection, record in records:
            store.put(collection, record, actor='scientist', expected_revision=store.read()['revision'])
        node = shutil.which('node')
        module = os.environ.get('LAB_SYNC_PLAYWRIGHT_MODULE', 'playwright')
        if not node or subprocess.run([node, '-e', 'require(process.argv[1])', module], capture_output=True).returncode:
            self.skipTest('Node and Playwright required')
        result = await asyncio.to_thread(subprocess.run, [node, str(Path(__file__).with_suffix('.mjs'))],
            env={**os.environ, 'MICEBALL_PREPARATION_ORIGIN': self.origin,
                 'MICEBALL_PREPARATION_PROTOCOL': '1' if protocol else '',
                 'MICEBALL_PREPARATION_ERRORS': str(self.root / 'errors')},
            capture_output=True, text=True, encoding='utf-8', timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        print(result.stdout)
        self.assertIsNone(self.controller.get_status()['session_id'])

    async def test_free_mode_preparation_completion_and_next_experiment(self):
        await self.check_workflow(False)

    async def test_protocol_mode_preparation_completion_and_next_experiment(self):
        await self.check_workflow(True)
