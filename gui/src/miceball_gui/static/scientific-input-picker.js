import {escapeText as escape} from './gui-presentation.js';

export function openScientificInputPicker({nodes, read, confirm, isCurrent}) {
  const dialog = document.createElement('dialog');
  dialog.className = 'catalog-dialog scientific-input-dialog';
  dialog.innerHTML = `<h2>Load existing recording</h2><p class="prototype-caption">Confirming Select file satisfies this Step; it does not execute an Experiment or Analysis.</p>
    <form data-input-location><button type="button" data-input-parent title="Parent directory" aria-label="Parent directory">↑</button><label>Current directory<input data-input-path></label><button type="submit" title="Open directory">Open</button></form>
    <p class="prototype-caption" data-input-node></p><div class="scientific-input-toolbar"><button type="button" data-input-roots ${nodes.length === 1 ? 'hidden' : ''}>Acquisition locations</button></div>
    <div class="scientific-input-entries" role="group" aria-label="Files and directories"></div><button type="button" data-input-more hidden>Load more entries</button><p class="prototype-caption" data-input-selection>No file selected.</p><p class="prototype-caption" role="status" data-input-error></p>
    <div class="catalog-dialog__actions"><button type="button" data-input-cancel>Cancel</button><button type="button" data-input-confirm class="dialog-button dialog-button--primary" disabled>Select file</button></div>`;
  document.body.append(dialog);
  const $ = selector => dialog.querySelector(selector);
  let version = 0, node = null, directory = null, selected = null, busy = false;
  const selection = () => { $('[data-input-selection]').textContent = selected ? `Selected: ${selected.name}` : 'No file selected.'; $('[data-input-confirm]').disabled = busy || !selected || !isCurrent(); };
  const icon = kind => kind === 'directory' ? '<span aria-hidden="true" class="node-file-icon node-folder-icon"></span>'
    : '<svg class="node-file-glyph" aria-hidden="true"><use href="#icon-session"></use></svg>';
  function roots() {
    version++; node = directory = selected = null;
    $('[data-input-path]').value = ''; $('[data-input-node]').textContent = 'Acquisition recording locations';
    $('[data-input-parent]').disabled = true; $('[data-input-more]').hidden = true;
    $('[data-input-error]').textContent = '';
    $('.scientific-input-entries').innerHTML = nodes.map(id => `<button type="button" data-input-root="${escape(id)}">${icon('directory')}${escape(id)} / scientific storage</button>`).join('');
    selection();
  }
  async function navigate(id, path = null, offset = 0) {
    if (busy || !isCurrent()) return;
    const ticket = ++version;
    node = id; $('[data-input-node]').textContent = id;
    busy = true; selected = null; selection(); $('[data-input-error]').textContent = 'Reading directory; confirmation pending.';
    try {
      const result = await read(id, path, offset);
      if (ticket !== version || !dialog.open || !isCurrent()) return;
      if (result.kind !== 'directory') throw new Error('Choose a directory for navigation.');
      if (offset > 0 && directory?.path === result.path) result.entries = [...directory.entries, ...result.entries];
      node = id; directory = result;
      $('[data-input-path]').value = result.path; $('[data-input-node]').textContent = id;
      $('[data-input-parent]').disabled = result.path === result.parent;
      $('[data-input-more]').hidden = result.next_offset == null;
      $('.scientific-input-entries').innerHTML = result.entries.map(entry => `<button type="button" data-input-entry="${escape(entry.path)}" data-input-kind="${escape(entry.kind)}" ${entry.kind === 'unavailable' ? 'disabled' : ''}>${icon(entry.kind)}${escape(entry.name)}</button>`).join('') || '<p>No entries in this directory.</p>';
      $('[data-input-error]').textContent = '';
    } catch (error) { if (ticket === version && dialog.open) $('[data-input-error]').textContent = error.message; }
    finally { busy = false; selection(); }
  }
  $('[data-input-location]').onsubmit = event => {event.preventDefault(); if (node) navigate(node, $('[data-input-path]').value);};
  $('[data-input-roots]').onclick = () => {if (!busy) roots();};
  $('[data-input-parent]').onclick = () => {if (directory) navigate(node, directory.parent);};
  $('[data-input-more]').onclick = () => {if (directory) navigate(node, directory.path, directory.next_offset);};
  $('.scientific-input-entries').onclick = event => {
    if (busy || !isCurrent()) return;
    const root = event.target.closest('[data-input-root]');
    if (root) {navigate(root.dataset.inputRoot); return;}
    const button = event.target.closest('[data-input-entry]');
    if (!button || button.disabled) return;
    if (button.dataset.inputKind === 'directory') {navigate(node, button.dataset.inputEntry); return;}
    selected = directory.entries.find(entry => entry.path === button.dataset.inputEntry);
    for (const item of dialog.querySelectorAll('[data-input-entry]')) item.setAttribute('aria-pressed', String(item === button));
    selection();
  };
  $('[data-input-confirm]').onclick = async () => {
    if (busy || !selected || !isCurrent()) return;
    busy = true; selection(); $('[data-input-error]').textContent = 'Confirming file and durable Step satisfaction.';
    $('[data-input-cancel]').disabled = true;
    try {
      const file = await read(node, selected.path, 0);
      if (!dialog.open || !isCurrent() || file.kind !== 'file') throw new Error('Selected file is no longer confirmed.');
      await confirm({reference: {node_id: node, path: file.path}, provenance: {
        kind: 'node_local_file', name: file.name, size_bytes: file.size_bytes, modified_at: file.modified_at}});
      dialog.close();
    } catch (error) {if (dialog.open) $('[data-input-error]').textContent = error.message;}
    finally {busy = false; $('[data-input-cancel]').disabled = false; selection();}
  };
  const changed = () => {if (!isCurrent()) dialog.close();};
  $('[data-input-cancel]').onclick = () => dialog.close();
  dialog.addEventListener('cancel', event => {if ($('[data-input-cancel]').disabled) event.preventDefault();});
  dialog.addEventListener('close', () => {version++; document.removeEventListener('gui-control-status', changed); dialog.remove();});
  document.addEventListener('gui-control-status', changed);
  dialog.showModal();
  roots();
  if (nodes.length === 1) navigate(nodes[0]);
}
