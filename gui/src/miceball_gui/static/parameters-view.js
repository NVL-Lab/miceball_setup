import { state } from './protocol-setup.js';
import { devices } from './protocol-demo.mjs';
import { deviceExamples, experimentStorageEstimate, saveExperimentTemplate } from './experiment-demo.mjs';
import { escapeText as escape, executionIdentity, configurationStringEditor, readConfigurationString } from './gui-presentation.js';
import { configurationNumber, scientificOutputIdentity, configurationStringText, parseConfigurationString } from './configuration-values.mjs';
import { clone } from './protocol-demo.mjs';
import { catalogClient, putCatalog, putSynchronization } from './catalog-client.mjs';
import {parameterEntries, applicableParameters, updateExperiment} from './experiment-demo.mjs';
import {procedureConfiguration} from './parameter-workspace.mjs';
import {executionProtocol} from './session-context.mjs';
import {catalogId} from './catalog-client.mjs';
import { parameterIssue, configuredParameterValue } from './parameter-constraints.mjs';
import { recordInvalidControl, recordActivity, updateActivity } from './activity-history.mjs';
import { servicesAdministrator, servicesAdministratorName } from './services-view.js';
import { confirmCatalogRemoval } from './catalog-removal.js';

const panel = document.querySelector('#panel-parameters');
function removableExperimentTemplate(control) {
  const context = entryFor(control);
  const input = (control?.closest('[data-parameter-occurrence]') || panel).querySelector('[name="templateName"]');
  if (!state.connected || !context || !input) return null;
  const owner = parameterOwner();
  return state.experimentTemplates.find(item => item.owner === owner && item.operation === context.step.operation && item.name === input.value);
}
function updateTemplateRemoval() {
  for (const button of panel.querySelectorAll('[data-remove-experiment-template]')) button.disabled = !removableExperimentTemplate(button);
}
panel.addEventListener('click', event => {
  if (!event.target.closest('[data-remove-experiment-template]')) return;
  const target = removableExperimentTemplate(event.target);
  if (target) confirmCatalogRemoval('experimentTemplates', target.id, target.owner);
});
panel.addEventListener('input', updateTemplateRemoval);
document.addEventListener('gui-catalog-changed', updateTemplateRemoval);
panel.addEventListener('invalid', event => recordInvalidControl(event.target.closest('[data-personal-experiment-template]') ? 'save_catalog' : 'validate_parameters', event.target), true);
panel.addEventListener('focusout', event => {
  if (event.target.matches('[data-parameter-fields] input, [data-parameter-fields] select, [data-parameter-fields] textarea')) recordInvalidControl('validate_parameters', event.target);
});
let message = '';

function renderNativeArtifactIdentification() {
  if (!state.connected || !state.controllerSnapshot?.status?.session_id) return;
  const products = devices.flatMap(device => (device.declaration?.scientific_products || [])
    .filter(product => product.storage_format === 'native').map(product => ({device, product})));
  if (!products.length) return;
  const snapshot = state.controllerSnapshot;
  const section = document.createElement('details');
  section.className = 'parameter-section';
  section.dataset.disclosureKey = 'native-originals';
  section.innerHTML = `<summary>Native scientific files</summary><form data-native-artifact class="parameter-section-body">
    <fieldset ${snapshot.control?.controlling && snapshot.status.session_state === 'running' ? '' : 'disabled'}>
    <label>Experiment<select name="experiment" required>${(snapshot.experiments || []).map(experiment => `<option value="${escape(experiment.experiment_id)}">${escape(experiment.experiment_id)}</option>`).join('')}</select></label>
    <label>Scientific product<select name="source" required>${products.map(({device, product}) => `<option value="${escape(JSON.stringify({node_id: device.nodeId, source_device_id: device.deviceId, data_product_id: product.data_product_id}))}">${escape(device.nodeId)} / ${escape(device.name)} / ${escape(product.data_product_id)}</option>`).join('')}</select></label>
    <label>Original file path on AcquisitionNode<input name="path" required></label>
    <label>Recording identity<input name="recording" required></label>
    <label>Microscope capture identity<input name="capture" required></label>
    <label><input name="finalized" type="checkbox">Writer has closed this file; confirm finalization</label>
    <button type="submit">Register file</button></fieldset></form>`;
  panel.append(section);
}
let synchronizationSection, synchronizationDirty = false, administrativeSection;

function renderDeviceValidationSettings() {
  const section = document.createElement('details');
  section.className = 'parameter-section device-validation-settings';
  section.open = true;
  section.innerHTML = `<summary>Device Validation</summary><div class="parameter-section-body"><label>Device Validation maximum (seconds)<input id="device-validation-maximum" type="number" min="0" step="any" required value="${escape(state.deviceValidationMaximumSeconds ?? '')}" aria-describedby="device-validation-maximum-help"></label><p id="device-validation-maximum-help">Applies to the next Device Validation.${state.connected ? ' Device Validation is unavailable in connected mode.' : ''}</p></div>`;
  const input = section.querySelector('input');
  input.setCustomValidity(parameterIssue({type: 'number', label: 'Device Validation maximum', exclusiveMin: 0}, state.deviceValidationMaximumSeconds));
  panel.append(section);
}

