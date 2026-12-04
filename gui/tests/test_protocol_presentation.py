"""Rendered presentation over existing Protocol projections, without framework commands."""
import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from gui.tests import test_catalog
from miceball_gui.protocol_progression import protocol_progression


class ProtocolPresentationTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = test_catalog.CatalogHttpTests.asyncSetUp

    async def test_parameter_sections_statuses_and_completion_reconstruct_in_both_themes(self):
        node = shutil.which('node')
        module = os.environ.get('LAB_SYNC_PLAYWRIGHT_MODULE', 'playwright')
        if not node or subprocess.run([node, '-e', 'require(process.argv[1])', module], capture_output=True).returncode:
            self.skipTest('Node and Playwright required')
        declaration = dict(device_id='camera', device_type='camera', enabled=True, required=True,
                           declared_capabilities=['camera_frames'], scientific_products=[])
        parameters = dict(durationSeconds=5, participants=['["node","camera"]'], values={},
                          experimentId='exact-"quoted"-λ%', recordingBudgets={'node': 1000000},
                          preservationBudget=1000000, outputs=[])
        steps = [dict(id=key, name=key.title(), operation='acquisition', mandatory=key not in ('skip', 'excluded'),
                      required=['camera_frames'], optional=[])
                 for key in ('one', 'recording', 'skip', 'last', 'excluded')]
        snapshot = dict(controller_id='controller', instance_id='owner', browser_control_required=True,
            control=dict(controlling=True, generation=1), configured_nodes=['node'], configured_services=[], pending_operations=[],
            status=dict(session_id='presentation', session_state='running', active_experiment_id=None,
                        experiment_lifecycle_evidence=[]),
            configuration=dict(protocol_reference='Procedure', protocol_plan=dict(protocol_id='procedure',
                steps=steps, included=['one', 'recording', 'skip', 'last'], initial_configurations={step['id']: deepcopy(parameters) for step in steps}), selected_devices=[declaration],
                expected_runtime_participants=[dict(component_type='acquisition_node', component_id='node')],
                session_parameters=dict(name='Presentation', experimenter='Scientist', project='Project', animal='Animal')),
            experiments=[])
        recording = dict(reference=dict(node_id='node', path='/scientific/' + 'long-directory/' * 12 + 'recording.h5'),
                         provenance=dict(name='recording.h5', kind='node_local_file'))
        first = ['execution', 'first', 2]
        record_token, skip_token = ['decision', 'recording'], ['decision', 'skip']
        decisions = [dict(occurrence_id='recording', decision_id='recording', outcome='satisfied', input=recording,
            applicability=dict(boundary=2, predecessors={'one': first}, fulfillment=record_token)),
            dict(occurrence_id='skip', decision_id='skip', outcome='skipped', input=None,
            applicability=dict(boundary=2, predecessors={'one': first, 'recording': record_token}, fulfillment=skip_token))]
        for identity, occurrence, sequence, basis in [('first', 'one', 2, {}), ('last', 'last', 4,
                {'one': first, 'recording': record_token, 'skip': skip_token})]:
            snapshot['experiments'].append(dict(experiment_id=identity,
                details=dict(protocol_occurrence_id=occurrence, progression_basis=basis), scientific_outputs=[],
                configuration=dict(duration_s=5, participating_devices={'node': ['camera']},
                    device_configurations={}, recording_budgets={'node': 1000000}, preservation_budget_bytes=1000000)))
            snapshot['status']['experiment_lifecycle_evidence'].append(dict(experiment_id=identity,
                event_type='experiment_stop', sequence=sequence, session_time_s=276.43800000008196))
        variants = {'complete': (deepcopy(snapshot), deepcopy(decisions))}
        review = deepcopy(snapshot)
        review['experiments'].append({**deepcopy(snapshot['experiments'][0]), 'experiment_id': 'repeat'})
        review['status']['experiment_lifecycle_evidence'].append(dict(experiment_id='repeat',
            event_type='experiment_stop', sequence=6, session_time_s=280.123456789))
        variants['review'] = (review, deepcopy(decisions))
        variants['unfinished'] = (deepcopy(snapshot), [*deepcopy(decisions), dict(occurrence_id='one',
            decision_id='clear', outcome=None, input=None, applicability=dict(boundary=4, predecessors={},
                fulfillment=['decision', 'clear']))])
        fixtures = {key: dict(snapshot=value, readback=dict(session_id='presentation', decisions=current,
            steps=protocol_progression(value, current))) for key, (value, current) in variants.items()}
        fixture_path = self.path.with_name('protocol-presentation.json')
        fixture_path.write_text(json.dumps(dict(variants=fixtures, inventory=dict(devices=[declaration],
            session_parameter_definitions={}), parameters=parameters)), encoding='utf-8')
        result = await asyncio.to_thread(subprocess.run, [node, str(Path(__file__).with_suffix('.mjs'))],
            env={**os.environ, 'MICEBALL_PRESENTATION_ORIGIN': self.origin,
                 'MICEBALL_PRESENTATION_FIXTURE': str(fixture_path)}, capture_output=True,
            text=True, encoding='utf-8', timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        print(result.stdout)
