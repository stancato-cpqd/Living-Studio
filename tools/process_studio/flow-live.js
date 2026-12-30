// Presentation-only playback of a validated, revision-scoped demonstration.
(() => {
  const home = document.querySelector('.playbook-home');
  const layer = home?.querySelector('[data-flow-layer]');
  if (!layer) return;
  const dock = home.querySelector('[data-flow-dock]');
  const toggle = home.querySelector('[data-flow-toggle]');
  const boardView = dock.querySelector('[data-flow-board]');
  const boardToggle = dock.querySelector('[data-flow-board-toggle]');
  const level = dock.querySelector('[data-flow-level]');
  const play = dock.querySelector('[data-flow-play]');
  const status = dock.querySelector('[data-flow-status]');
  const progress = dock.querySelector('[data-flow-progress]');
  const playLabel = play.querySelector('[data-flow-play-label]');
  const step = dock.querySelector('[data-flow-step]');
  const prev = dock.querySelector('[data-flow-prev]');
  const next = dock.querySelector('[data-flow-next]');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const data = JSON.parse(layer.dataset.flowData);
  const links = new Map([...home.querySelectorAll('[data-flow-type]')].map(a => [a.dataset.flowType, a]));
  const nodes = new Map();
  const toolbar = home.querySelector('[data-map-controls]');
  const viewport = home.querySelector('.map-viewport');
  // Keep every control reachable even when the dock reduces the map height.
  function fitToolbar() {
    if (!toolbar || !viewport || dock.hidden) return;
    const count = [...toolbar.children].filter(el => getComputedStyle(el).display !== 'none').length;
    const available = Math.max(1, Math.floor((viewport.clientHeight - 26) / 44));
    const rows = Math.max(1, Math.ceil(count / Math.max(1, Math.ceil(count / available))));
    toolbar.style.setProperty('--flow-toolbar-rows', rows);
  }
  if (viewport && toolbar) new ResizeObserver(fitToolbar).observe(viewport);
  function statusTone(status) {
    const text = status.trim().toLocaleLowerCase('pt-BR');
    if (/^fechad[ao]$/.test(text)) return 'closed';
    if (/^cancelad[ao]$/.test(text)) return 'cancelled';
    if (/^abert[ao]$/.test(text)) return 'open';
    if (/^(iniciar|para |aprovad[ao])/.test(text)) return 'ready';
    if (/^em (teste|homologação|avaliação)/.test(text)) return 'review';
    if (/^em /.test(text)) return 'active';
    return 'neutral';
  }
  let index = 0, selected = '', selectedLevel = '', timer = null, running = false, visible = false;
  function node(tag, cls, value) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (value != null) el.textContent = value;
    return el;
  }
  function ticketContent(el, t) {
    const isMap = el.classList.contains('flow-live-ticket');
    const statusBadge = node('span', isMap ? 'flow-live-status-badge' : '', t.status);
    if (isMap) statusBadge.dataset.tone = statusTone(t.status);
    el.replaceChildren(node('strong', '', t.type + ' · ' + t.id), statusBadge);
    if (t.parents.length) el.append(node('small', '', '↳ ' + t.parents.join(' · ')));
    el.title = t.status + (t.parents.length ? ' · Vinculado a ' + t.parents.join(', ') : '');
    el.dataset.ticket = t.id;
    el.dataset.level = t.level;
    el.classList.toggle('is-selected', selected === t.id);
  }
  function render() {
    const frame = data.frames[index];
    const tickets = frame.tickets.filter(t => !selectedLevel || t.level === selectedLevel);
    const keep = new Set(tickets.map(t => t.id));
    const slots = new Map();
    for (const [id, el] of nodes) if (!keep.has(id)) { el.remove(); nodes.delete(id); }
    for (const t of tickets) {
      const point = data.points[t.station];
      const slot = slots.get(t.station) || 0;
      slots.set(t.station, slot + 1);
      let el = nodes.get(t.id);
      if (!el) {
        el = node('a', 'flow-live-ticket flow-live-new');
        el.href = links.get(t.item).href;
        layer.append(el);
        nodes.set(t.id, el);
      }
      ticketContent(el, t);
      const dx = slot % 2 === 0 ? -1 : 1;
      el.style.left = Math.min(94, Math.max(6, point.x + dx * 11)) + '%';
      el.style.top = Math.min(94, Math.max(4, point.y + Math.floor(slot / 2) * 7)) + '%';
    }
    const focused = boardView.contains(document.activeElement) ? document.activeElement : null;
    const focusId = focused?.dataset.ticket;
    const boardScroll = boardView.scrollTop;
    boardView.replaceChildren();
    if (!boardView.hidden) {
      for (const board of data.boards.filter(b => !selectedLevel || b.level === selectedLevel)) {
        const section = node('section', 'flow-live-kanban');
        section.dataset.level = board.level;
        const head = node('div', 'flow-live-kanban-head');
        head.append(node('h3', '', board.levelTitle), node('span', '', board.title));
        const boardTickets = tickets.filter(t => t.board === board.id);
        head.append(node('small', 'flow-live-board-count', boardTickets.length + (boardTickets.length === 1 ? ' ticket' : ' tickets')));
        section.append(head);
        const cols = node('div', 'flow-live-kanban-cols');
        cols.dataset.boardColumns = board.id;
        for (const column of board.columns) {
          const cards = boardTickets.filter(t => t.column === column.id);
          const box = node('div', 'flow-live-kanban-col');
          box.classList.toggle('is-empty', cards.length === 0);
          box.dataset.column = column.id;
          box.title = column.title;
          const heading = node('h4', '');
          heading.append(node('span', '', column.title), node('small', 'flow-live-column-count', String(cards.length)));
          box.append(heading);
          for (const t of cards) {
            const button = node('button', 'flow-live-board-ticket');
            button.type = 'button';
            ticketContent(button, t);
            button.addEventListener('click', () => {
              selected = t.id;
              pause();
              home.dispatchEvent(new CustomEvent('playbook:activate', {detail: {estacao: t.station, atividade: t.mapActivity || t.activity}}));
              render();
            });
            box.append(button);
          }
          cols.append(box);
        }
        section.append(cols);
        boardView.append(section);
      }
      boardView.scrollTop = boardScroll;
      if (focused && document.activeElement === document.body) {
        const target = focusId ? [...boardView.querySelectorAll('[data-ticket]')].find(el => el.dataset.ticket === focusId) : null;
        (target || boardToggle).focus({preventScroll:true});
      }
    }
    progress.value = index + 1;
    step.textContent = String(index + 1).padStart(2, '0') + ' / ' + data.frames.length;
    status.textContent = frame.label;
    prev.disabled = index === 0;
    next.disabled = index === data.frames.length - 1;
    if (next.disabled) pause();
  }
  function pause() {
    running = false;
    clearTimeout(timer); timer = null;
    playLabel.textContent = 'Reproduzir';
    play.setAttribute('aria-label', 'Reproduzir'); play.title = 'Reproduzir';
    play.setAttribute('aria-pressed', 'false');
  }
  function schedule() {
    clearTimeout(timer);
    if (!running || !visible || document.hidden || home.querySelector('dialog[open]')) return;
    timer = setTimeout(() => {
      if (document.hidden || home.querySelector('dialog[open]')) { pause(); return; }
      if (index < data.frames.length - 1) { index++; render(); schedule(); } else pause();
    }, 3400);
  }
  function resume() {
    running = true;
    playLabel.textContent = 'Pausar';
    play.setAttribute('aria-label', 'Pausar');
    play.title = 'Pausar';
    play.setAttribute('aria-pressed', 'true');
    schedule();
  }
  function setBoard(value) {
    boardView.hidden = !value;
    boardToggle.setAttribute('aria-pressed', String(value));
  }
  function setLevel(value) {
    selectedLevel = value;
    for (const item of level.querySelectorAll('[data-flow-level-value]'))
      item.setAttribute('aria-pressed', String(item.dataset.flowLevelValue === value));
  }
  function show(value) {
    visible = value;
    layer.hidden = dock.hidden = !value;
    toggle.setAttribute('aria-pressed', String(value));
    toggle.setAttribute('aria-label', value ? 'Ocultar tickets simulados' : 'Mostrar tickets simulados');
    if (value) { render(); fitToolbar(); } else pause();
  }
  // The onboarding only previews the authored simulation. Preserve the user's
  // exact cursor/filter/selection and playback state, including on cancellation.
  let tourSnapshot;
  home.addEventListener('playbook:tour-preview', ({detail}) => {
    if (detail.mode === 'start') {
      tourSnapshot = {index, selected, selectedLevel, running, visible, board:!boardView.hidden,
        boardScroll:boardView.scrollTop};
      pause();
    } else if (detail.mode === 'preview' && tourSnapshot) {
      if (!detail.flow) { show(false); return; }
      index = 0; selected = '';
      setLevel(''); setBoard(true);
      show(true);
    } else if (detail.mode === 'restore-flow' && tourSnapshot) {
      const saved = tourSnapshot;
      tourSnapshot = null;
      index = saved.index; selected = saved.selected;
      setLevel(saved.selectedLevel); setBoard(saved.board);
      show(saved.visible);
      boardView.scrollTop = saved.boardScroll;
      if (saved.running && saved.visible) resume();
    }
  });
  toggle.addEventListener('click', () => show(!visible));
  dock.querySelector('[data-flow-hide]').addEventListener('click', () => { show(false); toggle.focus(); });
  home.querySelector('[data-flow-demo-start]')?.addEventListener('click', e => {
    e.currentTarget.closest('dialog').close();
    setBoard(true);
    show(true); toggle.focus();
  });
  play.addEventListener('click', () => {
    if (running) { pause(); return; }
    if (index === data.frames.length - 1) { index = 0; render(); }
    resume();
  });
  prev.addEventListener('click', () => { pause(); if (index > 0) { index--; render(); } });
  next.addEventListener('click', () => { pause(); if (index < data.frames.length - 1) { index++; render(); } });
  dock.querySelector('[data-flow-reset]').addEventListener('click', () => { pause(); index = 0; selected = ''; render(); });
  boardToggle.addEventListener('click', () => {
    setBoard(boardView.hidden);
    render();
  });
  level.addEventListener('click', event => {
    const button = event.target.closest('[data-flow-level-value]');
    if (!button) return;
    setLevel(button.dataset.flowLevelValue);
    render();
  });
  layer.addEventListener('click', event => {
    const ticket = event.target.closest('[data-ticket]');
    if (!ticket) return;
    pause(); selected = ticket.dataset.ticket;
    // Keep the original click target connected for native entity navigation.
    for (const el of home.querySelectorAll('[data-ticket]')) el.classList.toggle('is-selected', el.dataset.ticket === selected);
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  new MutationObserver(() => { if (home.querySelector('dialog[open]')) pause(); })
    .observe(home, {subtree:true, attributes:true, attributeFilter:['open']});
  motion.addEventListener('change', () => { if (motion.matches) pause(); });
})();