function administrativeParameters(form) {
  const parameters = Object.create(null);
  for (const field of form.parameterDefinitions) {
    const input = [...form.querySelectorAll('[data-example-value]')].find(input => input.dataset.exampleValue === field.id);
    const nullControl = [...form.querySelectorAll('[data-administrative-null]')].find(input => input.dataset.administrativeNull === field.id);
    const value = nullControl?.checked ? null : field.allowedValues ? input.value === '' ? null : field.allowedValues[Number(input.value)]
      : field.type === 'checkbox' ? input.checked : field.type === 'number'
      ? input.value === '' && field.nullable ? null : configurationNumber(input.value, Boolean(field.integer))
      : readConfigurationString(input);
    const issue = parameterIssue(field, value);
    if (issue) throw new Error(issue);
    parameters[field.name] = value;
  }
  return parameters;
}

function renderAdministrativeSettings() {
  if (!state.connected || !servicesAdministrator()) return;
  administrativeSection ||= document.createElement('section');
  administrativeSection.className = 'parameter-fields administrative-device-parameters';
  if (!administrativeSection.firstChild) administrativeSection.innerHTML = '<h3>Device Parameters</h3>';
  const currentDevices = new Set();
  for (const device of devices) {
    const fields = (deviceExamples[device.id]?.fields || []).filter(field => field.adjustmentScope === 'administrator');
    if (!fields.length) continue;
    currentDevices.add(device.id);
    let form = [...administrativeSection.querySelectorAll('form')].find(item => item.dataset.administrativeDevice === device.id);
    if (!form) {
      form = document.createElement('form'); form.dataset.administrativeDevice = device.id;
      form.className = 'setup-card';
      form.innerHTML = `<h4>${escape(device.nodeId)} / ${escape(device.deviceId)}</h4><p data-administrative-values></p><fieldset class="parameter-section-body" data-administrative-fields></fieldset><button type="submit" class="dialog-button">Save device settings</button><button type="button" data-administrative-reload>Reload saved values</button><p role="status" data-administrative-feedback></p>`;
      form.addEventListener('input', () => { form.dataset.dirty = 'true'; renderAdministrativeSettings(); });
      form.addEventListener('change', () => { form.dataset.dirty = 'true'; renderAdministrativeSettings(); });
      form.querySelector('[data-administrative-reload]').onclick = () => {
        form.dataset.dirty = ''; form.querySelector('[data-administrative-feedback]').textContent = '';
        renderAdministrativeSettings();
      };
      form.addEventListener('submit', async event => {
        event.preventDefault();
        if (!servicesAdministrator() || !state.actions.canControl?.() || form.dataset.available !== 'true'
            || form.dataset.pending || form.dataset.metadataChanged || !form.reportValidity()) return;
        const parameters = Object.create(null);
        try {
          Object.assign(parameters, administrativeParameters(form));
          form.dataset.pending = 'true'; renderAdministrativeSettings();
          const entry = await state.actions.updateDeviceConfiguration(device.nodeId, device.deviceId,
            parameters, form.dataset.revision, servicesAdministratorName());
          if (entry.status === 'succeeded') form.dataset.dirty = '';
          form.querySelector('[data-administrative-feedback]').textContent = entry.status === 'succeeded'
            ? 'Saved durably. Loaded settings are unchanged until normal AcquisitionNode restart.'
            : `${entry.status}: ${entry.error || 'Save not confirmed'}. Review authoritative saved values before another attempt.`;
        } catch (error) { form.querySelector('[data-administrative-feedback]').textContent = error.message; }
        finally { form.dataset.pending = ''; renderAdministrativeSettings(); }
      });
      administrativeSection.append(form);
    }
    const report = state.inventory[device.nodeId]?.administrative_configuration;
    const signature = JSON.stringify(fields);
    const changed = Boolean(form.dataset.definitions && form.dataset.definitions !== signature);
    let retainedDraft = null;
    if (changed && form.dataset.dirty && !form.dataset.pending) {
      try {
        const draft = administrativeParameters(form);
        if (Object.keys(draft).length === fields.length && fields.every(field =>
          Object.hasOwn(draft, field.name) && !parameterIssue(field, draft[field.name]))) retainedDraft = draft;
      } catch (_) { /* Keep invalid or incomplete drafts intact for explicit review. */ }
    }
    form.dataset.metadataChanged = changed && !retainedDraft && (form.dataset.dirty || form.dataset.pending) ? 'true' : '';
    const loaded = report?.loaded?.[device.deviceId], saved = report?.saved?.[device.deviceId];
    const comparable = report?.available && loaded && saved
      && fields.every(field => Object.hasOwn(loaded, field.name) && Object.hasOwn(saved, field.name));
    const restart = comparable ? fields.some(field => JSON.stringify(loaded[field.name]) !== JSON.stringify(saved[field.name])) : null;
    form.querySelector('[data-administrative-values]').textContent = `Loaded: ${JSON.stringify(loaded) ?? 'unavailable'}; Saved: ${report?.available ? JSON.stringify(saved) ?? 'unavailable' : 'unavailable'}. ${restart === null ? 'Restart requirement unknown.' : restart ? 'Normal AcquisitionNode restart required.' : 'Saved and loaded values match.'} ${report?.reason || ''} ${(report?.blockers || []).join('; ')}`;
    if (form.dataset.metadataChanged) form.querySelector('[data-administrative-feedback]').textContent = 'Parameter definitions changed. Unsaved values are retained; reload saved values to use the current definitions.';
    else if (retainedDraft) form.querySelector('[data-administrative-feedback]').textContent = 'Current definitions applied; unsaved values and the original saved revision are retained.';
    if (retainedDraft || !form.dataset.dirty && !form.dataset.pending) {
      form.parameterDefinitions = fields;
      form.dataset.definitions = signature;
      if (!retainedDraft) form.dataset.revision = report?.available ? report.revision : '';
      const values = retainedDraft || saved;
      form.querySelector('[data-administrative-fields]').innerHTML = fields.map(field => parameterField(field,
        values?.[field.name], values && Object.hasOwn(values, field.name), {available: false}, true)).join('');
      for (const input of form.querySelectorAll('[data-string-value]')) {
        const field = fields.find(field => field.id === input.dataset.exampleValue);
        configurationStringEditor(input, values && Object.hasOwn(values, field.name) ? values[field.name] ?? '' : '');
      }
    }
    const allowed = Boolean(report?.available && !report.blockers.length && device.available && state.actions.canControl?.() && !form.dataset.metadataChanged);
    form.dataset.available = String(allowed);
    form.querySelector('fieldset').disabled = !allowed || Boolean(form.dataset.pending);
    form.querySelector('[type="submit"]').disabled = !allowed || !form.dataset.dirty || Boolean(form.dataset.pending);
    form.querySelector('[data-administrative-reload]').disabled = !report?.available || Boolean(form.dataset.pending);
  }
  for (const form of administrativeSection.querySelectorAll('form')) if (!currentDevices.has(form.dataset.administrativeDevice)) {
    if (!form.dataset.dirty && !form.dataset.pending) { form.remove(); continue; }
    form.querySelector('fieldset').disabled = true;
    form.dataset.available = 'false';
    for (const button of form.querySelectorAll('button')) button.disabled = true;
    form.querySelector('[data-administrative-feedback]').textContent = 'Device or administrative definitions unavailable. Unsaved values are retained; saving is disabled.';
  }
  panel.append(administrativeSection);
}
function renderSynchronizationSettings() {
  if (!servicesAdministrator()) return;
  if (!synchronizationSection) {
    synchronizationSection = document.createElement('section');
    synchronizationSection.className = 'setup-card'; synchronizationSection.dataset.synchronizationSettings = '';
    const labels = {exchanges: 'Measured exchanges', initial_scale: 'Initial scale (ratio)', clock_rate_error_bound: 'Clock-rate error bound (ratio)', max_uncertainty_s: 'Maximum uncertainty (s)', max_mapping_age_s: 'Maximum mapping age (s)', assessment_interval_s: 'Assessment interval (s)', result_window_s: 'Result window (s)'};
    synchronizationSection.innerHTML = `<h3>Synchronization defaults</h3><form data-synchronization-form><div class="catalog-fields">${Object.entries(labels).map(([name, label]) => `<label>${label}<input type="number" name="${name}" required min="${name === 'exchanges' ? 2 : 0}" step="${name === 'exchanges' ? 1 : 'any'}"></label>`).join('')}<label>Timing-quality interpretation<select name="quality_interpretation">${['informational', 'warning', 'recoverable_failure', 'experiment_failure', 'session_failure', 'operator_required', 'uninterpreted'].map(value => `<option value="${value}">${value.replaceAll('_', ' ')}</option>`).join('')}</select></label></div><button type="submit" class="dialog-button">Save</button><small role="status" data-synchronization-feedback></small></form>`;
    const form = synchronizationSection.querySelector('form');
    form.addEventListener('input', () => { synchronizationDirty = true; });
    form.addEventListener('change', () => { synchronizationDirty = true; });
    form.addEventListener('invalid', event => recordInvalidControl('save_synchronization', event.target), true);
    form.addEventListener('submit', async event => {
      event.preventDefault();
      if (!state.connected || !servicesAdministrator()) return;
      if (!form.reportValidity()) return;
      const activity = recordActivity('save_synchronization');
      const button = form.querySelector('button'); button.disabled = true;
      try {
        const submittedValues = JSON.stringify([...new FormData(form)]);
        const configuration = Object.fromEntries([...new FormData(form)].map(([key, value]) => [key, key === 'quality_interpretation' ? value : configurationNumber(value)]));
        await putSynchronization(configuration, servicesAdministratorName(), Number(form.dataset.revision));
        synchronizationDirty = JSON.stringify([...new FormData(form)]) !== submittedValues;
        form.dataset.revision = String(catalogClient.snapshot.revision);
        updateActivity(activity, {status: 'succeeded'});
        form.querySelector('[role="status"]').textContent = synchronizationDirty ? 'Saved; newer edits remain unsaved.' : 'Saved for subsequent Sessions.';
        renderSynchronizationSettings();
      } catch (error) {
        form.querySelector('[role="status"]').textContent = error.message;
        updateActivity(activity, {status: error.catalogStatus || 'failed', error: error.message});
      } finally { button.disabled = false; }
    });
  }
  const form = synchronizationSection.querySelector('form');
  const configuration = state.connected && catalogClient.snapshot?.synchronization_configuration;
  if (!synchronizationDirty && configuration) {
    for (const [key, value] of Object.entries(configuration)) form.elements[key].value = value;
    form.dataset.revision = String(catalogClient.snapshot.revision);
  }
  for (const control of form.elements) control.disabled = !configuration;
  if (!configuration) form.querySelector('[role="status"]').textContent = 'Backend synchronization settings unavailable.';
  panel.prepend(synchronizationSection);
}
document.addEventListener('gui-catalog-changed', () => {
  if (panel.classList.contains('is-active')) renderSynchronizationSettings();
});

