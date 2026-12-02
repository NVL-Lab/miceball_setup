"""Focused connected-dialog navigation/rendering; native owner coverage is in test_backend."""
import asyncio
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from gui.tests import test_catalog


class ScientificInputPickerTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = test_catalog.CatalogHttpTests.asyncSetUp

    async def test_explicit_locations_access_recovery_and_stale_dialog(self):
        catalog = test_catalog.CatalogStore(self.path)
        catalog.put('experimenters', {'id': 'scientist', 'name': 'Scientist'},
                    actor='scientist', expected_revision=catalog.read()['revision'])
        catalog.put('projects', {'id': 'project', 'name': 'Project', 'primary_experimenter': 'scientist'},
                    actor='scientist', expected_revision=catalog.read()['revision'])
        node = shutil.which('node')
        module = os.environ.get('LAB_SYNC_PLAYWRIGHT_MODULE', 'playwright')
        if not node or subprocess.run([node, '-e', 'require(process.argv[1])', module], capture_output=True).returncode:
            self.skipTest('Node and Playwright required')
        result = await asyncio.to_thread(subprocess.run, [node, str(Path(__file__).with_suffix('.mjs'))],
            env={**os.environ, 'MICEBALL_PICKER_ORIGIN': self.origin}, capture_output=True,
            text=True, encoding='utf-8', timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        print(result.stdout)
