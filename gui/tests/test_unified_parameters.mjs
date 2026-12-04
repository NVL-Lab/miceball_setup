import test from 'node:test';
import assert from 'node:assert/strict';
import {createDemo, clone, preparedProtocol, selectProtocol, devices} from '../src/miceball_gui/static/protocol-demo.mjs';
import {updateExperiment, parameterEntries} from '../src/miceball_gui/static/experiment-demo.mjs';
import {launchSessionDemo} from '../src/miceball_gui/static/session-context.mjs';
import {selectedStepContext, actOnSessionStep, requestExperimentStop, finishExperimentStop, prepareFreeOperation} from '../src/miceball_gui/static/session-demo.mjs';
import {copyStepToEdit} from '../src/miceball_gui/static/protocol-demo.mjs';
import {deviceParameterFields, parameterIssue, configuredParameterValue} from '../src/miceball_gui/static/parameter-constraints.mjs';
import {experimentView, experimentIssues, deviceExamples, prepareExperimentRepeat, loadExperimentTemplate} from '../src/miceball_gui/static/experiment-demo.mjs';

test('template parameters and outputs survive participation changes and repeat preparation without changing executed records', t => {
  const state = createDemo(); state.connected = true;
  const [camera, other] = devices;
  for (const device of [camera, other]) {
    const previous = {nodeId: device.nodeId, deviceId: device.deviceId};
    device.nodeId = 'node'; device.deviceId = device.id;
    t.after(() => { Object.assign(device, previous); });
  }
  state.selectedDevices = [camera.id, other.id];
  const step = {...state.protocols[0].steps[2], parameters: undefined};
  const record = {status: 'ready'};
  const output = device => ({source_node_id: device.nodeId, source_device_id: device.deviceId, data_product_id: 'frames'});
  const firstField = deviceExamples[camera.id].fields[0].id, otherField = deviceExamples[other.id].fields[0].id;
  state.experimentTemplates = [{id: 'independent', operation: step.operation, owner: 'scientist',
    configuration: {durationSeconds: 2, participants: [], values: {[firstField]: 10, [otherField]: 20},
      experimentId: 'original', outputs: [output(camera), output(other)], recordingBudgets: {}, preservationBudget: null}}];
  loadExperimentTemplate(state, step, record, 'independent', 'scientist', true);
  const working = experimentView(state, step, record).configuration;
  assert.deepEqual(working.participants, []);
  working.participants = [camera.id];
  working.participants = [];
  assert.equal(working.values[otherField], 20);
  assert.equal(working.outputs.length, 2);
  const accepted = {...structuredClone(working), participants: [camera.id], values: {[firstField]: 10}, outputs: [output(camera)]};
  const original = structuredClone(accepted);
  record.status = 'completed'; record.attempts = [{configuration: accepted}];
  prepareExperimentRepeat(state, step, record);
  const next = experimentView(state, step, record).configuration;
  assert.equal(next.values[otherField], 20);
  assert.deepEqual(next.outputs, [output(camera), output(other)]);
  assert.deepEqual(next.participants, []);
  assert.deepEqual(accepted, original);
});

test('retained administrative overrides remain readable but cannot authorize future execution', () => {
  const device = devices[0], previous = deviceExamples[device.id];
  const fields = deviceParameterFields('node', 'technical', {
    service_interval: {type: 'integer', minimum: 1, adjustment_scope: 'administrator'},
    rate: {type: 'number', minimum: 1},
  });
  assert.equal(fields[0].adjustmentScope, 'administrator');
  assert.equal(fields[1].adjustmentScope, 'experimenter');
  try {
    deviceExamples[device.id] = {acquisition: true, fields};
    const state = createDemo(); state.connected = true; state.selectedDevices = [device.id];
    const configuration = {durationSeconds: 2, participants: [device.id], experimentId: 'future',
      preservationBudget: 1000, recordingBudgets: {[device.nodeId]: 1000}, values: {[fields[0].id]: 5}};
    const retained = structuredClone(configuration);
    assert.ok(experimentIssues(state, {required: []}, configuration).some(issue => issue.includes('administrator-only')));
    assert.deepEqual(configuration, retained);
    delete configuration.values[fields[0].id];
    assert.equal(experimentIssues(state, {required: []}, configuration).some(issue => issue.includes('administrator-only')), false);
  } finally { deviceExamples[device.id] = previous; }
});

