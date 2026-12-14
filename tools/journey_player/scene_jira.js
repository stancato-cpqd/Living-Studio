/* Entity icons shared by action chips and the scene overlay. */
function entityIcon(kind) {
  const path = kind === 'document'
    ? 'M5 2.5h6l4 4v9H5z M11 2.5v4h4 M7.5 9h5 M7.5 12h5'
    : 'M2.5 4h13v3a2 2 0 0 0 0 4v3h-13v-3a2 2 0 0 0 0-4z M10.5 6.5v1 M10.5 10.5v1';
  return `<svg class="sg-entity-icon" data-entity-icon="${kind}" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="${path}"/></svg>`;
}

function actionEntityIcon(action) {
  if (action.kind === 'artifact') return entityIcon('document');
  if (['issue', 'solution', 'defect'].includes(action.kind)) return entityIcon('jira');
  return esc(action.icon);
}

/* Scene-only projection of committed Jira changes. No timers or business mutations. */
function projectSceneJira(e, previous, next) {
  const p = e.payload, type = e.type;
  const artifact = type === 'artifact.create' ? next.artifacts[p.id] : null;
  const id = artifact ? artifact.issue : p.id;
  const before = previous.issues[id], after = next.issues[id];
  if (!after) return null;
  const assignee = after.ownership?.assignee?.id || null;
  const oldAssignee = before?.ownership?.assignee?.id || null;
  const base = {event:e.id, type, id:after.id, title:after.title, level:after.level,
    status:after.status, assignee, oldAssignee};
  switch (type) {
    case 'issue.move':
      return before && before.status !== after.status
        ? {...base, mode:'move', from:before.status, to:after.status} : null;
    case 'issue.create':
      return !before ? {...base, mode:'create', label:'Card criado', detail:after.status} : null;
    case 'issue.update': {
      if (!before) return null;
      const prior = before.documentLinks || [], current = after.documentLinks || [];
      const added = current.filter(id => !prior.includes(id));
      const removed = prior.filter(id => !current.includes(id));
      const description = before.description !== after.description;
      const parts = [];
      if (description) parts.push('Descrição atualizada');
      if (added.length) parts.push('+' + added.length + (added.length === 1 ? ' documento vinculado' : ' documentos vinculados'));
      if (removed.length) parts.push('−' + removed.length + (removed.length === 1 ? ' vínculo removido' : ' vínculos removidos'));
      if (!parts.length) return null;
      return {...base, mode:description ? 'update' : 'link',
        label:description ? 'Card atualizado' : 'Vínculos de documentos', detail:parts.join(' · ')};
    }
    case 'issue.assign': case 'issue.unassign':
      return before && oldAssignee !== assignee ? {...base, mode:'assign',
        label:assignee ? 'Responsável definido' : 'Responsável removido', detail:after.status} : null;
    case 'block.set':
      return before && !before.blocked && after.blocked ? {...base, mode:'block',
        label:'Impedimento registrado', detail:after.blocked.reason} : null;
    case 'block.clear':
      return before?.blocked && !after.blocked ? {...base, mode:'unblock',
        label:'Impedimento resolvido', detail:p.resolution || after.status} : null;
    case 'artifact.create':
      return artifact && !previous.artifacts[p.id] ? {...base, mode:'link',
        entity:'document', id:p.id, title:artifact.title,
        label:'Documento criado', detail:artifact.kind + ' · ' + after.id} : null;
    default: return null;
  }
}
function sceneJiraController() {
  const pref = 'living-studio.jira-scene';
  const boardPref = 'living-studio.jira-board';
  function read(key, fallback) {
    try { const v = localStorage.getItem(key); return v === null ? fallback : v === 'true'; }
    catch { return fallback; }
  }
  const stage = $('stage');
  const host = stage.querySelector('.detached-scene') || stage;
  const panel = document.querySelector('.board-panel');
  const root = document.createElement('div');
  root.id = 'sceneJiraOverlay';
  root.className = 'scene-jira-overlay';
  root.hidden = true;
  // Existing action chips and Kanban already expose the same event accessibly.
  root.setAttribute('aria-hidden', 'true');
  root.innerHTML = '<div class="scene-jira-head"><span data-from></span><span data-to></span></div>' +
    '<div class="scene-jira-track"><div class="scene-jira-drop"></div>' +
    '<span class="scene-jira-arrow">→</span><div class="scene-jira-card">' +
    '<div class="scene-jira-copy"><div class="scene-jira-key"><span data-icon></span><strong data-id></strong></div>' +
    '<span data-title></span><span class="scene-jira-assignee" hidden></span></div>' +
    '<img alt="" hidden><span class="scene-jira-mark" hidden></span></div></div>';
  host.append(root);
  const card = root.querySelector('.scene-jira-card'), drop = root.querySelector('.scene-jira-drop');
  const avatar = card.querySelector('img'), mark = card.querySelector('.scene-jira-mark');
  const icon = card.querySelector('[data-icon]');
  const assigneeCaption = root.querySelector('.scene-jira-assignee');
  const cardTitle = root.querySelector('[data-title]');
  const from = root.querySelector('[data-from]'), to = root.querySelector('[data-to]');
  function paintAvatar(id) {
    const image = id && actorCharacter(id)?.avatar;
    if (image && avatar.getAttribute('src') !== image) avatar.src = image;
    if (!image && avatar.hasAttribute('src')) avatar.removeAttribute('src');
    avatar.hidden = !image;
  }
  function nameFor(id) { return id ? ownerName({id}) : 'Sem responsável'; }
  let enabled = read(pref, false), boardVisible = read(boardPref, true);
  let lastEvent = null;
  const cache = new Map();
  function applyBoard() {
    panel?.classList.toggle('sg-jira-board-hidden', !boardVisible);
  }
  applyBoard();
  function changesFor(i) {
    if (cache.has(i)) return cache.get(i);
    const changes = [];
    for (let j = i ? beats[i - 1][0] : 0; j < beats[i][0]; j++) {
      const e = sc.events[j], change = projectSceneJira(e, states[j], states[j + 1]);
      if (!change) continue;
      const previous = changes.at(-1);
      if (change.mode === 'move' && previous?.mode === 'assign' && previous.id === change.id &&
          previous.assignee === change.assignee) {
        // Keep a single board layout and one entrance/exit for a same-card assignment and move.
        changes[changes.length - 1] = {...change, assignment:previous};
      } else changes.push(change);
    }
    cache.set(i, changes);
    return changes;
  }
  const intersects = (a, b, pad = 5) => a.left < b.right + pad && a.right > b.left - pad &&
    a.top < b.bottom + pad && a.bottom > b.top - pad;
  function place(i) {
    const h = host.getBoundingClientRect(), img = $('sceneNow'), r = img.getBoundingClientRect();
    const style = getComputedStyle(img);
    const obstacles = ['#cinematicHeading', '#bubble', '#squadConversation', '#chatToggle', '#artifactShortcut']
      .map(s => document.querySelector(s)).filter(el => el && !el.hidden && el.getClientRects().length)
      .map(el => el.getBoundingClientRect());
    if (img.naturalWidth && img.naturalHeight) {
      const scale = (style.objectFit === 'cover' ? Math.max : Math.min)(r.width / img.naturalWidth, r.height / img.naturalHeight);
      const w = img.naturalWidth * scale, height = img.naturalHeight * scale;
      const x = r.left + (r.width - w) / 2, y = r.top + (r.height - height) * (style.objectFit === 'cover' ? .44 : .5);
      for (const a of Object.values(P.anchors[visualFor(i)] || {})) {
        if (a.length >= 6) obstacles.push({left:x+a[2]*w, top:y+a[3]*height, right:x+(a[2]+a[4])*w, bottom:y+(a[3]+a[5])*height});
      }
    }
    const topCandidates = [8, ...obstacles.filter(o => o.top < h.top + h.height * .36)
      .map(o => Math.max(8, Math.ceil(o.bottom - h.top + 6)))].sort((a,b)=>a-b);
    for (const y of topCandidates) {
      root.style.top = y + 'px';
      const box = root.getBoundingClientRect();
      if (box.bottom <= h.top + h.height * (h.width < 600 ? .88 : .70) && box.left >= h.left && box.right <= h.right &&
          !obstacles.some(o => intersects(box, o))) return true;
    }
    return false;
  }
  function hide() {
    root.hidden = true;
    root.style.visibility = '';
  }
  function render(i, f, t, intro, reduce) {
    if (!enabled || intro || document.body.classList.contains('tour-active') || !$('chapterIntro').hidden ||
        !f.plan || t < f.plan.commit) { hide(); return; }
    const moves = changesFor(i);
    if (!moves.length) { hide(); return; }
    // The timeline is authoritative. Fit the effect into the existing action window.
    const elapsed = t - f.plan.commit;
    const activeMs = Math.min(3000 * moves.length, Math.max(1, f.plan.exitStart - f.plan.commit));
    const exitMs = Math.min(350, Math.max(1, f.ms - f.plan.commit - activeMs));
    if (elapsed > activeMs + exitMs) { hide(); return; }
    const slot = activeMs / moves.length;
    const index = Math.min(moves.length - 1, Math.floor(elapsed / slot));
    const move = moves[index];
    const progress = Math.min(1, Math.max(0, (elapsed - index * slot) / slot));
    const moving = move.mode === 'move';
    if (lastEvent !== move.event) {
      root.dataset.mode = move.mode;
      from.textContent = moving ? move.from : move.label;
      to.textContent = moving ? move.to : (move.mode === 'assign'
        ? nameFor(move.oldAssignee) + ' → ' + nameFor(move.assignee) : move.detail);
      root.querySelector('[data-id]').textContent = move.id;
      cardTitle.textContent = move.title;
      icon.innerHTML = entityIcon(move.entity || 'jira');
      if (move.mode === 'link' && !move.entity) mark.innerHTML = entityIcon('document');
      else mark.textContent = ({create:'+',update:'↻',assign:'↔',block:'!',unblock:'✓'})[move.mode] || '';
      mark.hidden = moving || move.entity === 'document';
      if (move.assignment) assigneeCaption.textContent = 'Responsável · ' + nameFor(move.assignee);
      root.dataset.event = move.event;
      root.dataset.level = move.level;
      lastEvent = move.event;
    }
    const flightStart = move.assignment ? .32 : .20;
    const flight = reduce ? 1 : M.smooth(clamp((progress - flightStart) / .48));
    const assigneeChange = .14;
    const assigning = move.assignment && !reduce && progress < assigneeChange;
    const showAssignee = Boolean(move.assignment) && (reduce || (!assigning && progress < flightStart));
    assigneeCaption.hidden = !showAssignee;
    cardTitle.hidden = showAssignee;
    const pulseAvatar = showAssignee && !reduce && move.assignee;
    avatar.style.scale = pulseAvatar
      ? String(1 + .12 * Math.sin(Math.PI * (progress - assigneeChange) / (flightStart - assigneeChange)))
      : '';
    if (moving) {
      card.style.left = (57 * flight) + '%';
      card.style.transform = reduce ? 'none' : 'translateY(' + (-6 * Math.sin(Math.PI * flight)) + 'px)';
      drop.style.opacity = String(1 - flight);
      paintAvatar(assigning ? move.assignment.oldAssignee : move.assignee);
    } else {
      const entrance = reduce ? 1 : M.smooth(clamp(progress / .35));
      const pulse = reduce ? 0 : Math.sin(Math.PI * clamp(progress / .65));
      card.style.left = '50%';
      card.style.transform = 'translateX(-50%) translateY(' + (move.mode === 'create' ? 8*(1-entrance) : 0) +
        'px) scale(' + (move.mode === 'create' ? .94+.06*entrance : 1+.025*pulse) + ')';
      card.style.setProperty('--jira-pulse', String(pulse));
      paintAvatar(move.mode === 'assign' && !reduce && progress < .48 ? move.oldAssignee : move.assignee);
    }
    root.style.opacity = String(reduce ? 1 : Math.min(1, progress / .12) *
      (elapsed > activeMs ? 1 - clamp((elapsed - activeMs) / exitMs) : 1));
    root.hidden = false;
    root.style.visibility = place(i) ? '' : 'hidden';
  }
  function mountSettings(container) {
    if (!container || container.querySelector('[data-scene-jira-settings]')) return;
    const section = document.createElement('section');
    section.className = 'scene-jira-settings sg-appearance';
    section.dataset.sceneJiraSettings = '';
    section.innerHTML = '<h2>Visualização do Jira</h2>' +
      '<label><input type="checkbox" data-jira-board> Exibir painel do Jira (Kanban e plano)</label>' +
      '<label><input type="checkbox" data-jira-overlay> Exibir mudanças do Jira na cena</label>';
    const board = section.querySelector('[data-jira-board]'), overlay = section.querySelector('[data-jira-overlay]');
    board.checked = boardVisible; overlay.checked = enabled;
    function save(key, value) { try { localStorage.setItem(key, String(value)); } catch {} }
    board.addEventListener('change', () => { boardVisible = board.checked; save(boardPref, boardVisible); applyBoard(); clock.draw(); });
    overlay.addEventListener('change', () => { enabled = overlay.checked; save(pref, enabled); clock.draw(); });
    container.append(section);
  }
  return {render, mountSettings};
}
// Function declaration is hoisted: the first clock.draw precedes the site mount.
function renderSceneJira(i, f, t, intro, reduce) {
  const controller = renderSceneJira.controller || (renderSceneJira.controller = sceneJiraController());
  controller.render(i, f, t, intro, reduce);
}
function mountSceneJiraSettings(container) {
  const controller = renderSceneJira.controller || (renderSceneJira.controller = sceneJiraController());
  controller.mountSettings(container);
}
window.SGSceneJiraSettings = mountSceneJiraSettings;
