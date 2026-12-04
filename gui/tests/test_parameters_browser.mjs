import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.LAB_SYNC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({headless: true, channel: process.env.LAB_SYNC_BROWSER_CHANNEL || undefined});
const page = await browser.newPage({viewport: {width: 1440, height: 1000}}), errors = [];
page.on('pageerror', error => errors.push(error.message));
const origin = process.env.MICEBALL_PARAMETERS_ORIGIN;
let inventory = JSON.parse(process.env.MICEBALL_PARAMETERS_INVENTORY);
const snapshot = {controller_id: 'controller', instance_id: 'controller', browser_control_required: true, control: {controlling: true, generation: 1}, configured_nodes: ['node'], configured_services: [], pending_operations: [], configuration: null, status: {session_id: null}, experiments: []};
await page.routeWebSocket('**/ws', socket => {
  socket.onMessage(raw => {
    const message = JSON.parse(raw);
    if (message.operation === 'view_only') snapshot.control.controlling = false;
    if (message.operation === 'take_browser_control') snapshot.control.controlling = true;
    socket.send(JSON.stringify({type: 'result', id: message.id, instance_id: 'controller', result: {status: 'succeeded', outcome: {details: message.operation === 'get_node_inventory' ? inventory : snapshot}}}));
  });
  socket.send(JSON.stringify({type: 'connected', browser_id: 'parameters'}));
});
const section = name => page.evaluate(name => document.dispatchEvent(new CustomEvent('gui-section', {detail: name})), name);
const values = async () => page.evaluate(async () => {
  const {state} = await import('/protocol-setup.js');
  const {parameterEntries} = await import('/experiment-demo.mjs');
  return parameterEntries(state).map(item => item.configuration);
});
try {
  await page.goto(origin); await page.locator('html[data-control-mode="controlling"]').waitFor();
  await page.locator('#load-inventory').click(); await page.locator('#session-device-list input').check();
  await section('parameters');
  assert.equal(await page.locator('[data-setup-parameters], [data-step-parameters], #setup-parameter-step').count(), 0);
  assert.equal(await page.locator('[data-parameter-occurrence]').count(), 1);
  assert.equal(await page.locator('[data-framework-field="experimentId"]').count(), 1);
  assert.equal(await page.locator('[data-parameter-participant]').count(), 0);
  const rate = page.getByLabel('rate', {exact: true});
  for (const invalid of ['0', '3.1']) {await rate.fill(invalid); assert.equal(await rate.evaluate(input => input.checkValidity()), false);}
  await rate.fill('.5'); await page.getByLabel('count', {exact: true}).selectOption('0');
  const text = '  "quoted" \\ Ω\nline'; await page.getByLabel('advanced_text', {exact: true}).fill(text);
  for (const invalid of ['', '0', '-1']) {
    await page.locator('[data-experiment-duration]').fill(invalid);
    assert.equal(await page.locator('[data-experiment-duration]').evaluate(input => input.checkValidity()), false);
  }
  await page.locator('[data-experiment-duration]').fill('.5');
  assert.equal(await page.locator('[data-experiment-duration]').evaluate(input => input.checkValidity()), true);
  await page.locator('[data-experiment-duration]').fill('17'); await page.locator('[data-scientific-output]').check();
  const free = await values(); await section('session'); await section('parameters'); assert.deepEqual(await values(), free);
  assert.equal(await page.locator('.parameter-step').evaluate(card => {
    const bounds = card.getBoundingClientRect();
    return [...card.querySelectorAll('input, textarea, select, button')].every(control => {
      const rect = control.getBoundingClientRect();
      return !rect.width || (rect.left >= bounds.left && rect.right <= bounds.right);
    });
  }), true, 'Free Mode controls remain inside their configuration card');
  if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: process.env.LAB_SYNC_GUI_EVIDENCE_DIR + '/decision465-free.png'});
  await section('setup');
  await page.selectOption('#experimenter-select', '__new_experimenter'); await page.locator('#catalog-fields [name="name"]').fill('Scientist');
  await page.locator('#catalog-save').click(); await page.locator('#catalog-dialog').waitFor({state: 'hidden'});
  const actor = await page.locator('#experimenter-select').inputValue();
  await page.selectOption('#project-select', '__new_project'); await page.locator('#catalog-fields [name="project_name"]').fill('Study');
  await page.locator('#catalog-fields [name="primary_experimenter"]').selectOption(actor);
  await page.locator('#catalog-save').click(); await page.locator('#catalog-dialog').waitFor({state: 'hidden'});
  const projectId = await page.locator('#project-select').inputValue();
  const protocol = {id: 'procedure', projectId, owner: actor, name: 'Procedure', protected: false, description: '', steps:
    ['one', 'two'].map((id, index) => ({id, name: index ? 'Second' : 'First', operation: 'acquisition', type: 'Experiment', mandatory: true, required: [], optional: []}))};
  const current = await (await page.request.get(origin + '/api/catalog')).json();
  const response = await page.request.post(origin + '/api/catalog', {headers: {Origin: origin}, data: {collection: 'protocols', record: protocol, actor, expected_revision: current.revision}});
  assert.equal(response.status(), 200, await response.text());
  await page.evaluate(async () => {const {loadCatalog} = await import('/catalog-client.mjs'); await loadCatalog();});
  await page.selectOption('#protocol-select', 'procedure'); await section('parameters');
  const cards = page.locator('[data-parameter-occurrence]'); assert.equal(await cards.count(), 2);
  assert.equal(await page.locator('[data-framework-field="experimentId"]').count(), 0);
  await cards.nth(0).locator('[data-experiment-duration]').fill('30'); await cards.nth(1).locator('[data-experiment-duration]').fill('60');
  await cards.nth(0).getByLabel('rate', {exact: true}).fill('1'); await cards.nth(1).getByLabel('rate', {exact: true}).fill('2');
  await cards.nth(0).getByLabel('advanced_text', {exact: true}).fill(text);
  const exactText = ' Ω\r\n\0\u0001\ud800"\\ ';
  const exactInput = cards.nth(0).getByLabel('advanced_text', {exact: true});
  await exactInput.locator('xpath=following-sibling::button[@data-string-mode]').click();
  await exactInput.fill(JSON.stringify(exactText));
  let configured = await values();
  await page.evaluate(async () => {
    const {state} = await import('/protocol-setup.js');
    const {parameterEntries, experimentEstimateKey} = await import('/experiment-demo.mjs');
    const {renderStorageEstimate} = await import('/parameters-view.js');
    const entries = parameterEntries(state), configuration = entries[1].configuration;
    state.expectedSize = {configuration, key: experimentEstimateKey(configuration), pending: true};
    for (const entry of entries) renderStorageEstimate(entry.configuration);
  });
  assert.doesNotMatch(await cards.nth(0).locator('[data-expected-size]').textContent(), /Calculating/);
  assert.match(await cards.nth(1).locator('[data-expected-size]').textContent(), /Calculating/);
  await page.evaluate(async () => {
    const {state} = await import('/protocol-setup.js'); state.expectedSize = null;
    const {parameterEntries} = await import('/experiment-demo.mjs'), {renderStorageEstimate} = await import('/parameters-view.js');
    for (const entry of parameterEntries(state)) renderStorageEstimate(entry.configuration);
  });
  await page.locator('[data-save-session-template]').click();
  await page.locator('dialog[open] [type="submit"]').click();
  assert.match(await page.locator('#activity-history').textContent(), /Catalog save.*Name/s);
  await page.locator('dialog[open] input[name="name"]').fill('Complete procedure');
  await page.locator('dialog[open] [type="submit"]').click(); await page.locator('dialog[open]').waitFor({state: 'hidden'});
  const catalog = (await (await page.request.get(origin + '/api/catalog')).json()).catalog, saved = catalog.templates[0];
  assert.deepEqual(Object.values(saved.configurations), configured);
  assert.equal(catalog.protocols[0].steps.some(step => 'parameters' in step || 'configuration' in step), false);
  await cards.nth(0).locator('[data-experiment-duration]').fill('90');
  assert.equal((await (await page.request.get(origin + '/api/catalog')).json()).catalog.templates[0].configurations.one.durationSeconds, 30);
  await page.locator('[data-save-session-template]').click(); await page.locator('dialog[open] input[name="name"]').fill('Complete procedure');
  await page.locator('dialog[open] [type="submit"]').click(); await page.locator('dialog[open]').waitFor({state: 'hidden'});
  configured = await values();
  const overwritten = (await (await page.request.get(origin + '/api/catalog')).json()).catalog.templates;
  assert.equal(overwritten.length, 1); assert.equal(overwritten[0].id, saved.id);
  assert.deepEqual(Object.values(overwritten[0].configurations), configured);
  assert.equal(overwritten[0].configurations.one.values[JSON.stringify(['node', 'camera', 'advanced_text'])], exactText);
  await section('setup'); await page.selectOption('#session-template', saved.id); await section('parameters'); assert.deepEqual(await values(), configured);
  const dimensions = await cards.evaluateAll(items => items.map(item => {const r=item.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width};}));
  assert.equal(dimensions[0].y, dimensions[1].y, 'Small Steps pack beside each other');
  for (const theme of ['light', 'dark']) for (const width of [1440, 800, 390]) {
    await page.setViewportSize({width, height: 900}); await page.evaluate(theme => document.documentElement.dataset.theme = theme, theme); await section('parameters');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= Math.max(innerWidth, 720) + 1), true);
    assert.equal(await cards.locator('[data-experiment-duration]').first().evaluate(input => input.getBoundingClientRect().width < 120), true);
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: process.env.LAB_SYNC_GUI_EVIDENCE_DIR + '/decision465-' + theme + '-' + width + '.png', fullPage: true});
  }
  await page.locator('#view-only').click(); await page.locator('html[data-control-mode="view-only"]').waitFor();
  assert.equal(await cards.locator('[data-experiment-duration]').first().isDisabled(), true);
  await page.locator('#take-over').click(); await page.locator('html[data-control-mode="controlling"]').waitFor();
  assert.equal(await cards.locator('[data-experiment-duration]').first().isEnabled(), true); assert.deepEqual(await values(), configured);
  // Larger declared fixture: whole-Step packing, internal wrapping only when
  // necessary, and a structural Step without manufactured parameter controls.
  inventory = JSON.parse(process.env.MICEBALL_PARAMETERS_WIDE_INVENTORY);
  await section('setup'); await page.locator('#load-inventory').click();
  for (const input of await page.locator('#session-device-list input').all()) if (await input.isEnabled()) await input.check();
  const latest = await (await page.request.get(origin + '/api/catalog')).json();
  const packed = {...protocol, id: 'packing', name: 'Packing', steps: [
    {id: 'small-one', name: 'Initial', operation: 'acquisition', mandatory: true, required: ['group-0'], optional: []},
    {id: 'small-two', name: 'Baseline', operation: 'acquisition', mandatory: true, required: ['group-1'], optional: []},
    {id: 'wide', name: 'Five devices', operation: 'acquisition', mandatory: true, required: Array.from({length: 5}, (_, i) => 'group-' + i), optional: []},
    {id: 'structural', name: 'No supplied configuration', operation: 'Analysis', mandatory: true, required: [], optional: []}]};
  const stored = await page.request.post(origin + '/api/catalog', {headers: {Origin: origin}, data: {collection: 'protocols', record: packed, actor, expected_revision: latest.revision}});
  assert.equal(stored.status(), 200, await stored.text());
  await page.evaluate(async () => (await import('/catalog-client.mjs')).loadCatalog());
  await page.selectOption('#protocol-select', 'packing'); await section('parameters');
  assert.equal(await page.locator('[data-parameter-occurrence="wide"] .parameter-device').count(), 5);
  assert.equal(await page.locator('.parameter-step-structural input, .parameter-step-structural .parameter-device').count(), 0);
  for (const theme of ['light', 'dark']) for (const width of [1440, 800]) {
    await page.setViewportSize({width, height: 1000}); await page.evaluate(theme => document.documentElement.dataset.theme = theme, theme);
    await page.locator('#panel-parameters').evaluate(panel => panel.scrollTop = 0);
    const rectangles = await page.locator('[data-parameter-occurrence]').evaluateAll(items => items.map(item => {const r=item.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom};}));
    if (width === 1440) {assert.equal(rectangles[0].y, rectangles[1].y); assert.ok(rectangles[2].y > rectangles[0].y);}
    const overflow = await page.locator('[data-parameter-occurrence]').evaluateAll(items => items.flatMap(card => {
      const outer = card.getBoundingClientRect(); return [...card.querySelectorAll('input, select, textarea, .parameter-device')].filter(input => input.getBoundingClientRect().right > outer.right + 1).map(input => ({step: card.dataset.parameterOccurrence, control: input.outerHTML.slice(0, 140), right: input.getBoundingClientRect().right, cardRight: outer.right, width: input.getBoundingClientRect().width}));
    }));
    assert.equal(await page.locator('[data-parameter-occurrence]').evaluateAll(items => items.every(card => {
      const outer=card.getBoundingClientRect(); return [...card.querySelectorAll('input, select, textarea, .parameter-device')].every(input => input.getBoundingClientRect().right <= outer.right + 1);
    })), true, 'Controls and device columns fit inside their Step: ' + JSON.stringify({width, overflow}));
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: process.env.LAB_SYNC_GUI_EVIDENCE_DIR + '/decision465-packing-' + theme + '-' + width + '.png', fullPage: true});
    await page.locator('[data-parameter-occurrence="wide"]').evaluate(element => element.scrollIntoView({block: 'start'}));
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: process.env.LAB_SYNC_GUI_EVIDENCE_DIR + '/decision465-wide-' + theme + '-' + width + '.png'});
    await page.locator('.parameter-step-structural').scrollIntoViewIfNeeded();
    assert.equal(await page.locator('.parameter-step-structural').isVisible(), true);
    if (process.env.LAB_SYNC_GUI_EVIDENCE_DIR) await page.screenshot({path: process.env.LAB_SYNC_GUI_EVIDENCE_DIR + '/decision465-bottom-' + theme + '-' + width + '.png'});
  }
  assert.deepEqual(errors, []);
  console.log('PASS: one workspace; typed constraints/exact text; independent Step values; complete durable template save/load; procedural ownership; navigation; responsive packing; both themes; View Only.');
} catch (error) {console.error(errors); console.error(await page.locator('body').innerText()); throw error;}
finally {await browser.close();}
