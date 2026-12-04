import {clone, operations} from './protocol-demo.mjs';
import {executionContext, executionProtocol} from './session-context.mjs';

// The sole editable owner. Accepted procedure and execution descriptors are inputs
// for first initialization only, never destinations for working edits.
export function parameterWorkspace(state) {
  const protocol = executionProtocol(state);
  const identity = protocol?.id ?? null;
  if (!state.parameterWorkspace || state.parameterWorkspace.protocolId !== identity) {
    const initial = state.activeSession ? state.controllerSnapshot?.configuration?.protocol_plan?.initial_configurations : null;
    state.parameterWorkspace = {protocolId: identity, configurations: clone(initial || {}), free: null};
  }
  return state.parameterWorkspace;
}

export function parameterSteps(state) {
  const protocol = executionProtocol(state);
  if (protocol) return protocol.steps;
  const context = executionContext(state);
  const selected = context.freeOperations?.find(step => step.id === context.sessionDemo?.[null]?.selectedId);
  const operation = selected || state.setupOperation || operations.find(item => item.type === 'Experiment' && !item.unavailable);
  return operation ? [{...operation, id: selected?.id || 'free', operation: operation.operation || operation.id,
    required: operation.required || [], optional: operation.optional || [], mandatory: true}] : [];
}

export function procedureConfiguration(state) {
  const configurations = parameterWorkspace(state).configurations;
  return Object.fromEntries(parameterSteps(state).filter(step => Object.hasOwn(configurations, step.id))
    .map(step => [step.id, clone(configurations[step.id])]));
}

export function nextExperimentName(base, used) {
  if (!used.has(base)) return base;
  let index = 1, candidate;
  do { candidate = `${base}_repeat${index === 1 ? '' : '_' + index}`; index++; } while (used.has(candidate));
  return candidate;
}

export function experimentNameIssue(name) {
  // experiment_id is a single path component on all supported platforms.
  if (typeof name !== 'string' || !name.trim() || /[<>:"/\\|?*\u0000-\u001f]/u.test(name)
      || /[. ]$/u.test(name) || /^(?:\.{1,2}|CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?$/iu.test(name))
    return 'Use a nonblank Experiment name that is a safe single filename component.';
  return '';
}