function stringField(attributes, value) {
  return `<textarea ${attributes} data-string-value ${value?.invalidString !== undefined ? 'data-invalid-string' : ''} rows="1">${escape(configurationStringText(value))}</textarea>`;
}

function parameterField(field, value, present, inherited = {available: false}, administrative = false) {
  if (state.connected && field.adjustmentScope === 'administrator' && !administrative) {
    if (!present) return '';
    return `<div class="parameter-override"><p>${escape(field.label)}: ${escape(JSON.stringify(value))} — retained administrator-only override; future ordinary execution is refused.</p><button type="button" data-unset-parameter="${escape(field.id)}">Remove retained override</button></div>`;
  }
  if (state.connected && !present && inherited.available) value = inherited.value;
  const displayed = present || state.connected && inherited.available;
  const attributes = `data-example-value="${escape(field.id)}" aria-label="${escape(field.label)}"`;
  let control;
  const undeclaredChoice = field.allowedValues && present && value !== null && !field.allowedValues.includes(value);
  if (field.allowedValues) control = `<label>${escape(field.label)}<select ${attributes}><option value="" ${!displayed || value === null ? 'selected' : ''}>${value === null && displayed ? 'Adapter-defined empty value' : 'No override'}</option>${undeclaredChoice ? `<option value="__current__" selected disabled>${escape(configurationStringText(value))} · not in current declared choices</option>` : ''}${field.allowedValues.map((option, index) => `<option value="${index}" ${displayed && option === value ? 'selected' : ''}>${escape(option)}</option>`).join('')}</select></label>`;
  else if (field.type === 'select') control = `<label>${escape(field.label)}<select ${attributes}>${field.options.map(option => `<option ${option === value ? 'selected' : ''}>${escape(option)}</option>`).join('')}</select></label>`;
  else if (field.type === 'checkbox') control = `<label class="parameter-checkbox"><input type="checkbox" ${attributes} ${value ? 'checked' : ''}>${escape(field.label)}</label>`;
  else if (state.connected && field.type === 'text') control = `<label>${escape(field.label)}${stringField(attributes, value)}</label>`;
  else control = `<label>${escape(field.label)}<input type="${escape(field.type)}" ${attributes} value="${escape(value ?? '')}" ${field.min !== undefined ? `min="${escape(field.min)}"` : ''} ${field.max !== undefined ? `max="${escape(field.max)}"` : ''} step="${field.integer ? '1' : 'any'}" ${state.connected || field.nullable ? '' : 'required'}></label>`;
  if (administrative) return `${control}${field.nullable ? `<label class="parameter-checkbox"><input type="checkbox" data-administrative-null="${escape(field.id)}" ${value === null ? 'checked' : ''}>${escape(field.nullDescription)}</label>` : ''}`;
  if (!state.connected) return control;
  return `<div class="parameter-override">${control}<div class="parameter-toolbar"><small>${present ? value === null ? 'Adapter-defined empty value requested' : 'Explicit override' : inherited.available ? value === null ? 'Inherited configuration: no value requested' : 'Inherited requested configuration' : escape(inherited.reason || 'Configured value unavailable; no explicit override')}</small>${field.type !== 'number' ? `<button type="button" data-unset-parameter="${escape(field.id)}" title="Remove draft override" aria-label="Remove draft override" ${present ? '' : 'hidden'}>×</button>` : ''}</div></div>`;
}

