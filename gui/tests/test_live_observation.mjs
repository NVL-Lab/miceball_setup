import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {once} from 'node:events';
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
const pages = [], errors = [];
const counts = page => page.requests.reduce((all, request) => {
  all[request.operation] = (all[request.operation] || 0) + 1; return all;
}, {});
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const snapshot = page => page.evaluate(async () => (await import('./protocol-setup.js')).state.controllerSnapshot);
async function waitState(page, predicate, argument) {
  const deadline = Date.now() + 15000;
  while (true) {
    const value = await snapshot(page);
    if (predicate(value, argument)) return value;
    if (Date.now() >= deadline) throw Error(`Unconfirmed displayed state: ${JSON.stringify(value)}`);
    await pause(25);
  }
}
async function open() {
  const page = await browser.newPage(); pages.push(page); page.requests = []; page.notices = [];
  page.setDefaultTimeout(15000);
  // Retain the real socket solely to exercise bounded wire requests and delivery
  // races. Responses still traverse the real backend/Controller/NATS path.
  await page.addInitScript(() => {
    const Native = WebSocket;
    window.testPending = new Set();
    window.WebSocket = class extends Native {
      constructor(...args) { super(...args); window.testSocket = this; }
      set onmessage(handler) {
        window.testDeliver = handler;
        super.onmessage = event => {
          const message = JSON.parse(event.data);
          if (message.id) window.testPending.delete(message.id);
          if (window.holdRead && message.id === window.holdRead) { window.heldRead = event.data; return; }
          if (window.holdOutcome && message.id === window.holdOutcome) { window.heldOutcome = event.data; return; }
          handler(event);
        };
      }
      send(data) {
        const message = JSON.parse(data);
        window.testPending.add(message.id);
        if (window.holdNextRead && message.operation === 'read_controller_state') {
          window.holdNextRead = false; window.holdRead = message.id;
        }
        if (window.holdNextOutcome && message.operation === 'read_operation_outcome') {
          window.holdNextOutcome = false; window.holdOutcome = message.id;
        }
        super.send(data);
      }
    };
  });
  page.on('pageerror', error => errors.push(error.message));
  page.on('websocket', socket => {
    socket.on('framesent', frame => { try { page.requests.push(JSON.parse(frame.payload)); } catch (_) {} });
    socket.on('framereceived', frame => {
      try { const message = JSON.parse(frame.payload); if (message.type === 'controller_change') page.notices.push(message); } catch (_) {}
    });
  });
  await page.goto(process.env.MICEBALL_OBSERVATION_ORIGIN);
  await page.locator('html[data-control-mode="view-only"]').waitFor();
  await waitState(page, state => Boolean(state?.instance_id));
  return page;
}
async function wire(page, operation, parameters = {}, session_id = null) {
  return page.evaluate(({operation, parameters, session_id}) => new Promise((resolve, reject) => {
    const id = crypto.randomUUID(), socket = window.testSocket;
    const timer = setTimeout(() => { socket.removeEventListener('message', receive); reject(Error(`Wire timeout: ${operation}`)); }, 15000);
    function receive(event) {
      const message = JSON.parse(event.data);
      if (message.id !== id) return;
      clearTimeout(timer); socket.removeEventListener('message', receive); resolve(message.result || message);
    }
    socket.addEventListener('message', receive);
    socket.send(JSON.stringify({id, operation, parameters, session_id}));
  }), {operation, parameters, session_id});
}
async function completed(page, operation, parameters = {}, sid = null) {
  let result = await wire(page, operation, parameters, sid);
  const request = result.request_id;
  while (result.status === 'pending') {
    const lookup = await wire(page, 'read_operation_outcome', {target_request_id: request, instance_id: (await snapshot(page)).instance_id});
    result = lookup.outcome?.details?.result || result;
    if (result.status === 'pending') await pause(25);
  }
  assert.equal(result.status, 'succeeded', JSON.stringify(result));
  return result;
}
const experiment = (id, duration) => ({experiment_id: id, configuration: {duration_s: duration,
  recording_budgets: {node: 1000000}, preservation_budget_bytes: 1000000, participating_devices: {node: ['device']}},
  scientific_outputs: [{source_node_id: 'node', source_device_id: 'device', data_product_id: 'frames'}]});
