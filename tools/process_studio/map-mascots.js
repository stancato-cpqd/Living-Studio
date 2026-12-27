(() => {
  const layer = document.querySelector('[data-map-mascots]');
  if (!layer) return;
  const home = layer.closest('.playbook-home');
  const world = layer.closest('.map-world');
  const dialog = home.querySelector('[data-entity-dialog]');
  const gallery = home.querySelector('[data-map-library="playbook-enablers"]');
  const panel = world.closest('.map-panel');
  const toggle = home.querySelector('[data-mascots-toggle]');
  const pause = home.querySelector('[data-mascots-pause]');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const stations = new Map([...world.querySelectorAll('[data-station]')].map(n => [n.dataset.station, n]));
  const actors = [...layer.querySelectorAll('[data-map-mascot]')].map(link => ({
    link, image: link.querySelector('img'), points: JSON.parse(link.dataset.mascotRoute),
    index: 0, progress: 0, dwell: 0, wait: 0, motion: null, remaining: [], direction: 1,
    x: null, y: null, hover: false, pressed: false, selected: false,
  }));
  let visible = true, paused = false, frame = 0, last = 0, active = null;
  let focusMode = null;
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
    for (const station of stations.values()) {
      station.classList.toggle(visitClass(actor), station.dataset.station === point.station && visible);
      const shadows = actors.filter(item => station.classList.contains(visitClass(item)))
        .map((item, i) => `0 0 0 ${2 * (i + 1)}px ${item.link.dataset.mascotHighlight}`);
      if (shadows.length) station.style.setProperty('--mascot-visit-shadow', shadows.join(', '));
      else station.style.removeProperty('--mascot-visit-shadow');
    }
  }
  const random = (min, max) => min + Math.random() * (max - min);
  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
  const bounded = (x, y) => ({x: clamp(x, 9, 91), y: clamp(y, 2.5, 97.5)});
  const ease = t => t * t * (3 - 2 * t);
  const isAgile = actor => actor.link.dataset.mascotMotion === 'agile';
  const restTime = actor => isAgile(actor) ? random(1100, 3000) : random(1800, 3800);

  function nextStation(actor) {
    // Visit each applicable station once per round, without following the process order.
    if (!actor.remaining.length) {
      actor.remaining = actor.points.map((_, index) => index).filter(index => index !== actor.index);
    }
    if (!actor.remaining.length) return actor.index;
    return actor.remaining.splice(Math.floor(Math.random() * actor.remaining.length), 1)[0];
  }

  function flight(actor, next) {
    const a = actor.points[actor.index], b = actor.points[next];
    const ratio = world.clientWidth / (world.clientHeight || 1) || 1;
    const dx = b.x - a.x, dy = (b.y - a.y) / ratio;
    const length = Math.hypot(dx, dy) || 1;
    const bend = clamp(length * .35, 5, isAgile(actor) ? 19 : 12);
    const side = Math.random() < .5 ? -1 : 1;
    const bow = (fraction, amount) => bounded(
      a.x + dx * fraction - dy / length * amount,
      a.y + (b.y - a.y) * fraction + dx / length * amount * ratio);
    const c = bow(.28, side * random(.65, 1.2) * bend);
    const d = bow(.72, side * random(-.65, 1.1) * bend);
    return {
      next, orbit: false,
      duration: clamp(Math.hypot(dx, b.y - a.y) * random(85, 125) * (isAgile(actor) ? .85 : 1.15), 2400, 10000),
      sample(t) {
        const s = 1 - t;
        return {x: s ** 3 * a.x + 3 * s ** 2 * t * c.x + 3 * s * t ** 2 * d.x + t ** 3 * b.x,
                y: s ** 3 * a.y + 3 * s ** 2 * t * c.y + 3 * s * t ** 2 * d.y + t ** 3 * b.y};
      }
    };
  }

  function orbit(actor, next) {
    const b = actor.points[next], station = stations.get(b.station);
    const width = world.clientWidth, height = world.clientHeight;
    const scene = station?.querySelector('.scene');
    if (!scene || !width || !height) return null;
    // Station anchors are at their bottom center. Use the actual illustration center
    // (not the label) and untransformed layout sizes so zoom does not affect the path.
    const cx = 100 * station.offsetLeft / width;
    const cy = 100 * (station.offsetTop - station.offsetHeight + scene.offsetTop + scene.offsetHeight / 2) / height;
    const ux = (b.x - cx) * width / 100, uy = (b.y - cy) * height / 100;
    if (Math.hypot(ux, uy) < 4) return null;
    const flatten = random(.48, .68), direction = Math.random() < .5 ? -1 : 1;
    return {
      next, orbit: true, duration: isAgile(actor) ? random(2300, 3600) : random(3400, 4900),
      sample(t) {
        const angle = direction * Math.PI * 2 * t;
        const point = bounded(cx + 100 * (ux * Math.cos(angle) - uy * flatten * Math.sin(angle)) / width,
          cy + 100 * (uy * Math.cos(angle) + ux * flatten * Math.sin(angle)) / height);
        // Back half of the oval is covered by the station artwork; front half is visible.
        return {...point, behind: point.y < cy && t > .015 && t < .985};
      }
    };
  }

  function finishVisit(actor, next) {
    actor.index = next; actor.progress = 0; actor.dwell = 0; actor.motion = null;
    actor.wait = restTime(actor);
    position(actor, actor.points[next].x, actor.points[next].y);
    actor.link.classList.remove('mascot-behind');
    visit(actor, actor.points[next]);
    imageState(actor, 'Body');
  }

  function step(now) {
    frame = 0;
    if (blocked()) { last = 0; return; }
    const dt = last ? Math.min(now - last, 80) : 0;
    last = now;
    for (const actor of actors) {
      if (actor.hover || actor.pressed || actor.selected || actor.link.matches(':focus-visible')) continue;
      if (!actor.motion) {
        if (actor.dwell < actor.wait) {
          actor.dwell += dt;
          imageState(actor, 'Body');
          continue;
        }
        const next = nextStation(actor);
        actor.motion = next === actor.index ? orbit(actor, next) : flight(actor, next);
        if (!actor.motion) { finishVisit(actor, next); continue; }
      }
      const motion = actor.motion;
      actor.progress = Math.min(1, actor.progress + dt / motion.duration);
      const t = ease(actor.progress);
      const point = motion.sample(t);
      const tangent = motion.sample(Math.min(1, t + .008)).x - motion.sample(Math.max(0, t - .008)).x;
      if (Math.abs(tangent) > .025) actor.direction = Math.sign(tangent);
      position(actor, point.x, point.y);
      actor.link.classList.toggle('mascot-behind', !!point.behind);
      imageState(actor, 'Travel', actor.direction);
      if (actor.progress === 1) {
        // Occasionally circle an applicable station before settling at its visit point.
        const loop = !motion.orbit && Math.random() < (isAgile(actor) ? .55 : .35) ? orbit(actor, motion.next) : null;
        if (loop) { actor.motion = loop; actor.progress = 0; }
        else finishVisit(actor, motion.next);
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
  function showCharacters() {
    if (visible) return;
    visible = true; layer.hidden = false;
    toggle.setAttribute('aria-pressed', 'true');
    for (const actor of actors) visit(actor, actor.points[actor.index]);
  }
  function selectActor(actor) {
    clearSelection();
    active = actor; actor.selected = true; actor.pressed = false;
    actor.link.setAttribute('data-mascot-selected', '');
    imageState(actor, 'Attention');
    dialog?.setAttribute('data-mascot-drawer', '');
    const ids = new Set(actor.points.map(point => point.station));
    for (const node of stations.values()) node.classList.toggle('mascot-related', ids.has(node.dataset.station));
  }
  function camera(mode, subjects, modal) {
    if (focusMode === mode) return;
    focusMode = mode;
    if (matchMedia('(max-width: 839px)').matches) panel.scrollIntoView({block: 'start', behavior: 'instant'});
    home.dispatchEvent(new CustomEvent('playbook:mascot-focus', {
      detail: {actors: subjects.map(actor => actor.link), modal}
    }));
  }
  function syncFocus(allowRelease = false) {
    if (gallery?.open) {
      showCharacters(); clearSelection();
      camera('group', actors, gallery);
    } else if (dialog?.open && active) {
      camera(active.link.dataset.mapMascot, [active], dialog);
    } else if (allowRelease && !dialog?.open && focusMode) {
      clearSelection();
      focusMode = null;
      home.dispatchEvent(new Event('playbook:mascot-release'));
    }
    sync();
  }
  // Bring the map into view before opening from the directory on small screens.
  // The catalog remains the existing, version-bound shared library.
  home.addEventListener('click', event => {
    if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('a[href]');
    if (!link) return;
    if (link.dataset.mapLibraryOpen === 'playbook-enablers') {
      showCharacters();
      if (matchMedia('(max-width: 839px)').matches) panel.scrollIntoView({block: 'start', behavior: 'instant'});
    } else if (gallery?.contains(link)) {
      const actor = actors.find(item => new URL(item.link.href).pathname === new URL(link.href).pathname);
      if (actor) selectActor(actor);
    }
  });
  for (const actor of actors) {
    const first = actor.points[0];
    actor.wait = restTime(actor);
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
      selectActor(actor);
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
  // Existing library close handlers restore the originating gallery first.
  dialog?.addEventListener('close', () => syncFocus(true));
  gallery?.addEventListener('close', () => syncFocus(true));
  // Pause even when a different shared modal or onboarding is open.
  const observer = new MutationObserver(() => syncFocus());
  for (const modal of home.querySelectorAll('dialog')) observer.observe(modal, {attributes: true, attributeFilter: ['open']});
  reduced.addEventListener('change', sync);
  document.addEventListener('visibilitychange', sync);
  sync();
})();
