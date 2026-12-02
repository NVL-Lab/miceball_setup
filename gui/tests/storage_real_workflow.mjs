import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
try {
  const page = await browser.newPage(), errors = [], commands = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('websocket', socket => socket.on('framesent', frame => commands.push(JSON.parse(frame.payload))));
  await page.goto(process.env.MICEBALL_STORAGE_ORIGIN);
  await page.locator('html[data-control-mode="view-only"]').waitFor();
  await page.locator('#take-over').click();
  await page.locator('html[data-control-mode="controlling"]').waitFor();
  await page.locator('#experimenter-select').selectOption('scientist');
  await page.locator('[data-section="storage"]').click();
  await page.locator('[data-storage-live-refresh]:enabled').click();
  assert.equal(await page.locator('[data-storage-live-workspace]').count(), 0);
  assert.equal(await page.locator('[data-storage-detail="history"]').getAttribute('open'), null);
  const sessions = process.env.MICEBALL_STORAGE_SESSIONS.split(',');
  await page.evaluate(async () => { window.storageActivities = (await import('/activity-history.mjs')).activities; });
  for (const sid of sessions.slice(0, 2)) await page.locator(`[data-storage-live-add="${sid}"]:enabled`).click();
  await page.locator('[data-storage-live-review]:enabled').click();
  assert.equal(await page.locator('[data-storage-live-delete]').isChecked(), false);
  await page.locator('[data-storage-live-confirm]').click();
  await page.waitForFunction(() => window.storageActivities.filter(entry =>
    entry.operation === 'collect_saved_session_artifacts_remote' && entry.status === 'succeeded').length === 2);
  await page.locator('[data-storage-live-refresh]:enabled').click();
  for (const sid of sessions) {
    if (sid === sessions[2]) await page.locator(`[data-storage-live-add="${sid}"]:enabled`).click();
    await page.locator(`[data-storage-live-delete-add="${sid}"]:enabled`).click();
    assert.equal(await page.locator(`[data-storage-live-remove="${sid}"]`).count(), 0, 'Buckets must be exclusive');
  }
  await page.locator('[data-storage-live-delete-review]:enabled').click();
  if (process.env.MICEBALL_STORAGE_SCREENSHOTS) await page.screenshot({path: `${process.env.MICEBALL_STORAGE_SCREENSHOTS}/integrated-storage-review.png`, fullPage: true});
  assert.match(await page.locator('.storage-dialog[open]').textContent(), /PERMANENT SCIENTIFIC DATA LOSS/);
  assert.equal(await page.locator('[data-storage-delete-confirm]').isDisabled(), true);
  await page.locator('[data-storage-delete-acknowledge]').check();
  await page.locator('[data-storage-delete-confirm]').click();
  try {
    await page.waitForFunction(() => window.storageActivities.filter(entry =>
      entry.operation === 'delete_original_artifacts' && entry.status === 'succeeded').length === 3);
  } catch (error) {
    console.error(JSON.stringify(await page.evaluate(() => window.storageActivities)));
    throw error;
  }
  assert.equal(commands.filter(command => command.operation === 'delete_original_artifacts').length, 3);
  assert.equal(commands.filter(command => command.operation === 'collect_saved_session_artifacts_remote').length, 2);
  await page.locator('[data-storage-live-refresh]:enabled').waitFor();
  assert.deepEqual(errors, []);
  for (const width of [1440, 390]) {
    await page.setViewportSize({width, height: 1000});
    await page.locator('#panel-storage').evaluate(panel => { panel.scrollTop = 0; });
    const overflow = await page.evaluate(() => ({width: innerWidth, scroll: document.documentElement.scrollWidth,
      elements: [...document.querySelectorAll('#panel-storage *')].filter(element => element.getBoundingClientRect().right > innerWidth + 1)
        .slice(0, 8).map(element => [element.tagName, element.className, element.getBoundingClientRect().width])}));
    if (process.env.MICEBALL_STORAGE_SCREENSHOTS) await page.screenshot({path: `${process.env.MICEBALL_STORAGE_SCREENSHOTS}/integrated-storage-${width}.png`, fullPage: true});
    // The application intentionally retains its documented 720px shell minimum.
    assert.equal(overflow.scroll > Math.max(width, 720), false, JSON.stringify(overflow));
  }
  console.log('PASS: real NATS, two collected Sessions, three explicit deletions and exclusive buckets');
} finally { await browser.close(); }
