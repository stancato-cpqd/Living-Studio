/* Scene-only projection of committed Jira moves. No timers or business mutations. */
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
    '<div class="scene-jira-copy"><strong data-id></strong><span data-title></span></div>' +
    '<img alt="" hidden></div></div>';
  host.append(root);
  const card = root.querySelector('.scene-jira-card'), drop = root.querySelector('.scene-jira-drop');
  const avatar = card.querySelector('img');
  let enabled = read(pref, false), boardVisible = read(boardPref, true);
  let lastEvent = null;
  const cache = new Map();
  function applyBoard() {
    panel?.classList.toggle('sg-jira-board-hidden', !boardVisible);
  }
  applyBoard();
  function movesFor(i) {
    if (cache.has(i)) return cache.get(i);
    const moves = [];
    for (let j = i ? beats[i - 1][0] : 0; j < beats[i][0]; j++) {
      const e = sc.events[j];
      if (e.type !== 'issue.move') continue;
      const before = states[j].issues[e.payload.id], after = states[j + 1].issues[e.payload.id];
      if (!before || !after || before.status === after.status) continue;
      moves.push({ event: e.id, id: after.id, title: after.title, from: before.status,
        to: after.status, level: after.level, assignee: after.ownership?.assignee?.id });
    }
    cache.set(i, moves);
    return moves;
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
    const moves = movesFor(i);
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
    if (lastEvent !== move.event) {
      root.querySelector('[data-from]').textContent = move.from;
      root.querySelector('[data-to]').textContent = move.to;
      root.querySelector('[data-id]').textContent = move.id;
      root.querySelector('[data-title]').textContent = move.title;
      const image = move.assignee && char(move.assignee)?.avatar;
      avatar.hidden = !image;
      if (image) avatar.src = image; else avatar.removeAttribute('src');
      root.dataset.event = move.event;
      root.dataset.level = move.level;
      lastEvent = move.event;
    }
    const flight = reduce ? 1 : M.smooth(clamp((progress - .20) / .48));
    card.style.left = (57 * flight) + '%';
    card.style.transform = reduce ? 'none' : 'translateY(' + (-6 * Math.sin(Math.PI * flight)) + 'px)';
    drop.style.opacity = String(1 - flight);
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
