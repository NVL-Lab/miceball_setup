import { clone, devices, preparedProtocol, preparedFreeOperation } from './protocol-demo.mjs';
import { configurationIdentity, configurationEqual } from './configuration-values.mjs';

export function applyControllerSnapshot(state, snapshot, {advance = false} = {}) {
  const previous = state.controllerSnapshot;
  state.controllerSnapshot = clone(snapshot);
  const config = snapshot.configuration;
  if (!snapshot.status.session_id || !config) { state.activeSession = null; return; }
  if (state.activeSession?.sessionId !== snapshot.status.session_id) {
    const plan = config.protocol_plan;
    const procedure = config.protocol_reference != null && plan?.protocol_id && Array.isArray(plan.steps)
      ? {id: plan.protocol_id, name: config.protocol_reference, steps: clone(plan.steps),
          included: clone(plan.included || []), templateId: plan.template_id || ''} : null;
    const parameters = config.session_parameters || {};
    state.activeSession = { connected: true, sessionId: snapshot.status.session_id,
      protocolId: procedure?.id ?? (config.protocol_reference == null ? null : 'unavailable-protocol'), protocols: procedure ? [clone(procedure)] : [],
      included: procedure?.included || procedure?.steps.filter(step => step.mandatory).map(step => step.id) || [], templateId: procedure?.templateId || '', selectedDevices: [], freeOperations: [], sessionDemo: procedure ? {[procedure.id]: {selectedId: procedure.steps.find(step => step.mandatory || procedure.included.includes(step.id))?.id, steps: {}}} : {},
      identity: { name: parameters.name || snapshot.status.session_id, date: parameters.date || '',
        experimenter: parameters.experimenter || 'Not recorded', owner: parameters.catalog_experimenter_id || parameters.experimenter || '',
        project: parameters.project || 'Not recorded', animal: parameters.animal || 'Not recorded' },
      sessionValues: clone(parameters), experimentTemplates: [], actions: state.actions,
      preparedOperation: procedure ? null : clone(state.submittedOperation || null) };
  }
  const context = state.activeSession;
  const reserved = new Set((config.expected_runtime_participants || []).filter(p => p.component_type === 'acquisition_node').map(p => p.component_id));
  context.selectedDevices = (config.selected_devices || []).flatMap(declaration => {
    const matches = devices.filter(device => reserved.has(device.nodeId) && configurationEqual(device.declaration, declaration));
    return matches.length === 1 ? [matches[0].id] : [];
  });
  // The Controller descriptors, not working edits or elapsed browser time, define executed attempts.
  const progress = context.sessionDemo[context.protocolId] ??= { selectedId: null, steps: {} };
  if (context.protocolId && previous?.status?.session_id === snapshot.status.session_id
      && previous.status.session_state === 'initialized' && snapshot.status.session_state === 'running') {
    progress.selectedId = context.protocols[0].steps.find(step => step.mandatory || context.included.includes(step.id))?.id;
  }
  const lifecycle = snapshot.status.experiment_lifecycle_evidence || [];
  // Monitoring follows executed chronology, independently of preparation selection.
  const latestStart = lifecycle.reduce((latest, event) => event.event_type === 'experiment_start'
    && (!latest || event.sequence > latest.sequence) ? event : latest, null);
  const monitoredId = snapshot.status.active_experiment_id ?? latestStart?.experiment_id;
  context.experimentMonitor = null;
  for (const descriptor of snapshot.experiments || []) {
    const steps = context.protocols[0]?.steps || context.freeOperations;
    let step = steps.find(item => progress.steps[item.id]?.attempts?.some(attempt => attempt.id === descriptor.experiment_id));
    if (!step && descriptor.details?.protocol_occurrence_id)
      step = steps.find(item => item.id === descriptor.details.protocol_occurrence_id);
    if (!step && context.protocolId === null && state.submittedExperiment?.experimentId === descriptor.experiment_id) step = steps.find(item => item.id === state.submittedExperiment.stepId);
    if (!step) {
      step = { id: `framework-${descriptor.experiment_id}`, name: descriptor.experiment_id, operation: 'acquisition',
        mandatory: true, required: [], optional: [], description: 'Controller Experiment readback' };
      // A missing application checklist is not reconstructed from a name-only protocol reference.
      if (context.protocolId === null) context.freeOperations.push(step);
    }
    const record = progress.steps[step.id] ??= { results: [], history: [], attempts: [], reviewReason: '' };
    let attemptIndex = record.attempts.findIndex(attempt => attempt.id === descriptor.experiment_id);
    if (attemptIndex < 0) { attemptIndex = record.attempts.length; record.attempts.push({id: descriptor.experiment_id}); }
    record.frameworkExperimentId = descriptor.experiment_id;
    const events = lifecycle.filter(event => event.experiment_id === descriptor.experiment_id);
    const last = events.at(-1)?.event_type || '';
    record.status = snapshot.status.active_experiment_id === descriptor.experiment_id ? 'running'
      : last.includes('fail') ? 'error' : last.includes('stop') || last.includes('complete') ? 'completed' : 'unavailable';
    const newlyExecuted = ['running', 'completed', 'error'].includes(record.status)
      && !['running', 'completed', 'error'].includes(record.attempts[attemptIndex].status);
    record.attempts[attemptIndex].status = record.status;
    record.history = lifecycle.filter(event => record.attempts.some(attempt => attempt.id === event.experiment_id))
      .map(event => `${event.experiment_id} / ${event.sequence}: ${event.event_type} · Session time ${Number.isFinite(event.session_time_s) ? event.session_time_s.toFixed(3) + ' s' : 'unavailable'}`);
    const executed = descriptor.configuration;
    if (executed) {
      const configuration = { durationSeconds: executed.duration_s,
        participants: Object.entries(executed.participating_devices || {}).flatMap(([node, ids]) => ids.map(id => configurationIdentity(node, id))),
        values: Object.fromEntries(Object.entries(executed.device_configurations || {}).flatMap(([node, entries]) => Object.entries(entries).flatMap(([device, values]) => Object.entries(values).map(([key, value]) => [configurationIdentity(node, device, key), value])))),
        experimentId: descriptor.experiment_id, recordingBudgets: clone(executed.recording_budgets || {}),
        preservationBudget: executed.preservation_budget_bytes, outputs: clone(descriptor.scientific_outputs || []) };
      const bundle = record.experiment ??= { working: clone(configuration), startingConfiguration: clone(configuration), editing: false, templateId: '', attempts: [] };
      bundle.attempts[attemptIndex] = configuration;
      // A short attempt can finish before its first GUI readback. Its accepted
      // configuration is still executed, even when no running frame was seen.
      if (newlyExecuted || record.status === 'running') bundle.editing = false;
      if (descriptor.experiment_id === monitoredId) context.experimentMonitor = {
        protocolId: context.protocolId, stepId: step.id, name: step.name, attemptId: descriptor.experiment_id,
        configuration, identity: context.identity };
    }
    progress.selectedId ??= step.id;
  }
  if (context.progressionReadback) applyApplicationProgression(state, context.progressionReadback);
  if (advance) advanceProtocolCompletion(state, previous, snapshot);
}

