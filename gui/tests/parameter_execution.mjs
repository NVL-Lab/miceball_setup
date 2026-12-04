import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
const page = await browser.newPage({viewport: {width: 1440, height: 1000}}), errors = [];
page.on('pageerror', error => errors.push(error.message));
const origin = process.env.MICEBALL_BROWSER_ORIGIN;
const section = name => page.evaluate(name => document.dispatchEvent(new CustomEvent('gui-section', {detail: name})), name);
const card = () => page.locator('[data-parameter-occurrence="one"]');
try {
  await page.goto(origin); await page.locator('#connection-state').filter({hasText: 'View Only'}).waitFor();
  await page.locator('#take-over').click(); await page.locator('#connection-state').filter({hasText: 'Controlling'}).waitFor();
  await page.locator('#load-inventory').click(); await page.locator('#session-device-list input').check();
  await page.locator('.session-identity-grid textarea[data-configuration-string]').fill('Parameter capture');
  await page.locator('.session-identity-grid input[type="number"]').fill('1');
  for (const [kind, name] of [['experimenter', 'Scientist'], ['project', 'Study'], ['animal', 'A1']]) {
    await page.selectOption('#' + kind + '-select', '__new_' + kind);
    await page.locator('#catalog-fields [name="' + (kind === 'project' ? 'project_name' : kind === 'animal' ? 'animal_id' : 'name') + '"]').fill(name);
    if (kind === 'project') await page.locator('#catalog-fields [name="primary_experimenter"]').selectOption({label: 'Scientist'});
    if (kind === 'animal') for (const [field, value] of Object.entries({animal_name: 'Animal', species: 'Mouse', strain: 'Lab', date_of_birth: '2026-01-01'}))
      await page.locator('#catalog-fields [name="' + field + '"]').fill(value);
    await page.locator('#catalog-save').click(); await page.locator('#catalog-dialog').waitFor({state: 'hidden'});
  }
  const actor = await page.locator('#experimenter-select').inputValue(), projectId = await page.locator('#project-select').inputValue();
  const snapshot = await (await page.request.get(origin + '/api/catalog')).json();
  const protocol = {id: 'procedure', owner: actor, projectId, name: 'Procedure', protected: false, description: '', steps:
    ['one', 'two'].map((id, index) => ({id, name: index ? 'later' : 'baseline', operation: 'acquisition', type: 'Experiment', mandatory: true, required: [], optional: []}))};
  const response = await page.request.post(origin + '/api/catalog', {headers: {Origin: origin}, data: {collection: 'protocols', actor, record: protocol, expected_revision: snapshot.revision}});
  assert.equal(response.status(), 200, await response.text());
  await page.evaluate(async () => (await import('/catalog-client.mjs')).loadCatalog());
  await page.selectOption('#protocol-select', 'procedure');
  await page.locator('#artifact-destination').selectOption('default');
  await section('parameters');
  await card().locator('[data-experiment-duration]').fill('30');
  await card().getByRole('spinbutton', {name: 'fps', exact: true}).fill('30');
  await card().locator('.parameter-storage').evaluate(element => element.open = true);
  await card().locator('[data-framework-field="preservationBudget"]').fill('1000000');
  await card().locator('[data-scientific-output]').check();
  await card().locator('.personal-template-area > summary').click();
  await card().locator('[name="templateName"]').fill('Initial camera');
  await card().locator('[data-personal-experiment-template] [type="submit"]').click();
  await page.locator('#parameter-feedback').filter({hasText: 'Saved personal Experiment Template'}).waitFor();
  const standalone = (await (await page.request.get(origin + '/api/catalog')).json()).catalog.experimentTemplates[0];
  assert.equal(standalone.configuration.values[JSON.stringify(['node', 'device', 'fps'])], 30);
  await section('setup'); await page.locator('.launch-session-demo').click();
  await page.waitForFunction(async () => {
    const {state} = await import('/protocol-setup.js'), {activities} = await import('/activity-history.mjs');
    return state.controllerSnapshot?.status.session_state === 'running'
      && activities.findLast(item => item.operation === 'launch_session')?.continuationPending === false;
  });
  await section('session');
  await page.locator('[data-session-step="two"]').click();
  await page.locator('#experiment-template-select').selectOption(standalone.id);
  await page.locator('[data-load-experiment-template]').click();
  await page.locator('[data-confirm-template-load]').click();
  await section('parameters');
  const future = page.locator('[data-parameter-occurrence="two"]');
  assert.equal(await future.getByRole('spinbutton', {name: 'fps', exact: true}).inputValue(), '30');
  await future.getByRole('spinbutton', {name: 'fps', exact: true}).fill('45');
  assert.equal((await (await page.request.get(origin + '/api/catalog')).json()).catalog.experimentTemplates[0].configuration.values[JSON.stringify(['node', 'device', 'fps'])], 30);
  assert.equal(await card().getByRole('spinbutton', {name: 'fps', exact: true}).inputValue(), '30');
  await section('session'); await page.locator('[data-session-step="one"]').click();
  // Participation remains in the existing Session interface.
  await page.locator('.experiment-additional-devices').evaluate(element => element.open = true);
  await page.locator('[data-session-experiment-device]').first().check();
  await section('parameters'); await card().locator('.parameter-storage').evaluate(element => element.open = true); await card().locator('[data-recording-budget]').fill('1000000');
  await section('session'); await page.locator('[data-launch-experiment]:enabled').click();
  await section('parameters'); await card().getByRole('spinbutton', {name: 'fps', exact: true}).fill('60');
  console.log('pending-edited');
  await page.waitForFunction(async () => {
    const {state} = await import('/protocol-setup.js'); return state.controllerSnapshot?.status.active_experiment_id === 'baseline';
  });
  await page.locator('#panel-experiment').waitFor({state: 'visible'});
  await section('parameters');
  await card().getByRole('spinbutton', {name: 'fps', exact: true}).fill('90');
  console.log('active-edited');
  await section('experiment'); await page.locator('[data-stop-experiment]').click(); await page.locator('[data-confirm-stop]').click();
  await page.waitForFunction(async () => !(await import('/protocol-setup.js')).state.controllerSnapshot.status.active_experiment_id);
  await page.waitForFunction(async () => {
    const {state} = await import('/protocol-setup.js'), {activities} = await import('/activity-history.mjs');
    return activities.findLast(item => item.operation === 'stop_launched_experiment')?.status === 'succeeded'
      && !state.controllerSnapshot.pending_operations.length
      && state.activeSession.sessionDemo.procedure.steps.one.fulfillment?.fulfilled;
  });
  await section('session');
  await page.locator('[data-session-step="two"][aria-pressed="true"]').waitFor();
  await page.locator('[data-session-step="one"]').click();
  await page.locator('[data-session-step="one"][aria-pressed="true"]').waitFor();
  await page.locator('[data-prepare-experiment]').click();
  await page.locator('[data-launch-experiment]:enabled').click();
  await page.waitForFunction(async () => (await import('/protocol-setup.js')).state.controllerSnapshot.status.active_experiment_id === 'baseline_repeat');
  await section('experiment'); await page.locator('[data-stop-experiment]').click(); await page.locator('[data-confirm-stop]').click();
  await page.waitForFunction(async () => !(await import('/protocol-setup.js')).state.controllerSnapshot.status.active_experiment_id);
  assert.deepEqual(errors, []);
  await page.waitForFunction(async () => {
    const {activities} = await import('/activity-history.mjs'), {state} = await import('/protocol-setup.js');
    return activities.findLast(item => item.operation === 'stop_launched_experiment')?.status === 'succeeded'
      && !state.controllerSnapshot.pending_operations.length;
  });
} catch (error) {console.error(errors); console.error(await page.locator('body').innerText()); throw error;}
finally {await browser.close();}