const ended = (state, id) => state?.status?.experiment_lifecycle_evidence?.some(event => event.experiment_id === id && event.event_type === 'experiment_stop');
try {
  let owner = await open();
  const observers = [await open(), await open()];
  for (const page of pages) assert.equal((await snapshot(page)).status.session_id, null);
  await owner.locator('#take-over').click();
  await owner.locator('html[data-control-mode="controlling"]').waitFor();
  await owner.locator('[data-section="setup"]').click();
  await owner.locator('[data-open-setup]').click();
  for (const [selector, value] of [['#experimenter-select', 'scientist'], ['#project-select', 'project'], ['#animal-select', 'animal']])
    await owner.locator(selector).selectOption(value);
  await owner.locator('.session-identity-grid textarea').fill('Live observers');
  await owner.locator('.session-identity-grid input[type="number"]').fill('1');
  await owner.locator('#load-inventory').click();
  await owner.locator('#inventory-status').filter({hasText: 'inventory confirmed'}).waitFor();
  await owner.locator('#session-device-list input').first().check();
  await owner.locator('#artifact-destination').selectOption('default');
  await owner.locator('.launch-session-demo:enabled').click();
  for (const page of pages) await waitState(page, state => state?.status?.session_state === 'running');
  const sid = (await snapshot(owner)).status.session_id;
  assert.ok(sid, JSON.stringify(await snapshot(owner)));
  for (const page of observers) {
    await page.locator('[data-section="session"]').click();
    assert.equal(await page.locator('[data-stop-session]').isDisabled(), true);
  }
  console.log('PASS: launch/start displayed by two live observers without manual refresh');

  await completed(owner, 'start_launched_experiment', experiment('first', 2), sid);
  for (const page of observers) await waitState(page, state => state?.status?.active_experiment_id === 'first');
  for (const page of pages) await waitState(page, ended, 'first');
  for (const page of observers) {
    await page.locator('.experiment-history').evaluate(element => { element.open = true; });
    assert.match(await page.locator('.experiment-history').innerText(), /first/);
    assert.equal((await snapshot(page)).status.active_experiment_id, null);
  }
  console.log('PASS: autonomous completion and displayed scientific execution history');

  await completed(owner, 'start_launched_experiment', experiment('second', 2), sid);
  for (const page of observers) await waitState(page, state => state?.status?.active_experiment_id === 'second');
  for (const page of pages) await waitState(page, ended, 'second');
  await completed(owner, 'start_launched_experiment', experiment('explicit-stop', 60), sid);
  for (const page of observers) await waitState(page, state => state?.status?.active_experiment_id === 'explicit-stop');
  await completed(owner, 'stop_launched_experiment', {experiment_id: 'explicit-stop'}, sid);
  for (const page of pages) await waitState(page, ended, 'explicit-stop');
  console.log('PASS: subsequent autonomous Experiment and explicit Stop observed');

  // Delay a real authoritative response, then deliver a duplicate burst of an
  // already received real notice. One existing coalesced follow-up is sufficient.
  const observer = observers[0], notice = observer.notices.at(-1);
  await pause(300);
  const readCount = () => observer.requests.filter(r => r.operation === 'read_controller_state').length;
  const beforeBurst = readCount();
  await observer.evaluate(notice => {
    window.holdNextRead = true;
    window.testDeliver(new MessageEvent('message', {data: JSON.stringify(notice)}));
  }, notice);
  await observer.waitForFunction(() => Boolean(window.heldRead));
  await observer.evaluate(notice => {
    for (let i = 0; i < 5; i++) window.testDeliver(new MessageEvent('message', {data: JSON.stringify(notice)}));
    const data = window.heldRead; window.heldRead = null; window.holdRead = null;
    window.testDeliver(new MessageEvent('message', {data}));
  }, notice);
  const burstEnd = Date.now() + 5000;
  while (readCount() < beforeBurst + 2 && Date.now() < burstEnd) await pause(25);
  await pause(300);
  assert.equal(readCount() - beforeBurst, 2, 'Duplicate burst uses one current read plus one coalesced follow-up');
  const beforeStale = observer.requests.length;
  await observer.evaluate(notice => {
    for (const replacement of [{controller_id: 'unrelated'}, {instance_id: 'old-owner'}])
      window.testDeliver(new MessageEvent('message', {data: JSON.stringify({...notice, notice: {...notice.notice, ...replacement}})}));
  }, notice);
  await pause(300); assert.equal(observer.requests.length, beforeStale);
  console.log('PASS: observer in-flight follow-up, duplicate coalescing and wrong-owner rejection');

  // Lose the connection after a real read response arrives but before its
  // frontend application; last-known presentation must not claim confirmation.
  await observer.evaluate(notice => {
    window.holdNextRead = true;
    window.testDeliver(new MessageEvent('message', {data: JSON.stringify(notice)}));
  }, notice);
  await observer.waitForFunction(() => Boolean(window.heldRead));
  await observer.evaluate(() => window.testSocket.close());
  await observer.locator('#connection-state').filter({hasText: /Backend disconnected|Unconfirmed/}).waitFor();
  await observer.locator('#connection-state').filter({hasText: 'View Only'}).waitFor();
  await waitState(observer, ended, 'explicit-stop');
  console.log('PASS: failed in-flight read stays last-known and same-browser reconnection restores state');

  // Preserve an actual accepted launch's identity while making only its local
  // presentation uncertain. The revoked browser must read its outcome, not
  // resume the launch/start chain or automatic navigation.
  await owner.evaluate(async () => {
    const {activities, updateActivity} = await import('./activity-history.mjs');
    const entry = activities.find(item => item.operation === 'launch_session');
    entry.navigationPending = false;
    window.holdNextOutcome = true;
    updateActivity(entry, {status: 'uncertain'});
    (await import('./services-view.js')).serviceActions.reconcile();
  });
  await owner.waitForFunction(() => Boolean(window.heldOutcome));
  await owner.locator('[data-section="services"]').click();
  assert.equal(await owner.locator('#services-refresh').inputValue(), '60');
  await owner.locator('#services-refresh').selectOption('5');
  await observers[1].locator('[data-section="services"]').click();
  await observers[1].locator('#services-refresh').selectOption('5');
  await observer.locator('#take-over').click();
  await waitState(observer, state => state?.control?.controlling);
  await waitState(owner, state => state?.control?.controlling === false);
  await owner.evaluate(() => {
    const data = window.heldOutcome; window.holdOutcome = null; window.heldOutcome = null;
    window.testDeliver(new MessageEvent('message', {data}));
  });
  const restored = Date.now() + 5000;
  let reconciled = false;
  while (Date.now() < restored) {
    const entry = await owner.evaluate(async () => (await import('./activity-history.mjs')).activities.find(item => item.operation === 'launch_session'));
    if (entry.status === 'succeeded') { assert.equal(entry.navigationPending, false); reconciled = true; break; }
    await pause(25);
  }
  assert.equal(reconciled, true, 'Revoked browser reconciles accepted launch outcome');
  const revoked = owner;
  owner = observer;
  await owner.locator('[data-section="services"]').click();
  assert.equal(await owner.locator('#services-refresh').inputValue(), '60');
  await owner.locator('#services-refresh').selectOption('5');
  await pause(1000);
  const beforeIdle = pages.map(page => page.requests.length);
  console.log('IDLE BEGIN'); await once(process.stdin, 'data');
  await pause(11500);
  console.log('IDLE END'); await once(process.stdin, 'data');
  const idle = pages.map((page, index) => page.requests.slice(beforeIdle[index]).map(request => request.operation));
  for (let index = 0; index < pages.length; index++) {
    if (pages[index] === owner) {
      assert.ok(idle[index].includes('read_service_status'));
      assert.ok(idle[index].includes('read_controller_state'));
    } else assert.deepEqual(idle[index], [], 'Observer has no timer, including after revocation');
  }
  assert.equal(revoked.requests.filter(r => r.operation === 'start_launched_session').length, 1);
  console.log('Measured 11.5s idle (readiness configured 5s):', JSON.stringify(idle));
  await owner.locator('#services-refresh').selectOption('0');
  assert.equal((await wire(revoked, 'stop_launched_experiment', {experiment_id: 'explicit-stop'}, sid)).status, 'rejected');
  console.log('PASS: takeover, revocation, no observer periodic requests, controlling readiness retained');

  // Close every GUI while a finite Experiment is active. Reopening observers
  // must reconstruct completion without triggering any lifecycle execution.
  await completed(owner, 'start_launched_experiment', experiment('without-gui', 2), sid);
  for (const page of pages) await page.waitForFunction(() => window.testPending.size === 0);
  for (const page of pages) await page.close();
  await pause(2500);
  owner = await open();
  await waitState(owner, ended, 'without-gui');
  await owner.locator('#take-over').click();
  await waitState(owner, state => state?.control?.controlling);
  const finalObservers = [await open(), await open()];
  for (const page of finalObservers) await waitState(page, ended, 'without-gui');
  await completed(owner, 'start_launched_experiment', experiment('failure', 60), sid);
  for (const page of [owner, ...finalObservers]) await waitState(page, state => state?.status?.active_experiment_id === 'failure');
  console.log('INJECT SCIENTIFIC FAILURE');
  await once(process.stdin, 'data');
  for (const page of [owner, ...finalObservers]) await waitState(page, state => state?.status?.experiment_lifecycle_evidence?.some(
    event => event.experiment_id === 'failure' && event.event_type.includes('fail')));
  assert.equal((await snapshot(owner)).status.session_state, 'running');
  console.log('PASS: confirmed scientific failure observed, Session remains running');
  await owner.locator('[data-section="session"]').click();
  await owner.locator('[data-stop-session]').click();
  await owner.locator('[data-confirm-stop]').click();
  for (const page of [owner, ...finalObservers]) await waitState(page, state => state?.status?.session_id === null);
  for (const page of finalObservers) assert.equal(page.requests.some(request => ![
    'read_controller_state', 'read_operation_outcome', 'list_artifact_destinations', 'get_node_inventory',
    'read_synchronization_status', 'read_application_progression'].includes(request.operation)), false);
  assert.deepEqual(errors, []);
  console.log('PASS: reconnect, GUI-independent completion, Normal Stop/preservation/automatic Release and observer authority');
} finally {
  console.log('Measured browser requests:', JSON.stringify(pages.map(counts)));
  try {
    for (const page of pages.filter(page => !page.isClosed()))
      await page.waitForFunction(() => window.testPending.size === 0, null, {timeout: 5000});
  } finally {
    await browser.close();
    process.stdin.destroy();
  }
}