function parameterOwner() {
  return state.activeSession ? executionIdentity(state).owner : document.querySelector('#experimenter-select').value;
}
function entryFor(control) {
  const occurrence = control?.closest('[data-parameter-occurrence]')?.dataset.parameterOccurrence;
  const entry = occurrence ? parameterEntries(state).find(item => item.step.id === occurrence) : applicableParameters(state);
  return entry?.configuration ? {...entry, update: patch => updateExperiment(state, entry.step, null, patch)} : null;
}

export function renderParameters() {
  const disclosureStates = new Map([...panel.querySelectorAll('[data-disclosure-key]')].map(element => [element.dataset.disclosureKey, element.open]));
  const entries = parameterEntries(state), protocol = executionProtocol(state);
  panel.innerHTML = `<div class="view-heading"><div><h2 id="heading-parameters">Parameters</h2>${protocol ? `<p>Protocol: ${escape(protocol.name)}</p>` : ''}</div>${protocol ? '<button type="button" class="dialog-button" data-save-session-template>Save Session Template</button>' : ''}</div>
    <div class="parameter-toolbar"><button type="button" data-parameter-expand>Expand all</button><button type="button" data-parameter-collapse>Collapse all</button></div>
    <div class="parameter-procedure">${entries.map(({step, configuration, devices: pool}, index) => {
      if (!configuration) return `<section class="parameter-step parameter-step-structural"><h3>${protocol ? `Step ${index + 1} — ` : ''}${escape(step.name)}</h3></section>`;
      const capabilities = [...step.required, ...step.optional];
      const configurable = devices.filter(device => (pool.includes(device.id) || configuration.participants.includes(device.id))
        && (!capabilities.length || device.capabilities.some(capability => capabilities.includes(capability)) || configuration.participants.includes(device.id))
        && (deviceExamples[device.id]?.fields?.some(field => field.adjustmentScope !== 'administrator') || device.declaration?.scientific_products?.length));
      const participants = devices.filter(device => configuration.participants.includes(device.id));
      return `<section class="parameter-step" data-parameter-occurrence="${escape(step.id)}" style="--parameter-columns:${Math.max(1, configurable.length)}">
        <fieldset class="parameter-fields" data-parameter-fields><div class="parameter-step-heading">${protocol ? `<h3>Step ${index + 1} — ${escape(step.name)}</h3>` : `<label>Experiment name${stringField('data-framework-field="experimentId"', configuration.experimentId)}</label>`}<label>Duration (s)<input type="number" data-experiment-duration value="${escape(configuration.durationSeconds ?? '')}" min="0" step="any" required></label></div>
        <div class="parameter-device-columns">${configurable.map(device => `<details class="parameter-section parameter-device" data-disclosure-key="${escape(JSON.stringify([step.id, device.id]))}" open><summary>${escape(device.name)}</summary><div class="parameter-section-body">${(deviceExamples[device.id]?.fields || []).map(field => parameterField(field, configuration.values[field.id], Object.hasOwn(configuration.values, field.id), configuredParameterValue(state, device, field, state.activeSession?.sessionId || null))).join('')}${(device.declaration?.scientific_products || []).map(product => {const output = {source_node_id: device.nodeId, source_device_id: device.deviceId, data_product_id: product.data_product_id}; return `<label class="parameter-checkbox"><input type="checkbox" data-scientific-output="${escape(JSON.stringify(output))}" ${configuration.outputs?.some(item => scientificOutputIdentity(item) === scientificOutputIdentity(output)) ? 'checked' : ''}>${escape(product.data_product_id)}</label>`;}).join('')}</div></details>`).join('')}</div>
        ${state.connected ? `<details class="parameter-section parameter-storage" data-disclosure-key="${escape(JSON.stringify([step.id, 'storage']))}"><summary>Storage budgets</summary><div class="parameter-section-body"><div data-expected-size role="status"></div><label>Preservation budget (bytes)<input type="number" min="0" step="1" data-framework-field="preservationBudget" value="${escape(configuration.preservationBudget ?? '')}"></label>${[...new Set(participants.map(device => device.nodeId))].map(node => `<label>${escape(node)} recording budget (bytes)<input type="number" min="0" step="1" data-recording-budget="${escape(node)}" value="${escape(configuration.recordingBudgets?.[node] ?? '')}"></label>`).join('')}</div></details>` : ''}</fieldset>
        <details class="personal-template-area" data-disclosure-key="${escape(JSON.stringify([step.id, 'template']))}"><summary>Save personal Experiment Template</summary><form data-personal-experiment-template><label>Personal template name<input name="templateName" required></label><button type="submit">Save</button><button type="button" data-remove-experiment-template ${state.connected ? '' : 'hidden'}>Remove</button></form></details></section>`;
    }).join('')}</div><p id="parameter-feedback" role="status">${escape(message)}</p>`;
  for (const control of panel.querySelectorAll('[data-string-value]')) configurationStringEditor(control,
    control.hasAttribute('data-invalid-string') ? {invalidString: control.value} : control.value ? parseConfigurationString(control.value) : '');
  for (const control of panel.querySelectorAll('[data-example-value]')) {
    const field = Object.values(deviceExamples).flatMap(device => device.fields).find(item => item.id === control.dataset.exampleValue);
    const configuration = entryFor(control)?.configuration;
    if (field && configuration && Object.hasOwn(configuration.values, field.id)) control.setCustomValidity(parameterIssue(field, configuration.values[field.id]));
  }
  for (const control of panel.querySelectorAll('[data-experiment-duration]')) control.setCustomValidity(parameterIssue(
    {type: 'number', label: 'Duration', exclusiveMin: 0}, entryFor(control).configuration.durationSeconds));
  renderDeviceValidationSettings(); renderSynchronizationSettings(); renderAdministrativeSettings(); renderNativeArtifactIdentification(); updateTemplateRemoval();
  for (const element of panel.querySelectorAll('[data-disclosure-key]')) if (disclosureStates.has(element.dataset.disclosureKey)) element.open = disclosureStates.get(element.dataset.disclosureKey);
  for (const entry of entries) if (entry.configuration) renderStorageEstimate(entry.configuration);
  state.actions.syncControls?.();
}

