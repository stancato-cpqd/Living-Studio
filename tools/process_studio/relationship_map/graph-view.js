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

export function layout(graph) {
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
    // New optional layers get their own ring without changing camera or filters.
    let offset = 0;
    for (const type of Object.keys(graph.nodeTypes)) {
      const unplaced = kind(type).filter(node => !result.has(node.key));
      if (unplaced.length) {
        ring(unplaced, 510 + 35 * offset, offset * .35, 120);
        offset++;
      }
    }
    return result;
  }
