(() => {
  const panel = document.querySelector('.map-panel');
  if (!panel) return;
  const viewport = panel.querySelector('.map-viewport');
  const world = panel.querySelector('.map-world');
  const toolbar = panel.querySelector('[data-map-controls]');
  const stations = new Map([...world.querySelectorAll('[data-station]')].map(node => [node.id, node]));
  const edges = [...world.querySelectorAll('.map-edge')];
  const selection = document.querySelector('[data-map-selection]');
  const details = [...selection.querySelectorAll('[data-station-detail]')];
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const home = panel.closest('.playbook-home');
  const sidebar = home?.querySelector('.map-sidebar');
  const sidebarToggle = toolbar.querySelector('[data-sidebar-toggle]');
  const indexButton = toolbar.querySelector('[data-map-action="index"]');
  const pause = (home ? document.querySelector('.playbook-bar') : toolbar).querySelector('[data-map-action="pause"]');
  const open = toolbar.querySelector('[data-map-open]');
  const ratio = world.offsetWidth / world.offsetHeight;
  const preference = 'living-studio.process-map-paused';
  let paused = false;
  let current = null;
  let fitted = false;
  let manualZoom = false;
  let pinch = null;
  let zoomAnimation;
  const sectionOrbit = home && createSectionOrbit(panel, viewport, () => paused || reduced.matches);
  try { paused = localStorage.getItem(preference) === 'true'; } catch {}

  const availableWidth = () => Math.max(1, Math.min(
    viewport.clientWidth - 16,
    home ? Math.max(310, viewport.clientHeight * .697) : 520,
    home ? 540 : 520,
  ));
  const fitWidth = () => Math.min(availableWidth(), Math.max(1, viewport.clientHeight - 16) * ratio);
  const center = () => [
    (viewport.scrollLeft + viewport.clientWidth / 2 - world.offsetLeft) / world.offsetWidth,
    (viewport.scrollTop + viewport.clientHeight / 2 - world.offsetTop) / world.offsetHeight,
  ];
  const point = station => {
    const node = station.getBoundingClientRect();
    const surface = world.getBoundingClientRect();
    return [(node.left + node.width / 2 - surface.left) / surface.width,
      (node.top + node.height / 2 - surface.top) / surface.height];
  };

  function zoom(target, [x, y], animate = true) {
    const start = animate && !paused && !reduced.matches && world.getBoundingClientRect();
    zoomAnimation?.cancel();
    const width = Math.min(availableWidth() * 2.55, Math.max(fitWidth(), target));
    world.style.width = width + 'px';
    viewport.scrollTo({
      left: world.offsetLeft + x * world.offsetWidth - viewport.clientWidth / 2,
      top: world.offsetTop + y * world.offsetHeight - viewport.clientHeight / 2,
      behavior: 'instant',
    });
    sectionOrbit?.schedule();
    if (!start) return;

    // Lay out the final view once, then animate from the map's previous onscreen bounds.
    const end = world.getBoundingClientRect();
    const dx = start.left - end.left;
    const dy = start.top - end.top;
    const scale = start.width / end.width;
    if (dx === 0 && dy === 0 && scale === 1) return;
    zoomAnimation = world.animate([
      { transform: `translate(${dx}px, ${dy}px) scale(${scale})`, transformOrigin: 'top left' },
      { transform: 'none', transformOrigin: 'top left' },
    ], { duration: 440, easing: 'cubic-bezier(.2, .65, .25, 1)' });
    sectionOrbit?.follow(zoomAnimation);
  }

  function reveal(animate = true) {
    const previous = current;
    current = stations.get(location.hash.slice(1)) || null;
    const changed = previous !== current;
    sectionOrbit?.close();
    home?.dispatchEvent(new Event('playbook:reset-reader'));
    const selected = current?.dataset.station;
    for (const node of stations.values()) {
      if (node === current) node.setAttribute('aria-current', 'true');
      else node.removeAttribute('aria-current');
    }
    for (const edge of edges) {
      edge.classList.toggle('is-active', selected === edge.dataset.from || selected === edge.dataset.to);
    }
    for (const card of details) card.hidden = selected !== card.dataset.stationDetail;
    selection.hidden = !current;
    if (sidebar && changed) sidebar.scrollTop = 0;
    if (indexButton) indexButton.hidden = !current || !sidebar.hidden;
    const card = details.find(item => !item.hidden);
    const destination = card?.querySelector('[data-station-open]');
    open.hidden = !destination;
    if (destination) open.href = destination.href;
    else open.removeAttribute('href');
    if (!current) {
      if (changed) sectionOrbit?.select(null, null, animate);
      return;
    }
    fitted = false;
    manualZoom = false;
    const zoomForStation = Math.min(viewport.clientWidth * (home ? .69 : .80),
      viewport.clientHeight * (home ? .57 : .65), 435);
    const stationRatio = current.offsetWidth / world.offsetWidth;
    zoom(Math.max(availableWidth(), zoomForStation / stationRatio), point(current), animate);
    if (changed) sectionOrbit?.select(current, card, animate);
  }

  function updatePause() {
    if (paused || reduced.matches) zoomAnimation?.cancel();
    pause.disabled = reduced.matches;
    pause.setAttribute('aria-pressed', String(paused || reduced.matches));
    panel.dataset.paused = String(paused || reduced.matches);
    if (paused || reduced.matches) sectionOrbit?.stopMotion();
  }

  toolbar.hidden = false;
  pause.hidden = false;
  pause.addEventListener('click', () => {
    paused = !paused;
    try { localStorage.setItem(preference, String(paused)); } catch {}
    updatePause();
  });
  updatePause();
  reduced.addEventListener('change', updatePause);
  const selectStation = (event, station) => {
    if (!station || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const searchPreview = home?.querySelector('[data-find-preview]');
    if (searchPreview) searchPreview.hidden = true;
    if (location.hash !== '#' + station.id) history.pushState(null, '', '#' + station.id);
    reveal();
    if (event.detail === 0 && event.currentTarget === station) sectionOrbit?.focusFirst();
  };
  for (const station of stations.values()) station.addEventListener('click', event => selectStation(event, station));
  if (home) {
    function setSidebar(visible) {
      if (visible === !sidebar.hidden) return;
      const origin = center();
      if (!visible && sidebar.contains(document.activeElement)) sidebarToggle.focus();
      sidebar.hidden = !visible;
      sidebarToggle.setAttribute('aria-expanded', String(visible));
      const label = visible ? 'Recolher painel' : 'Mostrar painel';
      sidebarToggle.setAttribute('aria-label', label);
      sidebarToggle.title = label;
      indexButton.hidden = visible || !current;
      if (fitted) zoom(fitWidth(), [.5, .5], false);
      else zoom(world.offsetWidth, current && !manualZoom ? point(current) : origin, false);
      sectionOrbit.place();
    }

    function returnToIndex() {
      const station = current;
      history.pushState(null, '', location.pathname + location.search);
      reveal();
      fitted = false;
      manualZoom = false;
      zoom(availableWidth(), [.5, 0]);
      const phaseLink = [...home.querySelectorAll('.playbook-phases [data-map-select]')]
        .find(item => item.dataset.mapSelect === station?.dataset.station);
      (sidebar.hidden ? viewport : phaseLink)?.focus({preventScroll: true});
    }

    sidebarToggle.addEventListener('click', () => setSidebar(sidebar.hidden));
    indexButton.addEventListener('click', returnToIndex);
    home.addEventListener('playbook:reset-reader', () => sectionOrbit.close());
    home.addEventListener('playbook:content', ({detail}) => {
      if (detail.matches('[data-find-preview]')) setSidebar(true);
    });
    home.addEventListener('keydown', event => {
      if (event.key !== 'Escape' || event.defaultPrevented || event.target.closest('dialog')) return;
      if (sectionOrbit.close(true)) event.preventDefault();
      else if (current && panel.contains(event.target)) {
        event.preventDefault();
        returnToIndex();
      }
    });
    const stationByKey = new Map([...stations.values()].map(station => [station.dataset.station, station]));
    home.addEventListener('playbook:activate', ({detail}) => {
      const station = stationByKey.get(detail.estacao);
      if (!station) return;
      setSidebar(true);
      if (location.hash !== '#' + station.id) history.pushState(null, '', '#' + station.id);
      reveal();
      const card = details.find(item => item.dataset.stationDetail === detail.estacao);
      const block = detail.bloco && [...card.querySelectorAll('[id]')].find(item => item.id.endsWith('-' + detail.bloco));
      const activity = detail.atividade && [...card.querySelectorAll('[data-search-activity]')]
        .find(item => item.dataset.searchActivity === detail.atividade);
      if (activity) activity.querySelector('details').open = true;
      const target = block || activity?.querySelector('summary') || card.querySelector('h2');
      home.querySelectorAll('[data-search-highlight]').forEach(item => item.removeAttribute('data-search-highlight'));
      if (target) {
        const scope = block || activity || card;
        home.dispatchEvent(new CustomEvent('playbook:focused', {detail: {scope, terms: detail.termos}}));
        const occurrence = scope.querySelector('[data-playbook-match]') || target;
        occurrence.setAttribute('data-search-highlight', '');
        for (let parent = occurrence.parentElement; parent && parent !== card; parent = parent.parentElement) {
          if (parent.tagName === 'DETAILS') parent.open = true;
        }
        if (!target.matches('summary')) target.tabIndex = -1;
        target.focus({preventScroll: true});
        occurrence.scrollIntoView({block: 'nearest'});
      }
    });
    home.addEventListener('click', event => {
      const link = event.target.closest('[data-map-select]');
      if (link) {
        selectStation(event, stationByKey.get(link.dataset.mapSelect));
        if (event.defaultPrevented) home.querySelector('[data-map-clear]').focus({preventScroll: true});
      } else if (event.target.closest('[data-map-clear]')) {
        returnToIndex();
      }
    });
  }
  addEventListener('hashchange', () => {
    reveal();
    if (!current) {
      fitted = false;
      manualZoom = false;
      zoom(availableWidth(), [.5, 0]);
    }
  });
  toolbar.addEventListener('click', event => {
    switch (event.target.closest('[data-map-action]')?.dataset.mapAction) {
      case 'zoom-in':
        fitted = false;
        manualZoom = true;
        zoom(world.offsetWidth * 1.23, center());
        break;
      case 'zoom-out':
        fitted = false;
        manualZoom = true;
        zoom(world.offsetWidth / 1.23, center());
        break;
      case 'fit':
        fitted = true;
        zoom(fitWidth(), [.5, .5], false);
        panel.scrollIntoView({block: 'nearest', behavior: 'instant'});
        break;
    }
  });

  const distance = touches => Math.hypot(touches[0].clientX - touches[1].clientX, touches[0].clientY - touches[1].clientY);
  viewport.addEventListener('touchstart', event => {
    if (event.touches.length === 2) {
      const spread = distance(event.touches);
      if (spread > 0) pinch = { width: world.offsetWidth, distance: spread, center: center() };
    }
  }, {passive: true});
  viewport.addEventListener('touchmove', event => {
    if (pinch && event.touches.length === 2) {
      if (event.cancelable) event.preventDefault();
      fitted = false;
      manualZoom = true;
      zoom(pinch.width * distance(event.touches) / pinch.distance, pinch.center, false);
    }
  }, {passive: false});
  const endPinch = () => { pinch = null; };
  viewport.addEventListener('touchend', endPinch);
  viewport.addEventListener('touchcancel', endPinch);
  addEventListener('resize', () => {
    if (fitted) zoom(fitWidth(), [.5, .5], false);
    else if (home && !manualZoom && !current) zoom(availableWidth(), viewport.scrollTop ? center() : [.5, 0], false);
    else zoom(world.offsetWidth, current ? point(current) : center(), false);
  });
  zoom(availableWidth(), [.5, 0], false);
  reveal(false);

  function createSectionOrbit(panel, viewport, motionOff) {
    const popup = document.createElement('section');
    popup.id = 'map-section-popup';
    popup.className = 'map-section-popup';
    popup.hidden = true;
    popup.setAttribute('role', 'dialog');
    popup.setAttribute('aria-labelledby', 'map-section-title');
    popup.innerHTML = '<header><h3 id="map-section-title"></h3>' +
      '<button type="button" class="theme-button" aria-label="Fechar seção">×</button></header>' +
      '<div class="map-section-body" tabindex="0"></div>';
    panel.append(popup);
    const title = popup.querySelector('h3');
    const body = popup.querySelector('.map-section-body');
    const closeButton = popup.querySelector('button');
    const shortLabels = new Map([
      ['critérios de conclusão', 'Critérios'], ['papéis e responsabilidades', 'Papéis'],
      ['riscos e controles', 'Riscos'], ['documentação relacionada', 'Documentação'],
      ['diretrizes transversais de engenharia', 'Diretrizes'],
    ]);
    const compactLayout = matchMedia('(max-width: 839px)');
    let active;
    let opened;
    let frame;
    let camera;
    const leaving = new Set();
    const clamp = (value, min, max) => Math.min(Math.max(min, max), Math.max(min, value));

    function place() {
      if (!active) return;
      const bounds = viewport.getBoundingClientRect();
      const rect = active.station.getBoundingClientRect();
      const width = viewport.clientWidth;
      const height = viewport.clientHeight - (compactLayout.matches ? 58 : 0);
      const x = rect.left + rect.width / 2 - bounds.left;
      const y = rect.top + rect.height / 2 - bounds.top;
      const offscreen = rect.bottom <= bounds.top || rect.top >= bounds.top + height ||
        rect.right <= bounds.left || rect.left >= bounds.left + width;
      if (offscreen && !camera) {
        if (active.group.contains(document.activeElement) || popup.contains(document.activeElement)) {
          viewport.focus({preventScroll: true});
        }
        close();
        active.group.style.visibility = 'hidden';
        return;
      }
      active.group.style.visibility = '';
      const right = width - (compactLayout.matches ? 48 : 104);
      const radius = Math.max(rect.width / 2 + 48, active.buttons.length * 13);
      const rx = Math.max(0, Math.min(radius, (right - 48) / 2));
      const ry = Math.min(rect.height / 2 + 38, height / 2 - 43);
      const cx = clamp(x, 48 + rx, right - rx);
      const cy = clamp(y, 36 + ry, height - 42 - ry);
      active.positions = active.buttons.map(({button}, i, buttons) => {
        const angle = -Math.PI / 2 + 2 * Math.PI * i / buttons.length;
        const left = cx + rx * Math.cos(angle);
        const top = cy + ry * Math.sin(angle);
        button.style.left = left + 'px';
        button.style.top = top + 'px';
        return {left, top, dx: x - left, dy: y - top};
      });
      if (!opened) return;
      const {left, top} = active.positions.find((_, i) => active.buttons[i].button === opened.button);
      const popupWidth = popup.offsetWidth;
      const gap = 32;
      const rightSpace = width - left - gap - 8;
      const leftSpace = left - gap - 8;
      const beside = Math.max(rightSpace, leftSpace) >= popupWidth;
      const toRight = rightSpace >= popupWidth && (left >= cx || leftSpace < popupWidth);
      const belowSpace = height - top - gap - 8;
      const aboveSpace = top - gap - 8;
      const below = belowSpace >= aboveSpace;
      popup.style.maxHeight = Math.floor(beside ? height - 16 : Math.max(belowSpace, aboveSpace)) + 'px';
      const popupHeight = popup.offsetHeight;
      const popupX = beside ? (toRight ? left + gap : left - gap - popupWidth)
        : clamp(left - popupWidth / 2, 8, width - popupWidth - 8);
      const popupY = beside ? clamp(top - 48, 8, height - popupHeight - 8)
        : clamp(below ? top + gap : top - gap - popupHeight, 8, height - popupHeight - 8);
      popup.style.left = popupX + 'px';
      popup.style.top = popupY + 'px';
      popup.style.setProperty('--popup-from', `${clamp(left - popupX - popupWidth / 2, -24, 24)}px`);
      popup.style.setProperty('--popup-rise', `${clamp(top - popupY - popupHeight / 2, -16, 16)}px`);
    }

    function schedule() {
      if (frame) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        if (camera?.playState !== 'running') camera = null;
        place();
        if (camera) schedule();
      });
    }

    function move(orbit, enter) {
      return orbit.buttons.map(({button}, i) => {
        const {dx, dy} = orbit.positions[i];
        const center = {transform: `translate(${dx}px, ${dy}px) scale(.2)`, opacity: 0};
        const orbitPoint = {transform: 'none', opacity: 1};
        return button.animate(enter ? [center, orbitPoint] : [orbitPoint, center], {
          duration: enter ? 310 : 190, delay: enter ? Math.min(i * 22, 150) : 0,
          fill: enter ? 'backwards' : 'forwards', easing: 'cubic-bezier(.2, .65, .25, 1)',
        });
      });
    }

    function select(station, card, animate) {
      if (active) {
        const previous = active;
        active = null;
        previous.group.inert = true;
        previous.group.classList.add('is-leaving');
        if (animate && !motionOff() && previous.positions) {
          leaving.add(previous.group);
          Promise.allSettled(move(previous, false).map(animation => animation.finished)).then(() => {
            previous.group.remove();
            leaving.delete(previous.group);
          });
        } else previous.group.remove();
      }
      const sections = [...(card?.querySelectorAll('[data-phase-orb]') || [])];
      if (!station || !sections.length) return;
      const group = document.createElement('div');
      group.className = 'map-section-orbit';
      group.setAttribute('role', 'group');
      group.setAttribute('aria-label', 'Seções da macroatividade');
      const buttons = sections.map(section => {
        const label = section.dataset.phaseOrb;
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'map-section-orb';
        button.setAttribute('aria-label', label);
        button.setAttribute('aria-haspopup', 'dialog');
        button.setAttribute('aria-expanded', 'false');
        button.setAttribute('aria-controls', popup.id);
        const caption = document.createElement('span');
        const name = label.trim().toLowerCase();
        const collaboration = name.match(/^atividades? (colaborativas?)/);
        caption.textContent = collaboration?.[1] || shortLabels.get(name) || label;
        caption.classList.toggle('map-orb-word', !caption.textContent.includes(' '));
        button.append(caption);
        group.append(button);
        const entry = {button, section, label};
        button.addEventListener('click', () => show(entry));
        return entry;
      });
      active = {station, group, buttons};
      panel.append(group);
      place();
      if (animate && !motionOff() && active.positions) move(active, true);
      schedule();
    }

    function close(restoreFocus = false) {
      if (!opened) return false;
      const {button, section, marker, wasOpen} = opened;
      opened = null;
      popup.hidden = true;
      popup.getAnimations().forEach(animation => animation.cancel());
      marker.replaceWith(section);
      if (section instanceof HTMLDetailsElement) section.open = wasOpen;
      button.setAttribute('aria-expanded', 'false');
      if (restoreFocus) button.focus({preventScroll: true});
      return true;
    }

    function show(entry) {
      if (opened?.button === entry.button) {
        close(true);
        return;
      }
      close();
      const {button, section, label} = entry;
      const marker = document.createComment('map section');
      section.before(marker);
      opened = {...entry, marker, wasOpen: section.open};
      if (section instanceof HTMLDetailsElement) section.open = true;
      title.textContent = label;
      body.append(section);
      body.scrollTop = 0;
      button.setAttribute('aria-expanded', 'true');
      popup.hidden = false;
      place();
      if (!motionOff()) {
        popup.animate([
          {transform: 'translate(var(--popup-from), var(--popup-rise)) scale(.96)', opacity: 0},
          {transform: 'none', opacity: 1},
        ], {duration: 230, easing: 'cubic-bezier(.2, .65, .25, 1)'});
      }
      closeButton.focus({preventScroll: true});
    }

    closeButton.addEventListener('click', () => close(true));
    document.addEventListener('pointerdown', event => {
      if (opened && !event.target.closest('.map-section-orbit, .map-section-popup, dialog')) {
        close(popup.contains(document.activeElement));
      }
    });
    viewport.addEventListener('scroll', schedule, {passive: true});
    const observer = new ResizeObserver(schedule);
    observer.observe(viewport);
    observer.observe(body);
    return {
      close, place, schedule, select,
      focusFirst: () => active?.buttons[0].button.focus({preventScroll: true}),
      follow: animation => { camera = animation; schedule(); },
      stopMotion: () => {
        for (const group of leaving) {
          group.getAnimations({subtree: true}).forEach(animation => animation.cancel());
          group.remove();
        }
        popup.getAnimations().forEach(animation => animation.cancel());
        active?.group.getAnimations({subtree: true}).forEach(animation => animation.cancel());
        schedule();
      },
    };
  }
})();