export function advanceProtocolCompletion(state, previous, snapshot) {
  if (!state.activeSession?.protocolId || previous?.instance_id !== snapshot.instance_id
      || previous.status?.session_id !== snapshot.status.session_id || !previous.control?.controlling
      || !snapshot.control?.controlling || previous.control.generation !== snapshot.control.generation) return;
  const lifecycle = snapshot.status.experiment_lifecycle_evidence || [];
  const boundary = Math.max(0, ...(previous.status.experiment_lifecycle_evidence || []).map(event => event.sequence));
  const completion = lifecycle.findLast(event => event.sequence > boundary && event.event_type === 'experiment_stop');
  if (!completion || lifecycle.findLast(event => event.experiment_id === completion.experiment_id) !== completion) return;
  const descriptor = snapshot.experiments.find(item => item.experiment_id === completion.experiment_id);
  if (descriptor?.details?.protocol_occurrence_id) selectNextUnresolvedStep(state, descriptor.details.protocol_occurrence_id);
}

export function applyApplicationProgression(state, readback) {
  const context = state.activeSession;
  if (!context || context.sessionId !== readback.session_id || context.protocolId === null) return;
  context.progressionReadback = clone(readback);
  const progress = context.sessionDemo[context.protocolId] ??= {selectedId: null, steps: {}};
  for (const record of Object.values(progress.steps)) {
    if (record.progressionDecision) {
      delete record.progressionDecision;
      delete record.recordedInputs;
      record.status = record.attempts?.at(-1)?.status || 'not-started';
    }
  }
  for (const decision of readback.decisions) {
    if (!context.protocols[0]?.steps.some(step => step.id === decision.occurrence_id)) continue;
    const record = progress.steps[decision.occurrence_id] ??= {results: [], history: [], attempts: [], reviewReason: ''};
    record.progressionDecision = clone(decision);
    if (decision.outcome !== null) record.status = decision.outcome;
    if (decision.input) record.recordedInputs = [{inputId: decision.decision_id, selection: clone(decision.input), outcome: 'accepted'}];
  }
  for (const item of readback.steps || []) {
    const record = progress.steps[item.occurrence_id] ??= {results: [], history: [], attempts: [], reviewReason: ''};
    record.fulfillment = clone(item);
    if (record.attempts?.at(-1)?.status === 'running') record.status = 'running';
    else if (item.reassessment) record.status = 'needs-review';
    else if (item.fulfilled) record.status = item.outcome;
    else if (record.status !== 'running') record.status = record.attempts?.at(-1)?.status === 'error' ? 'error' : 'not-started';
  }
}

