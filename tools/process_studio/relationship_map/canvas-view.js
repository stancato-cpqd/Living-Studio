// Canvas projection, drawing and hit testing. Controller owns interaction state.
export function createCanvasView(canvas, nodes, positions) {
  const context = canvas.getContext('2d');
  let drawnNodes = [], drawnEdges = [], drawnLabels = [];

  function project(point, scale, { mode, camera, width, height }) {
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
    const factor = 1100 / Math.max(150, 1100 - z);
    return { x: width / 2 + camera.x + x * scale * factor,
      y: height / 2 + camera.y + y * scale * factor, z, scale: factor };
  }

  function curve(edge, a, b, parallels) {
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

  function draw(state) {
    const { width, height, pixelRatio, mode, camera, showAll, expanded,
      selection, showLabels, visibleNodes, visibleEdges, emphasis, parallels } = state;
    if (!context || !width || !height) return;
    const styles = getComputedStyle(document.documentElement);
    const color = key => styles.getPropertyValue(`--color-${key}`).trim();
    const theme = key => styles.getPropertyValue(`--map-${key}`).trim();
    const colors = { macro: color('violet'), activity: color('blue'), context: color('pink'),
      role: color('peach'), artifact: color('mint'), enabler: color('indigo'),
      ticket: color('warning'), 'flow-entity': color('info'), 'flow-state': color('success'),
      guide: color('danger'), section: theme('secondary'), journey: color('primary') };
    // Frame the visible catalog rather than assuming a fixed six-layer radius.
    const extent = visibleNodes.reduce((bounds, key) => {
      const point = project(positions.get(key), 1, { ...state, camera: { ...camera, x: 0, y: 0 } });
      return [Math.max(bounds[0], Math.abs(point.x - width / 2)),
        Math.max(bounds[1], Math.abs(point.y - height / 2))];
    }, [230, 170]);
    const scale = Math.min(Math.max(1, width - 48) / (2 * extent[0]),
      Math.max(1, height - 64) / (2 * extent[1])) * camera.zoom;
    const placed = new Map(visibleNodes.map(key => {
      const point = project(positions.get(key), scale, state);
      point.radius = Math.max(4, (nodes.get(key).kind === 'macro' ? 11 : visibleNodes.length > 120 ? 4.5 : 7) * point.scale);
      return [key, point];
    }));
    context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    context.clearRect(0, 0, width, height);
    drawnEdges = visibleEdges.map(edge => {
      const active = edge.key === selection || edge.start === selection || edge.end === selection;
      return { edge, active, points: curve(edge, placed.get(edge.start), placed.get(edge.end), parallels) };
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
      context.fillStyle = colors[node.kind] || color("blue");
      context.strokeStyle = key === selection ? theme('focus') : theme('text');
      context.lineWidth = key === selection ? 3 : 1;
      context.beginPath();
      const sides = { macro: 4, role: 3, context: 4, artifact: 6, enabler: 5, ticket: 4, 'flow-entity': 6, guide: 4, section: 4, journey: 5 }[node.kind];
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

  return { draw, hit };
}
