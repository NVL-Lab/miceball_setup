import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
const expected = JSON.parse(process.env.MICEBALL_RECONSTRUCTION_PLAN);
const phase = process.env.MICEBALL_RECONSTRUCTION_PHASE;
const sent = [], errors = [];
async function attach(duration = phase === 'repeat' ? '0.1' : '0.2') {
  const page = await browser.newPage();
  page.on('pageerror', error => errors.push(error.message));
  page.on('websocket', socket => socket.on('framesent', frame => sent.push(JSON.parse(frame.payload))));
  await page.goto(process.env.MICEBALL_RECONSTRUCTION_ORIGIN);
  await page.locator('html[data-control-mode="view-only"]').waitFor();
  await page.evaluate(async () => {window.model = (await import('/protocol-setup.js')).state;});
  if (phase === 'unavailable') {
    await page.locator('#inventory-status').filter({hasText: 'inventory is unconfirmed'}).waitFor({state: 'attached'});
    assert.equal(await page.evaluate(() => window.model.activeSession.selectedDevices.length), 0);
    assert.equal(await page.evaluate(() => window.model.controllerSnapshot.configuration.selected_devices.length), 1);
    return page;
  }
  await page.waitForFunction(() => window.model.activeSession?.selectedDevices.length === 1, null, {timeout: 8000});
  assert.deepEqual(await page.evaluate(() => window.model.controllerSnapshot.configuration.protocol_plan), expected);
  await page.locator('[data-section="session"]').click();
  await page.locator('[data-session-step="one"]').click();
  assert.doesNotMatch(await page.locator('.experiment-current-card').textContent(), /\["node","device"\]/);
  await page.locator('[data-session-navigate="parameters"]').click();
  assert.equal(await page.locator('[data-scientific-output]').count(), 1);
  assert.equal(await page.locator('[data-scientific-output]').isChecked(), true);
  assert.equal(await page.locator('[data-scientific-output]').isDisabled(), true);
  assert.equal(await page.locator('#experiment-duration').inputValue(), duration);
  return page;
}
async function verifyWorkflow() {
  if (phase === 'capabilities') {
    const page = await browser.newPage();
    await page.goto(process.env.MICEBALL_RECONSTRUCTION_ORIGIN);
    await page.locator('html[data-control-mode="view-only"]').waitFor();
    await page.locator('#take-over').click();
    await page.locator('html[data-control-mode="controlling"]').waitFor();
    await page.locator('[data-open-setup]').click();
    await page.locator('#experimenter-select').selectOption('scientist');
    await page.locator('#project-select').selectOption('project');
    await page.locator('#load-inventory').click();
    await page.locator('#inventory-status').filter({hasText: 'inventory confirmed'}).waitFor();
    await page.locator('#new-protocol').click();
    await page.locator('#add-step').click();
    for (const kind of ['required', 'optional']) assert.equal(await page.locator(
      `.capability-picker[data-kind="${kind}"] [data-capability="camera_frames"]`).count(), 1);
    console.log('PASS: hydrated owner capability in both existing Protocol selectors');
    return;
  }
  const page = await attach();
  assert.equal(sent.filter(r => r.operation === 'start_launched_experiment').length, 0);
  const count = sent.length;
  await page.waitForTimeout(2200); // Observe absence of the superseded two-second polling loop.
  assert.equal(sent.length, count, 'View Only must remain passive after bounded reconstruction');
  if (phase === 'unavailable') {
    assert.equal(sent.filter(r => r.operation === 'get_node_inventory').length, 1);
    assert.deepEqual(errors, []);
    console.log('PASS: unavailable inventory remains unconfirmed without retry or invented membership');
    return;
  }
  await page.locator('#take-over').click();
  await page.locator('html[data-control-mode="controlling"]').waitFor();
  await page.locator('[data-section="session"]').click();
  await page.locator('[data-session-step="one"]').click();
  await page.locator('[data-prepare-experiment]:enabled').click();
  const participant = page.locator('[data-session-experiment-device]');
  assert.equal(await participant.count(), 1);
  assert.equal(await participant.isChecked(), true);
  assert.equal(await participant.isEnabled(), true);
  if (phase === 'repeat') {
    await page.locator('[data-session-navigate="parameters"]').click();
    await page.locator('#experiment-duration').fill('0.2');
    await page.locator('[data-framework-field="experimentId"]').fill('repeat');
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-launch-experiment]:enabled').click();
    await page.waitForFunction(() => window.model.controllerSnapshot.status.experiment_lifecycle_evidence
      .some(e => e.experiment_id === 'repeat' && e.event_type === 'experiment_stop'));
    await page.reload();
    await page.evaluate(async () => {window.model = (await import('/protocol-setup.js')).state;});
    await page.waitForFunction(() => window.model.activeSession?.selectedDevices.length === 1);
    await page.locator('#take-over').click();
    await page.locator('html[data-control-mode="controlling"]').waitFor();
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-session-step="two"]').click();
    await page.locator('[data-session-experiment-device]').check();
    await page.locator('[data-session-navigate="parameters"]').click();
    assert.equal(await page.locator('[data-scientific-output]').count(), 1);
    const second = await attach('0.2');
    await second.locator('#take-over').click();
    await second.locator('html[data-control-mode="controlling"]').waitFor();
    await page.locator('html[data-control-mode="view-only"]').waitFor();
    assert.equal(await page.locator('[data-scientific-output]').isDisabled(), true);
    await second.close();
  }
  assert.equal(sent.filter(r => r.operation === 'start_launched_experiment').length, phase === 'repeat' ? 1 : 0);
  assert.deepEqual(await page.evaluate(() => window.model.activeSession.protocols[0].steps.map(s => s.id)), ['one', 'two', 'three']);
  assert.equal(await page.evaluate(() => window.model.activeSession.sessionDemo.procedure.steps.three.status), 'skipped');
  assert.deepEqual(errors, []);
  console.log(`PASS: ${phase} connected reconstruction, accepted membership/products, explicit execution and passive observation`);
}
try {
  await verifyWorkflow();
} catch (error) {
  console.error('Requests:', JSON.stringify(sent));
  throw error;
} finally {await browser.close();}
