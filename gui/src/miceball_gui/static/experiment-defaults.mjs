// Explicit browser-local fictional defaults, never connected adapter definitions.
export const exampleDevices = {
  orca: { acquisition: true, fields: [{ id: 'orca.exposure', label: 'Example exposure (ms)', type: 'number', value: 10, min: 1, max: 1000 }, { id: 'orca.trigger', label: 'Example trigger mode', type: 'select', value: 'Internal', options: ['Internal', 'External'] }] },
  logitech: { acquisition: true, fields: [{ id: 'logitech.rate', label: 'Example frame rate (Hz)', type: 'number', value: 30, min: 1, max: 60 }] },
  extra: { acquisition: true, fields: [{ id: 'extra.rate', label: 'Example frame rate (Hz)', type: 'number', value: 20, min: 1, max: 60 }] },
  display: { acquisition: false, fields: [{ id: 'display.pattern', label: 'Example stimulus', type: 'select', value: 'Uniform', options: ['Uniform', 'Grating'] }] },
  reward: { acquisition: false, fields: [{ id: 'reward.pulse', label: 'Example pulse duration (ms)', type: 'number', value: 15, min: 1, max: 100 }] },
  holograph: { acquisition: false, fields: [{ id: 'holograph.enabled', label: 'Example stimulation enabled', type: 'checkbox', value: true }] },
};
export const operationExamples = {
  initial: { name: 'Standard initial imaging', durationSeconds: 120, participants: ['orca'] },
  baseline: { name: 'Standard baseline', durationSeconds: 900, participants: ['orca', 'logitech'] },
  holo: { name: 'Standard stimulation', durationSeconds: 60, participants: ['orca', 'holograph'] },
  loop: { name: 'Standard closed-loop', durationSeconds: 1800, participants: ['orca', 'display', 'reward'] },
};
export function exampleConfiguration(operation) {
  const example = operationExamples[operation];
  if (!example) throw new Error('No Experiment demonstration configuration for this operation.');
  return { durationSeconds: example.durationSeconds, participants: [...example.participants], values: Object.fromEntries(Object.values(exampleDevices).flatMap(device => device.fields.map(field => [field.id, field.value]))) };
}
