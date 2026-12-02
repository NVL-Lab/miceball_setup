import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
try {
  const page = await browser.newPage({viewport: {width: 1440, height: 1000}});
  const errors = [], sent = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('websocket', socket => socket.on('framesent', frame => sent.push(JSON.parse(frame.payload))));
  await page.goto(process.env.MICEBALL_RECONSTRUCTION_ORIGIN);
  await page.locator('html[data-control-mode="view-only"]').waitFor();
  await page.locator('#take-over').click();
  await page.locator('html[data-control-mode="controlling"]').waitFor();
  await page.locator('[data-section="session"]').click();
  await page.locator('[data-session-step="one"][aria-pressed="true"]').waitFor();
  assert.equal(await page.locator('[data-start-session]').isVisible(), false);
  await page.locator('[data-session-step="four"]').click();
  assert.match(await page.locator('.step-blocker').textContent(), /Waiting for Step 2/);
  assert.equal(await page.locator('[data-load-existing-recording]').isDisabled(), true);
  await page.locator('[data-session-step="two"]').click();
  const row = page.locator('[data-progression-occurrence="two"] .session-action-buttons');
  assert.equal(await row.locator('button').count(), 4);
  assert.equal(await row.locator('button').first().textContent(), 'Confirm Step');
  assert.match(await page.locator('.existing-recording-decision').textContent(), /reassessment required/);
  for (const theme of ['light', 'dark']) {
    await page.evaluate(theme => document.documentElement.dataset.theme = theme, theme);
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: `${process.env.LAB_SYNC_GUI_EVIDENCE_DIR}/protocol-reassessment-${theme}.png`, fullPage: true});
  }
  await page.locator('[data-progression="confirmed"]').click();
  await page.locator('[data-session-step="three"][aria-pressed="true"]').waitFor();
  await page.locator('[data-progression="confirmed"]').click();
  await page.locator('[data-session-step="four"][aria-pressed="true"]').waitFor();
  await page.locator('[data-session-step="two"]').click();
  assert.equal(await page.locator('[data-progression="confirmed"]').count(), 0);
  assert.equal(await page.locator('.experiment-device-warning:visible').count(), 0);
  assert.match(await page.locator('.existing-recording-decision').textContent(), /Using existing recording/);
  await page.locator('[data-session-navigate="parameters"]').click();
  const id = page.locator('[data-framework-field="experimentId"]');
  await id.fill('exact-"quoted"-λ%');
  assert.equal(await id.inputValue(), 'exact-"quoted"-λ%');
  assert.equal(await page.evaluate(async () => {
    const state = (await import('/protocol-setup.js')).state;
    return state.activeSession.sessionDemo.ordered.steps.two.experiment.working.experimentId;
  }), 'exact-"quoted"-λ%');
  assert.equal(await page.locator('[data-framework-field="experimentId"] + [data-string-mode]').count(), 0);
  await page.locator('[data-section="session"]').click();
  await page.locator('[data-session-step="one"]').click();
  await page.locator('.experiment-history summary').click();
  assert.match(await page.locator('.experiment-history').textContent(), /Session time \d+\.\d{3} s/);
  await page.reload();
  await page.locator('html[data-control-mode="view-only"]').waitFor();
  await page.locator('[data-section="session"]').click();
  await page.locator('[data-session-step="one"][aria-pressed="true"]').waitFor();
  assert.equal(sent.filter(request => request.operation === 'start_launched_experiment').length, 0);
  assert.deepEqual(errors, []);
  console.log('PASS: rendered ordered blocking/reassessment, Confirm Step, navigation, recording/warning presentation, exact ID input, display-only precision and refresh without replay');
} finally {await browser.close();}
