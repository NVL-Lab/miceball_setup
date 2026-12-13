import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
const page = await browser.newPage({viewport: {width: 1280, height: 900}});
const errors = [], registrations = [];
page.on('pageerror', error => errors.push(error.message));
const snapshot = {controller_id: 'controller', instance_id: 'controller', browser_control_required: true,
  control: {controlling: true, generation: 1}, configured_nodes: [], configured_services: [],
  pending_operations: [], configuration: null, status: {session_id: null}, experiments: []};
await page.routeWebSocket('**/ws', socket => {
  socket.onMessage(raw => {
    const request = JSON.parse(raw);
    if (request.operation === 'register_native_artifact') registrations.push(request);
    socket.send(JSON.stringify({type: 'result', id: request.id, instance_id: 'controller',
      result: {status: 'succeeded', outcome: {details: request.operation === 'register_native_artifact'
        ? {manifest: {lifecycle_state: 'finalized'}} : snapshot}}}));
  });
  socket.send(JSON.stringify({type: 'connected', browser_id: 'native-files'}));
});
const prepare = async controlling => page.evaluate(async controlling => {
  const {state} = await import('/protocol-setup.js');
  const {devices} = await import('/protocol-demo.mjs');
  devices.splice(0, devices.length, {id: 'cabmi', deviceId: 'cabmi', nodeId: 'microscope-pc', name: 'CaBMI',
    capabilities: [], available: true, declaration: {scientific_products: [
      {data_product_id: 'native', storage_format: 'native', product_type: 'native_recording', schema: {}}]}});
  state.controllerSnapshot = {...state.controllerSnapshot, control: {controlling, generation: 1},
    status: {session_id: 'session', session_state: 'running', active_experiment_id: 'experiment'},
    experiments: [{experiment_id: 'experiment'}]};
  (await import('/parameters-view.js')).renderParameters();
  document.dispatchEvent(new CustomEvent('gui-section', {detail: 'parameters'}));
}, controlling);
try {
  await page.goto(process.env.MICEBALL_PARAMETERS_ORIGIN);
  await page.locator('html[data-control-mode="controlling"]').waitFor();
  await prepare(true);
  await page.locator('[data-disclosure-key="native-originals"] summary').click();
  const form = page.locator('[data-native-artifact]');
  await form.locator('[name="path"]').fill('/science/recording original.npz');
  await form.locator('[name="recording"]').fill('recording-actual');
  await form.locator('[name="capture"]').fill('capture-actual');
  await form.locator('[name="finalized"]').check();
  await form.locator('button').click();
  await page.waitForFunction(() => document.querySelector('#parameter-feedback')?.textContent.includes('succeeded'));
  assert.equal(registrations.length, 1);
  assert.deepEqual(registrations[0].parameters, {node_id: 'microscope-pc', source_device_id: 'cabmi',
    data_product_id: 'native', experiment_id: 'experiment', path: '/science/recording original.npz',
    details: {recording_id: 'recording-actual', capture_id: 'capture-actual'}, finalization_confirmed: true});
  assert.equal(registrations[0].session_id, 'session');
  await prepare(false);
  assert.equal(await page.locator('[data-native-artifact] button').isDisabled(), true);
  assert.deepEqual(errors, []);
  console.log('PASS: native file identity, explicit writer finality, current Session request, View Only.');
} finally { await browser.close(); }
