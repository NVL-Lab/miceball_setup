import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
const expected = JSON.parse(process.env.MICEBALL_RECONSTRUCTION_PLAN);
const phase = process.env.MICEBALL_RECONSTRUCTION_PHASE;
const sent = [], errors = [];
async function attach(duration = '0.2') {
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
  assert.equal(await page.locator('[data-parameter-occurrence="one"] [data-scientific-output]').count(), 1);
  assert.equal(await page.locator('[data-parameter-occurrence="one"] [data-scientific-output]').isChecked(), true);
  assert.equal(await page.locator('[data-parameter-occurrence="one"] [data-scientific-output]').isDisabled(), true);
  assert.equal(await page.locator('[data-parameter-occurrence="one"] [data-experiment-duration]').inputValue(), duration);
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
    assert.match(await page.locator('.reusable-step-actions').textContent(), /connected catalog/);
    for (const kind of ['required', 'optional']) assert.equal(await page.locator(
      `.capability-picker[data-kind="${kind}"] [data-capability="camera_frames"]`).count(), 1);
    await page.locator('#cancel-protocol').click();
    const discard = page.locator('dialog[aria-labelledby="discard-title"]');
    if (await discard.isVisible()) await discard.locator('button[value="discard"]').click();
    await page.locator('#protocol-select').selectOption('procedure');
    assert.equal(await page.locator('[data-step="three"]').isChecked(), true);
    assert.equal(await page.locator('[data-step="one"]').isDisabled(), true);
    await page.locator('[data-step="three"]').uncheck();
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-section="setup"]').click();
    assert.equal(await page.locator('[data-step="three"]').isChecked(), false);
    await page.locator('#session-template').selectOption('required-only');
    assert.equal(await page.locator('[data-step="three"]').isChecked(), false);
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
  await page.locator('#load-inventory:enabled').waitFor();
  if (phase === 'recordings') {
    await verifyRecordings(page);
    return;
  }
  if (phase === 'recording-reconnect') {
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-session-step="two"]').click();
    assert.match(await page.locator('.existing-recording-decision').textContent(), /recording-two.bin/);
    const second = await attach('0.2');
    await second.locator('[data-section="session"]').click();
    await second.locator('[data-session-step="two"]').click();
    assert.match(await second.locator('.existing-recording-decision').textContent(), /recording-two.bin/);
    assert.equal(await second.locator('[data-load-existing-recording]').isDisabled(), true);
    await page.locator('[data-load-existing-recording]').click();
    await page.locator('.scientific-input-dialog[open]').waitFor();
    await second.locator('#take-over').click();
    await second.locator('html[data-control-mode="controlling"]').waitFor();
    await page.locator('.scientific-input-dialog').waitFor({state: 'hidden'});
    assert.equal(sent.filter(r => r.operation === 'submit_application_progression').length, 0);
    await second.close();
    console.log('PASS: recording decision survives backend restart and second browser; takeover invalidates the stale file dialog');
    return;
  }
  await page.locator('[data-section="session"]').click();
  await page.locator('[data-session-step="one"]').click();
  await page.locator('[data-prepare-experiment]:enabled').click();
  const participant = page.locator('[data-session-experiment-device]');
  assert.equal(await participant.count(), 1);
  assert.equal(await participant.isChecked(), true);
  assert.equal(await participant.isEnabled(), true);
  if (phase === 'repeat') {
    await page.locator('[data-session-navigate="parameters"]').click();
    assert.equal(await page.locator('[data-framework-field="experimentId"]').count(), 0);
    await page.locator('[data-parameter-occurrence="one"] [data-experiment-duration]').fill('0.2');
    assert.equal(await page.evaluate(async () => {
      const {experimentView} = await import('/experiment-demo.mjs');
      return experimentView(window.model, window.model.activeSession.protocols[0].steps[0], {}).configuration.experimentId;
    }), 'one_repeat');
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-launch-experiment]:enabled').click();
    await page.waitForFunction(() => window.model.controllerSnapshot.status.experiment_lifecycle_evidence
      .some(e => e.experiment_id === 'one_repeat' && e.event_type === 'experiment_stop'));
    await page.locator('[data-session-step="two"][aria-pressed="true"]').waitFor();
    await page.reload();
    await page.evaluate(async () => {window.model = (await import('/protocol-setup.js')).state;});
    await page.waitForFunction(() => window.model.activeSession?.selectedDevices.length === 1);
    await page.locator('#take-over').click();
    await page.locator('html[data-control-mode="controlling"]').waitFor();
    await page.locator('[data-section="session"]').click();
    await page.locator('[data-session-step="two"]').click();
    await page.locator('[data-session-experiment-device]').check();
    await page.locator('[data-session-navigate="parameters"]').click();
    assert.equal(await page.locator('[data-parameter-occurrence="two"] [data-scientific-output]').count(), 1);
    const second = await attach('0.2');
    await second.locator('#take-over').click();
    await second.locator('html[data-control-mode="controlling"]').waitFor();
    await page.locator('html[data-control-mode="view-only"]').waitFor();
    assert.equal(await page.locator('[data-parameter-occurrence="one"] [data-scientific-output]').isDisabled(), true);
    await second.close();
  }
  assert.equal(sent.filter(r => r.operation === 'start_launched_experiment').length, phase === 'repeat' ? 1 : 0);
  assert.deepEqual(await page.evaluate(() => window.model.activeSession.protocols[0].steps.map(s => s.id)), ['one', 'two', 'three']);
  assert.equal(await page.evaluate(() => window.model.activeSession.sessionDemo.procedure.steps.three.status), 'needs-review');
  assert.deepEqual(errors, []);
  console.log(`PASS: ${phase} connected reconstruction, accepted membership/products, explicit execution and passive observation`);
}
async function verifyRecordings(page) {
  await page.locator('[data-section="session"]').click();
  await page.locator('[data-session-step="two"]').click();
  const original = await page.evaluate(() => JSON.stringify(window.model.controllerSnapshot.experiments));
  const row = page.locator('[data-progression-occurrence="two"] .session-action-buttons');
  assert.deepEqual(await row.locator('button').allTextContents(), ['Confirm Step', 'Launch Experiment', 'Change recording']);
  assert.equal(await row.locator('[data-progression="skipped"]').count(), 0);
  assert.equal(await page.locator('[data-progression-reference], [data-progression-provenance]').count(), 0);
  if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) {
    await page.setViewportSize({width: 1440, height: 1000});
    await page.screenshot({path: `${process.env.LAB_SYNC_GUI_EVIDENCE_DIR}/protocol-session-actions.png`, fullPage: true});
  }
  const modal = page.locator('.scientific-input-dialog[open]');
  const selectFile = async (name, framework = false, cancel = false) => {
    await page.locator('[data-load-existing-recording]:enabled').click();
    await modal.locator('[data-input-parent]:enabled').waitFor();
    if (framework) {
      const path = process.env.MICEBALL_RECONSTRUCTION_RECORDING;
      await modal.locator('[data-input-path]').fill(path.slice(0, Math.max(path.lastIndexOf('/'), path.lastIndexOf('\\'))));
      await modal.locator('[data-input-location] button[type="submit"]').click();
    } else {
      await modal.locator('[data-input-parent]').click();
      await modal.locator('[data-input-entry]').filter({hasText: 'external inputs'}).click();
    }
    await modal.locator('[data-input-entry]').filter({hasText: name}).click();
    assert.equal(await modal.locator('[data-input-entry][aria-pressed="true"]').count(), 1);
    if (cancel) {
      if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) for (const theme of ['light', 'dark']) {
        await page.evaluate(theme => document.documentElement.dataset.theme = theme, theme);
        for (const width of [1440, 390]) {
          await page.setViewportSize({width, height: 900});
          const bounds = await modal.boundingBox();
          assert.ok(bounds.x >= 0 && bounds.x + bounds.width <= width + 1);
          await page.screenshot({path: `${process.env.LAB_SYNC_GUI_EVIDENCE_DIR}/scientific-input-${theme}-${width}.png`, fullPage: true});
        }
      }
      await page.setViewportSize({width: 1440, height: 1000});
      await page.evaluate(() => document.documentElement.dataset.theme = 'light');
      await modal.locator('[data-input-cancel]').click();
    } else {
      await modal.locator('[data-input-confirm]:enabled').click();
    }
    await modal.waitFor({state: 'hidden'});
  };
  await selectFile('recording-one.bin', false, true);
  assert.equal(await page.evaluate(() => window.model.activeSession.sessionDemo.procedure.steps.two.progressionDecision.decision_id), 'prior-recording');
  const framework = process.env.MICEBALL_RECONSTRUCTION_RECORDING.split(/[\\/]/).at(-1);
  await selectFile(framework, true);
  assert.match(await page.locator('.existing-recording-decision').textContent(), /Using existing recording/);
  await selectFile('recording-one.bin');
  assert.match(await page.locator('.existing-recording-decision').textContent(), /recording-one.bin/);
  await selectFile('recording-two.bin');
  assert.match(await page.locator('.existing-recording-decision').textContent(), /recording-two.bin/);
  await page.locator('[data-progression="clear"]').click();
  await page.locator('.existing-recording-decision').waitFor({state: 'hidden'});
  await selectFile('recording-two.bin');
  await page.locator('[data-session-step="three"]').click();
  await page.getByRole('button', {name: 'Undo skip', exact: true}).click();
  await page.getByRole('button', {name: 'Skip Step', exact: true}).waitFor();
  await page.getByRole('button', {name: 'Skip Step', exact: true}).click();
  await page.getByRole('button', {name: 'Undo skip', exact: true}).waitFor();
  await page.locator('[data-session-step="two"]').click();
  await selectFile('recording-two.bin');
  await page.reload();
  await page.locator('html[data-control-mode="view-only"]').waitFor();
  await page.evaluate(async () => {window.model = (await import('/protocol-setup.js')).state;});
  await page.waitForFunction(() => window.model.activeSession?.progressionReadback);
  await page.locator('[data-section="session"]').click();
  await page.locator('[data-session-step="two"]').click();
  assert.match(await page.locator('.existing-recording-decision').textContent(), /recording-two.bin/);
  assert.equal(await page.locator('[data-load-existing-recording]').isDisabled(), true);
  assert.equal(await page.evaluate(() => JSON.stringify(window.model.controllerSnapshot.experiments)), original);
  assert.equal(sent.filter(r => r.operation === 'start_launched_experiment').length, 0);
  console.log('PASS: real node navigation, cancel, framework/external recordings, replace/clear, skip/undo and durable reconstruction without execution');
}
try {
  await verifyWorkflow();
} catch (error) {
  console.error('Requests:', JSON.stringify(sent));
  throw error;
} finally {await browser.close();}
