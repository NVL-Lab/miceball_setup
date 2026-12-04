import assert from 'node:assert/strict';
import {createDemo, clone, selectProtocol, selectTemplate} from '../src/miceball_gui/static/protocol-demo.mjs';
import {experimentView, updateExperiment, prepareExperimentRepeat, captureExperiment, parameterEntries, experimentEstimateKey, experimentStorageEstimate, saveExperimentTemplate} from '../src/miceball_gui/static/experiment-demo.mjs';
import {launchSessionDemo, activeProtocolPlan, applyControllerSnapshot} from '../src/miceball_gui/static/session-context.mjs';
import {nextExperimentName, experimentNameIssue, procedureConfiguration} from '../src/miceball_gui/static/parameter-workspace.mjs';

const state = createDemo();
const step = state.protocols[0].steps[0];
const other = {...clone(step), id: 'second-imaging'};
state.protocols[0].steps.push(other);
const record = {status: 'ready', attempts: []};
const second = {status: 'ready', attempts: []};
updateExperiment(state, step, record, {durationSeconds: 12});
updateExperiment(state, other, second, {durationSeconds: 24});
assert.equal(experimentView(state, step, record).configuration.durationSeconds, 12);
assert.equal(experimentView(state, other, second).configuration.durationSeconds, 24);
launchSessionDemo(state, {owner: 'owner', name: 'Session'});
assert.equal(experimentView(state, step, record).configuration.durationSeconds, 12);
const accepted = captureExperiment(state, step, record);
record.status = 'running';
updateExperiment(state, step, record, {durationSeconds: 36});
assert.equal(accepted.durationSeconds, 12);
assert.equal(state.activeSession.initialConfigurations[step.id].durationSeconds, 12);
assert.equal(experimentView(state, step, record).configuration.durationSeconds, 36);
record.status = 'completed';
prepareExperimentRepeat(state, step, record);
assert.equal(experimentView(state, step, record).configuration.durationSeconds, 36);
assert.equal(experimentView(state, other, second).configuration.durationSeconds, 24);
console.log('Workspace occurrence isolation, launch continuity, immutable capture, active editing and repetition PASS');

// Explicit whole-procedure load is the only template-to-working transfer.
const preparation = createDemo(); parameterEntries(preparation);
const original = procedureConfiguration(preparation);
const template = {id: 'whole', protocol: 'cabmi', included: [...preparation.included], devices: [...preparation.selectedDevices], configurations: clone(original)};
preparation.templates.push(template); selectTemplate(preparation, 'whole');
const first = preparation.protocols[0].steps[0];
updateExperiment(preparation, first, {}, {durationSeconds: 777, values: {text: ' Ω\r\n\0"\\ ', empty: '', null: null}});
assert.deepEqual(template.configurations, original);
first.configuration = 'Procedural notes remain structural';
const plan = activeProtocolPlan(preparation);
assert.equal(plan.steps.find(step => step.id === first.id).configuration, first.configuration);
assert.equal(plan.steps.some(step => 'parameters' in step), false);
assert.equal(plan.initial_configurations[first.id].durationSeconds, 777);
updateExperiment(preparation, first, {}, {durationSeconds: 888});
assert.equal(plan.initial_configurations[first.id].durationSeconds, 777);
selectTemplate(preparation, 'whole');
assert.deepEqual(procedureConfiguration(preparation), original);
const removedStep = preparation.protocols[0].steps.pop();
assert.equal(Object.hasOwn(procedureConfiguration(preparation), removedStep.id), false);
preparation.protocols[0].steps.push(removedStep);

