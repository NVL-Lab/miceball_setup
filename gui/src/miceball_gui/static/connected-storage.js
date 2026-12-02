// Transient Controller readback and explicit whole-Session collection, not a registry.
import {escapeText as esc} from './gui-presentation.js';
import {servicesAdministrator} from './services-view.js';
import {destinationManagementMarkup} from './artifact-destinations.js';
import {activityPresentation} from './activity-presentation.mjs';
import {activities} from './activity-history.mjs';

let adapter, history = null, current = false, loading = false, collecting = false;
let message = 'Historical Session information is unconfirmed.';
let contextKey = '', revision = 0, query = '', outcomeSignature = '', activeSession = null;
let renderKey = '';
const selected = new Set(), deletionSelected = new Set(), details = new Map(), results = new Map();
const panel = () => document.querySelector('#panel-storage');
const operator = () => {
  const select = document.querySelector('#experimenter-select');
  return {experimenter_name: select.value ? select.selectedOptions[0]?.textContent || '' : '', administrator_mode: servicesAdministrator()};
};
const context = () => JSON.stringify([adapter?.snapshot()?.instance_id, adapter?.snapshot()?.control, operator()]);
const collected = row => row.collection_summary?.succeeded === true && row.collection_progress?.outcome_archived === true;
const unresolved = id => activities.some(entry => entry.session_id === id
  && ['collect_saved_session_artifacts_remote', 'delete_original_artifacts'].includes(entry.operation)
  && ['pending', 'uncertain'].includes(entry.status));
const eligible = row => !collected(row) && !unresolved(row.session_id)
  && row.collection_status?.eligible === true && row.collection_status?.collection_available === true;
const identity = row => row.session_name || row.session_id;
const json = value => esc(JSON.stringify(value, null, 2));
const button = (attribute, label, disabled = false) => `<button type="button" ${attribute} ${disabled ? 'disabled' : ''}>${label}</button>`;

function collectionLabel(row) {
  const summary = row.collection_summary;
  if (!summary?.has_outcome) return 'No confirmed collection outcome';
  return `${row.collection_progress?.outcome_archived ? 'Collection outcome archived' : 'Collection preservation unconfirmed'}; ${summary.artifact_count} reported artifacts; ${summary.verified_count} verified`;
}

function storageResult(row) {
  const entry = results.get(row.session_id);
  if (!entry) return '';
  if (collected(row) && entry.operation === 'collect_saved_session_artifacts_remote') {
    if (entry.deletion_requested) return entry.result?.outcome?.details?.deletion?.succeeded === true
      ? 'Collection succeeded. Authorized original deletion succeeded.'
      : 'Collection succeeded. Original deletion was not fully confirmed. No automatic retry.';
    return `${collectionLabel(row)}. Earlier request feedback remains in Storage Activity History.`;
  }
  return activityPresentation(entry).message;
}

function originalLabel(id) {
  const nodes = Object.values(details.get(id)?.nodes || {});
  if (!nodes.length) return 'Original availability unknown; read source details to confirm.';
  const files = nodes.flatMap(node => node.inventory?.artifacts || []);
  const present = files.filter(file => file.file_status === 'present').length;
  const missing = files.filter(file => file.file_status === 'missing').length;
  const unknown = nodes.some(node => !node.confirmed || node.inventory?.issues?.length)
    || files.some(file => !['present', 'missing'].includes(file.file_status));
  return `${present} originals present · ${missing} missing${unknown ? ' · some source availability unconfirmed' : ' · source-owner readback'}`;
}

