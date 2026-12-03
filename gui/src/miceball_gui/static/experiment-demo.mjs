// Explicitly fictional fixtures, not device SDK definitions or a framework schema.
import { clone, devices, declaredCoverage } from './protocol-demo.mjs';
import { executionContext } from './session-context.mjs';
import { catalogClient, catalogId } from './catalog-client.mjs';
import { parameterIssue } from './parameter-constraints.mjs';

import { connectedMode } from './protocol-demo.mjs';
export const deviceExamples = connectedMode ? {} : {
  orca: { acquisition: true, fields: [{ id: 'orca.exposure', label: 'Example exposure (ms)', type: 'number', value: 10, min: 1, max: 1000 }, { id: 'orca.trigger', label: 'Example trigger mode', type: 'select', value: 'Internal', options: ['Internal', 'External'] }] },
  logitech: { acquisition: true, fields: [{ id: 'logitech.rate', label: 'Example frame rate (Hz)', type: 'number', value: 30, min: 1, max: 60 }] },
  extra: { acquisition: true, fields: [{ id: 'extra.rate', label: 'Example frame rate (Hz)', type: 'number', value: 20, min: 1, max: 60 }] },
  display: { acquisition: false, fields: [{ id: 'display.pattern', label: 'Example stimulus', type: 'select', value: 'Uniform', options: ['Uniform', 'Grating'] }] },
  reward: { acquisition: false, fields: [{ id: 'reward.pulse', label: 'Example pulse duration (ms)', type: 'number', value: 15, min: 1, max: 100 }] },
  holograph: { acquisition: false, fields: [{ id: 'holograph.enabled', label: 'Example stimulation enabled', type: 'checkbox', value: true }] },
};
const operationExamples = {
  initial: { name: 'Standard initial imaging', durationSeconds: 120, participants: ['orca'] },
  baseline: { name: 'Standard baseline', durationSeconds: 900, participants: ['orca', 'logitech'] },
  holo: { name: 'Standard stimulation', durationSeconds: 60, participants: ['orca', 'holograph'] },
  loop: { name: 'Standard closed-loop', durationSeconds: 1800, participants: ['orca', 'display', 'reward'] },
};
function exampleConfiguration(operation) {
  const example = operationExamples[operation];
  if (!example) throw new Error('No Experiment demonstration configuration for this operation.');
  return { durationSeconds: example.durationSeconds, participants: [...example.participants], values: Object.fromEntries(Object.values(deviceExamples).flatMap(device => device.fields.map(field => [field.id, field.value]))) };
}
function freezeConfiguration(configuration) {
  const copy = clone(configuration);
  Object.freeze(copy.participants);
  Object.freeze(copy.values);
  return Object.freeze(copy);
}
export function experimentTemplates(state, operation, owner) {
  state.experimentTemplates ??= state.connected ? [] : Object.entries(operationExamples).map(([id, example]) => Object.freeze({ id: `experiment-${id}`, operation: id, owner: null, name: example.name, configuration: freezeConfiguration(exampleConfiguration(id)) }));
  return state.experimentTemplates.filter(template => template.operation === operation && (template.owner === null || template.owner === owner));
}
export function experimentView(state, step, record) {
  const templates = state.experimentTemplates;
  state = executionContext(state);
  if (!record.experiment) {
    const working = step.parameters ? clone(step.parameters) : state.connected ? { durationSeconds: null, participants: [], values: {}, experimentId: '', recordingBudgets: {}, preservationBudget: null, outputs: [] } : exampleConfiguration(step.operation);
    if (!step.parameters) working.participants = working.participants.filter(id => state.selectedDevices.includes(id));
    const historical = !state.connected && ['completed', 'needs-review'].includes(record.status);
    if (state.connected && !historical) { working.recordingBudgets = {}; working.preservationBudget = null; }
    record.experiment = { working, startingConfiguration: clone(working), templateId: '', editing: !historical, attempts: historical ? [freezeConfiguration(working)] : [] };
  }
  const bundle = record.experiment;
  const readOnly = record.status === 'running' || (!bundle.editing && bundle.attempts.length > 0);
  if (state.connected && !readOnly && bundle.catalogRevision == null) bundle.catalogRevision = catalogClient.snapshot?.revision;
  const configuration = readOnly ? bundle.attempts.at(-1) : bundle.working;
  const template = templates?.find(item => item.id === bundle.templateId);
  const comparable = config => JSON.stringify([config.durationSeconds, [...config.participants].sort(), Object.entries(config.values).sort()]);
  const modified = !!template && comparable(configuration) !== comparable(template.configuration);
  return { bundle, configuration, readOnly, template, modified, workingModified: !readOnly && (modified || comparable(bundle.working) !== comparable(bundle.startingConfiguration)) };
}
export function updateExperiment(state, step, record, patch) {
  const view = experimentView(state, step, record);
  if (view.readOnly) throw new Error('Executed configuration is read-only. Prepare a new demonstration attempt first.');
  for (const key of ['durationSeconds', 'participants', 'values', 'experimentId', 'recordingBudgets', 'preservationBudget', 'outputs']) if (key in patch) view.bundle.working[key] = patch[key];
  return experimentView(state, step, record);
}
export function loadExperimentTemplate(state, step, record, id, owner, replaceModified = false) {
  const template = experimentTemplates(state, step.operation, owner).find(item => item.id === id);
  if (!template) throw new Error('Select an available Experiment template.');
  const view = experimentView(state, step, record);
  if (view.readOnly) throw new Error('Executed configuration is read-only. Prepare a new demonstration attempt first.');
  if (view.workingModified && !replaceModified) throw new Error('Confirm replacing modified working values before loading a template.');
  updateExperiment(state, step, record, clone(template.configuration));
  if (state.connected) updateExperiment(state, step, record, {recordingBudgets: {}, preservationBudget: null});
  record.experiment.startingConfiguration = clone(template.configuration);
  record.experiment.templateId = template.id;
  if (state.connected) record.experiment.catalogRevision = catalogClient.snapshot?.revision;
}
export function saveExperimentTemplate(state, step, record, name, owner) {
  const view = experimentView(state, step, record);
  if (view.readOnly) throw new Error('Prepare an editable configuration before saving a new template.');
  const available = experimentTemplates(state, step.operation, owner);
  const trimmed = name.trim();
  const existing = available.find(template => template.name.toLowerCase() === trimmed.toLowerCase());
  if (!trimmed || existing && (!state.connected || existing.owner !== owner)) throw new Error('Choose a new personal template name; laboratory references cannot be overwritten.');
  const template = Object.freeze({ id: existing?.id || catalogId(), operation: step.operation, owner, name: trimmed, configuration: freezeConfiguration(view.configuration) });
  if (existing) state.experimentTemplates[state.experimentTemplates.indexOf(existing)] = template;
  else state.experimentTemplates.push(template);
  record.experiment.templateId = template.id;
  record.experiment.startingConfiguration = clone(view.configuration);
  return template;
}
export function prepareExperimentRepeat(state, step, record) {
  if (record.status === 'running') throw new Error('A running demonstration configuration cannot be edited.');
  const view = experimentView(state, step, record);
  const prepared = view.bundle.working;
  view.bundle.working = clone(view.configuration);
  if (state.connected && prepared !== view.configuration) {
    const participating = devices.filter(device => view.configuration.participants.includes(device.id));
    const appliedFields = new Set(participating.flatMap(device => (deviceExamples[device.id]?.fields || []).map(field => field.id)));
    view.bundle.working.values = {...Object.fromEntries(Object.entries(prepared.values).filter(([key]) => !appliedFields.has(key))), ...view.bundle.working.values};
    view.bundle.working.outputs = [...(view.bundle.working.outputs || []), ...(prepared.outputs || []).filter(output =>
      !participating.some(device => device.nodeId === output.source_node_id && device.deviceId === output.source_device_id))];
  }
  view.bundle.startingConfiguration = clone(view.configuration);
  view.bundle.editing = true;
  if (state.connected) {
    const current = view.bundle.working.experimentId || '';
    const suffix = /-repeat(?:-(\d+))?$/.exec(current);
    const base = suffix ? current.slice(0, suffix.index) : current;
    const used = new Set((state.controllerSnapshot?.experiments || []).map(item => item.experiment_id));
    let number = suffix ? BigInt(suffix[1] || 1) + 1n : 1n;
    let candidate;
    do { candidate = `${base}-repeat${number === 1n ? '' : '-' + number}`; number++; } while (used.has(candidate));
    view.bundle.working.experimentId = candidate;
    view.bundle.catalogRevision = catalogClient.snapshot?.revision;
  }
}
export function experimentEstimateKey(configuration) {
  return JSON.stringify([configuration.durationSeconds, configuration.participants,
    configuration.values, configuration.outputs]);
}
export function experimentStorageEstimate(state, configuration) {
  const estimate = state.expectedSize;
  return estimate?.configuration === configuration && estimate.key === experimentEstimateKey(configuration) ? estimate : null;
}
export function experimentIssues(state, step, configuration) {
  const estimate = experimentStorageEstimate(state, configuration)?.result;
  state = executionContext(state);
  const issues = [];
  if (!Number.isFinite(configuration.durationSeconds) || configuration.durationSeconds <= 0) issues.push('Set a positive planned duration.');
  if (configuration.participants.some(id => !state.selectedDevices.includes(id))) issues.push('Remove participants outside this Session device pool.');
  const participants = devices.filter(device => configuration.participants.includes(device.id));
  if (!participants.some(device => deviceExamples[device.id]?.acquisition)) issues.push(state.connected ? 'Select at least one declared data-acquisition device.' : 'Select at least one demonstration data-acquisition device.');
  if (participants.some(device => !device.available)) issues.push(state.connected ? 'Participating inventory is unconfirmed.' : 'A participating demonstration device is unavailable.');
  if (state.connected) {
    if (typeof configuration.experimentId !== 'string' || !configuration.experimentId.trim()) issues.push('Set a nonblank Experiment ID.');
    const preservation = estimate?.preservation?.available
      ? Math.max(0, ...estimate.preservation.destinations.map(d => d.required_bytes)) : null;
    if (configuration.preservationBudget != null) {
      if (!Number.isSafeInteger(configuration.preservationBudget) || configuration.preservationBudget < 0) issues.push('Set a valid preservation budget.');
      else if (preservation != null && configuration.preservationBudget < preservation) issues.push('Preservation budget is below the automatic requirement.');
    } else if (preservation == null) issues.push('Set an explicit preservation budget or obtain an automatic estimate.');
    for (const node of new Set(participants.map(device => device.nodeId))) {
      const budget = Object.hasOwn(configuration.recordingBudgets || {}, node) ? configuration.recordingBudgets[node] : null;
      const automatic = estimate?.recording?.find(r => r.node_id === node)?.estimated_bytes;
      if (budget != null) {
        if (!Number.isSafeInteger(budget) || budget < 0) issues.push(`Set a valid recording budget for ${node}.`);
        else if (automatic != null && budget < automatic) issues.push(`${node} recording budget is below the automatic requirement.`);
      } else if (automatic == null) issues.push(`Set an explicit recording budget for ${node} or obtain an automatic estimate.`);
    }
    for (const field of participants.flatMap(device => deviceExamples[device.id]?.fields || [])) {
      if (!Object.hasOwn(configuration.values, field.id)) continue;
      if (field.adjustmentScope === 'administrator') {
        issues.push(`${field.label} is administrator-only; remove this retained override before future execution.`);
        continue;
      }
      const value = configuration.values[field.id];
      const constraint = parameterIssue(field, value);
      if (constraint) issues.push(constraint);
    }
    return issues;
  }
  if (declaredCoverage(step.required, configuration.participants).some(row => !row.providers.some(device => device.available))) issues.push('A required capability has no available participating provider.');
  const fields = participants.flatMap(device => deviceExamples[device.id]?.fields || []);
  if (fields.some(field => {
    const value = configuration.values[field.id];
    if (field.type === 'number') return !Number.isFinite(value) || value < field.min || value > field.max;
    if (field.type === 'select') return !field.options.includes(value);
    return typeof value !== 'boolean';
  })) issues.push('Correct the illustrative parameter values.');
  return issues;
}
export function captureExperiment(state, step, record) {
  state = executionContext(state);
  const view = experimentView(state, step, record);
  if (state.deviceValidation?.status === 'running' && view.configuration.participants.includes(state.deviceValidation.deviceId)) throw new Error('A participating device has active browser-local Validation. Compatible concurrent use is unverified; Stop Validation before launching this simulation.');
  const issues = experimentIssues(state, step, view.configuration);
  if (issues.length) throw new Error(issues.join(' '));
  const snapshot = freezeConfiguration(view.configuration);
  view.bundle.attempts.push(snapshot);
  view.bundle.editing = false;
  state.experimentMonitor = { protocolId: state.protocolId, stepId: step.id, name: step.name, operation: step.operation, configuration: snapshot };
  return snapshot;
}

export function experimentDeviceGroups(state, step, configuration) {
  state = executionContext(state);
  const groups = [...step.required.map(capability => ({ capability, required: true })), ...step.optional.filter(capability => !step.required.includes(capability)).map(capability => ({ capability, required: false }))];
  const coverage = declaredCoverage(groups.map(group => group.capability), configuration.participants.filter(id => state.selectedDevices.includes(id)));
  return groups.map((group, index) => ({ ...group, options: devices.filter(device => state.selectedDevices.includes(device.id) && device.capabilities.includes(group.capability)), covered: coverage[index].providers.some(device => device.available) }));
}
