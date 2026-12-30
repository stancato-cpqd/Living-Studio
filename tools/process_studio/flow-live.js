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
  const prev = dock.querySelector('[data-flow-prev]');
  const next = dock.querySelector('[data-flow-next]');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const data = JSON.parse(layer.dataset.flowData);
  const links = new Map([...home.querySelectorAll('[data-flow-type]')].map(a => [a.dataset.flowType, a]));
  const nodes = new Map();
  let index = 0, selected = '', timer = null, running = false, visible = false;
  for (const board of data.boards) {
    if ([...level.options].some(o => o.value === board.level)) continue;
    level.add(new Option(board.levelTitle, board.level));
  }
  function node(tag, cls, value) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (value != null) el.textContent = value;
    return el;
  }
  function ticketContent(el, t) {
    el.replaceChildren(node('strong', '', t.type + ' · ' + t.id), node('span', '', t.status));
    if (t.parents.length) el.append(node('small', '', '↳ ' + t.parents.join(' · ')));
    el.title = t.status + (t.parents.length ? ' · Vinculado a ' + t.parents.join(', ') : '');
    el.dataset.ticket = t.id;
    el.dataset.level = t.level;
    el.classList.toggle('is-selected', selected === t.id);
  }
  function render() {
    const frame = data.frames[index];
    const tickets = frame.tickets.filter(t => !level.value || t.level === level.value);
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
    const focused = boardView.contains(document.activeElement) ? document.activeElement.dataset.ticket : null;
    const scrolls = new Map([...boardView.querySelectorAll('[data-board-columns]')].map(el => [el.dataset.boardColumns, el.scrollLeft]));
    boardView.replaceChildren();
    if (!boardView.hidden) {
      for (const board of data.boards.filter(b => !level.value || b.level === level.value)) {
        const section = node('section', 'flow-live-kanban');
        section.append(node('h3', '', board.levelTitle + ' · ' + board.title));
        const cols = node('div', 'flow-live-kanban-cols');
        cols.dataset.boardColumns = board.id;
        for (const column of board.columns) {
          const box = node('div', 'flow-live-kanban-col');
          box.dataset.column = column.id;
          const cards = tickets.filter(t => t.board === board.id && t.column === column.id);
          box.append(node('h4', '', column.title + ' · ' + cards.length));
          for (const t of cards) {
            const button = node('button', 'flow-live-board-ticket');
            button.type = 'button';
            ticketContent(button, t);
            button.addEventListener('click', () => {
              selected = t.id;
              pause();
              home.dispatchEvent(new CustomEvent('playbook:activate', {detail: {estacao: t.station, atividade: t.activity}}));
              render();
            });
            box.append(button);
          }
          cols.append(box);
        }
        section.append(cols);
        boardView.append(section);
        cols.scrollLeft = scrolls.get(board.id) || 0;
      }
      const aux = tickets.filter(t => !t.board);
      if (aux.length) {
        const outside = node('div', 'flow-live-aux-list');
        outside.append(node('strong', '', 'Tickets vinculados · fora dos quadros'));
        for (const t of aux) {
          const a = node('a', 'flow-live-board-ticket');
          a.href = links.get(t.item).href;
          ticketContent(a, t);
          outside.append(a);
        }
        boardView.append(outside);
      }
      if (focused && document.activeElement === document.body) {
        [...boardView.querySelectorAll('[data-ticket]')].find(el => el.dataset.ticket === focused)?.focus({preventScroll:true});
      }
    }
    status.textContent = (index + 1) + ' / ' + data.frames.length + ' · ' + frame.label;
    prev.disabled = index === 0;
    next.disabled = index === data.frames.length - 1;
    if (next.disabled) pause();
  }
  function pause() {
    running = false;
    clearTimeout(timer); timer = null;
    play.textContent = 'Reproduzir';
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
  function show(value) {
    visible = value;
    layer.hidden = dock.hidden = !value;
    toggle.setAttribute('aria-pressed', String(value));
    toggle.setAttribute('aria-label', value ? 'Ocultar tickets simulados' : 'Mostrar tickets simulados');
    if (value) render(); else pause();
  }
  toggle.addEventListener('click', () => show(!visible));
  dock.querySelector('[data-flow-hide]').addEventListener('click', () => { show(false); toggle.focus(); });
  home.querySelector('[data-flow-demo-start]')?.addEventListener('click', e => {
    e.currentTarget.closest('dialog').close();
    boardView.hidden = false; boardToggle.setAttribute('aria-pressed', 'true');
    show(true); toggle.focus();
  });
  play.addEventListener('click', () => {
    if (running) { pause(); return; }
    if (index === data.frames.length - 1) { index = 0; render(); }
    running = true; play.textContent = 'Pausar'; play.setAttribute('aria-pressed', 'true'); schedule();
  });
  prev.addEventListener('click', () => { pause(); if (index > 0) { index--; render(); } });
  next.addEventListener('click', () => { pause(); if (index < data.frames.length - 1) { index++; render(); } });
  dock.querySelector('[data-flow-reset]').addEventListener('click', () => { pause(); index = 0; selected = ''; render(); });
  boardToggle.addEventListener('click', () => {
    boardView.hidden = !boardView.hidden;
    boardToggle.setAttribute('aria-pressed', String(!boardView.hidden));
    render();
  });
  level.addEventListener('change', render);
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
