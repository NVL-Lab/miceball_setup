import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
const fixture = JSON.parse(readFileSync(process.env.MICEBALL_PRESENTATION_FIXTURE, 'utf8'));
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
const sent = [], errors = [];
let current = fixture.variants.complete;
async function attach() {
  const page = await browser.newPage({viewport: {width: 1440, height: 1000}});
  page.on('pageerror', error => errors.push(error.message));
  await page.routeWebSocket('**/ws', socket => {
    socket.onMessage(raw => {
      const request = JSON.parse(raw); sent.push(request);
      const details = request.operation === 'read_controller_state' ? current.snapshot
        : request.operation === 'read_application_progression' ? current.readback
        : request.operation === 'get_node_inventory' ? fixture.inventory : {destinations: []};
      socket.send(JSON.stringify({type: 'result', id: request.id,
        result: {status: 'succeeded', outcome: {details}}}));
    });
    socket.send(JSON.stringify({type: 'connected', browser_id: 'presentation'}));
  });
  await page.goto(process.env.MICEBALL_PRESENTATION_ORIGIN);
  await page.waitForFunction(async () => {
    const {state} = await import('/protocol-setup.js');
    return state.activeSession?.progressionReadback && state.activeSession.selectedDevices.length === 1;
  });
  await page.locator('[data-section="session"]').click();
  await page.evaluate(async () => {
    const {state} = await import('/protocol-setup.js');
    state.actions.refreshExpectedSize = () => {};
    window.present = async (data, {unconfirmed=false, controlling=true}={}) => {
      const {applyControllerSnapshot, applyApplicationProgression} = await import('/session-context.mjs');
      data = structuredClone(data);
      data.snapshot.control.controlling = controlling;
      applyControllerSnapshot(state, data.snapshot);
      applyApplicationProgression(state, data.readback);
      state.activeSession.progressionUnconfirmed = unconfirmed;
      (await import('/session-view.js')).renderSession();
    };
  });
  return page;
}
const row = (page, id) => page.locator(`[data-session-step="${id}"]`);
const style = locator => locator.evaluate(element => {
  const value = getComputedStyle(element);
  return {color: value.color, background: value.backgroundColor, fontSize: value.fontSize};
});
try {
  const page = await attach();
  for (const theme of ['light', 'dark']) {
    await page.evaluate(theme => document.documentElement.dataset.theme = theme, theme);
    await page.evaluate(data => window.present(data), fixture.variants.complete);
    assert.equal(await page.locator('.protocol-completion').count(), 1);
    assert.equal(await page.evaluate(() => Boolean(document.querySelector('.session-protocol-list').compareDocumentPosition(
      document.querySelector('.protocol-completion')) & Node.DOCUMENT_POSITION_FOLLOWING)), true);
    assert.match(await row(page, 'recording').textContent(), /Existing recording/);
    const completed = await style(row(page, 'one').locator('.session-status'));
    const recording = await style(row(page, 'recording').locator('.session-status'));
    const skipped = await style(row(page, 'skip').locator('.session-status'));
    assert.equal(recording.color, completed.color);
    assert.notEqual(skipped.color, completed.color);
    for (const id of ['one', 'recording', 'skip']) assert.equal((await style(row(page, id).locator('.session-status'))).background, 'rgba(0, 0, 0, 0)');
    await row(page, 'recording').click();
    assert.equal(await page.locator('.recording-location').getAttribute('title'), fixture.variants.complete.readback.decisions[0].input.reference.path);
    assert.ok(parseFloat((await style(page.locator('.existing-recording-decision'))).fontSize) <= 12);
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) {
      await page.locator('.existing-recording-decision').scrollIntoViewIfNeeded();
      await page.screenshot({path: `${process.env.LAB_SYNC_GUI_EVIDENCE_DIR}/protocol-presentation-recording-${theme}.png`, fullPage: true});
    }
    await page.locator('[data-session-navigate="parameters"]').click();
    const sections = page.locator('#parameter-fields > details');
    assert.equal(await sections.first().locator('summary').textContent(), 'Experiment information');
    assert.equal(await sections.first().evaluate(element => element.open), true);
    assert.equal(await sections.first().locator('[data-framework-field="experimentId"], #experiment-duration').count(), 2);
    assert.equal(await sections.last().locator(':scope > summary').textContent(), 'Storage budgets');
    assert.equal(await sections.nth(-2).locator(':scope > summary').textContent(), 'Scientific outputs');
    assert.equal(await sections.last().locator('.scientific-outputs, [data-scientific-output]').count(), 0);
    assert.equal(await page.locator('#parameter-fields > .scientific-outputs').count(), 1);
    assert.doesNotMatch(await page.locator('#parameter-fields').textContent(), /Framework recording configuration/);
    await page.locator('[data-framework-field="experimentId"]').fill('edited-"λ"%');
    await page.locator('#experiment-duration').fill('7.5');
    assert.equal(await page.evaluate(async () => (await import('/protocol-setup.js')).state.activeSession.sessionDemo.procedure.steps.recording.experiment.working.experimentId), 'edited-"λ"%');
    assert.equal(await page.evaluate(async () => (await import('/protocol-setup.js')).state.activeSession.sessionDemo.procedure.steps.recording.experiment.working.durationSeconds), 7.5);
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: `${process.env.LAB_SYNC_GUI_EVIDENCE_DIR}/protocol-presentation-parameters-${theme}.png`, fullPage: true});
    await page.locator('[data-section="session"]').click();
    await page.evaluate(data => window.present(data), fixture.variants.unfinished);
    assert.equal(await page.locator('.protocol-completion').count(), 0);
    await page.evaluate(data => window.present(data), fixture.variants.review);
    assert.equal(await page.locator('.protocol-completion').count(), 0);
    await row(page, 'skip').click();
    assert.match(await page.locator('.skipped-confirmation').textContent(), /Previously skipped · reassessment required/);
    assert.doesNotMatch(await page.locator('.skipped-confirmation').textContent(), /Step explicitly skipped/);
    assert.equal(await page.getByRole('button', {name: 'Undo skip', exact: true}).count(), 1);
    const reviewColor = (await style(row(page, 'recording').locator('.session-status'))).color;
    assert.equal((await style(row(page, 'skip').locator('.session-status'))).color, reviewColor);
    assert.equal((await row(page, 'skip').textContent()).match(/🔒/g)?.length, 1);
    assert.equal((await style(row(page, 'skip').locator('.session-status'))).background, 'rgba(0, 0, 0, 0)');
    assert.notEqual((await style(page.locator('.confirm-step'))).background, 'rgba(0, 0, 0, 0)');
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: `${process.env.LAB_SYNC_GUI_EVIDENCE_DIR}/protocol-presentation-review-${theme}.png`, fullPage: true});
    await page.evaluate(data => window.present(data), fixture.variants.complete);
    assert.equal(await page.locator('.protocol-completion').count(), 1);
    await row(page, 'skip').click();
    assert.match(await page.locator('.skipped-confirmation').textContent(), /Step skipped/);
    await page.evaluate(data => window.present(data, {unconfirmed: true}), fixture.variants.complete);
    assert.equal(await page.locator('.protocol-completion').count(), 0);
    await page.evaluate(data => window.present(data), fixture.variants.complete);
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: `${process.env.LAB_SYNC_GUI_EVIDENCE_DIR}/protocol-presentation-complete-${theme}.png`, fullPage: true});
  }
  await page.reload();
  await page.locator('.protocol-completion').waitFor({state: 'attached'});
  await page.locator('[data-section="session"]').click();
  await row(page, 'one').click();
  await page.locator('[data-session-navigate="parameters"]').click();
  assert.equal(await page.locator('[data-framework-field="experimentId"]').isDisabled(), true);
  assert.equal(await page.locator('[data-framework-field="experimentId"]').inputValue(), 'first');
  const second = await attach();
  await second.evaluate(data => window.present(data, {controlling: false}), fixture.variants.complete);
  assert.equal(await second.locator('.protocol-completion').count(), 1);
  await second.evaluate(data => window.present(data, {controlling: true}), fixture.variants.complete);
  assert.equal(await second.locator('.protocol-completion').count(), 1);
  const free = structuredClone(fixture.variants.complete);
  free.snapshot.status.session_id = 'free'; free.snapshot.configuration.protocol_reference = null;
  free.snapshot.configuration.protocol_plan = {}; free.snapshot.experiments = [];
  free.snapshot.status.experiment_lifecycle_evidence = [];
  await second.evaluate(data => window.present(data), free);
  assert.equal(await second.locator('.protocol-completion').count(), 0);
  assert.ok(sent.every(request => ['read_controller_state', 'read_application_progression', 'get_node_inventory', 'list_artifact_destinations', 'estimate_experiment_storage', 'read_synchronization_status'].includes(request.operation)), JSON.stringify(sent));
  assert.deepEqual(errors, []);
  console.log('PASS: shared parameter grouping/identity edits, both-theme statuses/recording/skip typography, completion appearance/removal/reconstruction and Free Mode exclusion; controlled readbacks only');
} finally {await browser.close();}
