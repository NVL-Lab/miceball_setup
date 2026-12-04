// Explicitly fictional fixtures, not device SDK definitions or a framework schema.
import { clone, devices, declaredCoverage, operations } from './protocol-demo.mjs';
import { executionContext } from './session-context.mjs';
import { catalogId } from './catalog-client.mjs';
import { parameterIssue } from './parameter-constraints.mjs';
import {parameterWorkspace, parameterSteps, nextExperimentName, experimentNameIssue} from './parameter-workspace.mjs';

import { connectedMode } from './protocol-demo.mjs';
import {exampleDevices, operationExamples, exampleConfiguration} from './experiment-defaults.mjs';
export const deviceExamples = connectedMode ? {} : exampleDevices;
function freezeConfiguration(configuration) {
  const copy = clone(configuration);
  const freeze = value => {
    if (value && typeof value === 'object') {Object.values(value).forEach(freeze); Object.freeze(value);}
    return value;
  };
  return freeze(copy);
}
export function experimentTemplates(state, operation, owner) {
  state.experimentTemplates ??= state.connected ? [] : Object.entries(operationExamples).map(([id, example]) => Object.freeze({ id: `experiment-${id}`, operation: id, owner: null, name: example.name, configuration: freezeConfiguration(exampleConfiguration(id)) }));
  return state.experimentTemplates.filter(template => template.operation === operation && (template.owner === null || template.owner === owner));
}
export function experimentView(state, step, record) {
  const workspace = parameterWorkspace(state), context = executionContext(state);
  const initial = () => {
    const configuration = state.connected ? {durationSeconds: null, participants: [], values: {}, experimentId: '', recordingBudgets: {}, preservationBudget: null, outputs: []} : {...exampleConfiguration(step.operation), experimentId: step.name, outputs: []};
    configuration.participants = configuration.participants.filter(id => context.selectedDevices.includes(id));
    return configuration;
  };
  if (workspace.protocolId !== null && !Object.hasOwn(workspace.configurations, step.id))
    Object.defineProperty(workspace.configurations, step.id, {value: initial(), enumerable: true, configurable: true, writable: true});
  const configuration = workspace.protocolId === null ? (workspace.free ??= initial()) : workspace.configurations[step.id];
  if (workspace.protocolId !== null) {
    const used = new Set((state.controllerSnapshot?.experiments || []).map(item => item.experiment_id));
    if ((context.sessionDemo?.[context.protocolId]?.steps[step.id]?.attempts || record?.attempts || []).length
        || state.controllerSnapshot?.experiments?.some(item => item.details?.protocol_occurrence_id === step.id)) used.add(step.name);
    for (const item of Object.values(context.sessionDemo?.[context.protocolId]?.steps || {}))
      for (const attempt of item.attempts || []) used.add(attempt.configuration?.experimentId || attempt.id);
    configuration.experimentId = nextExperimentName(step.name, used);
  }
  return {configuration};
}
export function parameterEntries(state) {
  const context = executionContext(state);
  return parameterSteps(state).map(step => ({step, devices: context.selectedDevices,
    configurable: operations.find(item => item.id === step.operation)?.type === 'Experiment',
    ...((operations.find(item => item.id === step.operation)?.type === 'Experiment') ? experimentView(state, step) : {})}));
}
export function applicableParameters(state, occurrence = null) {
  const entries = parameterEntries(state).filter(entry => entry.configurable);
  const selected = occurrence || state.parameterEstimateOccurrence || executionContext(state).sessionDemo?.[executionContext(state).protocolId]?.selectedId;
  return entries.find(entry => entry.step.id === selected) || entries[0] || null;
}
export function updateExperiment(state, step, record, patch) {
  const view = experimentView(state, step, record);
  for (const key of ['durationSeconds', 'participants', 'values', 'experimentId', 'recordingBudgets', 'preservationBudget', 'outputs'])
    if (key in patch && (key !== 'experimentId' || parameterWorkspace(state).protocolId === null)) view.configuration[key] = clone(patch[key]);
  return view;
}
export function loadExperimentTemplate(state, step, record, id, owner, replaceModified = false) {
  const template = experimentTemplates(state, step.operation, owner).find(item => item.id === id);
  if (!template) throw new Error('Select an available Experiment template.');
  if (!replaceModified) throw new Error('Confirm replacing current working values before loading a template.');
  updateExperiment(state, step, record, clone(template.configuration));
}
export function saveExperimentTemplate(state, step, record, name, owner) {
  const available = experimentTemplates(state, step.operation, owner), trimmed = name.trim();
  const existing = available.find(template => template.owner === owner && template.name.toLowerCase() === trimmed.toLowerCase());
  if (!trimmed) throw new Error('Choose a personal template name.');
  const template = Object.freeze({id: existing?.id || catalogId(), operation: step.operation, owner, name: trimmed,
    configuration: freezeConfiguration(experimentView(state, step, record).configuration)});
  if (!state.connected) {
    if (existing) state.experimentTemplates[state.experimentTemplates.indexOf(existing)] = template;
    else state.experimentTemplates.push(template);
  }
  return template;
}
export function prepareExperimentRepeat(state, step, record) {
  if (record.status === 'running') throw new Error('Finish the running Experiment before preparing a repetition.');
  if (parameterWorkspace(state).protocolId === null) {
    const configuration = experimentView(state, step, record).configuration;
    const base = record.attempts?.find(attempt => attempt.configuration)?.configuration.experimentId
      || record.attempts?.[0]?.id || configuration.experimentId;
    const used = new Set((state.controllerSnapshot?.experiments || []).map(item => item.experiment_id));
    for (const item of Object.values(executionContext(state).sessionDemo?.[null]?.steps || {}))
      for (const attempt of item.attempts || []) used.add(attempt.configuration?.experimentId || attempt.id);
    used.add(base);
    configuration.experimentId = nextExperimentName(base, used);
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
    const nameIssue = experimentNameIssue(configuration.experimentId);
    if (nameIssue) issues.push(nameIssue);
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
  const context = executionContext(state);
  const view = experimentView(state, step, record);
  if (context.deviceValidation?.status === 'running' && view.configuration.participants.includes(context.deviceValidation.deviceId)) throw new Error('A participating device has active browser-local Validation. Compatible concurrent use is unverified; Stop Validation before launching this simulation.');
  const issues = experimentIssues(state, step, view.configuration);
  if (issues.length) throw new Error(issues.join(' '));
  const snapshot = freezeConfiguration(view.configuration);
  context.experimentMonitor = { protocolId: context.protocolId, stepId: step.id, name: step.name, operation: step.operation, configuration: snapshot };
  return snapshot;
}

export function experimentDeviceGroups(state, step, configuration) {
  state = executionContext(state);
  const groups = [...step.required.map(capability => ({ capability, required: true })), ...step.optional.filter(capability => !step.required.includes(capability)).map(capability => ({ capability, required: false }))];
  const coverage = declaredCoverage(groups.map(group => group.capability), configuration.participants.filter(id => state.selectedDevices.includes(id)));
  return groups.map((group, index) => ({ ...group, options: devices.filter(device => state.selectedDevices.includes(device.id) && device.capabilities.includes(group.capability)), covered: coverage[index].providers.some(device => device.available) }));
}
