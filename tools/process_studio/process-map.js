(() => {
  const panel = document.querySelector('.map-panel');
  if (!panel) return;
  const viewport = panel.querySelector('.map-viewport');
  const stage = viewport.querySelector('.map-stage');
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
  const open = toolbar.querySelector('[data-map-open]');
  const ratio = world.offsetWidth / world.offsetHeight;
  let current = null;
  let fitted = false;
  let manualZoom = false;
  let pan = null;
  let pinch = null;
  let zoomAnimation;
  let lastWidth, lastHeight;
  let mascotFocus = null, mascotSnapshot = null;

  const executionMap = world.classList.contains('map-world--execution');
  const availableWidth = () => Math.max(1, Math.min(
    viewport.clientWidth - 16,
    home ? Math.max(310, viewport.clientHeight * (executionMap ? .90 : .697)) : 520,
    home ? (executionMap ? 680 : 540) : 520,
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

  function zoom(target, [x, y], animate = true, anchor) {
    const start = animate && !reduced.matches && world.getBoundingClientRect();
    zoomAnimation?.cancel();
    const stationLimit = current && sidebar && !sidebar.hidden
      ? Math.min(viewport.clientWidth * .80, viewport.clientHeight * .65, 435)
        / (current.offsetWidth / world.offsetWidth) * 1.5
      : 0;
    const width = Math.min(Math.max(availableWidth() * 2.55, stationLimit), Math.max(mascotFocus ? 100 : fitWidth(), target));
    world.style.width = width + 'px';
    const worldWidth = world.offsetWidth;
    const worldHeight = world.offsetHeight;
    const [anchorX, anchorY] = anchor ?? [viewport.clientWidth / 2, viewport.clientHeight / 2];
    const room = (space, distance) => (mascotFocus || current && !fitted) ? Math.max(0, Math.ceil(space - distance)) : 0;
    const left = room(anchorX, x * worldWidth);
    const right = room(viewport.clientWidth - anchorX, (1 - x) * worldWidth);
    const top = room(anchorY, y * worldHeight);
    const bottom = room(viewport.clientHeight - anchorY, (1 - y) * worldHeight);
    // Give stations at the edges enough scroll space to reach the zoom anchor.
    stage.style.padding = `${top}px ${right}px ${bottom}px ${left}px`;
    stage.style.width = worldWidth + left + right + 'px';
    viewport.scrollTo({
      left: world.offsetLeft + x * worldWidth - anchorX,
      top: world.offsetTop + y * worldHeight - anchorY,
      behavior: 'instant',
    });
    viewport.classList.toggle('is-pannable', viewport.scrollWidth > viewport.clientWidth ||
      viewport.scrollHeight > viewport.clientHeight);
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
  }

  // Character focus changes only the camera, never the selected process station.
  function focusMascots(animate = true) {
    if (!mascotFocus) return;
    const {actors, modal} = mascotFocus;
    const bounds = viewport.getBoundingClientRect();
    const card = modal.getBoundingClientRect();
    let right = viewport.clientWidth, bottom = viewport.clientHeight;
    // Reserve the visible part of the map beside (or above) the open card.
    if (card.left > bounds.left && card.left < bounds.right && card.top < bounds.bottom) {
      right = Math.max(1, card.left - bounds.left);
    } else if (card.top > bounds.top && card.top < bounds.bottom && card.left < bounds.right) {
      bottom = Math.max(1, card.top - bounds.top);
    }
    const xs = actors.map(node => parseFloat(node.style.left) / 100);
    const ys = actors.map(node => parseFloat(node.style.top) / 100);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const anchor = [right / 2, bottom / 2];
    const closeWidth = availableWidth() * 2.1;
    const groupWidth = Math.min(
      (Math.max(100, right - 110)) / Math.max(.001, maxX - minX),
      (Math.max(100, bottom - 110)) * ratio / Math.max(.001, maxY - minY)
    );
    zoom(Math.max(100, Math.min(closeWidth, groupWidth)),
      [(minX + maxX) / 2, (minY + maxY) / 2], animate, anchor);
  }

  function abandonMascotFocus() {
    mascotFocus = mascotSnapshot = null;
    delete panel.dataset.mascotFocus;
  }

  home?.addEventListener('playbook:mascot-focus', ({detail}) => {
    if (!detail.actors.length) return;
    if (!mascotSnapshot) mascotSnapshot = {width: world.offsetWidth, center: center(), fitted, manualZoom};
    mascotFocus = detail;
    panel.dataset.mascotFocus = detail.actors.length > 1 ? 'group' : detail.actors[0].dataset.mapMascot;
    focusMascots();
  });
  home?.addEventListener('playbook:mascot-release', () => {
    if (!mascotSnapshot) return;
    const saved = mascotSnapshot;
    abandonMascotFocus();
    fitted = saved.fitted;
    manualZoom = saved.manualZoom;
    zoom(saved.width, saved.center);
  });

  function toggleActivities(button, expanded) {
    button.setAttribute('aria-expanded', String(expanded));
    const options = document.getElementById(button.getAttribute('aria-controls'));
    options.hidden = !expanded;
    if (expanded) {
      button.focus({preventScroll: true});
      button.closest('.phase-controls').scrollIntoView({block: 'start'});
    }
  }

  function focusStation(animate = true) {
    const zoomForStation = Math.min(viewport.clientWidth * .80, viewport.clientHeight * .65, 435);
    const stationRatio = current.offsetWidth / world.offsetWidth;
    zoom(Math.max(availableWidth(), zoomForStation / stationRatio), point(current), animate);
  }

  let revealSequence = 0;
  async function reveal(animate = true, previewStation = undefined) {
    const sequence = ++revealSequence;
    abandonMascotFocus();
    const previous = current;
    selection.querySelectorAll('[data-phase-toggle][aria-expanded="true"]')
      .forEach(button => toggleActivities(button, false));
    current = previewStation === undefined ? stations.get(location.hash.slice(1)) || null : previewStation;
    // Preview navigation does not discard an open contextual reader or search.
    if (previewStation === undefined) {
      home?.dispatchEvent(new Event('playbook:reset-reader'));
      home?.dispatchEvent(new Event('process:clear-navigation-highlight', {bubbles: true}));
    }
    const selected = current?.dataset.station;
    for (const node of stations.values()) {
      if (node === current) node.setAttribute('aria-current', 'true');
      else node.removeAttribute('aria-current');
    }
    const detail = details.find(card => card.dataset.stationDetail === selected);
    // Flow guidance starts collapsed each time a macroactivity is entered.
    if (previous !== current) detail?.querySelectorAll('details.flow-disclosure[open]')
      .forEach(group => { group.open = false; });
    function updateRelated() {
      const related = new Set([...detail?.querySelectorAll('[data-relation-other]') || []].map(row => row.dataset.relationOther));
      for (const node of stations.values()) node.classList.toggle('is-related', related.has(node.dataset.station));
    }
    updateRelated();
    const hasContext = edges.some(edge => edge.classList.contains('map-edge--contextual') &&
      (selected === edge.dataset.from || selected === edge.dataset.to));
    for (const edge of edges) {
      const direct = selected === edge.dataset.from || selected === edge.dataset.to;
      const aggregate = Boolean(selected && edge.dataset.members?.split(' ').includes(selected));
      const contextual = edge.classList.contains('map-edge--contextual');
      edge.classList.toggle('is-active', direct || aggregate);
      edge.classList.toggle('is-visible', contextual && direct);
      edge.classList.toggle('is-suppressed', !contextual && aggregate && hasContext && edge.classList.contains('map-edge--conditional'));
    }
    for (const card of details) card.hidden = selected !== card.dataset.stationDetail;
    selection.hidden = !current;
    if (sidebar && previous !== current) sidebar.scrollTop = 0;
    if (indexButton) indexButton.hidden = !current || !sidebar.hidden;
    const card = details.find(item => !item.hidden);
    const destination = card?.querySelector('[data-station-open]');
    open.hidden = !destination;
    if (destination) open.href = destination.href;
    else open.removeAttribute('href');
    if (!current) return true;
    fitted = false;
    manualZoom = false;
    focusStation(animate);
    if (detail?.querySelector('[data-runtime-fragment]')) {
      const loaded = await window.livingStudioFragments.station(detail);
      if (sequence !== revealSequence) return false;
      updateRelated();
      return loaded;
    }
    return true;
  }

  // Reopening an activity begins with its flow guidance collapsed.
  selection.addEventListener('toggle', event => {
    if (event.target.matches('.phase-activity > details') && !event.target.open) {
      event.target.querySelectorAll('details.flow-disclosure[open]')
        .forEach(group => { group.open = false; });
    }
  }, true);

  toolbar.hidden = false;
  reduced.addEventListener('change', () => {
    if (reduced.matches) zoomAnimation?.cancel();
  });
  const selectStation = async (event, station) => {
    if (!station || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const searchPreview = home?.querySelector('[data-find-preview]');
    if (searchPreview) searchPreview.hidden = true;
    if (location.hash !== '#' + station.id) history.pushState(null, '', '#' + station.id);
    const loading = reveal();
    if (home && matchMedia('(max-width: 839px)').matches && sidebar.contains(event.target)) {
      panel.scrollIntoView({block: 'start', behavior: 'instant'});
    }
    if (!await loading || current !== station) return;
    const heading = details.find(item => !item.hidden)?.querySelector('h2');
    if (home && heading) heading.dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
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
      if (matchMedia('(max-width: 839px)').matches) panel.scrollIntoView({block: 'start', behavior: 'instant'});
    }

    sidebarToggle.addEventListener('click', () => setSidebar(sidebar.hidden));
    indexButton.addEventListener('click', returnToIndex);
    home.addEventListener('playbook:content', ({detail}) => {
      if (detail.matches('[data-find-preview]')) setSidebar(true);
    });
    // Close the disclosure before document-level glossary and map shortcuts.
    window.addEventListener('keydown', event => {
      if (event.key !== 'Escape' || !selection.contains(event.target)) return;
      const expanded = selection.querySelector('[data-phase-toggle][aria-expanded="true"]');
      if (expanded) {
        event.preventDefault();
        toggleActivities(expanded, false);
        expanded.focus();
      }
    }, true);
    home.addEventListener('keydown', event => {
      if (event.key !== 'Escape' || event.defaultPrevented || event.target.closest('dialog')) return;
      if (current && panel.contains(event.target)) {
        event.preventDefault();
        returnToIndex();
      }
    });
    const stationByKey = new Map([...stations.values()].map(station => [station.dataset.station, station]));
    // Temporary tutorial navigation does not add history entries or change the URL.
    const tourPanels = [...home.querySelectorAll('[data-find-preview], [data-sidebar-reader]')];
    let tourSnapshot;
    home.addEventListener('playbook:tour-preview', ({detail}) => {
      if (detail.mode === 'start') {
        zoomAnimation?.cancel();
        tourSnapshot = {current, fitted, manualZoom, width:world.offsetWidth, center:center(),
          sidebarHidden:sidebar.hidden, sidebarScroll:sidebar.scrollTop,
          panels:tourPanels.map(node=>[node,node.hidden]),
          disclosures:[...selection.querySelectorAll('details[open]')],
          expanded:[...selection.querySelectorAll('[data-phase-toggle][aria-expanded="true"]')],
          scroll:[viewport.scrollLeft, viewport.scrollTop]};
        return;
      }
      if (!tourSnapshot) return;
      if (detail.mode === 'preview') {
        for (const node of tourPanels) node.hidden = true;
        setSidebar(true);
        const station = stationByKey.get(detail.station) || null;
        if (station === current) return;
        reveal(false, station);
        if (!station) {
          fitted = false; manualZoom = false;
          zoom(availableWidth(), [.5, 0], false);
        }
      } else if (detail.mode === 'finish') {
        const saved = tourSnapshot;
        tourSnapshot = null;
        if (current !== saved.current) reveal(false, saved.current);
        for (const [node, hidden] of saved.panels) node.hidden = hidden;
        setSidebar(!saved.sidebarHidden);
        fitted = saved.fitted; manualZoom = saved.manualZoom;
        zoom(saved.width, saved.center, false);
        viewport.scrollTo({left:saved.scroll[0], top:saved.scroll[1], behavior:'instant'});
        for (const group of saved.disclosures) group.open = true;
        for (const button of saved.expanded) {
          button.setAttribute('aria-expanded', 'true');
          document.getElementById(button.getAttribute('aria-controls')).hidden = false;
        }
        sidebar.scrollTop = saved.sidebarScroll;
        // The resize observer must not overwrite the just-restored camera.
        lastWidth = viewport.clientWidth; lastHeight = viewport.clientHeight;
      }
    });
    home.addEventListener('playbook:activate', async ({detail}) => {
      const station = stationByKey.get(detail.estacao);
      if (!station) return;
      setSidebar(true);
      if (location.hash !== '#' + station.id) history.pushState(null, '', '#' + station.id);
      const loaded = await reveal();
      if (!loaded || current !== station) return;
      const card = details.find(item => item.dataset.stationDetail === detail.estacao);
      const block = detail.bloco && [...card.querySelectorAll('[id]')].find(item => item.id.endsWith('-' + detail.bloco));
      const activity = detail.atividade && [...card.querySelectorAll('[data-search-activity]')]
        .find(item => item.dataset.searchActivity === detail.atividade);
      if (activity) activity.querySelector('details').open = true;
      const target = block || activity?.querySelector('summary') || card.querySelector('h2');
      if (target) {
        const scope = block || activity || card;
        // A direct reference to a newly collapsible section must reveal it.
        if (target.matches('details')) target.open = true;
        if (target.matches('.phase-records')) {
          const disclosure = target.querySelector(':scope > details');
          if (disclosure) disclosure.open = true;
        }
        home.dispatchEvent(new CustomEvent('playbook:focused', {detail: {scope, terms: detail.termos}}));
        // Match the hidden group's text directly. A term can cross markup
        // boundaries or occur inside a collapsed native details, so expansion
        // must not depend solely on the highlight renderer's individual nodes.
        const normalize = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR');
        const terms = (detail.termos || []).filter(t => typeof t === 'string')
          .map(t => normalize(t).trim()).filter(Boolean);
        const matches = (text, term) => {
          for (let at = text.indexOf(term); at !== -1; at = text.indexOf(term, at + term.length)) {
            if (term.length >= 3 || (!/[\p{L}\p{N}]/u.test(text[at - 1] || '') &&
                !/[\p{L}\p{N}]/u.test(text[at + term.length] || ''))) return true;
          }
          return false;
        };
        const groups = new Set([...scope.querySelectorAll('details.phase-relevance, .phase-activity details.phase-subsection, details.flow-disclosure')]);
        // Block-level search results may themselves be inside a disclosure.
        const parentGroup = scope.closest('details.phase-relevance, .phase-activity details.phase-subsection, details.flow-disclosure');
        if (parentGroup) groups.add(parentGroup);
        for (const group of groups) {
          const content = group.querySelector(':scope > :not(summary)');
          if (content && (content.querySelector('[data-playbook-match]') ||
              terms.some(term => matches(normalize(content.textContent), term)))) {
            for (let parent = group; parent && parent !== card; parent = parent.parentElement) {
              if (parent.tagName === 'DETAILS') parent.open = true;
            }
          }
        }
        // The inline disclosure has no nested details element. Expand the exact
        // group containing a matching secondary badge before scrolling to it.
        for (const item of scope.querySelectorAll('[data-inline-secondary]')) {
          if (item.querySelector('[data-playbook-match]') ||
              terms.some(term => matches(normalize(item.textContent), term))) {
            window.LivingInlineSecondary?.reveal(item);
          }
        }
        const occurrence = scope.querySelector('[data-playbook-match]') || target;
        for (let parent = occurrence.parentElement; parent && parent !== card; parent = parent.parentElement) {
          if (parent.tagName === 'DETAILS') parent.open = true;
        }
        if (!target.matches('summary')) target.tabIndex = -1;
        target.focus({preventScroll: true});
        occurrence.scrollIntoView({block: 'nearest'});
        const cue = target.matches('.phase-flow-anchor') ? target.parentElement.querySelector('summary, h3') :
          target.querySelector(':scope > h3') || target;
        (cue || target).dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
      }
    });
    home.addEventListener('click', event => {
      const toggle = event.target.closest('[data-phase-toggle]');
      if (toggle) {
        toggleActivities(toggle, toggle.getAttribute('aria-expanded') !== 'true');
        return;
      }
      const link = event.target.closest('[data-map-select]');
      if (link) {
        const station = stationByKey.get(link.dataset.mapSelect);
        const selectionTask = selectStation(event, station);
        if (event.defaultPrevented) selectionTask.then(() => {
          if (current === station) selection.querySelector('[data-station-detail]:not([hidden]) [data-map-clear]')
            ?.focus({preventScroll: true});
        });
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
    const action = event.target.closest('[data-map-action]')?.dataset.mapAction;
    if (['zoom-in', 'zoom-out', 'fit'].includes(action)) abandonMascotFocus();
    switch (action) {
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

  viewport.addEventListener('wheel', event => {
    const mode = event.deltaMode;
    const delta = event.deltaY;
    if (!delta || Math.abs(event.deltaX) > Math.abs(delta) ||
        event.ctrlKey || event.metaKey || !event.cancelable) return;
    event.preventDefault();
    if (pan) return;
    const bounds = viewport.getBoundingClientRect();
    const surface = world.getBoundingClientRect();
    const anchorX = event.clientX - bounds.left - viewport.clientLeft;
    const anchorY = event.clientY - bounds.top - viewport.clientTop;
    const fraction = (position, start, size) => Math.min(1, Math.max(0, (position - start) / size));
    const x = fraction(event.clientX, surface.left, surface.width);
    const y = fraction(event.clientY, surface.top, surface.height);
    const unit = mode === WheelEvent.DOM_DELTA_LINE ? 16 :
      mode === WheelEvent.DOM_DELTA_PAGE ? viewport.clientHeight : 1;
    const factor = Math.exp(-Math.max(-240, Math.min(240, delta * unit)) / 480);
    fitted = false;
    manualZoom = true;
    zoom(parseFloat(world.style.width) * factor, [x, y], false, [anchorX, anchorY]);
  }, {passive: false});

  viewport.addEventListener('pointerdown', event => {
    if (event.pointerType !== 'mouse' || event.button !== 0 ||
        event.ctrlKey || event.metaKey || event.shiftKey || event.altKey ||
        !viewport.classList.contains('is-pannable')) return;
    pan = { id: event.pointerId, x: event.clientX, y: event.clientY };
  });
  viewport.addEventListener('dragstart', event => {
    if (pan) event.preventDefault();
  });
  const endPan = event => {
    if (event.pointerId !== pan?.id) return;
    pan = null;
    viewport.classList.remove('is-panning');
  };
  addEventListener('pointermove', event => {
    if (event.pointerId !== pan?.id) return;
    if (!(event.buttons & 1)) {
      endPan(event);
      return;
    }
    const dx = event.clientX - pan.x;
    const dy = event.clientY - pan.y;
    if (!viewport.hasPointerCapture(pan.id)) {
      if (Math.hypot(dx, dy) < 5) return;
      // Capture only a drag so a plain click still reaches the station link.
      viewport.setPointerCapture(pan.id);
      viewport.classList.add('is-panning');
      zoomAnimation?.cancel();
      pan.left = viewport.scrollLeft;
      pan.top = viewport.scrollTop;
      if (current) manualZoom = true;
    }
    viewport.scrollTo({left: pan.left - dx, top: pan.top - dy, behavior: 'instant'});
  });
  addEventListener('pointerup', endPan);
  addEventListener('pointercancel', endPan);
  viewport.addEventListener('lostpointercapture', endPan);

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
    if (mascotFocus) focusMascots(false);
    else if (fitted) zoom(fitWidth(), [.5, .5], false);
    else if (home && !manualZoom && !current) zoom(availableWidth(), viewport.scrollTop ? center() : [.5, 0], false);
    else zoom(world.offsetWidth, current && !manualZoom ? point(current) : center(), false);
  });
  zoom(availableWidth(), [.5, 0], false);
  reveal(false);
  // Keep the station centered as the playbook track (or mobile map height)
  // animates. This also covers back/forward, onboarding and deep links.
  if (home && typeof ResizeObserver !== 'undefined') {
    lastWidth = viewport.clientWidth; lastHeight = viewport.clientHeight;
    new ResizeObserver(() => {
      if (lastWidth === viewport.clientWidth && lastHeight === viewport.clientHeight) return;
      lastWidth = viewport.clientWidth;
      lastHeight = viewport.clientHeight;
      if (mascotFocus) focusMascots(false);
      else if (fitted) zoom(fitWidth(), [.5, .5], false);
      else if (!manualZoom && current) focusStation(false);
      else if (!manualZoom) zoom(availableWidth(), [.5, 0], false);
      else zoom(world.offsetWidth, center(), false);
    }).observe(viewport);
  }
})();