function bucketMarkup(bucket, deletion, rows, available) {
  const applicable = [...bucket].some(id => deletion ? !unresolved(id) : rows.some(row => row.session_id === id && eligible(row)));
  return `<section class="storage-card ${deletion ? 'storage-delete' : 'storage-bucket'}"><h3>${deletion ? 'Deletion' : 'Collection'} bucket (${bucket.size})</h3>
    <div ${deletion ? '' : 'data-storage-live-bucket'}>${[...bucket].map(id => `<div class="storage-bucket-item"><div class="storage-row"><strong>${esc(identity(rows.find(row => row.session_id === id) || {session_id: id}))}</strong>${button(`${deletion ? 'data-storage-live-delete-remove' : 'data-storage-live-remove'}="${esc(id)}"`, 'Remove', collecting)}</div><small>${esc(id)}</small>${deletion ? `<p>${esc(collectionLabel(rows.find(row => row.session_id === id) || {}))}</p>` : ''}</div>`).join('') || `<p>No Sessions in the ${deletion ? 'deletion' : 'collection'} bucket.</p>`}</div>
    <p>${deletion ? 'Only source originals are selected. Permanent copies and historical evidence are not deletion targets.' : 'Whole Sessions only. Originals are preserved unless deletion is explicitly authorized in review.'}</p>
    ${button(`${deletion ? 'data-storage-live-delete-review' : 'data-storage-live-review'} class="dialog-button ${deletion ? '' : 'dialog-button--primary'}"`, deletion ? 'Delete originals — review selection' : 'Store — review selection', !available || !applicable || !adapter?.canControl())}
    ${[...bucket].some(unresolved) ? '<p>Unconfirmed selections remain here for reconciliation and will not be resubmitted.</p>' : ''}
    ${bucket.size && !applicable && current && !collecting ? '<p>No selected Session is currently eligible for a new request. Inspect its reported availability or remove it from this bucket.</p>' : ''}
    ${!adapter?.canControl() ? '<p>Current Controller control is required.</p>' : !current ? '<p>Refresh Sessions to confirm current availability.</p>' : collecting ? '<p>An authorized batch is awaiting its outcomes.</p>' : ''}</section>`;
}