// Names are based on original identities, including legitimate suffixes.
assert.equal(nextExperimentName('baseline', new Set(['baseline', 'baseline_repeat'])), 'baseline_repeat_2');
assert.equal(nextExperimentName('baseline_repeat', new Set(['baseline_repeat'])), 'baseline_repeat_repeat');
for (const unsafe of ['../escape', '..', '.', 'C:\\escape', 'bad/name', 'bad\\name', 'CON', 'nul.txt', 'trailing.', 'new\nline']) assert.ok(experimentNameIssue(unsafe), unsafe);
for (const safe of ['baseline', 'baseline_repeat_2', 'Ω baseline']) assert.equal(experimentNameIssue(safe), '');
const freeState = createDemo(); selectProtocol(freeState, null);
const freeStep = {id: 'free-one', operation: 'initial', name: 'Free', required: [], optional: []};
updateExperiment(freeState, freeStep, {}, {experimentId: 'test_repeat', durationSeconds: 3});
const freeRecord = {status: 'completed', attempts: [{id: 'test_repeat', configuration: clone(experimentView(freeState, freeStep, {}).configuration)}]};
prepareExperimentRepeat(freeState, freeStep, freeRecord);
assert.equal(experimentView(freeState, freeStep, freeRecord).configuration.experimentId, 'test_repeat_repeat');
assert.equal(experimentView(freeState, {...freeStep, id: 'another-occurrence'}, {}).configuration, experimentView(freeState, freeStep, freeRecord).configuration);
assert.equal(experimentView(freeState, freeStep, freeRecord).configuration.durationSeconds, 3);

const editable = experimentView(preparation, first, {}).configuration;
preparation.expectedSize = {configuration: editable, key: experimentEstimateKey(editable), result: {expected_bytes: 123}};
assert.equal(experimentStorageEstimate(preparation, editable).result.expected_bytes, 123);
assert.equal(experimentStorageEstimate(preparation, experimentView(preparation, preparation.protocols[0].steps[2], {}).configuration), null);
updateExperiment(preparation, first, {}, {durationSeconds: 999});
assert.equal(experimentStorageEstimate(preparation, editable), null);

// Reconciliation reconstructs immutable execution information, never working edits.
const connected = {connected: true, protocolId: 'procedure', protocols: [{id: 'procedure', name: 'Procedure', steps: [{id: 'one', operation: 'acquisition', name: 'baseline', mandatory: true, required: [], optional: []}]}], selectedDevices: [], actions: {}};
const workingStep = connected.protocols[0].steps[0];
updateExperiment(connected, workingStep, {}, {durationSeconds: 60, values: {text: 'current'}});
const snapshot = {instance_id: 'owner', status: {session_id: 'session', active_experiment_id: null, experiment_lifecycle_evidence: [{experiment_id: 'baseline', sequence: 1, event_type: 'experiment_stop'}]}, configuration: {protocol_reference: 'Procedure', protocol_plan: {protocol_id: 'procedure', steps: clone(connected.protocols[0].steps), initial_configurations: {one: {durationSeconds: 30, participants: [], values: {}}}}, selected_devices: [], expected_runtime_participants: []}, experiments: [{experiment_id: 'baseline', details: {protocol_occurrence_id: 'one'}, configuration: {duration_s: 30}}]};
applyControllerSnapshot(connected, snapshot);
assert.equal(experimentView(connected, workingStep, {}).configuration.durationSeconds, 60);
assert.equal(connected.activeSession.sessionDemo.procedure.steps.one.attempts[0].configuration.durationSeconds, 30);
applyControllerSnapshot(connected, clone(snapshot));
assert.equal(experimentView(connected, workingStep, {}).configuration.values.text, 'current');
connected.controllerSnapshot.experiments[0].experiment_id = 'historical-custom-name';
assert.equal(experimentView(connected, workingStep, {}).configuration.experimentId, 'baseline_repeat');
assert.equal(connected.controllerSnapshot.experiments[0].experiment_id, 'historical-custom-name');
const fresh = {connected: true, protocols: [], protocolId: null, selectedDevices: [], actions: {}};
applyControllerSnapshot(fresh, snapshot);
assert.equal(experimentView(fresh, workingStep, {}).configuration.durationSeconds, 30);
console.log('Templates, complete initial capture, names/path safety, single Free configuration, estimate association, readback and fresh-page reconstruction PASS');

const reusable = createDemo(); reusable.connected = true; reusable.experimentTemplates = [];
const reusableStep = reusable.protocols[0].steps[0];
updateExperiment(reusable, reusableStep, {}, {durationSeconds: 10});
const proposed = saveExperimentTemplate(reusable, reusableStep, null, 'Personal', 'owner');
assert.deepEqual(reusable.experimentTemplates, [], 'Unconfirmed catalog saves must not replace the confirmed collection');
updateExperiment(reusable, reusableStep, {}, {durationSeconds: 20});
assert.equal(proposed.configuration.durationSeconds, 10);
console.log('Standalone template snapshot and confirmation boundary PASS');
