import {test} from 'node:test';
import assert from 'node:assert/strict';
globalThis.document = {documentElement: {dataset: {runtime: 'connected'}}};
const {createDemo, devices} = await import('../src/miceball_gui/static/protocol-demo.mjs');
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
  refreshed.protocols = [{id: 'protocol', name: 'Changed reusable catalog', steps: []}];
  applyControllerSnapshot(refreshed, snapshot);
  assert.deepEqual(executionSteps(refreshed).map(step => step.id), ['one', 'two']);
  assert.deepEqual(record.attempts.map(attempt => attempt.id), ['test2', 'test3']);
  assert.deepEqual(record.attempts.map(attempt => attempt.configuration.durationSeconds), [5, 8]);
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

test('installed inventory resolves only exact accepted Session declarations on reserved nodes', () => {
  const accepted = {device_id: 'camera', enabled: true, declared_capabilities: ['camera_frames'],
    scientific_products: [{data_product_id: 'frames'}]};
  const extra = {...accepted, device_id: 'extra'};
  const row = (nodeId, declaration) => ({id: JSON.stringify([nodeId, declaration.device_id]), nodeId,
    deviceId: declaration.device_id, declaration: structuredClone(declaration)});
  const snapshot = {status: {session_id: 'membership'}, configuration: {
    protocol_reference: null, selected_devices: [accepted], expected_runtime_participants: [
      {component_type: 'acquisition_node', component_id: 'accepted-node'}]}, experiments: []};
  try {
    devices.push(row('accepted-node', accepted), row('accepted-node', extra), row('other-node', accepted));
    const state = createDemo();
    applyControllerSnapshot(state, snapshot);
    assert.deepEqual(state.activeSession.selectedDevices, [JSON.stringify(['accepted-node', 'camera'])]);
    devices[0].declaration.declared_capabilities = ['different_installation'];
    applyControllerSnapshot(state, snapshot);
    assert.deepEqual(state.activeSession.selectedDevices, []);
    assert.deepEqual(snapshot.configuration.selected_devices, [accepted]);
  } finally {devices.splice(0);}
});

test('older Protocol Sessions retain execution records without invented Step associations', () => {
  const state = createDemo();
  applyControllerSnapshot(state, {status: {session_id: 'old', experiment_lifecycle_evidence: []},
    configuration: {protocol_reference: 'old', protocol_plan: {}, selected_devices: [], expected_runtime_participants: []},
    experiments: [{experiment_id: 'known'}]});
  assert.deepEqual(executionSteps(state), []);
  assert.ok(state.activeSession.sessionDemo['unavailable-protocol'].steps['framework-known']);
});