export function renderConnectedStorage() {
  const root = panel();
  if (!root) return;
  const key = JSON.stringify([history, current, loading, collecting, activeSession, message, query, [...selected], [...deletionSelected], [...details], [...results].map(([id, entry]) => [id, entry.status, entry.result, entry.error]), adapter?.canControl(), destinationManagementMarkup()]);
  if (key === renderKey) return;
  renderKey = key;
  const opened = new Set([...root.querySelectorAll('details[open][data-storage-detail]')].map(item => item.dataset.storageDetail));
  const rows = history?.sessions || [], available = current && !loading && !collecting;
  const visible = rows.filter(row => JSON.stringify([row.session_id, row.session_name, row.experimenter_name]).toLowerCase().includes(query.toLowerCase()));
  const historyVisible = visible.filter(row => query || !collected(row) || !Number.isFinite(row.collection_summary?.finished_at)
      || Date.now() / 1000 - row.collection_summary.finished_at <= 30 * 86400 || deletionSelected.has(row.session_id));
  const uncertainCollections = activities.some(entry => entry.operation === 'collect_saved_session_artifacts_remote'
    && ['pending', 'uncertain'].includes(entry.status) && !rows.some(row => row.session_id === entry.session_id
      && collected(row) && row.collection_summary?.evidence_id === entry.evidence_id));
  const progress = collecting === 'collection' ? `${activeSession || ''}: request pending; authoritative completion is not yet confirmed.`
    : uncertainCollections ? 'Collection outcome unconfirmed; whether transfer is still active is unknown.' : 'No collection in progress.';
  root.innerHTML = `<header><h2 class="visually-hidden" id="heading-storage">Storage</h2><p>Controller-mediated historical readback and whole-Session collection.</p></header>
    <div class="storage-tabs">${button('data-storage-live-refresh', 'Refresh Sessions', !adapter || loading)}</div>
    <p role="status" data-storage-live-feedback>${esc(message)}${history && !current ? ' Last-known history only; current availability unconfirmed.' : ''}</p>
    <div class="storage-columns"><section class="storage-card"><h3>Data on AcquisitionNodes</h3>
    <label>Search Sessions<input type="search" data-storage-live-query value="${esc(query)}"></label>
    ${button('data-storage-live-pending', 'Collect everything pending', !available || !adapter?.canControl())}
    ${visible.map(row => `<article class="storage-session" draggable="${available && eligible(row) && adapter?.canControl() ? 'true' : 'false'}" data-storage-live-drag="${esc(row.session_id)}"><div class="storage-row"><div><strong>${esc(identity(row))}</strong><small>${esc(row.session_id)} · ${esc(row.experimenter_name || 'Owner unavailable')}</small></div><div class="storage-row">${button(`data-storage-live-add="${esc(row.session_id)}"`, selected.has(row.session_id) ? 'In collection bucket' : 'Add to collection', !available || !eligible(row) || selected.has(row.session_id) || !adapter?.canControl())}${button(`data-storage-live-delete-add="${esc(row.session_id)}"`, deletionSelected.has(row.session_id) ? 'In deletion bucket' : 'Add to deletion', !available || unresolved(row.session_id) || deletionSelected.has(row.session_id) || !adapter?.canControl())}</div></div>
      <p>${esc(row.collection_status?.lifecycle_state || 'Lifecycle unavailable')} · ${esc(collectionLabel(row))}</p>
      <p>${esc(row.collection_status?.availability_reason || row.collection_status?.eligibility_reason || 'StorageManager admission is checked again on collection.')}</p>
      <p>${esc(originalLabel(row.session_id))}</p>
      <details data-storage-detail="${esc(row.session_id)}" ${opened.has(row.session_id) ? 'open' : ''}><summary>Session, Experiments and artifacts</summary>
      ${button(`data-storage-live-inspect="${esc(row.session_id)}"`, 'Read source details', !available)}
      <p>Recorded artifact count: ${esc(row.collection_progress?.artifact_count ?? 'unavailable')}. Source reachability is independent of historical discovery.</p>
      <pre>${json(details.get(row.session_id) || row)}</pre></details>
      ${results.has(row.session_id) ? `<p data-storage-live-result="${esc(row.session_id)}">${esc(storageResult(row))}</p>` : ''}</article>`).join('') || `<p>${current ? 'No matching historical Sessions in the confirmed readback.' : 'Historical Session discovery unavailable. No empty-history conclusion is implied.'}</p>`}
    </section><div class="storage-operations">${bucketMarkup(selected, false, rows, available)}
    <section class="storage-card"><h3>Collection progress</h3><p role="status">${esc(progress)}</p><p>Live artifact, byte progress, verification progress, speed and estimated remaining time are unavailable. Recorded per-file outcomes are available in source details and history.</p><details><summary>Storage capacity</summary><pre data-storage-live-capacity>${history?.capacity ? json(history.capacity) : 'Capacity unavailable'}</pre><p>Capacity is an owner observation, not collection admission.</p></details></section>
    ${bucketMarkup(deletionSelected, true, rows, available)}</div></div>
    <details class="storage-card" data-storage-detail="history" ${opened.has('history') ? 'open' : ''}><summary>Storage Activity History</summary><p>Successful collection history defaults to 30 days. Search Sessions to include older successful collections.</p>
      ${historyVisible.filter(row => row.collection_summary?.has_outcome).map(row => `<p>${esc(identity(row))}: ${esc(collectionLabel(row))}</p>`).join('')}
      ${activities.filter(entry => ['collect_saved_session_artifacts_remote', 'delete_original_artifacts'].includes(entry.operation)
        && visible.some(row => row.session_id === entry.session_id)
        && (['pending', 'uncertain'].includes(entry.status) || historyVisible.some(row => row.session_id === entry.session_id)))
        .map(entry => `<p>${esc(entry.session_id)} · ${esc(activityPresentation(entry).message)}</p>`).join('')}
      ${[...details].filter(([id]) => historyVisible.some(row => row.session_id === id)).map(([id, data]) => `<details><summary>${esc(id)} · preserved collection and deletion records</summary><pre>${json({collection: data.collection_history, deletion: data.deletion_history, nodes: data.nodes})}</pre></details>`).join('')}
    </details>`;
  root.insertAdjacentHTML('beforeend', destinationManagementMarkup());
}

