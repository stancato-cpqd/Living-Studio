(() => {
  const layer = document.querySelector('[data-map-mascots]');
  if (!layer) return;
  const home = layer.closest('.playbook-home');
  const world = layer.closest('.map-world');
  const dialog = home.querySelector('[data-entity-dialog]');
  const toggle = home.querySelector('[data-mascots-toggle]');
  const pause = home.querySelector('[data-mascots-pause]');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const stations = new Map([...world.querySelectorAll('[data-station]')].map(n => [n.dataset.station, n]));
  const actors = [...layer.querySelectorAll('[data-map-mascot]')].map(link => ({
    link, image: link.querySelector('img'), points: JSON.parse(link.dataset.mascotRoute),
    index: 0, progress: 0, dwell: 0, x: null, y: null, hover: false, pressed: false, selected: false,
  }));
  let visible = true, paused = false, frame = 0, last = 0, active = null;
  const blocked = () => !visible || paused || reduced.matches || document.hidden || !!home.querySelector('dialog[open]');
  const visitClass = actor => 'mascot-visit-' + actor.link.dataset.mapMascot;
  function imageState(actor, state, direction = 1) {
    const source = actor.link.dataset['mascot' + state];
    if (actor.image.getAttribute('src') !== source) actor.image.setAttribute('src', source);
    actor.link.classList.toggle('mascot-moving', state === 'Travel');
    actor.link.classList.toggle('mascot-left', state === 'Travel' && direction < 0);
    actor.link.classList.toggle('mascot-attentive', state === 'Attention');
  }
  function position(actor, x, y) {
    if (actor.x !== x) actor.link.style.left = x + '%';
    if (actor.y !== y) actor.link.style.top = y + '%';
    actor.x = x; actor.y = y;
    actor.link.dataset.mascotEdge = x < 25 ? 'left' : x > 75 ? 'right' : 'center';
  }
  function visit(actor, point) {
    actor.link.dataset.mascotStation = point.station;
    const name = actor.link.getAttribute('aria-label').replace('Abrir ficha de ', '');
    actor.link.title = name + ' — ' + point.label;
    actor.link.querySelector('.map-mascot-tooltip span').textContent = point.label;
    for (const station of stations.values()) station.classList.toggle(visitClass(actor), station.dataset.station === point.station && visible);
  }
  function step(now) {
    frame = 0;
    if (blocked()) { last = 0; return; }
    const dt = last ? Math.min(now - last, 80) : 0;
    last = now;
    for (const actor of actors) {
      if (actor.hover || actor.pressed || actor.selected || actor.link.matches(':focus-visible')) continue;
      const a = actor.points[actor.index];
      if (actor.points.length < 2 || actor.dwell < 2200) {
        actor.dwell += dt;
        imageState(actor, 'Body');
        continue;
      }
      const next = (actor.index + 1) % actor.points.length;
      const b = actor.points[next];
      const duration = Math.max(2500, Math.min(8500, Math.hypot(b.x - a.x, b.y - a.y) * 100));
      actor.progress = Math.min(1, actor.progress + dt / duration);
      // Smooth acceleration/deceleration, without treating the movement as a process transition.
      const t = actor.progress * actor.progress * (3 - 2 * actor.progress);
      position(actor, a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t);
      imageState(actor, 'Travel', b.x - a.x);
      if (actor.progress === 1) {
        actor.index = next; actor.progress = 0; actor.dwell = 0;
        visit(actor, b);
        imageState(actor, 'Body');
      }
    }
    frame = requestAnimationFrame(step);
  }
  function sync() {
    const stop = blocked();
    layer.classList.toggle('mascot-paused', stop);
    if (stop) { cancelAnimationFrame(frame); frame = 0; last = 0; }
    else if (!frame) { last = 0; frame = requestAnimationFrame(step); }
    pause.disabled = !visible || reduced.matches;
    pause.setAttribute('aria-pressed', String(paused || reduced.matches));
    const label = reduced.matches ? 'Movimento reduzido' : paused ? 'Retomar personagens' : 'Pausar personagens';
    pause.setAttribute('aria-label', label);
    pause.title = label;
  }
  function clearSelection() {
    if (!active) return;
    active.selected = false;
    active.hover = false;
    active.link.removeAttribute('data-mascot-selected');
    imageState(active, 'Body');
    for (const node of stations.values()) node.classList.remove('mascot-related');
    active = null;
    dialog?.removeAttribute('data-mascot-drawer');
  }
  for (const actor of actors) {
    const first = actor.points[0];
    position(actor, first.x, first.y);
    visit(actor, first);
    // Preload the posture changes so the card never waits on image decode.
    for (const key of ['mascotTravel', 'mascotAttention']) {
      const img = new Image(); img.src = actor.link.dataset[key];
    }
    actor.link.addEventListener('pointerenter', event => { if (event.pointerType === 'mouse') actor.hover = true; });
    actor.link.addEventListener('pointerleave', () => { actor.hover = false; });
    actor.link.addEventListener('pointerdown', () => { actor.pressed = true; });
    actor.link.addEventListener('click', event => {
      if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      clearSelection();
      active = actor; actor.selected = true; actor.pressed = false;
      actor.link.setAttribute('data-mascot-selected', '');
      imageState(actor, 'Attention');
      dialog?.setAttribute('data-mascot-drawer', '');
      const ids = new Set(actor.points.map(point => point.station));
      for (const node of stations.values()) node.classList.toggle('mascot-related', ids.has(node.dataset.station));
      // The existing entity-link handler opens the version-bound enabler card.
    });
  }
  addEventListener('pointerup', () => { for (const actor of actors) actor.pressed = false; });
  addEventListener('pointercancel', () => { for (const actor of actors) actor.pressed = false; });
  toggle.addEventListener('click', () => {
    visible = !visible;
    layer.hidden = !visible;
    toggle.setAttribute('aria-pressed', String(visible));
    for (const actor of actors) visit(actor, actor.points[actor.index]);
    clearSelection(); sync();
  });
  pause.addEventListener('click', () => { paused = !paused; sync(); });
  dialog?.addEventListener('close', () => { clearSelection(); sync(); });
  // Pause even when a different shared modal or onboarding is open.
  const observer = new MutationObserver(sync);
  for (const modal of home.querySelectorAll('dialog')) observer.observe(modal, {attributes: true, attributeFilter: ['open']});
  reduced.addEventListener('change', sync);
  document.addEventListener('visibilitychange', sync);
  sync();
})();