export function selectNextUnresolvedStep(state, occurrence) {
  const context = executionContext(state), steps = executionSteps(state);
  const progress = context.sessionDemo?.[context.protocolId];
  const index = steps.findIndex(step => step.id === occurrence);
  const next = steps.slice(index + 1).find(step => (step.mandatory || context.included.includes(step.id))
    && !(progress.steps[step.id]?.fulfillment?.fulfilled
      ?? ['completed', 'satisfied', 'skipped', 'running'].includes(progress.steps[step.id]?.status)));
  if (index >= 0 && next) progress.selectedId = next.id;
}

export function activeProtocolPlan(state) {
  const protocol = preparedProtocol(state);
  if (!protocol) return {};
  return {protocol_id: protocol.id, template_id: state.templateId || null,
    included: clone(state.included), steps: protocol.steps.map(step => Object.fromEntries(
      ['id', 'name', 'operation', 'mandatory', 'required', 'optional', 'parameters', 'description', 'configuration']
        .filter(key => Object.hasOwn(step, key)).map(key => [key, clone(step[key])])))};
}

function freezeSnapshot(value) {
  if (value && typeof value === 'object') {
    Object.values(value).forEach(freezeSnapshot);
    Object.freeze(value);
  }
  return value;
}

// Before launch retain the editable preview; afterwards use one fixed context.
export function executionContext(state) {
  return state.activeSession || state;
}

export function executionProtocol(state) {
  const context = executionContext(state);
  return context.protocols.find(item => item.id === context.protocolId) || null;
}

export function executionSteps(state) {
  return executionProtocol(state)?.steps || executionContext(state).freeOperations || [];
}

export function launchSessionDemo(state, identity, sessionValues = {}) {
  if (state.connected) throw new Error('Connected launch requires Controller admission.');
  if (state.activeSession) throw new Error('A demonstration Session is already active. Reload to start another.');
  const protocol = preparedProtocol(state);
  if (!protocol && state.protocolId !== null) throw new Error('Select a protocol or None before launching the demonstration Session.');
  const protocolId = protocol?.id ?? null;
  const progress = protocol ? state.sessionDemo?.[protocolId] : null;
  if (Object.values(progress?.steps || {}).some(record => record.status === 'running')) {
    throw new Error('Finish the running preview simulation before launching a demonstration Session.');
  }
  const context = { sessionDemo: progress ? { [protocolId]: clone(progress) } : {} };
  if (!protocol) { context.freeOperations = []; context.preparedOperation = preparedFreeOperation(state); }
  const fixed = clone({ protocols: protocol ? [protocol] : [], protocolId, included: state.included, templateId: state.templateId,
    selectedDevices: state.selectedDevices, identity, sessionValues });
  for (const [key, value] of Object.entries(fixed)) {
    Object.defineProperty(context, key, { value: freezeSnapshot(value), enumerable: true });
  }
  for (const record of Object.values(context.sessionDemo[protocolId]?.steps || {})) {
    record.experiment?.attempts.forEach(freezeSnapshot);
  }
  // Reusable templates are a catalog, not the fixed execution configuration.
  if (state.experimentTemplates) context.experimentTemplates = state.experimentTemplates;
  state.activeSession = context;
  return context;
}