function saveSessionTemplate() {
  const protocol = executionProtocol(state);
  if (!protocol) return;
  parameterEntries(state);
  const configurations = procedureConfiguration(state), revision = catalogClient.snapshot?.revision;
  const dialog = document.createElement('dialog'); dialog.className = 'catalog-dialog';
  dialog.innerHTML = '<form><h2>Save Session Template</h2><label>Name<input name="name" required></label><p role="status"></p><div class="catalog-dialog__actions"><button type="button" data-dialog-dismiss>Cancel</button><button type="submit" class="dialog-button">Save</button></div></form>';
  dialog.querySelector('[data-dialog-dismiss]').onclick = () => dialog.close();
  dialog.addEventListener('close', () => dialog.remove());
  dialog.addEventListener('invalid', event => recordInvalidControl('save_catalog', event.target), true);
  dialog.querySelector('form').onsubmit = async event => {
    event.preventDefault();
    const owner = parameterOwner(), name = event.target.elements.name.value.trim();
    const existing = state.templates.find(item => item.protocol === protocol.id && item.owner === owner && item.name.toLocaleLowerCase() === name.toLocaleLowerCase());
    const context = state.activeSession || state;
    const template = {id: existing?.id || catalogId(), projectId: protocol.projectId, protocol: protocol.id,
      owner, name, description: existing?.description || '', included: clone(context.included), devices: clone(context.selectedDevices), configurations};
    const button = event.target.querySelector('[type="submit"]'); button.disabled = true;
    try {
      if (state.connected) {
        await putCatalog('templates', template, owner, revision);
        state.templates = clone(catalogClient.snapshot.catalog.templates);
      } else if (existing) state.templates[state.templates.indexOf(existing)] = template;
      else state.templates.push(template);
      state.actions.recordActivity?.('save_catalog'); dialog.close();
    } catch (error) {dialog.querySelector('[role="status"]').textContent = error.message; state.actions.recordActivity?.('save_catalog', error.message, error.catalogStatus);}
    finally {button.disabled = false;}
  };
  document.body.append(dialog); dialog.showModal();
}