export function syncConnectedStorage() {
  const key = context();
  if (key !== contextKey) {
    contextKey = key; revision++; current = false; history = null; details.clear(); selected.clear(); deletionSelected.clear(); results.clear();
    message = 'Controller or operator context changed. Refresh Sessions; earlier requests are not replayed. Their outcomes remain in Activity History.';
  }
  for (const entry of activities.filter(entry => ['collect_saved_session_artifacts_remote', 'delete_original_artifacts'].includes(entry.operation) && entry.session_id))
    results.set(entry.session_id, entry);
  renderConnectedStorage();
}

export function invalidateConnectedStorage() {
  revision++; current = false;
  message = 'Controller connection unconfirmed. Refresh Sessions after reconnecting.';
  renderConnectedStorage();
}

export async function refreshConnectedStorage(reconcile = true) {
  if (!adapter || loading) return;
  syncConnectedStorage();
  const version = revision;
  loading = true; message = 'Reading historical Sessions; confirmation pending.'; renderConnectedStorage();
  try {
    if (reconcile) await adapter.refreshOutcomes();
    if (version !== revision) return;
    const data = await adapter.read('read_storage_sessions', operator(), null);
    if (version !== revision) return;
    if (!Array.isArray(data.sessions)) throw new Error('Historical Session response is invalid.');
    history = data; current = true; details.clear();
    for (const id of selected) if (data.sessions.some(row => row.session_id === id && collected(row)
        && (!results.get(id)?.evidence_id || row.collection_summary?.evidence_id === results.get(id).evidence_id))) selected.delete(id);
    message = `${data.sessions.length} historical Sessions received. Discovery is not collection.`;
  } catch (error) {
    if (version === revision) { current = false; message = `Historical readback unconfirmed: ${error.message}`; }
  } finally { loading = false; renderConnectedStorage(); }
}

async function inspectSession(id) {
  if (!current || loading || collecting) return;
  const version = revision;
  loading = true; message = 'Reading Session and original-owner details; confirmation pending.'; renderConnectedStorage();
  try {
    const data = await adapter.read('read_storage_session', operator(), id);
    if (version !== revision) return;
    if (data.session_id !== id) throw new Error('Historical Session identity mismatch.');
    details.set(id, data); message = 'Session details received. Unconfirmed original owners do not remove historical records.';
  } catch (error) { if (version === revision) message = `Source detail readback unconfirmed: ${error.message}. Historical Session information is retained.`; }
  finally { loading = false; renderConnectedStorage(); }
}

function reviewDeletion(dialog) {
  const ids = [...deletionSelected].filter(id => !unresolved(id)), version = revision, owner = operator();
  if (!ids.length) return;
  const uncollected = ids.some(id => !collected(history.sessions.find(row => row.session_id === id) || {}));
  dialog.innerHTML = `<h2>Review original-file deletion</h2><ul>${ids.map(id => `<li>${esc(id)} — entire Session, all original scientific artifact files</li>`).join('')}</ul>
    <p class="${uncollected ? 'storage-loss-warning' : ''}">${uncollected ? 'PERMANENT SCIENTIFIC DATA LOSS: some selected originals have no confirmed verified collection. Deletion may destroy the only scientific copy.' : 'Verified collection is recorded. Only AcquisitionNode originals will be deleted.'}</p>
    <p>Active, unsafe, ambiguous or recovery-dependent files are rejected by their owners. Permanent copies, metadata and evidence are not deletion targets.</p>
    <label><input type="checkbox" data-storage-delete-acknowledge>I authorize this irreversible deletion and acknowledge the stated data-loss risk.</label>
    <div class="catalog-dialog__actions">${button('data-storage-live-cancel', 'Cancel')}${button('data-storage-delete-confirm', 'Delete originals', true)}</div>`;
  const acknowledge = dialog.querySelector('[data-storage-delete-acknowledge]');
  const confirm = dialog.querySelector('[data-storage-delete-confirm]');
  acknowledge.onchange = () => { confirm.disabled = !acknowledge.checked; };
  dialog.querySelector('[data-storage-live-cancel]').onclick = () => dialog.close();
  confirm.onclick = async () => {
    if (!acknowledge.checked || collecting || version !== revision || !current || !adapter.canControl()
        || !ids.every(id => deletionSelected.has(id) && !unresolved(id))) return;
    confirm.disabled = true; dialog.close(); collecting = 'deletion';
    try {
      for (const id of ids) {
        if (version !== revision || !adapter.canControl()) break;
        activeSession = id; message = `${id}: original deletion requested; owner confirmation pending.`; renderConnectedStorage();
        const entry = await adapter.delete(id, {...owner, operation_id: crypto.randomUUID(), experiment_ids: null,
          confirmed: true, warning_acknowledged: true});
        if (version !== revision) break;
        results.set(id, entry);
        if (entry.status === 'succeeded') deletionSelected.delete(id);
        message = `${id}: ${activityPresentation(entry).message}`;
      }
    } finally {
      collecting = false; activeSession = null;
      if (version === revision) {
        await refreshConnectedStorage(false);
        for (const id of ids) if (adapter.canControl()) await inspectSession(id);
      }
      renderConnectedStorage();
    }
  };
  dialog.showModal();
}