test('configured readback distinguishes scope, null, absent, invalid and unavailable without mutating overrides', () => {
  const device = {nodeId: 'node', deviceId: 'camera', available: true};
  const field = deviceParameterFields('node', 'camera', {fps: {type: 'number', nullable: true, exclusive_minimum: 0}})[0];
  const state = {inventory: {node: {configured_parameters: {scope: 'installation', session_id: null,
    values: {camera: {fps: null}}}}}};
  const before = structuredClone(state);
  assert.deepEqual(configuredParameterValue(state, device, field), {available: true, value: null});
  assert.deepEqual(configuredParameterValue(state, device, field, 'session'), {available: false});
  assert.deepEqual(state, before);
  state.inventory.node.configured_parameters = {scope: 'session', session_id: 'session', values: {camera: {fps: 30}}};
  assert.deepEqual(configuredParameterValue(state, device, field, 'session'), {available: true, value: 30});
  assert.deepEqual(configuredParameterValue(state, device, field, 'other'), {available: false});
  assert.deepEqual(configuredParameterValue(state, {...device, available: false}, field, 'session'), {available: false});
  state.inventory.node.configured_parameters.values.camera = {};
  assert.deepEqual(configuredParameterValue(state, device, field, 'session'),
    {available: false, reason: 'Not specified in confirmed configuration; no explicit override'});
  for (const values of [{fps: -1}, {fps: true}, {fps: Infinity}]) {
    state.inventory.node.configured_parameters.values.camera = values;
    assert.deepEqual(configuredParameterValue(state, device, field, 'session'), {available: false});
  }
  delete state.inventory.node.configured_parameters;
  assert.deepEqual(configuredParameterValue(state, device, field), {available: false});
  state.inventory.node.configured_parameters = {scope: 'installation', session_id: null, values: {}};
  assert.deepEqual(configuredParameterValue(state, {...device, deviceId: '__proto__'},
    {...field, name: '__proto__'}), {available: false});
});

test('Parameters values are shared across Setup and Session while attempts stay independent', () => {
  const state = createDemo(), step = state.protocols[0].steps[2];
  const configuration = experimentView(state, step, {}).configuration;
  updateExperiment(state, step, {}, {durationSeconds: 321});
  launchSessionDemo(state, {name: 'Fixed'});
  actOnSessionStep(state, step.id, 'run');
  updateExperiment(state, step, {}, {durationSeconds: 999});
  assert.equal(experimentView(state, step, {}).configuration, configuration);
  assert.equal(state.activeSession.experimentMonitor.configuration.durationSeconds, 321);
  requestExperimentStop(state); finishExperimentStop(state);
  assert.equal(configuration.durationSeconds, 999);
  assert.equal(state.activeSession.sessionDemo.cabmi.steps[step.id].attempts[0].configuration.durationSeconds, 321);
  assert.equal(state.protocols[0].steps[2].parameters, undefined);
});

test('adapter constraints retain typed choices, defaults, null and inclusive/exclusive boundaries', () => {
  const [choice, number, flag, text] = deviceParameterFields('node', 'camera', {
    mode: {type: 'integer', allowed_values: [0, 2]},
    fps: {type: 'number', minimum: 0, exclusive_minimum: 0, maximum: 3, nullable: true},
    flag: {type: 'boolean'}, text: {type: 'string'},
  });
  assert.deepEqual(choice.allowedValues, [0, 2]);
  assert.equal(parameterIssue(choice, 0), '');
  assert.ok(parameterIssue(choice, '0'));
  assert.ok(parameterIssue(choice, 1));
  assert.equal(parameterIssue(number, null), '');
  assert.ok(parameterIssue(number, 0));
  assert.equal(parameterIssue(number, 3), '');
  assert.ok(parameterIssue(number, 3.1));
  assert.equal(parameterIssue(flag, false), '');
  assert.ok(parameterIssue(flag, 0));
  assert.equal(parameterIssue(text, '\r\n\0\ud800"\\'), '');
  assert.equal('value' in number, false, 'Unavailable resolved defaults are never manufactured');
  const described = deviceParameterFields('node', 'camera', {
    fps: {type: 'number', nullable: true, null_description: 'Do not request a value from the device'},
    other: {type: 'number', nullable: true, null_description: {unexpected: 'metadata'}},
  });
  assert.equal(described[0].nullDescription, 'Do not request a value from the device');
  assert.equal(described[1].nullDescription, 'Use the adapter-defined empty value');
  assert.throws(() => deviceParameterFields('node', 'device', {unknown: {type: 'unsupported'}}), /Unsupported/);
});

test('Free Mode preparation keeps one editable configuration across launch and operation selection', () => {
  const state = createDemo(); selectProtocol(state, null);
  state.setupOperation = {id: 'free', operation: 'baseline', name: 'Baseline', required: ['imaging_camera'], optional: []};
  updateExperiment(state, state.setupOperation, {}, {durationSeconds: 17});
  const configuration = experimentView(state, state.setupOperation, {}).configuration;
  launchSessionDemo(state, {name: 'Free'});
  updateExperiment(state, state.setupOperation, {}, {durationSeconds: 99});
  const occurrence = prepareFreeOperation(state, 'baseline');
  assert.equal(experimentView(state, occurrence, {}).configuration, configuration);
  assert.equal(configuration.durationSeconds, 99);
});

test('loading explicit Step participants preserves preferences and rejects execution outside the fixed pool', () => {
  const state = createDemo(); state.selectedDevices = [];
  const step = {...state.protocols[0].steps[2], parameters: {durationSeconds: 3, participants: ['orca'], values: {}}};
  const before = clone(step);
  updateExperiment(state, step, {}, step.parameters);
  const view = experimentView(state, step, {status: 'ready'});
  assert.deepEqual(view.configuration.participants, ['orca']);
  assert.ok(experimentIssues(state, step, view.configuration).some(issue => issue.includes('outside this Session device pool')));
  assert.deepEqual(step, before);
});