export function renderStorageEstimate(configuration) {
  const entry = parameterEntries(state).find(item => item.configuration === configuration);
  const card = [...panel.querySelectorAll('[data-parameter-occurrence]')].find(item => item.dataset.parameterOccurrence === entry?.step.id);
  if (!card) return;
  card.querySelectorAll('[data-storage-estimate-note], [data-storage-automatic]').forEach(e => e.remove());
  const estimate = experimentStorageEstimate(state, configuration), result = estimate?.result;
  const bytes = value => {
    if (!Number.isSafeInteger(value) || value < 0) return 'Unavailable';
    const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB'];
    let amount = value, unit = 0;
    while (amount >= 1024 && unit < units.length - 1) { amount /= 1024; unit++; }
    return `${amount.toLocaleString(undefined, {maximumFractionDigits: 2})} ${units[unit]}`;
  };
  const target = card.querySelector('[data-expected-size]');
  const unavailable = result?.expected_bytes == null
    ? result?.recording?.flatMap(r => r.unavailable || []).join('; ') : '';
  if (target) target.textContent = `Expected size: ${estimate?.pending ? 'Calculating…' : bytes(result?.expected_bytes)}${estimate?.error || unavailable ? ` · ${estimate?.error || unavailable}` : ''}`;
  const inputs = [...card.querySelectorAll('[data-recording-budget], [data-framework-field="preservationBudget"]')];
  for (const input of inputs) {
    input.required = false; input.min = '0';
    const minimum = input.dataset.recordingBudget
      ? result?.recording?.find(r => r.node_id === input.dataset.recordingBudget)?.estimated_bytes
      : result?.preservation?.available ? Math.max(0, ...result.preservation.destinations.map(d => d.required_bytes)) : null;
    const value = input.dataset.recordingBudget ? configuration.recordingBudgets?.[input.dataset.recordingBudget] : configuration.preservationBudget;
    const explicit = value != null || input.validity.badInput;
    const label = input.closest('label'); label.dataset.storageBudget = '';
    label.hidden = false;
    // Calculated display values remain inherited, never working overrides.
    if (!explicit) input.value = minimum == null ? '' : String(minimum);
    input.placeholder = minimum == null ? 'Explicit budget required' : String(minimum);
    if (minimum != null) input.min = String(minimum);
    const note = document.createElement('small');
    note.dataset.storageEstimateNote = '';
    note.textContent = explicit ? 'Explicit override' : minimum == null ? 'Automatic estimate unavailable' : `Automatic: ${bytes(minimum)}`;
    input.after(note);
    if (explicit) {
      const automatic = document.createElement('button');
      automatic.dataset.storageAutomatic = '';
      automatic.type = 'button'; automatic.textContent = 'Calculate value';
      automatic.disabled = minimum == null;
      automatic.onclick = () => {
        const context = entryFor(input);
        if (!context || document.documentElement.dataset.controlMode !== 'controlling') return;
        if (input.dataset.recordingBudget) {
          const recordingBudgets = {...configuration.recordingBudgets}; delete recordingBudgets[input.dataset.recordingBudget];
          context.update({recordingBudgets});
        } else context.update({preservationBudget: null});
        renderParameters(); state.actions.syncControls?.();
      };
      input.after(automatic);
    }
  }
}

