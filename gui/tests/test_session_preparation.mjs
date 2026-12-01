import {returnFromParameters} from './parameter_navigation.mjs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
const page = await browser.newPage();
const requests = [], errors = [];
const replies = [];
const echoedKnownPlans = [];
let latest, lastState;
async function fillIdentity() {
  await page.locator('#experimenter-select').selectOption('scientist');
  await page.locator('#project-select').selectOption('project');
  await page.locator('#animal-select').selectOption('animal');
  await page.locator('.session-identity-grid textarea').fill('Reconstruction validation');
  await page.locator('.session-identity-grid input[type="date"]').fill('2026-12-01');
  await page.locator('.session-identity-grid input[type="number"]').fill('1');
}
page.on('pageerror', error => errors.push(error.message));
page.on('websocket', socket => {
  socket.on('framesent', frame => {
    try { requests.push(JSON.parse(frame.payload)); } catch (_) {}
  });
  socket.on('framereceived', frame => {
    try {
      const response = JSON.parse(frame.payload);
      if (response.result?.error || response.error) replies.push(response);
      const details = response.result?.outcome?.details;
      const submitted = requests.find(request => request.id === response.id);
      if (submitted?.operation === 'read_controller_state' && submitted.parameters.known_session_id
          && details?.configuration && Object.hasOwn(details.configuration, 'protocol_plan'))
        echoedKnownPlans.push(response.id);
      if (details?.configuration && !Object.hasOwn(details.configuration, 'protocol_plan')
          && details.status?.session_id === latest?.status?.session_id)
        details.configuration.protocol_plan = structuredClone(latest.configuration.protocol_plan);
      if (details?.status && typeof details.status === 'object') lastState = details;
      if (details?.status && details?.configuration) latest = details;
    } catch (_) {}
  });
});
try {
  await page.goto(process.env.MICEBALL_PREPARATION_ORIGIN);
  await page.locator('html[data-control-mode="view-only"]').waitFor();
  assert.equal(await page.locator('.launch-session-demo').isDisabled(), true);
  assert.match(await page.locator('.launch-session-demo span').innerText(), /View Only/);
  await page.locator('#take-over').click();
  await page.locator('html[data-control-mode="controlling"]').waitFor();
  await page.locator('[data-open-setup]').click();
  const protocol = process.env.MICEBALL_PREPARATION_PROTOCOL === '1';
  await fillIdentity();
  await page.locator('#protocol-select').selectOption(protocol ? 'procedure' : '');
  if (protocol) await page.locator('[data-step="two"]').check();
  await page.locator('#load-inventory').click();
  await page.locator('#inventory-status').filter({hasText: 'inventory confirmed'}).waitFor();
  await page.locator('#session-device-list input').first().check();
  await page.locator('[data-setup-parameters]').click();
  await page.locator('#experiment-duration').fill('5');
  await page.locator('#device-validation-maximum').fill('8.5');
  await returnFromParameters(page);
  await page.locator('#artifact-destination').selectOption('default');
  await page.locator('#error-evidence-location').fill(process.env.MICEBALL_PREPARATION_ERRORS);
  await page.locator('.launch-session-demo').click();
  for (let count = 0; count < 150 && latest?.status?.session_state !== 'running'; count++) await page.waitForTimeout(100);
  assert.equal(latest?.status?.session_state, 'running',
    (await page.locator('.setup-demo-note').textContent()) + JSON.stringify(replies)
    + JSON.stringify(await page.evaluate(async () => (await import('./activity-history.mjs')).activities.slice(-4))));
  const launch = requests.find(request => request.operation === 'launch_session');
  assert.equal(launch.parameters.config_parameters.protocol_reference, protocol ? 'Procedure' : null);
  if (protocol) assert.deepEqual(launch.parameters.config_parameters.protocol_plan.steps.map(step => step.id), ['one', 'two']);
  else assert.deepEqual(launch.parameters.config_parameters.protocol_plan, {});
  assert.equal(requests.filter(request => request.operation === 'start_launched_session').length, 1);
  assert.equal(requests.filter(request => request.operation === 'start_launched_experiment').length, 0);
  assert.equal('deviceValidationMaximumSeconds' in launch.parameters.config_parameters, false);
  const accepted = structuredClone(latest.configuration);
  await page.locator('[data-section="parameters"]').click();
  assert.equal(await page.locator('#device-validation-maximum').inputValue(), '8.5');
  await page.locator('#device-validation-maximum').fill('13.5');
  assert.equal(await page.locator('#device-validation-maximum').evaluate(input => input.checkValidity()), true);
  await page.locator('[data-section="session"]').click();
  if (!protocol) await page.locator('[data-prepare-free-operation]').waitFor({state: 'attached'});
  assert.equal(await page.locator('[data-validate-device]:enabled').count(), 0);
  assert.deepEqual(latest.configuration, accepted);
  if (protocol) {
    for (const [id, duration] of [['test2', 5], ['test3', 8]]) {
      if (id === 'test3') await page.locator('[data-prepare-experiment]').click();
      await page.locator('[data-session-experiment-device]').first().check();
      await page.locator('[data-session-navigate="parameters"]').click();
      await page.locator('#experiment-duration').fill(String(duration));
      await page.locator('[data-framework-field="experimentId"]').fill(id);
      await page.locator('[data-framework-field="preservationBudget"]').fill('1000000');
      for (const field of await page.locator('[data-recording-budget]').all()) await field.fill('1000000');
      await page.locator('[data-scientific-output]').first().check();
      await page.locator('[data-section="session"]').click();
      await page.locator('[data-launch-experiment]:enabled').click();
      for (let i = 0; i < 200; i++) {
        if (lastState?.status?.experiment_lifecycle_evidence?.some(event => event.experiment_id === id && event.event_type === 'experiment_stop')) break;
        await page.waitForTimeout(100);
      }
      assert.ok(lastState.status.experiment_lifecycle_evidence.some(event => event.experiment_id === id && event.event_type === 'experiment_stop'));
      await page.locator('[data-section="session"]').click();
      await page.locator('[data-prepare-experiment]').waitFor();
    }
    const count = requests.filter(request => request.operation === 'start_launched_experiment').length;
    await page.reload();
    await page.locator('html[data-control-mode="view-only"]').waitFor();
    await page.locator('[data-section="session"]').click();
    assert.match(await page.locator('#session-protocol-title').innerText(), /Protocol steps \(2\)/);
    assert.match(await page.locator('.experiment-history').textContent(), /test2/);
    assert.match(await page.locator('.experiment-history').textContent(), /test3/);
    assert.equal(requests.filter(request => request.operation === 'start_launched_experiment').length, count);
    const observer = await browser.newPage();
    await observer.goto(process.env.MICEBALL_PREPARATION_ORIGIN);
    await observer.locator('html[data-control-mode="view-only"]').waitFor();
    await observer.locator('[data-section="session"]').click();
    assert.match(await observer.locator('#session-protocol-title').innerText(), /Protocol steps \(2\)/);
    await observer.close();
    await page.locator('#take-over').click();
    await page.locator('html[data-control-mode="controlling"]').waitFor();
    await page.locator('[data-session-step="two"]').click();
    await page.locator('[data-progression="skipped"]').click();
    await page.locator('[data-progression-occurrence="two"] p').filter({hasText: 'skipped'}).waitFor();
    await page.reload();
    await page.locator('html[data-control-mode="view-only"]').waitFor();
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-session-step="two"]').click();
    assert.equal(await page.locator('[data-progression="clear"]').isDisabled(), true);
    await page.locator('[data-progression-occurrence="two"] p').filter({hasText: 'skipped'}).waitFor();
    await page.locator('#take-over').click();
    await page.locator('html[data-control-mode="controlling"]').waitFor();
    const reference = `${accepted.session_id}/test2/node/camera/frames`;
    await page.locator('[data-progression-reference]').fill(reference);
    await page.locator('[data-progression-provenance]').fill('Controller-completed original test2 recording');
    await page.locator('[data-progression="satisfied"]').click();
    await page.locator('[data-progression-occurrence="two"] p').filter({hasText: 'satisfied'}).waitFor();
    await page.reload();
    await page.locator('html[data-control-mode="view-only"]').waitFor();
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-session-step="two"]').click();
    assert.match(await page.locator('[data-progression-occurrence="two"]').textContent(), new RegExp(reference));
    await page.locator('#take-over').click();
    await page.locator('html[data-control-mode="controlling"]').waitFor();
    await page.locator('[data-progression="clear"]').click();
    await page.locator('[data-progression="clear"]').waitFor({state: 'detached'});
    assert.equal(requests.filter(request => request.operation === 'start_launched_experiment').length, count);
    console.log('PASS: test2 (5s), test3 (8s), browser refresh and another GUI reconstruct without automatic execution');
  }
  if (process.env.MICEBALL_PREPARATION_CLOSEOUT === '1') {
    await page.evaluate(() => document.dispatchEvent(new CustomEvent('gui-section', {detail: 'session'})));
    await page.locator('[data-stop-session]').click();
    await page.locator('[data-confirm-stop]').click();
    for (let count = 0; count < 200 && lastState?.status?.session_id; count++) await page.waitForTimeout(100);
    assert.equal(lastState?.status?.session_id, null, 'Controller must confirm binding release');
    assert.equal(lastState.configuration, null);
    assert.equal(requests.filter(request => request.operation === 'normal_stop_session').length, 1);
    assert.equal(requests.filter(request => request.operation === 'release_session').length, 1);
    await page.locator('.launch-session-demo:enabled').waitFor({state: 'attached'});
    await page.locator('[data-section="parameters"]').click();
    assert.equal(await page.locator('#device-validation-maximum').inputValue(), '13.5', 'Release does not reset GUI working settings');
    await page.locator('[data-section="setup"]').click();
    await page.locator('[data-open-setup]').click();
    await fillIdentity();
    await page.locator('#error-evidence-location').fill(process.env.MICEBALL_PREPARATION_ERRORS);
    await page.locator('#load-inventory').click();
    await page.locator('#inventory-status').filter({hasText: 'inventory confirmed'}).waitFor();
    await page.locator('#session-device-list input').first().check();
    await page.locator('.launch-session-demo').click();
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-stop-session]:enabled').waitFor();
    await page.locator('[data-section="parameters"]').click();
    assert.equal(await page.locator('#device-validation-maximum').inputValue(), '13.5', 'The next Session shares GUI working settings, not scientific configuration');
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-stop-session]').click(); await page.locator('[data-confirm-stop]').click();
    await page.locator('.launch-session-demo:enabled').waitFor({state: 'attached'});
    console.log('PASS: one Stop confirmation completed Normal Stop and release through real NATS owners');
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(echoedKnownPlans, [], 'Routine refresh must not repeat the known fixed procedure');
  console.log(protocol ? 'PASS: Protocol reconstruction and explicit progression through real owners'
    : 'PASS: JSON-free Free Mode preparation through real owners; no Experiment started');
} finally { await browser.close(); }
