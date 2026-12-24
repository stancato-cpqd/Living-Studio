(() => {
  'use strict';

  const $ = selector => document.querySelector(selector);
  const graph = JSON.parse($('#graph-data').textContent);
  const nodes = new Map(graph.nodes.map(node => [node.key, node]));
  const edges = new Map(graph.edges.map(edge => [edge.key, edge]));
  const adjacent = new Map(graph.nodes.map(node => [node.key, []]));
  for (const edge of edges.values()) {
    adjacent.get(edge.start).push(edge);
    if (edge.end !== edge.start) adjacent.get(edge.end).push(edge);
  }

  const canvas = $('canvas');
  const context = canvas.getContext('2d');
  const detail = $('#detail');
  const hover = $('.hover-card');
  const expanded = new Set();
  const camera = { yaw: -.22, pitch: .3, zoom: 1, x: 0, y: 0, target: null };
  const initialCamera = { ...camera };
  const nodeFilters = addFilters('#node-types', graph.nodeTypes, true);
  const edgeFilters = addFilters('#edge-types', graph.edgeTypes, false);
  const positions = layout();
  const parallels = new Map();
  const pointers = new Map();
  let selection, mode = '3d', showAll = false, isolate = false;
  let visibleNodes, visibleEdges, emphasis;
  let width, height, pixelRatio, frame, drawnNodes = [], drawnEdges = [], drawnLabels = [];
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
        const marker = el('span', null, { className: 'marker' });
        marker.dataset.kind = kind;
        marker.setAttribute('aria-hidden', 'true');
        label.append(marker);
      }
      label.append(text);
      $(selector).append(label);
      input.addEventListener('change', () => refresh());
      return [kind, input];
    }));
  }

  function layout() {
    const result = new Map();
    const ring = (rows, radius, offset, depth) => rows.forEach((node, index) => {
      const angle = offset + index * 2 * Math.PI / rows.length;
      result.set(node.key, {
        x: radius * Math.cos(angle), y: radius * Math.sin(angle) * .73,
        z: depth * Math.cos(angle * 2),
      });
    });
    const kind = type => graph.nodes.filter(node => node.kind === type);
    const macros = kind('macro');
    ring(macros, 165, -Math.PI / 2, 35);
    for (const macro of macros) {
      const parent = result.get(macro.key);
      const children = kind('activity').filter(node => node.parents.includes(macro.id));
      const heading = Math.atan2(parent.y, parent.x);
      children.forEach((node, index) => {
        const angle = heading + (index - (children.length - 1) / 2) * .52;
        result.set(node.key, {
          x: parent.x + 72 * Math.cos(angle), y: parent.y + 61 * Math.sin(angle),
          z: parent.z + 26 + (index % 2) * 34,
        });
      });
    }
    ring(kind('context'), 93, -.35, 74);
    ring(kind('enabler'), 130, .12, 117);
    ring(kind('role'), 305, -.2, 100);
    const artifacts = kind('artifact');
    ring(artifacts.filter((_, index) => index % 2 === 0), 390, 0, 158);
    ring(artifacts.filter((_, index) => index % 2 === 1), 460, .11, 110);
    return result;
  }

  function refresh() {
    const candidates = new Set();
    const allowedEdge = edge => edgeFilters.get(edge.kind).checked;
    const allowedNode = key => nodeFilters.get(nodes.get(key).kind).checked;
    const selectedEdge = edges.get(selection);
    const seeds = selectedEdge ? [selectedEdge.start, selectedEdge.end] : selection ? [selection] : [];
    emphasis = new Set(seeds);

    for (const key of seeds) {
      if (!allowedNode(key)) continue;
      for (const edge of adjacent.get(key)) {
        if (allowedEdge(edge)) emphasis.add(edge.start === key ? edge.end : edge.start);
      }
    }
    for (const node of nodes.values()) {
      if (showAll || node.kind === 'macro' || node.parents.some(parent => expanded.has(parent))) {
        candidates.add(node.key);
        if (!showAll && node.kind !== 'macro') {
          for (const edge of adjacent.get(node.key)) {
            const related = nodes.get(edge.start === node.key ? edge.end : edge.start);
            if (allowedEdge(edge) && ['role', 'artifact', 'enabler'].includes(related.kind)) {
              candidates.add(related.key);
            }
          }
        }
      }
    }
    emphasis.forEach(key => candidates.add(key));
    visibleNodes = [...candidates].filter(key => allowedNode(key) && (!isolate || emphasis.has(key)));
    const keys = new Set(visibleNodes);
    visibleEdges = graph.edges.filter(edge => allowedEdge(edge) && keys.has(edge.start) && keys.has(edge.end));
    parallels.clear();
    for (const edge of visibleEdges) {
      const pair = [edge.start, edge.end].sort().join('|');
      if (!parallels.has(pair)) parallels.set(pair, []);
      parallels.get(pair).push(edge.key);
    }
    $('#counts').textContent = `${visibleNodes.length}/${nodes.size} nós · ${visibleEdges.length}/${edges.size} conexões visíveis`;
    $('#all-nodes').setAttribute('aria-pressed', showAll);
    $('#isolate').disabled = !selection;
    $('#isolate').setAttribute('aria-pressed', isolate);
    $('#inspect-selection').hidden = !selection;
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
    if (center && nodes.has(key)) {
      camera.target = key;
      camera.x = camera.y = 0;
      // Keep the selected node in frame even when it is outside the initial overview.
      camera.zoom = Math.min(camera.zoom, 1.25);
    }
    $('.inspector').open = true;
    refresh();
    if (focus) detail.querySelector('h2')?.focus({ preventScroll: true });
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
        article.append(el('p', record.source));
        detail.append(article);
      }
      return;
    }

    heading.textContent = nodeName(node.key);
    detail.append(el('p', graph.nodeTypes[node.kind]));
    const actions = el('div', null, { className: 'actions' });
    actions.append(el('a', 'Abrir documentação', { href: node.url }));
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
    const results = term ? graph.nodes.filter(node => fold(`${node.id} ${node.name}`).includes(term))
      : showAll ? graph.nodes : [];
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

  function project(point, scale) {
    const center = positions.get(camera.target) || { x: 0, y: 0, z: 0 };
    const px = point.x - center.x, py = point.y - center.y, pz = point.z - center.z;
    if (mode === '2d') {
      return { x: width / 2 + camera.x + px * scale, y: height / 2 + camera.y + py * scale, z: 0, scale: 1 };
    }
    const sinYaw = Math.sin(camera.yaw), cosYaw = Math.cos(camera.yaw);
    const sinPitch = Math.sin(camera.pitch), cosPitch = Math.cos(camera.pitch);
    const x = px * cosYaw + pz * sinYaw;
    const depth = pz * cosYaw - px * sinYaw;
    const y = py * cosPitch - depth * sinPitch;
    const z = py * sinPitch + depth * cosPitch;
    const factor = 1100 / (1100 - z);
    return { x: width / 2 + camera.x + x * scale * factor,
      y: height / 2 + camera.y + y * scale * factor, z, scale: factor };
  }

  function curve(edge, a, b) {
    const pair = [edge.start, edge.end].sort();
    const siblings = parallels.get(pair.join('|'));
    const offset = (siblings.indexOf(edge.key) - (siblings.length - 1) / 2) * 12;
    if (edge.start === edge.end) {
      return [a, { x: a.x - 36, y: a.y - 30 - offset }, { x: a.x, y: a.y - 37 - offset },
        { x: a.x + 36, y: a.y - 30 - offset }, a];
    }
    const length = Math.hypot(b.x - a.x, b.y - a.y) || 1;
    const skew = offset * (edge.start === pair[0] ? 1 : -1);
    const cx = (a.x + b.x) / 2 - (b.y - a.y) / length * skew;
    const cy = (a.y + b.y) / 2 + (b.x - a.x) / length * skew;
    return [0, .2, .4, .6, .8, 1].map(t => ({
      x: (1 - t) ** 2 * a.x + 2 * t * (1 - t) * cx + t ** 2 * b.x,
      y: (1 - t) ** 2 * a.y + 2 * t * (1 - t) * cy + t ** 2 * b.y,
    }));
  }

  function draw() {
    frame = null;
    if (!context || !width || !height) return;
    const styles = getComputedStyle(document.documentElement);
    const color = key => styles.getPropertyValue(`--color-${key}`).trim();
    const theme = key => styles.getPropertyValue(`--map-${key}`).trim();
    const colors = { macro: color('violet'), activity: color('blue'), context: color('pink'),
      role: color('peach'), artifact: color('mint'), enabler: color('indigo') };
    const showLabels = $('#labels').checked;
    const scale = Math.min(width / 950, height / 730) * camera.zoom * (showAll || expanded.size || selection ? 1 : 1.65);
    const placed = new Map(visibleNodes.map(key => {
      const point = project(positions.get(key), scale);
      point.radius = Math.max(6, (nodes.get(key).kind === 'macro' ? 11 : 7) * point.scale);
      return [key, point];
    }));
    context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    context.clearRect(0, 0, width, height);
    drawnEdges = visibleEdges.map(edge => {
      const active = edge.key === selection || edge.start === selection || edge.end === selection;
      return { edge, active, points: curve(edge, placed.get(edge.start), placed.get(edge.end)) };
    }).sort((a, b) => Number(a.active) - Number(b.active));
    for (const { edge, active, points } of drawnEdges) {
      context.strokeStyle = active ? theme('focus') : theme('secondary');
      context.fillStyle = context.strokeStyle;
      context.globalAlpha = active ? .95 : selection ? .13 : visibleEdges.length > 100 ? .19 : .55;
      context.lineWidth = active ? 2.1 : 1.15;
      context.setLineDash(edge.directed ? [] : [3, 4]);
      context.beginPath();
      points.forEach((point, index) => index ? context.lineTo(point.x, point.y) : context.moveTo(point.x, point.y));
      context.stroke();
      if (edge.directed && (active || visibleEdges.length < 100)) {
        const a = points.at(-2), b = points.at(-1);
        const angle = Math.atan2(b.y - a.y, b.x - a.x);
        const radius = placed.get(edge.end).radius + 2;
        const x = b.x - Math.cos(angle) * radius, y = b.y - Math.sin(angle) * radius;
        context.beginPath();
        context.moveTo(x, y);
        for (const offset of [-.48, .48]) {
          context.lineTo(x - 8 * Math.cos(angle + offset), y - 8 * Math.sin(angle + offset));
        }
        context.fill();
      }
    }
    context.setLineDash([]);
    drawnNodes = [...placed].sort((a, b) => a[1].z - b[1].z);
    drawnLabels = [];
    for (const [key, point] of drawnNodes) {
      const node = nodes.get(key);
      const { x, y, radius } = point;
      const active = emphasis.has(key);
      context.globalAlpha = !selection || active ? 1 : .29;
      context.fillStyle = colors[node.kind];
      context.strokeStyle = key === selection ? theme('focus') : theme('text');
      context.lineWidth = key === selection ? 3 : 1;
      context.beginPath();
      const sides = { macro: 4, role: 3, context: 4, artifact: 6, enabler: 5 }[node.kind];
      if (sides) {
        const offset = node.kind === 'macro' ? Math.PI / 4 : -Math.PI / 2;
        for (let index = 0; index < sides; index++) {
          const angle = offset + 2 * Math.PI * index / sides;
          context.lineTo(x + radius * Math.cos(angle), y + radius * Math.sin(angle));
        }
        context.closePath();
      } else context.arc(x, y, radius, 0, 2 * Math.PI);
      context.fill();
      context.stroke();
    }
    for (const [key, { x, y, radius }] of [...drawnNodes].sort((a, b) =>
      Number(b[0] === selection) - Number(a[0] === selection) ||
      Number(nodes.get(b[0]).kind === 'macro') - Number(nodes.get(a[0]).kind === 'macro'))) {
      const node = nodes.get(key);
      if (!showLabels || (visibleNodes.length > 40 && key !== selection && node.kind !== 'macro')) continue;
      context.font = `${node.kind === 'macro' ? 650 : 550} 12px system-ui`;
      const label = key === selection || (node.kind === 'macro' && width > 485) ? node.name : node.id;
      const max = Math.min(context.measureText(label).width, width - 16);
      const left = Math.max(8, Math.min(x - max / 2, width - max - 8));
      const top = y + radius + 5;
      if (top < 0 || top + 16 > height || x < 0 || x > width) continue;
      if (drawnLabels.some(box => left < box.right && left + max > box.left && top < box.top + 16 && top + 16 > box.top)) continue;
      drawnLabels.push({ key, left, right: left + max, top });
      context.globalAlpha = selection && !emphasis.has(key) ? .59 : 1;
      context.fillStyle = theme('surface');
      context.fillRect(left - 3, top, max + 6, 16);
      context.fillStyle = theme('text');
      context.fillText(label, left, top + 12, max);
    }
    context.globalAlpha = 1;
  }

  function distanceToSegment(x, y, a, b) {
    const dx = b.x - a.x, dy = b.y - a.y;
    const length = dx * dx + dy * dy;
    const fraction = length ? Math.min(1, Math.max(0, ((x - a.x) * dx + (y - a.y) * dy) / length)) : 0;
    return Math.hypot(x - a.x - dx * fraction, y - a.y - dy * fraction);
  }

  function hit(event) {
    const { left, top } = canvas.getBoundingClientRect();
    const x = event.clientX - left, y = event.clientY - top;
    for (let index = drawnNodes.length - 1; index >= 0; index--) {
      const [key, point] = drawnNodes[index];
      if (Math.hypot(x - point.x, y - point.y) < point.radius + 4) return key;
    }
    const label = drawnLabels.find(box => x >= box.left && x <= box.right && y >= box.top && y <= box.top + 16);
    if (label) return label.key;
    let closest, distance = 8;
    for (const { edge, points } of drawnEdges) {
      for (let i = 1; i < points.length; i++) {
        const next = distanceToSegment(x, y, points[i - 1], points[i]);
        if (next >= distance) continue;
        closest = edge.key;
        distance = next;
      }
    }
    return closest;
  }

  function zoom(factor) {
    camera.zoom = Math.max(.45, Math.min(5, camera.zoom * factor));
    schedule();
  }

  function pan(dx, dy) {
    camera.x += dx;
    camera.y += dy;
    schedule();
  }

  canvas.addEventListener('pointerdown', event => {
    canvas.setPointerCapture(event.pointerId);
    if (!pointers.size) moved = false;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  });
  canvas.addEventListener('pointermove', event => {
    const current = { x: event.clientX, y: event.clientY };
    const previous = pointers.get(event.pointerId);
    if (!previous) {
      const key = hit(event);
      const edge = edges.get(key);
      hover.hidden = !key;
      if (key) hover.textContent = edge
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
      const key = hit(event);
      if (key) select(key);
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
    frame: () => Object.assign(camera, initialCamera),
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
  $('#theme').addEventListener('click', () => window.SGTheme.open());
  $('#inspect-selection').addEventListener('click', event => {
    event.preventDefault();
    $('.inspector').open = true;
    detail.querySelector('h2')?.focus();
  });
  $('#revision').addEventListener('change', event => location.assign(event.target.value));
  $('#all-nodes').addEventListener('click', () => {
    showAll = !showAll;
    renderMatches();
    refresh();
  });
  $('#isolate').addEventListener('click', () => { isolate = !isolate; refresh(); });
  $('#reset').addEventListener('click', () => {
    showAll = isolate = false;
    selection = undefined;
    expanded.clear();
    for (const input of [...nodeFilters.values(), ...edgeFilters.values(), $('#labels')]) input.checked = true;
    $('#search').value = '';
    $('#search').dispatchEvent(new Event('input'));
    Object.assign(camera, initialCamera);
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
})();
