import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
try {
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.routeWebSocket('**/ws', socket => {
    socket.onMessage(raw => {
      const request = JSON.parse(raw);
      const state = {controller_id: 'rendering', instance_id: 'owner', control: {controlling: true, generation: 1},
        status: {session_id: null}, configuration: null, experiments: [], configured_nodes: [], configured_services: [], pending_operations: []};
      socket.send(JSON.stringify({type: 'result', id: request.id, result: {status: 'succeeded', outcome: {details: state}}}));
    });
    socket.send(JSON.stringify({type: 'connected', browser_id: 'rendering'}));
  });
  await page.goto(process.env.MICEBALL_PICKER_ORIGIN);
  await page.locator('html[data-control-mode="controlling"]').waitFor();
  await page.evaluate(async () => {
    const {openScientificInputPicker} = await import('/scientific-input-picker.js');
    window.reads = []; window.confirmations = []; window.currentInputScope = true;
    window.showInputs = nodes => openScientificInputPicker({nodes, isCurrent: () => window.currentInputScope,
      read: async (node, path) => {
        window.reads.push({node, path});
        if (node === 'unavailable' && !path) throw new Error('Directory access denied');
        if (path?.endsWith('recording.bin')) return {kind: 'file', path, name: 'recording.bin', size_bytes: 20, modified_at: 1};
        return {kind: 'directory', path: path || `/${node}/scientific`, parent: '/', next_offset: null,
          entries: [{name: 'recording.bin', path: `/${node}/recording.bin`, kind: 'file'}]};
      }, confirm: async input => window.confirmations.push(input)});
  });
  const modal = page.locator('.scientific-input-dialog[open]');
  await page.evaluate(() => window.showInputs(['node-b', 'node-a']));
  assert.deepEqual(await page.evaluate(() => window.reads), [], 'No arbitrary first node');
  await modal.locator('[data-input-root="node-b"]').click();
  await modal.locator('[data-input-entry]').click();
  for (const theme of ['light', 'dark']) for (const width of [1440, 390]) {
    await page.setViewportSize({width, height: 900});
    await page.evaluate(theme => document.documentElement.dataset.theme = theme, theme);
    const bounds = await modal.boundingBox();
    assert.ok(bounds.x >= 0 && bounds.x + bounds.width <= width + 1);
    assert.equal(await modal.locator('label').evaluate(element => getComputedStyle(element).fontSize), '12px');
    assert.equal(await modal.locator('[data-input-selection]').evaluate(element => getComputedStyle(element).fontSize), '11px');
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: `${process.env.LAB_SYNC_GUI_EVIDENCE_DIR}/scientific-input-${theme}-${width}.png`, fullPage: true});
  }
  await modal.locator('[data-input-confirm]').click();
  await modal.waitFor({state: 'hidden'});
  assert.deepEqual(await page.evaluate(() => window.confirmations[0].reference), {node_id: 'node-b', path: '/node-b/recording.bin'});
  await page.evaluate(() => window.showInputs(['unavailable']));
  await modal.locator('[data-input-error]').filter({hasText: 'access denied'}).waitFor();
  await modal.locator('[data-input-path]').fill('/accessible');
  await modal.locator('[data-input-location] button[type="submit"]').click();
  await modal.locator('[data-input-entry]').waitFor();
  await page.evaluate(() => {window.currentInputScope = false; document.dispatchEvent(new Event('gui-control-status'));});
  await modal.waitFor({state: 'hidden'});
  assert.equal(await page.evaluate(() => window.confirmations.length), 1);
  await page.setViewportSize({width: 1440, height: 900});
  await page.locator('[data-open-setup]').click();
  await page.locator('#experimenter-select').selectOption('scientist');
  await page.locator('#project-select').selectOption('project');
  await page.locator('#new-protocol').click();
  await page.locator('#add-step').click();
  assert.equal(await page.locator('.capability-options input').count(), 0);
  await page.evaluate(async () => {
    const {devices} = await import('/protocol-demo.mjs');
    devices.push({id: 'declared-device', name: 'Camera', nodeId: 'node-b', available: true,
      capabilities: ['camera_frames', 'auxiliary']});
    (await import('/protocol-setup.js')).renderSetup();
  });
  for (const kind of ['required', 'optional']) assert.equal(await page.locator(
    `.capability-picker[data-kind="${kind}"] [data-capability="camera_frames"]`).count(), 1);
  await page.locator('.capability-picker[data-kind="required"] summary').click();
  await page.locator('[data-kind="required"][data-capability="camera_frames"]').check();
  await page.locator('.capability-picker[data-kind="optional"] summary').click();
  await page.locator('[data-kind="optional"][data-capability="auxiliary"]').check();
  await page.evaluate(async () => (await import('/protocol-setup.js')).renderSetup());
  assert.equal(await page.locator('[data-kind="required"][data-capability="camera_frames"]').isChecked(), true);
  assert.equal(await page.locator('[data-kind="optional"][data-capability="auxiliary"]').isChecked(), true);
  console.log('PASS: explicit multi-location routing, permission recovery, stale-dialog refusal and light/dark desktop/mobile rendering; controlled readback only');
  console.log('PASS: already-open capability selectors refresh from changed declarations without losing required/optional selections; controlled inventory projection');
} finally {await browser.close();}
