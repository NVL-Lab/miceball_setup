"""Application decisions survive reconnect without becoming Experiment executions."""
from copy import deepcopy
import asyncio
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lab_sync_acquisition import InMemoryIngestor, RuntimeParticipant, ExperimentConfiguration, ScientificOutputSelection
from tests import test_communication_payloads as fixtures


class ProgressionRecoveryTests(unittest.TestCase):
    def test_application_applicability_and_retry_proofs_survive_owner_restart(self):
        import hashlib
        import json
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'session.jsonl'
            def owner():
                return InMemoryIngestor(session_id='session', recovery_journal_path=path)
            raw = dict(occurrence_id='step', decision_id='one', outcome='skipped', input=None)
            digest = hashlib.sha256(json.dumps(raw, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
            accepted = {**raw, 'applicability': {'boundary': 1, 'predecessors': {},
                'fulfillment': ['decision', 'one'], 'submission_fingerprint': digest}}
            intake = owner()
            intake.submit_application_progression('session', accepted, 'controller')
            clear = {**raw, 'decision_id': 'clear', 'outcome': None,
                     'applicability': {'boundary': 2, 'predecessors': {}, 'fulfillment': ['decision', 'clear']}}
            intake.submit_application_progression('session', clear, 'controller')
            intake = owner()
            before = path.read_bytes()
            self.assertTrue(intake.read_application_progression('session', decision=raw,
                requester_id='controller')['previously_accepted'])
            self.assertFalse(intake.submit_application_progression('session', raw, 'controller')['applicable'])
            self.assertEqual(intake.read_application_progression('session')['decisions'], [clear])
            with self.assertRaisesRegex(ValueError, 'conflicts'):
                intake.read_application_progression('session', decision={**raw, 'outcome': None}, requester_id='controller')
            self.assertEqual(path.read_bytes(), before)

    def test_confirmed_applicability_retries_do_not_restore_superseded_fulfillment(self):
        import hashlib
        import json
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'session.jsonl'
            raw = dict(occurrence_id='step', decision_id='confirm', outcome='confirmed', input=None)
            digest = hashlib.sha256(json.dumps(raw, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            confirmed = {**raw, 'outcome': 'completed', 'applicability': {
                'boundary': 5, 'predecessors': {}, 'fulfillment': ['execution', 'actual', 3],
                'submission_fingerprint': digest}}
            intake = InMemoryIngestor(session_id='session', recovery_journal_path=path)
            intake.submit_application_progression('session', confirmed, 'controller')
            intake.submit_application_progression('session', {**raw, 'decision_id': 'clear', 'outcome': None}, 'controller')
            intake = InMemoryIngestor(session_id='session', recovery_journal_path=path)
            before = path.read_bytes()
            self.assertFalse(intake.submit_application_progression('session', raw, 'controller')['applicable'])
            self.assertEqual(intake.read_application_progression('session')['decisions'], [])
            with self.assertRaises(ValueError):
                intake.submit_application_progression('session', {**raw, 'decision_id': 'new-unprepared'}, 'controller')
            self.assertEqual(path.read_bytes(), before)

    def test_replacement_clearing_and_stale_retry_survive_restart(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'session.jsonl'
            def owner():
                return InMemoryIngestor(session_id='session', recovery_journal_path=path)
            intake = owner()
            first = dict(occurrence_id='step', decision_id='one', outcome='skipped', input=None)
            intake.submit_application_progression('session', first, 'controller')
            before = path.read_bytes()
            self.assertTrue(intake.submit_application_progression('session', first, 'controller')['accepted'])
            self.assertEqual(path.read_bytes(), before)
            with self.assertRaisesRegex(ValueError, 'conflicts'):
                intake.submit_application_progression('session', {**first, 'outcome': None}, 'controller')
            second = {**first, 'decision_id': 'two', 'outcome': 'satisfied',
                      'input': {'reference': 'session/experiment/manifest', 'provenance': 'preserved source'}}
            intake.submit_application_progression('session', second, 'controller')
            intake = owner()
            self.assertEqual(intake.read_application_progression('session')['decisions'], [second])
            self.assertFalse(intake.submit_application_progression('session', first, 'controller')['applicable'])
            intake.submit_application_progression('session', {**first, 'decision_id': 'clear', 'outcome': None}, 'controller')
            intake = owner()
            self.assertFalse(intake.submit_application_progression('session', second, 'controller')['applicable'])
            self.assertEqual(intake.read_application_progression('session')['decisions'], [])

    def test_durability_failure_never_confirms_or_exposes_decision(self):
        with tempfile.TemporaryDirectory() as root:
            intake = InMemoryIngestor(session_id='session', recovery_journal_path=Path(root) / 'session.jsonl')
            with patch('lab_sync_acquisition.ingestor.os.fsync', side_effect=OSError('disk failure')):
                with self.assertRaises(OSError):
                    intake.submit_application_progression('session', dict(
                        occurrence_id='step', decision_id='one', outcome='skipped', input=None), 'controller')
            with self.assertRaises(RuntimeError):
                intake.read_application_progression('session')

    def test_finalization_fence_survives_restart_and_rejects_late_changes(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'session.jsonl'
            intake = InMemoryIngestor(session_id='session', recovery_journal_path=path)
            decision = dict(occurrence_id='step', decision_id='one', outcome='skipped', input=None)
            intake.submit_application_progression('session', decision, 'controller')
            intake.freeze_application_progression('session')
            intake = InMemoryIngestor(session_id='session', recovery_journal_path=path)
            self.assertEqual(intake.read_application_progression('session')['decisions'], [decision])
            before = path.read_bytes()
            with self.assertRaises(RuntimeError):
                intake.submit_application_progression('session', {**decision, 'decision_id': 'late'}, 'controller')
            self.assertEqual(path.read_bytes(), before)


class ProgressionLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        setup = fixtures.CommunicationPayloadTests()
        setup.real_transport = True
        setup.addCleanup = self.addCleanup
        setup.addAsyncCleanup = self.addAsyncCleanup
        await setup.asyncSetUp()
        self.f = setup.workflow

    async def test_submission_confirmation_and_termination_cannot_omit_accepted_decision(self):
        f = self.f
        arrived, release = asyncio.Event(), asyncio.Event()
        publish = f.intake._boundary.publish_command_result
        async def delayed(result, operation):
            if operation == 'submit_application_progression' and result.success:
                arrived.set()
                await release.wait()
            await publish(result, operation)
        decision = dict(occurrence_id='step', decision_id='race', outcome='skipped', input=None)
        with patch.object(f.intake._boundary, 'publish_command_result', side_effect=delayed):
            task = asyncio.create_task(f.controller.submit_application_progression(decision))
            try:
                await asyncio.wait_for(arrived.wait(), 2)
                stopped = await f.controller.normal_stop_session(communication=f.communication,
                    storage_participant=RuntimeParticipant('storage_manager', 'storage'), result_window_s=2)
                self.assertFalse(stopped.succeeded)
                self.assertEqual(f.controller.get_status()['session_state'], 'running')
            finally:
                release.set()
                await task
        stopped = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=RuntimeParticipant('storage_manager', 'storage'), result_window_s=2)
        self.assertTrue(stopped.succeeded, stopped.error)
        self.assertEqual(f.ingestor.read_session_closeout(f.sid)['session_record']['application_progression'], [decision])

    async def test_live_decisions_are_preserved_by_normal_stop_and_release(self):
        f = self.f
        decision = dict(occurrence_id='step', decision_id='one', outcome='satisfied',
                        input={'reference': 'source/experiment/artifact', 'provenance': 'original acquisition'})
        reply = await f.controller.submit_application_progression(decision, expected_session_id=f.sid)
        self.assertTrue(reply.succeeded)
        live = await f.controller.read_application_progression(expected_session_id=f.sid)
        self.assertEqual(live.details['decisions'], [decision])
        executed = await f.controller.start_launched_experiment('consuming',
            configuration=ExperimentConfiguration(60, {'node': 1000000}, 1000000,
                participating_devices={'node': ['camera']}),
            scientific_outputs=(ScientificOutputSelection('camera', 'node', 'frames'),),
            details={'protocol_occurrence_id': 'step', 'scientific_input': deepcopy(decision['input'])},
            storage_participant=RuntimeParticipant('storage_manager', 'storage'))
        self.assertTrue(executed.succeeded, executed.error)
        with self.assertRaisesRegex(RuntimeError, 'between operations'):
            await f.controller.submit_application_progression({**decision, 'decision_id': 'during'})
        ended = await f.controller.stop_launched_experiment('consuming')
        self.assertTrue(ended.succeeded, ended.error)
        replacement = {**decision, 'decision_id': 'replacement', 'outcome': 'skipped', 'input': None}
        self.assertTrue((await f.controller.submit_application_progression(replacement)).succeeded)
        stopped = await f.controller.normal_stop_session(communication=f.communication,
            storage_participant=RuntimeParticipant('storage_manager', 'storage'), result_window_s=2)
        self.assertTrue(stopped.succeeded, stopped.error)
        archive = f.ingestor.read_session_closeout(f.sid)
        self.assertEqual(archive['session_record']['application_progression'], [replacement])
        self.assertEqual(archive['session_record']['experiment_descriptors'][0]['details']['scientific_input'], decision['input'])
        with self.assertRaises(RuntimeError):
            await f.controller.submit_application_progression({**decision, 'decision_id': 'late'})
        self.assertTrue((await f.controller.release_session(communication=f.communication, result_window_s=2)).succeeded)
        self.assertEqual(f.ingestor.read_session_closeout(f.sid)['session_record']['application_progression'], [replacement])