panel.addEventListener('click', event => {
  if (event.target.closest('[data-save-session-template]')) {saveSessionTemplate(); return;}
  const override = event.target.closest('[data-unset-parameter]');
  if (override) {
    const context = entryFor(event.target);
    if (!context) return;
    const values = {...context.configuration.values};
    delete values[override.dataset.unsetParameter];
    context.update({values}); message = ''; renderParameters(); return;
  }
  if (event.target.closest('[data-parameter-expand], [data-parameter-collapse]')) {
    const open = !!event.target.closest('[data-parameter-expand]');
    panel.querySelectorAll('.parameter-section').forEach(section => { section.open = open; });
  }
});
function updateParameterWorking(event) {
  const control = event.target;
  if (control.id === 'device-validation-maximum') {
    try {
      state.deviceValidationMaximumSeconds = control.value === '' ? null : configurationNumber(control.value);
      if (control.validity.badInput) throw new Error('Invalid numeric input.');
      control.setCustomValidity(parameterIssue({type: 'number', label: 'Device Validation maximum', exclusiveMin: 0}, state.deviceValidationMaximumSeconds));
    } catch (error) {
      state.deviceValidationMaximumSeconds = control.value || null;
      control.setCustomValidity(error.message);
    }
    return;
  }
  if (control.closest('[data-administrative-device]')) return;
  const view = entryFor(control);
  if (!view) return;
  if (control.matches('[data-personal-experiment-template] [name="templateName"]')) {
    return;
  }
  if (!control.matches('[data-experiment-duration], [data-example-value], [data-framework-field], [data-recording-budget], [data-scientific-output]')) return;
  try {
    const definition = control.dataset.exampleValue
      ? Object.values(deviceExamples).flatMap(device => device.fields).find(field => field.id === control.dataset.exampleValue) : null;
    let numeric = null, inputError = null, stringValue;
    if (control.hasAttribute('data-configuration-string')) {
      try { stringValue = readConfigurationString(control); }
      catch (error) { stringValue = {invalidString: control.value}; inputError = error; }
      control.setCustomValidity(inputError ? 'Invalid exact-character representation.' : '');
    }
    if (control.type === 'number' && control.validity.badInput) {
      numeric = 'Invalid numeric input';
      inputError = new Error('Invalid numeric input. Enter a finite value representable by this GUI.');
    } else if (control.type === 'number' && control.value !== '') {
      const integer = Boolean(definition?.integer || control.dataset.recordingBudget || control.dataset.frameworkField === 'preservationBudget');
      try { numeric = configurationNumber(control.value, integer); }
      catch (error) { numeric = control.value; inputError = error; }
    }
    if (control.hasAttribute('data-experiment-duration')) {
      const issue = parameterIssue({type: 'number', label: 'Duration', exclusiveMin: 0}, numeric);
      control.setCustomValidity(inputError?.message || issue);
      if (issue && !inputError) inputError = new Error(issue);
      view.update({durationSeconds: numeric});
    }
    else if (control.dataset.frameworkField) view.update({ [control.dataset.frameworkField]: control.type === 'number' ? numeric : stringValue });
    else if (control.dataset.recordingBudget) view.update({ recordingBudgets: { ...view.configuration.recordingBudgets, [control.dataset.recordingBudget]: numeric } });
    else if (control.dataset.scientificOutput) {
      const output = JSON.parse(control.dataset.scientificOutput);
      const outputs = (view.configuration.outputs || []).filter(item => scientificOutputIdentity(item) !== scientificOutputIdentity(output));
      if (control.checked) outputs.push(output);
      view.update({ outputs });
    }
    else if (control.dataset.exampleValue) {
      const values = { ...view.configuration.values };
      if (definition?.allowedValues) {
        if (control.value === '') delete values[control.dataset.exampleValue];
        else values[control.dataset.exampleValue] = definition.allowedValues[Number(control.value)];
      }
      else if (state.connected && control.type === 'number' && control.value === '' && !inputError) delete values[control.dataset.exampleValue];
      else values[control.dataset.exampleValue] = control.hasAttribute('data-configuration-string') ? stringValue : control.type === 'checkbox' ? control.checked : control.type === 'number' ? numeric : control.value;
      const issue = Object.hasOwn(values, control.dataset.exampleValue) ? parameterIssue(definition, values[control.dataset.exampleValue]) : '';
      control.setCustomValidity(inputError?.message || issue);
      if (issue && !inputError) inputError = new Error(issue);
      view.update({ values });
      if (state.connected) {
        const toolbar = control.closest('label').nextElementSibling;
        toolbar.querySelector('small').textContent = Object.hasOwn(values, control.dataset.exampleValue) ? values[control.dataset.exampleValue] === null ? 'Adapter-defined empty value requested' : 'Explicit override' : 'No explicit override';
        const unset = toolbar.querySelector('[data-unset-parameter]');
        if (unset) unset.hidden = !Object.hasOwn(values, control.dataset.exampleValue);
      }
    }
    message = inputError ? `Invalid configuration value: ${inputError.message}` : '';
    state.actions.syncControls?.();
    state.parameterEstimateOccurrence = view.step.id;
    state.actions.refreshExpectedSize?.();
    if (control.matches('[data-recording-budget], [data-framework-field="preservationBudget"]')) renderStorageEstimate(view.configuration);
  } catch (error) { message = error.message; state.actions.recordActivity?.('validate_parameters', error.message); }
  panel.querySelector('#parameter-feedback').textContent = message;
}
panel.addEventListener('input', updateParameterWorking);
panel.addEventListener('change', event => { if (event.target.type === 'checkbox' || event.target.tagName === 'SELECT') updateParameterWorking(event); });
panel.addEventListener('submit', async event => {
  if (event.target.matches('[data-native-artifact]')) {
    event.preventDefault();
    const form = event.target, fields = form.elements;
    if (!form.reportValidity()) return;
    const button = form.querySelector('button'); button.disabled = true;
    try {
      const result = await state.actions.registerNativeArtifact({...JSON.parse(fields.source.value),
        experiment_id: fields.experiment.value, path: fields.path.value,
        details: {recording_id: fields.recording.value, capture_id: fields.capture.value},
        finalization_confirmed: fields.finalized.checked});
      message = result.error || `Native file registration: ${result.status}.`;
    } catch (error) { message = error.message; }
    finally {button.disabled = false;}
    panel.querySelector('#parameter-feedback').textContent = message;
    return;
  }
  if (!event.target.matches('[data-personal-experiment-template]')) return;
  event.preventDefault();
  const context = entryFor(event.target), card = event.target.closest('[data-parameter-occurrence]');
  const invalid = [...card.querySelectorAll('[data-parameter-fields] input, [data-parameter-fields] select, [data-parameter-fields] textarea')].find(control => !control.checkValidity());
  if (!context || invalid) {invalid?.reportValidity(); return;}
  const button = event.target.querySelector('[type="submit"]'); button.disabled = true;
  const revision = catalogClient.snapshot?.revision;
  try {
    // Construct the reusable snapshot without temporarily replacing working values.
    const owner = parameterOwner(), name = event.target.elements.templateName.value.trim();
    const template = saveExperimentTemplate(state, context.step, null, name, owner);
    if (state.connected) {await putCatalog('experimentTemplates', template, owner, revision); state.experimentTemplates = clone(catalogClient.snapshot.catalog.experimentTemplates);}
    message = `Saved personal Experiment Template “${name}”.`; state.actions.recordActivity?.('save_catalog');
  } catch (error) {message = error.message; state.actions.recordActivity?.('save_catalog', error.message, error.catalogStatus);}
  finally {button.disabled = false;}
  panel.querySelector('#parameter-feedback').textContent = message;
});

document.addEventListener('gui-section-changed', event => { if (event.detail === 'parameters') renderParameters(); });
renderParameters();
document.addEventListener('gui-administrator-changed', renderParameters);
