import {test} from 'node:test';
import assert from 'node:assert/strict';
globalThis.document = {documentElement: {dataset: {runtime: 'connected'}}};
const {createDemo, selectProtocol, selectTemplate} = await import('../src/miceball_gui/static/protocol-demo.mjs');
const {applyControllerSnapshot, executionSteps} = await import('../src/miceball_gui/static/session-context.mjs');
const {prepareExperimentRepeat, updateExperiment, experimentView} = await import('../src/miceball_gui/static/experiment-demo.mjs');

test('fresh inclusion defaults preserve deliberate exclusions and template choices', () => {
  const state = createDemo();
  state.protocols = [{id: 'p', steps: [{id: 'required', mandatory: true}, {id: 'optional', mandatory: false}]}];
  selectProtocol(state, 'p');
  assert.deepEqual(state.included, ['required', 'optional']);
  state.included = ['required'];
  assert.deepEqual(state.included, ['required']);
  state.templates = [{id: 't', protocol: 'p', included: [], devices: [], configurations: {}}];
  selectTemplate(state, 't');
  assert.deepEqual(state.included, ['required']);
});

const snapshot = () => ({instance_id: 'owner', control: {controlling: true, generation: 1},
  status: {session_id: 'session', session_state: 'running', active_experiment_id: null, experiment_lifecycle_evidence: []},
  configuration: {protocol_reference: 'Protocol', selected_devices: [], expected_runtime_participants: [],
    protocol_plan: {protocol_id: 'p', included: ['one', 'skip', 'satisfied', 'completed', 'next'],
      steps: ['one', 'excluded', 'skip', 'satisfied', 'completed', 'next'].map(id => ({id, name: id,
        operation: 'acquisition', mandatory: false, required: [], optional: []}))}}, experiments: []});
function finished(value, event_type = 'experiment_stop') {
  value.experiments = [{experiment_id: 'run', details: {protocol_occurrence_id: 'one'}}];
  value.status.experiment_lifecycle_evidence = [{sequence: 1, experiment_id: 'run', event_type,
    details: {reason: 'configured_duration_expired'}}];
  return value;
}
test('new Session start selects its first included Step without resetting later inspection', () => {
  const state = createDemo(), initial = snapshot();
  initial.status.session_state = 'initialized';
  applyControllerSnapshot(state, initial);
  const progress = state.activeSession.sessionDemo.p;
  assert.equal(progress.selectedId, 'one');
  progress.selectedId = 'next';
  const running = structuredClone(initial);
  running.status.session_state = 'running';
  applyControllerSnapshot(state, running);
  assert.equal(progress.selectedId, 'one');
  progress.selectedId = 'next';
  applyControllerSnapshot(state, running);
  assert.equal(progress.selectedId, 'next');
});
test('only a new successful autonomous completion navigates to the next included unfinished Step', () => {
  const state = createDemo(), initial = snapshot();
  applyControllerSnapshot(state, initial);
  const progress = state.activeSession.sessionDemo.p;
  progress.selectedId = 'one';
  for (const [id, status] of Object.entries({skip: 'skipped', satisfied: 'satisfied', completed: 'completed'})) progress.steps[id] = {status};
  applyControllerSnapshot(state, finished(structuredClone(initial)), {advance: true});
  assert.equal(progress.selectedId, 'next');
  progress.selectedId = 'one';
  applyControllerSnapshot(state, state.controllerSnapshot, {advance: true});
  assert.equal(progress.selectedId, 'one', 'historical completion is not replayed');
  assert.deepEqual(executionSteps(state).map(step => step.id), initial.configuration.protocol_plan.steps.map(step => step.id));
});
for (const scenario of ['failure', 'failure after stop', 'attachment', 'takeover', 'none remaining']) test(`completion navigation preserves ${scenario}`, () => {
  const state = createDemo(), initial = snapshot();
  applyControllerSnapshot(state, initial);
  const progress = state.activeSession.sessionDemo.p;
  progress.selectedId = 'one';
  if (scenario === 'none remaining') for (const id of ['skip', 'satisfied', 'completed', 'next']) progress.steps[id] = {status: 'satisfied'};
  const next = finished(structuredClone(initial), scenario === 'failure' ? 'experiment_fail' : 'experiment_stop');
  if (scenario === 'failure after stop') next.status.experiment_lifecycle_evidence.push({
    sequence: 2, experiment_id: 'run', event_type: 'experiment_fail'});
  if (scenario === 'takeover') next.control.generation++;
  applyControllerSnapshot(state, next, {advance: scenario !== 'attachment'});
  assert.equal(progress.selectedId, 'one');
});
test('repeat suggestions use original names and avoid Session collisions without editing accepted snapshots', () => {
  const state = createDemo();
  state.controllerSnapshot = {experiments: ['tes1', 'tes1_repeat', 'tes1_repeat_2'].map(experiment_id => ({experiment_id}))};
  const accepted = {experimentId: 'tes1', durationSeconds: 5, participants: [], values: {exact: null}};
  const record = {status: 'completed', attempts: [{id: 'tes1', configuration: structuredClone(accepted)}]};
  const step = {id: 'one', operation: 'acquisition'};
  updateExperiment(state, step, record, {...accepted, durationSeconds: 9});
  prepareExperimentRepeat(state, step, record);
  assert.equal(experimentView(state, step, record).configuration.experimentId, 'tes1_repeat_3');
  assert.equal(experimentView(state, step, record).configuration.durationSeconds, 9);
  assert.deepEqual(record.attempts[0].configuration, accepted);
  state.controllerSnapshot.experiments.push({experiment_id: 'tes1_repeat_3'});
  prepareExperimentRepeat(state, step, record);
  assert.equal(experimentView(state, step, record).configuration.experimentId, 'tes1_repeat_4');
});