export function installConnectedStorage(operations) {
  adapter = operations;
  const dialog = document.createElement('dialog'); dialog.className = 'catalog-dialog storage-dialog'; document.body.append(dialog);
  panel().addEventListener('click', event => {
    const target = event.target.closest('button');
    if (!target || target.disabled) return;
    if (target.hasAttribute('data-storage-live-refresh')) { refreshConnectedStorage(); return; }
    if (target.dataset.storageLiveInspect) { inspectSession(target.dataset.storageLiveInspect); return; }
    if (target.dataset.storageLiveRemove && !collecting) selected.delete(target.dataset.storageLiveRemove);
    if (target.dataset.storageLiveDeleteRemove && !collecting) deletionSelected.delete(target.dataset.storageLiveDeleteRemove);
    if (current && !collecting && adapter.canControl()) {
      if (target.dataset.storageLiveAdd && history.sessions.some(row => row.session_id === target.dataset.storageLiveAdd && eligible(row))) {
        selected.add(target.dataset.storageLiveAdd); deletionSelected.delete(target.dataset.storageLiveAdd);
      }
      if (target.dataset.storageLiveDeleteAdd && !unresolved(target.dataset.storageLiveDeleteAdd)) {
        deletionSelected.add(target.dataset.storageLiveDeleteAdd); selected.delete(target.dataset.storageLiveDeleteAdd);
      }
      if (target.hasAttribute('data-storage-live-delete-review')) { reviewDeletion(dialog); return; }
      if (target.hasAttribute('data-storage-live-pending')) history.sessions.filter(row => eligible(row)
        && row.collection_summary?.succeeded !== true).forEach(row => { selected.add(row.session_id); deletionSelected.delete(row.session_id); });
      if (target.hasAttribute('data-storage-live-review') && selected.size) {
        const ids = [...selected].filter(id => history.sessions.some(row => row.session_id === id && eligible(row))), version = revision, owner = operator();
        if (!ids.length) return;
        dialog.innerHTML = `<h2>Review whole-Session collection</h2><ul>${ids.map(id => `<li>${esc(identity(history.sessions.find(row => row.session_id === id)))} · ${esc(id)} — entire Session, all original scientific artifact files</li>`).join('')}</ul><label><input type="checkbox" data-storage-live-delete>Delete originals after successful collection</label><p>Leave unchecked to preserve original recordings.</p><label data-storage-live-warning hidden><input type="checkbox" data-storage-live-acknowledge>I understand that deleting these originals is irreversible. Deletion requires verified global copies and preserved evidence; global copies and historical records are not deleted.</label><div class="catalog-dialog__actions">${button('data-storage-live-cancel', 'Cancel')}${button('data-storage-live-confirm class="dialog-button dialog-button--primary"', 'Store')}</div>`;
        const deletion = dialog.querySelector('[data-storage-live-delete]');
        const acknowledgment = dialog.querySelector('[data-storage-live-acknowledge]');
        const confirm = dialog.querySelector('[data-storage-live-confirm]');
        deletion.onchange = () => {
          acknowledgment.checked = false;
          acknowledgment.closest('label').hidden = !deletion.checked;
          confirm.disabled = deletion.checked;
        };
        acknowledgment.onchange = () => { confirm.disabled = deletion.checked && !acknowledgment.checked; };
        dialog.querySelector('[data-storage-live-cancel]').onclick = () => dialog.close();
        dialog.querySelector('[data-storage-live-confirm]').onclick = async event => {
          if (collecting || version !== revision || !current || !adapter.canControl()
              || !ids.every(id => selected.has(id) && history.sessions.some(row => row.session_id === id && eligible(row)))) { dialog.close(); return; }
          if (deletion.checked && !acknowledgment.checked) return;
          const deleteOriginals = deletion.checked;
          event.target.disabled = true; dialog.close(); collecting = 'collection';
          try {
            for (const id of ids) {
              if (version !== revision || !adapter.canControl()) { message = 'Remaining selections were not submitted: control or confirmation is unavailable.'; break; }
              activeSession = id; message = `${id}: collection requested; awaiting authoritative outcome.`; renderConnectedStorage();
              const result = await adapter.collect(id, {...owner, evidence_id: crypto.randomUUID(),
                ...(deleteOriginals ? {deletion: {operation_id: crypto.randomUUID(), experiment_ids: null,
                  confirmed: true, warning_acknowledged: true}} : {})});
              if (version !== revision) break;
              results.set(id, result);
              message = `${id}: ${activityPresentation(result).message}`;
              if (result.status === 'succeeded') selected.delete(id);
              renderConnectedStorage();
            }
          } finally { collecting = false; activeSession = null; if (version === revision) await refreshConnectedStorage(false); renderConnectedStorage(); }
        };
        dialog.showModal(); return;
      }
    }
    renderConnectedStorage();
  });
  panel().addEventListener('input', event => {
    if (!event.target.hasAttribute('data-storage-live-query')) return;
    const caret = event.target.selectionStart; query = event.target.value; renderConnectedStorage();
    const input = panel().querySelector('[data-storage-live-query]'); input.focus(); input.setSelectionRange(caret, caret);
  });
  panel().addEventListener('dragstart', event => {
    const source = event.target.closest('[data-storage-live-drag][draggable="true"]');
    if (source) event.dataTransfer.setData('text/plain', source.dataset.storageLiveDrag);
  });
  panel().addEventListener('dragover', event => { if (event.target.closest('[data-storage-live-bucket]')) event.preventDefault(); });
  panel().addEventListener('drop', event => {
    if (!event.target.closest('[data-storage-live-bucket]')) return;
    event.preventDefault();
    const id = event.dataTransfer.getData('text/plain');
    if (current && !loading && !collecting && adapter.canControl() && history.sessions.some(row => row.session_id === id && eligible(row))) { selected.add(id); deletionSelected.delete(id); }
    renderConnectedStorage();
  });
  document.addEventListener('gui-section-changed', event => { if (event.detail === 'storage' && !current) refreshConnectedStorage(); });
  for (const target of [document, document.querySelector('#experimenter-select')]) target.addEventListener(target === document ? 'gui-administrator-changed' : 'change', () => { dialog.close(); syncConnectedStorage(); });
  document.addEventListener('gui-activity-changed', () => {
    syncConnectedStorage();
    const signature = JSON.stringify([...results].map(([id, entry]) => [id, entry.status, entry.result?.outcome?.details?.collection_outcome?.archival_confirmed]));
    if (signature !== outcomeSignature) {
      outcomeSignature = signature;
      if (!collecting && !loading && adapter.canControl() && [...results.values()].some(entry => ['succeeded', 'failed'].includes(entry.status)
          || entry.result?.outcome?.details?.collection_outcome?.archival_confirmed === true))
        refreshConnectedStorage(false);
    }
  });
  syncConnectedStorage();
}
