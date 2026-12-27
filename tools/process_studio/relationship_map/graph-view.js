// View-only graph operations; no DOM or process-specific IDs.
export function indexGraph(graph) {
  const nodes = new Map(graph.nodes.map(node => [node.key, node]));
  const edges = new Map(graph.edges.map(edge => [edge.key, edge]));
  const adjacent = new Map(graph.nodes.map(node => [node.key, []]));
  for (const edge of edges.values()) {
    adjacent.get(edge.start).push(edge);
    if (edge.end !== edge.start) adjacent.get(edge.end).push(edge);
  }
  return { nodes, edges, adjacent };
}

export function visibility(graph, { nodes, edges, adjacent },
    { selection, showAll, expanded, isolate, enabledNodes, enabledEdges }) {
    const candidates = new Set();
    const allowedEdge = edge => enabledEdges.has(edge.kind);
    const allowedNode = key => enabledNodes.has(nodes.get(key).kind);
    const selectedEdge = edges.get(selection);
    const seeds = selectedEdge ? [selectedEdge.start, selectedEdge.end] : selection ? [selection] : [];
    const emphasis = new Set(seeds);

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
            if (allowedEdge(edge) && !['macro', 'activity', 'context'].includes(related.kind)) {
              candidates.add(related.key);
            }
          }
        }
      }
    }
    emphasis.forEach(key => candidates.add(key));
    const visibleNodes = [...candidates].filter(key => allowedNode(key) && (!isolate || emphasis.has(key)));
    const keys = new Set(visibleNodes);
    const visibleEdges = graph.edges.filter(edge => allowedEdge(edge) && keys.has(edge.start) && keys.has(edge.end));
    const parallels = new Map();
    for (const edge of visibleEdges) {
      const pair = [edge.start, edge.end].sort().join('|');
      if (!parallels.has(pair)) parallels.set(pair, []);
      parallels.get(pair).push(edge.key);
    }
    return { visibleNodes, visibleEdges, emphasis, parallels };
}

// Deterministic constellation: spatial proximity is derived from links for
// presentation only. It never creates new process relationships.
export function layout(graph) {
    const result = new Map();
    const { nodes, adjacent } = indexGraph(graph);
    const tau = 2 * Math.PI;
    const kind = type => graph.nodes.filter(node => node.kind === type);
    const macros = kind('macro');
    const anchors = new Map();
    const polar = (radius, angle, depth) => ({ x: radius * Math.cos(angle),
      y: radius * Math.sin(angle) * .76, z: depth });
    macros.forEach((macro, index) => {
      const angle = -Math.PI / 2 + index * tau / macros.length;
      result.set(macro.key, polar(160, angle, 0));
      anchors.set(macro.key, new Set([macro.key]));
      const children = kind('activity').filter(node => node.parents.includes(macro.id));
      children.forEach((node, i) => {
        const a = angle + (i - (children.length - 1) / 2) * Math.min(.23, .85 / children.length);
        result.set(node.key, polar(275 + (i % 2) * 36, a, 35 + (i % 2) * 36));
        anchors.set(node.key, new Set([macro.key]));
      });
    });
    for (const node of kind('context')) {
      anchors.set(node.key, new Set(node.parents.map(id => `macro:${id}`).filter(key => nodes.has(key))));
    }
    // Use direct activity/macro associations first, then one hop via already
    // anchored catalog entities for otherwise disconnected visual layers.
    const near = key => adjacent.get(key).map(edge => edge.start === key ? edge.end : edge.start);
    for (let pass = 0; pass < 2; pass++) {
      const additions = new Map();
      for (const node of graph.nodes) {
        if (anchors.get(node.key)?.size) continue;
        const related = new Set(near(node.key).flatMap(key => [...(anchors.get(key) || [])]));
        if (related.size) additions.set(node.key, related);
      }
      for (const [key, members] of additions) anchors.set(key, members);
    }
    const layers = {
      context: [205, -85], enabler: [210, 120], role: [365, 105],
      artifact: [440, -60], ticket: [410, 150], guide: [500, 95],
      'flow-entity': [550, -110], 'flow-state': [665, -150],
      section: [475, -175], journey: [300, 195],
    };
    for (const type of Object.keys(graph.nodeTypes)) {
      const rows = kind(type).filter(node => !result.has(node.key));
      if (!rows.length) continue;
      const [radius, depth] = layers[type] || [550, 0];
      const ranked = rows.map((node, index) => {
        const points = [...(anchors.get(node.key) || [])].map(key => result.get(key)).filter(Boolean);
        const x = points.reduce((sum, p) => sum + p.x, 0);
        const y = points.reduce((sum, p) => sum + p.y / .76, 0);
        const angle = Math.hypot(x, y) > 10 ? Math.atan2(y, x) : -Math.PI + index * tau / rows.length;
        return { node, angle, shared: points.length > 1 };
      }).sort((a, b) => a.angle - b.angle || a.node.key.localeCompare(b.node.key));
      ranked.forEach(({ node, angle, shared }, i) => {
        // Blend semantic sectors with uniform spacing; shared entities sit
        // nearer the central region instead of being assigned to one macro.
        const even = -Math.PI + (i + .5) * tau / ranked.length;
        const a = angle * .40 + even * .60;
        const r = radius * (shared ? .87 : 1) + (i % 2 ? 24 : -8);
        result.set(node.key, polar(r, a, depth + 32 * Math.sin(a * 2)));
      });
    }
    return result;
}

// Group only nearby screen-space nodes of the same kind, never formal nodes
// or relationships. Members remain available to search, inspector and filters.
export function clusterNodes(placed, nodes, { enabled, zoom, selection }) {
  const membership = new Map();
  const groups = new Map();
  if (!enabled || zoom >= 1.7 || selection || placed.size < 55) return { groups, membership };
  const bins = new Map();
  const cell = 42;
  for (const [key, point] of placed) {
    const kind = nodes.get(key).kind;
    if (kind === 'macro' || kind === 'activity') continue;
    const bin = `${kind}:${Math.floor(point.x / cell)}:${Math.floor(point.y / cell)}`;
    if (!bins.has(bin)) bins.set(bin, []);
    bins.get(bin).push(key);
  }
  for (const [bin, keys] of bins) {
    if (keys.length < 3) continue;
    const key = `cluster:${bin}`;
    const points = keys.map(member => placed.get(member));
    groups.set(key, { members: keys, kind: nodes.get(keys[0]).kind,
      x: points.reduce((sum, p) => sum + p.x, 0) / points.length,
      y: points.reduce((sum, p) => sum + p.y, 0) / points.length,
      z: Math.max(...points.map(p => p.z)), radius: 13 });
    for (const member of keys) membership.set(member, key);
  }
  return { groups, membership };
}
