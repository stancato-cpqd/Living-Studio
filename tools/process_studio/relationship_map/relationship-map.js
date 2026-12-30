import { indexGraph, layout, visibility } from './graph-view.js';
import { createCanvasView } from './canvas-view.js';
import { nodeColor, edgeColor, edgeStyle, symbolElement, themes } from './visual-style.js';

export function startRelationshipMap(graph, {documentation = true, revisionNavigation = true} = {}) {

  const $ = selector => document.querySelector(selector);
  const index = indexGraph(graph);
  const { nodes, edges, adjacent } = index;

  const canvas = $('canvas');
  const detail = $('#detail');
  const hover = $('.hover-card');
  const expanded = new Set();
  const camera = { yaw: -.22, pitch: .3, zoom: 1, x: 0, y: 0, target: null, center: null };
  const initialCamera = { ...camera };
  const nodeFilters = addFilters('#node-types', graph.nodeTypes, true);
  const edgeFilters = addFilters('#edge-types', graph.edgeTypes, false);
  const positions = layout(graph);
  const view = createCanvasView(canvas, nodes, positions, schedule);
  const legend = new Map();
  let cameraMotion;
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const pointers = new Map();
  let selection, mode = '3d', showAll = false, isolate = false;
  let visibleNodes, visibleEdges, emphasis, parallels;
  let width, height, pixelRatio, frame;
  let moved = false;

  function el(tag, text, props) {
    const element = document.createElement(tag);
    if (text != null) element.textContent = text;
    if (props) Object.assign(element, props);
    return element;
  }

  function button(text, action) {
    const control = el('button', text, { type: 'button' });
    control.addEventListener('click', action);
    return control;
  }

  function addFilters(selector, labels, markers) {
    return new Map(Object.entries(labels).map(([kind, text]) => {
      const label = el('label', null, { className: 'check' });
      const input = el('input', null, { type: 'checkbox', checked: true });
      label.append(input);
      if (markers) {
        const marker = symbolElement(kind);
        marker.style.background = nodeColor(kind);
        label.append(marker);
      } else {
        const marker = el('span', null, { className: 'edge-marker' });
        marker.style.color = edgeColor(kind);
        marker.dataset.pattern = edgeStyle(kind).dash.length ? 'dashed' : 'solid';
        marker.setAttribute('aria-hidden', 'true');
        label.append(marker);
      }
      const count = (markers ? graph.nodes : graph.edges).filter(row => row.kind === kind).length;
      input.disabled = count === 0;
      input.checked = count > 0;
      label.append(`${text} (${count})`);
      $(selector).append(label);
      input.addEventListener('change', () => {
        if (markers && input.checked) showAll = true;
        $('#view-theme').value = 'custom';
        renderMatches();
        refresh();
      });
      return [kind, input];
    }));
  }

  function refresh() {
    const enabled = filters => new Set([...filters].filter(([, input]) => input.checked).map(([kind]) => kind));
    ({ visibleNodes, visibleEdges, emphasis, parallels } = visibility(graph, index, {
      selection, showAll, expanded, isolate,
      enabledNodes: enabled(nodeFilters), enabledEdges: enabled(edgeFilters),
    }));
    $('#counts').textContent = `${visibleNodes.length}/${nodes.size} nós · ${visibleEdges.length}/${edges.size} conexões visíveis`;
    $('#all-nodes').setAttribute('aria-pressed', showAll && [...nodeFilters.values()].every(input => input.disabled || input.checked));
    $('#isolate').disabled = !selection;
    $('#isolate').setAttribute('aria-pressed', isolate);
    $('#inspect-selection').hidden = !selection;
    for (const [kind, control] of legend) {
      const visible = visibleNodes.some(key => nodes.get(key).kind === kind);
      control.setAttribute('aria-pressed', String(showAll ? nodeFilters.get(kind).checked : visible));
    }
    renderDetail();
    schedule();
  }

  function nodeName(key) {
    const node = nodes.get(key);
    return `${node.id} · ${node.name}`;
  }

  function connected(edge, key) {
    return edge.start === key ? edge.end : edge.start;
  }

  function select(key, { center = false, focus = false } = {}) {
    selection = key;
    if (nodes.has(key)) {
      const input = nodeFilters.get(nodes.get(key).kind);
      if (!input.checked) $('#view-theme').value = 'custom';
      input.checked = true;
    }
    else if (edges.has(key)) {
      const edge = edges.get(key);
      edgeFilters.get(edge.kind).checked = true;
      for (const endpoint of [edge.start, edge.end]) nodeFilters.get(nodes.get(endpoint).kind).checked = true;
    }
    if (center && nodes.has(key)) {
      focusCamera(positions.get(key), Math.max(1.25, Math.min(camera.zoom, 2)));
    }
    $('.inspector').open = true;
    refresh();
    if (focus) {
      const heading = detail.querySelector('h2');
      heading?.focus({ preventScroll: true });
      if (matchMedia('(max-width: 680px)').matches) heading?.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' });
    }
  }

  function appendFields(parent, values) {
    const list = el('dl');
    for (const [label, value] of Object.entries(values)) {
      if (value === null || value === undefined || value === '') continue;
      list.append(el('dt', label));
      for (const item of Array.isArray(value) ? value : [value]) {
        list.append(el('dd', typeof item === 'boolean' ? item ? 'Sim' : 'Não' : String(item)));
      }
    }
    if (list.childElementCount) parent.append(list);
  }

  function nodeLink(key) {
    return button(nodeName(key), () => select(key, { center: true, focus: true }));
  }

  function renderDetail() {
    const groupsOpen = new Set(
      [...detail.querySelectorAll('details[open]')].map(item => item.dataset.group),
    );
    const heading = el('h2', 'Selecione um nó ou uma conexão', { tabIndex: -1, id: 'selection' });
    detail.replaceChildren(heading);
    if (!selection) {
      detail.append(el('p', 'Comece pelas macroatividades do mapa ou busque qualquer elemento em Explorar.'));
      return;
    }

    const node = nodes.get(selection);
    if (!node) {
      const edge = edges.get(selection);
      heading.textContent = graph.edgeTypes[edge.kind];
      const separator = edge.directed ? ' → ' : ' ↔ ';
      detail.append(el('p', edge.directed ? 'Origem → destino' : 'Vínculo contextual · sem direção formal'));
      const endpoints = el('div', null, { className: 'actions' });
      endpoints.append(nodeLink(edge.start), separator, nodeLink(edge.end));
      detail.append(endpoints);
      for (const record of edge.records) {
        const article = el('article');
        appendFields(article, record.fields);
        article.append(el('p', (record.basis === 'derived' ? 'Projeção derivada · ' : 'Registro declarado · ') + record.source));
        detail.append(article);
      }
      return;
    }

    heading.textContent = nodeName(node.key);
    const identity = el('div', null, { className: 'entity-identity' });
    const pictures = node.visual?.portraits || [];
    if (pictures.length) {
      for (const src of pictures) identity.append(el('img', null, { className: 'entity-portrait', src, alt: '' }));
    } else {
      const symbol = symbolElement(node.visual?.symbol || node.kind, 'entity-symbol');
      symbol.style.background = nodeColor(node.kind);
      identity.append(symbol);
    }
    identity.append(el('p', graph.nodeTypes[node.kind]));
    detail.append(identity);
    const actions = el('div', null, { className: 'actions' });
    if (documentation) actions.append(el('a', 'Abrir documentação', { href: node.url }));
    if (node.kind === 'macro') {
      actions.append(button(expanded.has(node.id) ? 'Recolher grupo' : 'Expandir grupo', () => {
        if (expanded.has(node.id)) expanded.delete(node.id);
        else expanded.add(node.id);
        refresh();
        detail.querySelector('button')?.focus({ preventScroll: true });
      }));
    }
    detail.append(actions);
    appendFields(detail, node.fields);
    const incident = adjacent.get(node.key);
    const visible = new Set(visibleEdges.map(edge => edge.key));
    for (const [kind, label] of Object.entries(graph.edgeTypes)) {
      const relations = incident.filter(edge => edge.kind === kind);
      if (!relations.length) continue;
      const group = el('details');
      group.dataset.group = kind;
      group.open = groupsOpen.has(kind);
      group.append(el('summary', `${label} (${relations.length})`));
      const list = el('ul', null, { className: 'links' });
      for (const edge of relations) {
        const key = connected(edge, node.key);
        const row = el('li');
        const action = button(nodeName(key), () => select(edge.key, { focus: true }));
        const direction = !edge.directed ? '' : edge.start === node.key ? 'Saída · ' : 'Entrada · ';
        const hidden = visible.has(edge.key) ? '' : ' · Oculto no mapa';
        action.append(el('small', `${direction}${edge.records.length} registro(s)${hidden}`));
        row.append(action);
        list.append(row);
      }
      group.append(list);
      detail.append(group);
    }
  }

  const fold = value => value.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().trim();
  function renderMatches() {
    const term = fold($('#search').value);
    const results = term ? graph.nodes.filter(node => fold(`${node.id} ${node.name} ${graph.nodeTypes[node.kind]}`).includes(term))
      : showAll ? graph.nodes.filter(node => nodeFilters.get(node.kind).checked) : [];
    $('#match-count').textContent = term ? `${results.length} resultado(s)` : showAll ? `${results.length} nós` : '';
    $('#matches').replaceChildren(...results.map(node => {
      const row = el('li');
      const action = nodeLink(node.key);
      action.append(el('small', graph.nodeTypes[node.kind]));
      row.append(action);
      return row;
    }));
  }
  $('#search').addEventListener('input', renderMatches);

  function schedule() {
    if (!frame) frame = requestAnimationFrame(draw);
  }

  function draw() {
    frame = null;
    if (cameraMotion) {
      const t = Math.min(1, (performance.now() - cameraMotion.start) / 280);
      const mix = 1 - (1 - t) ** 3;
      camera.center = Object.fromEntries(['x','y','z'].map(k => [k, cameraMotion.from[k] + (cameraMotion.to[k] - cameraMotion.from[k]) * mix]));
      camera.zoom = cameraMotion.zoomFrom + (cameraMotion.zoomTo - cameraMotion.zoomFrom) * mix;
      camera.x = cameraMotion.x * (1 - mix);
      camera.y = cameraMotion.y * (1 - mix);
      if (t >= 1) cameraMotion = null;
    }
    const animating = view.draw({ width, height, pixelRatio, mode, camera, showAll, expanded, selection,
      showLabels: $('#labels').checked, showGroups: $('#groups').checked, visibleNodes, visibleEdges, emphasis, parallels });
    const count = view.groupCount();
    $('#group-count').hidden = !count;
    $('#group-count').textContent = count ? `${count} grupos visuais · toque em um grupo ou amplie para detalhar.` : '';
    if (animating || cameraMotion) schedule();
  }

  function focusCamera(to, zoomTo) {
    if (!to) return;
    const from = camera.center || positions.get(camera.target) || { x: 0, y: 0, z: 0 };
    camera.target = null;
    if (reducedMotion) Object.assign(camera, { center: to, zoom: zoomTo, x: 0, y: 0 });
    else cameraMotion = { from, to, start: performance.now(), zoomFrom: camera.zoom, zoomTo, x: camera.x, y: camera.y };
    schedule();
  }

  function resetCamera() {
    cameraMotion = null;
    Object.assign(camera, initialCamera);
  }

  function zoom(factor) {
    cameraMotion = null;
    camera.zoom = Math.max(.45, Math.min(5, camera.zoom * factor));
    schedule();
  }

  function pan(dx, dy) {
    camera.x += dx;
    camera.y += dy;
    schedule();
  }

  canvas.addEventListener('pointerdown', event => {
    cameraMotion = null;
    canvas.setPointerCapture(event.pointerId);
    if (!pointers.size) moved = false;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  });
  canvas.addEventListener('pointermove', event => {
    const current = { x: event.clientX, y: event.clientY };
    const previous = pointers.get(event.pointerId);
    if (!previous) {
      const key = view.hit(event);
      const edge = edges.get(key);
      const group = view.group(key);
      hover.hidden = !key;
      if (key) hover.textContent = group ? `${group.members.length} · ${graph.nodeTypes[group.kind]} · aproximar` : edge
        ? `${graph.edgeTypes[edge.kind]} · ${nodeName(edge.start)} ${edge.directed ? '→' : '↔'} ${nodeName(edge.end)}`
        : nodeName(key);
      return;
    }
    const dx = current.x - previous.x, dy = current.y - previous.y;
    if (!moved && Math.hypot(dx, dy) < 3 && pointers.size === 1) return;
    hover.hidden = true;
    moved = true;
    pointers.set(event.pointerId, current);
    const other = [...pointers].find(([id]) => id !== event.pointerId)?.[1];
    if (other) {
      const before = Math.hypot(previous.x - other.x, previous.y - other.y);
      if (before > 0) zoom(Math.hypot(current.x - other.x, current.y - other.y) / before);
      pan(dx / 2, dy / 2);
    } else if (event.shiftKey || mode === '2d') pan(dx, dy);
    else {
      camera.yaw += dx * .008;
      camera.pitch = Math.max(-1.35, Math.min(1.35, camera.pitch + dy * .008));
      schedule();
    }
  });
  canvas.addEventListener('pointerleave', () => { hover.hidden = true; });
  canvas.addEventListener('pointerup', event => {
    pointers.delete(event.pointerId);
    if (!moved) {
      const key = view.hit(event);
      const group = view.group(key);
      if (group) {
        const points = group.members.map(member => positions.get(member));
        const center = Object.fromEntries(['x','y','z'].map(k => [k, points.reduce((sum,p) => sum+p[k],0)/points.length]));
        focusCamera(center, Math.max(2.2, camera.zoom));
      } else if (key) select(key);
    }
  });
  canvas.addEventListener('lostpointercapture', event => pointers.delete(event.pointerId));
  canvas.addEventListener('wheel', event => {
    event.preventDefault();
    zoom(Math.exp(-event.deltaY * .0015));
  }, { passive: false });

  const graphPanel = $('.graph');
  graphPanel.tabIndex = 0;
  graphPanel.addEventListener('keydown', event => {
    if (event.target !== graphPanel) return;
    const deltas = { ArrowLeft: [-28, 0], ArrowRight: [28, 0], ArrowUp: [0, -28], ArrowDown: [0, 28] };
    if (!deltas[event.key]) return;
    event.preventDefault();
    pan(...deltas[event.key]);
  });
  const cameraActions = {
    left: () => { camera.yaw -= .22; },
    right: () => { camera.yaw += .22; },
    out: () => zoom(1 / 1.26),
    in: () => zoom(1.26),
    frame: resetCamera,
    fullscreen: () => {
      const action = document.fullscreenElement ? document.exitFullscreen() : graphPanel.requestFullscreen();
      action.catch(() => {});
    },
  };
  $('[data-camera="fullscreen"]').hidden = !document.fullscreenEnabled || !graphPanel.requestFullscreen;
  for (const control of document.querySelectorAll('[data-camera]')) {
    control.addEventListener('click', () => { cameraActions[control.dataset.camera](); schedule(); });
  }
  function setMode(next) {
    mode = next;
    for (const control of document.querySelectorAll('[data-mode]')) {
      control.setAttribute('aria-pressed', control.dataset.mode === mode);
    }
    for (const direction of ['left', 'right']) $('[data-camera="' + direction + '"]').disabled = mode === '2d';
    schedule();
  }
  for (const control of document.querySelectorAll('[data-mode]')) {
    control.addEventListener('click', () => setMode(control.dataset.mode));
  }
  $('#labels').addEventListener('change', schedule);
  $('#groups').addEventListener('change', schedule);
  $('#theme').addEventListener('click', () => window.SGTheme.open());
  $('#inspect-selection').addEventListener('click', event => {
    event.preventDefault();
    $('.inspector').open = true;
    detail.querySelector('h2')?.focus();
  });
  if (revisionNavigation) $('#revision').addEventListener('change', event => location.assign(event.target.value));
  function applyTheme(name) {
    const preset = themes[name];
    if (!preset) return;
    selection = undefined;
    isolate = false;
    expanded.clear();
    showAll = !preset.overview;
    for (const [kind,input] of nodeFilters) input.checked = !input.disabled &&
      (preset.overview || !preset.nodes || preset.nodes.includes(kind));
    for (const [kind,input] of edgeFilters) input.checked = !input.disabled &&
      (preset.overview || !preset.edges || preset.edges.includes(kind));
    $('#view-theme').value = name;
    $('#search').value = '';
    resetCamera();
    renderMatches();
    refresh();
  }
  for (const [theme, required] of Object.entries({ flow: ['ticket','flow-entity'], journeys: ['journey'], support: ['guide','enabler'] })) {
    $('#view-theme').querySelector(`option[value="${theme}"]`).disabled =
      !required.some(kind => nodeFilters.has(kind) && !nodeFilters.get(kind).disabled);
  }
  $('#view-theme').addEventListener('change', event => applyTheme(event.target.value));
  $('#all-nodes').addEventListener('click', () => {
    applyTheme(showAll && [...nodeFilters.values()].every(input => input.disabled || input.checked) ? 'overview' : 'all');
  });
  for (const [kind, label] of Object.entries(graph.nodeTypes)) {
    if (nodeFilters.get(kind).disabled) continue;
    const control = button(label, () => {
      if (!showAll) {
        for (const [type,input] of nodeFilters) input.checked = type === kind;
        showAll = true;
      } else {
        const input = nodeFilters.get(kind);
        input.checked = !input.checked;
      }
      selection = undefined; isolate = false;
      $('#view-theme').value = 'custom';
      resetCamera(); renderMatches(); refresh();
    });
    control.prepend(symbolElement(kind));
    control.firstChild.style.background = nodeColor(kind);
    control.className = 'legend-toggle';
    $('#quick-legend').append(control);
    legend.set(kind, control);
  }
  $('#layer-only').addEventListener('change', event => {
    const kind = event.target.value;
    if (!kind) return;
    for (const [type, input] of nodeFilters) input.checked = type === kind;
    selection = undefined;
    isolate = false;
    showAll = true;
    resetCamera();
    $('#view-theme').value = 'custom';
    renderMatches();
    refresh();
    event.target.value = '';
  });
  for (const [kind, label] of Object.entries(graph.nodeTypes)) {
    if (!nodeFilters.get(kind).disabled) $('#layer-only').append(el('option', label, { value: kind }));
  }
  $('#isolate').addEventListener('click', () => { isolate = !isolate; refresh(); });
  $('#reset').addEventListener('click', () => {
    showAll = isolate = false;
    selection = undefined;
    expanded.clear();
    for (const input of [...nodeFilters.values(), ...edgeFilters.values(), $('#labels'), $('#groups')]) input.checked = !input.disabled;
    $('#search').value = '';
    $('#search').dispatchEvent(new Event('input'));
    resetCamera();
    $('#view-theme').value = 'overview';
    setMode('3d');
    refresh();
  });

  new MutationObserver(schedule).observe(document.documentElement, {
    attributes: true, attributeFilter: ['data-sg-theme'],
  });
  new ResizeObserver(([entry]) => {
    ({ width, height } = entry.contentRect);
    pixelRatio = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * pixelRatio);
    canvas.height = Math.round(height * pixelRatio);
    schedule();
  }).observe($('.viewport'));
  if (matchMedia('(max-width: 1000px)').matches) $('.filters').open = false;
  refresh();
}

const embedded = document.querySelector('#graph-data');
if (embedded) startRelationshipMap(JSON.parse(embedded.textContent));
