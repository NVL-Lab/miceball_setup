import {test} from 'node:test';
import assert from 'node:assert/strict';
globalThis.document = {documentElement: {dataset: {runtime: 'connected'}}};
const {createDemo} = await import('../src/miceball_gui/static/protocol-demo.mjs');
const {activeProtocolPlan, applyControllerSnapshot, applyApplicationProgression, executionSteps} =
  await import('../src/miceball_gui/static/session-context.mjs');

test('accepted procedure and repeated Experiment configurations reconstruct without the reusable catalogs', () => {
  const preparation = createDemo();
  preparation.protocols = [{id: 'protocol', name: 'ICC Protocol', steps: [
    {id: 'one', definitionId: 'reusable', name: 'Acquire', operation: 'acquisition', mandatory: true, required: [], optional: []},
    {id: 'two', definitionId: 'reusable', name: 'Acquire again', operation: 'acquisition', mandatory: false, required: [], optional: []}]}];
  preparation.protocolId = 'protocol'; preparation.included = ['one', 'two'];
  const plan = activeProtocolPlan(preparation);
  const snapshot = {status: {session_id: 'session', session_state: 'running', active_experiment_id: null,
    experiment_lifecycle_evidence: ['test2', 'test3'].map((id, i) => ({experiment_id: id, event_type: 'experiment_stop', sequence: i + 1}))},
    configuration: {protocol_reference: 'ICC Protocol', protocol_plan: plan, session_parameters: {}, selected_devices: [], expected_runtime_participants: []},
    experiments: [5, 8].map((duration_s, i) => ({experiment_id: `test${i + 2}`, details: {protocol_occurrence_id: 'one'},
      configuration: {duration_s, participating_devices: {}, device_configurations: {}, recording_budgets: {}, preservation_budget_bytes: 100}}))};
  preparation.protocols = []; // Deleted/edited catalogs are not reconstruction inputs.
  const refreshed = createDemo();
  applyControllerSnapshot(refreshed, snapshot);
  assert.deepEqual(executionSteps(refreshed).map(step => step.id), ['one', 'two']);
  const record = refreshed.activeSession.sessionDemo.protocol.steps.one;
  assert.deepEqual(record.attempts.map(attempt => attempt.id), ['test2', 'test3']);
  assert.deepEqual(record.experiment.attempts.map(attempt => attempt.durationSeconds), [5, 8]);
  assert.equal(record.status, 'completed');
  assert.equal(refreshed.submittedExperiment, undefined);
  applyApplicationProgression(refreshed, {session_id: 'session', decisions: [
    {occurrence_id: 'two', decision_id: 'skip', outcome: 'skipped', input: null}]});
  applyControllerSnapshot(refreshed, snapshot);
  assert.equal(refreshed.activeSession.sessionDemo.protocol.steps.two.status, 'skipped');
  const input = {reference: 'original/session/experiment/artifact', provenance: 'preserved scientific source'};
  applyApplicationProgression(refreshed, {session_id: 'session', decisions: [
    {occurrence_id: 'two', decision_id: 'recording', outcome: 'satisfied', input}]});
  assert.deepEqual(refreshed.activeSession.sessionDemo.protocol.steps.two.progressionDecision.input, input);
  applyApplicationProgression(refreshed, {session_id: 'session', decisions: []});
  assert.equal(refreshed.activeSession.sessionDemo.protocol.steps.two.status, 'not-started');
  assert.deepEqual(snapshot.configuration.protocol_plan, plan);
});

test('older Protocol Sessions retain execution records without invented Step associations', () => {
  const state = createDemo();
  applyControllerSnapshot(state, {status: {session_id: 'old', experiment_lifecycle_evidence: []},
    configuration: {protocol_reference: 'old', protocol_plan: {}, selected_devices: [], expected_runtime_participants: []},
    experiments: [{experiment_id: 'known'}]});
  assert.deepEqual(executionSteps(state), []);
  assert.ok(state.activeSession.sessionDemo['unavailable-protocol'].steps['framework-known']);
});
