import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createDemo } from '../src/miceball_gui/static/protocol-demo.mjs';
import { launchSessionDemo } from '../src/miceball_gui/static/session-context.mjs';
import { selectedStepContext, actOnSessionStep, sessionProgress } from '../src/miceball_gui/static/session-demo.mjs';
import { experimentView, updateExperiment } from '../src/miceball_gui/static/experiment-demo.mjs';
import {monitoredExperiment} from '../src/miceball_gui/static/session-demo.mjs';
import { formatCalendarDate } from '../src/miceball_gui/static/calendar-date.mjs';
import { createAnimalCatalog } from '../src/miceball_gui/static/animal-demo.mjs';

test('one Parameters workspace retains values before and after launch', () => {
  const state = createDemo();
  const {step, record} = selectedStepContext(state);
  updateExperiment(state, step, record, {durationSeconds: 321});
  const configuration = experimentView(state, step, record).configuration;
  launchSessionDemo(state, {});
  assert.equal(experimentView(state, step, record).configuration, configuration);
  assert.equal(configuration.durationSeconds, 321);
});

test('executing configuration wins over mutable working values and other selected steps', () => {
  const state = createDemo();
  launchSessionDemo(state, {});
  const { step, record } = selectedStepContext(state);
  updateExperiment(state, step, record, { durationSeconds: 321 });
  actOnSessionStep(state, step.id, 'run');
  updateExperiment(state, step, record, {durationSeconds: 999});
  state.selectedDevices = [];
  sessionProgress(state).selectedId = state.activeSession.protocols[0].steps[1].id;
  assert.equal(monitoredExperiment(state).monitor.configuration.durationSeconds, 321);
  updateExperiment(state, step, record, {durationSeconds: 50});
  assert.equal(monitoredExperiment(state).monitor.configuration.durationSeconds, 321);
});

test('mouse and Session calendar dates use YYYYMMDD without rewriting timestamps or ISO storage', () => {
  assert.equal(formatCalendarDate('2026-10-30'), '20261030');
  assert.equal(formatCalendarDate('20261030'), '20261030');
  assert.equal(formatCalendarDate('Aug 24, 2026'), '20260824');
  assert.equal(formatCalendarDate('2026-10-30T12:30:00Z'), '2026-10-30T12:30:00Z');
  assert.equal(formatCalendarDate('Not set'), 'Not set');
  const animal = createAnimalCatalog().get('M1023');
  assert.equal(animal.date_of_birth, 'Sep 16, 2026');
  assert.equal(formatCalendarDate(animal.date_of_birth), '20260916');
});
