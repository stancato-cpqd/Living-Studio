// One presentation vocabulary for canvas, legend and list controls.
export const nodeColor = kind => `var(--map-node-${kind})`;
export const symbolUrl = symbol => new URL(`symbols/${symbol}.svg`, import.meta.url).href;

const edgeGroups = [
  ['hierarchy', ['hierarchy'], 'Hierarquia', []],
  ['execution', ['transition', 'workflow-transition'], 'Transições', []],
  ['information', ['flow', 'operation', 'dependency'], 'Artefatos', [7, 3]],
  ['responsibility', ['assignment', 'macro-role', 'artifact-role', 'accountability'], 'Responsabilidades', [5, 4]],
  ['enablement', ['enabler-guidance', 'enabler-gain', 'enabler-process-guidance'], 'Habilitadores', [2, 5]],
  ['jira', ['jira-representation'], 'Representação Jira', [9, 4]],
  ['flow', ['flow-relation', 'flow-context', 'flow-reference', 'workflow-state', 'column-state'], 'FLSA', [8, 3, 2, 3]],
  ['reference', ['guide-reference', 'journey-reference'], 'Referências', [2, 4]],
];
const edgeMap = new Map(edgeGroups.flatMap(([family, kinds, , dash]) =>
  kinds.map(kind => [kind, { family, dash }])));
export const edgeStyle = kind => edgeMap.get(kind) || { family: 'reference', dash: [3, 4] };
export const edgeColor = kind => `var(--map-edge-${edgeStyle(kind).family})`;

export const themes = {
  overview: { nodes: ['macro', 'activity', 'context'], edges: ['hierarchy','transition'], overview: true },
  process: { nodes: ['macro','activity','context','section'], edges: ['hierarchy','transition','flow-reference'] },
  artifacts: { nodes: ['macro','activity','context','artifact','ticket'], edges: ['hierarchy','flow','operation','dependency','jira-representation'] },
  roles: { nodes: ['macro','activity','context','role','artifact'], edges: ['hierarchy','assignment','macro-role','artifact-role','accountability'] },
  flow: { nodes: ['macro','activity','ticket','flow-entity','flow-state','artifact','section'], edges: ['hierarchy','transition','flow-relation','flow-context','flow-reference','jira-representation','workflow-state','workflow-transition','column-state'] },
  support: { nodes: ['macro','activity','context','enabler','guide','role','artifact'], edges: ['hierarchy','enabler-guidance','enabler-gain','enabler-process-guidance','guide-reference'] },
  journeys: { nodes: ['journey','macro','activity','role','artifact','ticket','guide','enabler','flow-entity','flow-state'], edges: ['hierarchy','journey-reference'] },
  all: { nodes: null, edges: null },
};

export function symbolElement(symbol, className = 'map-symbol') {
  const img = document.createElement('img');
  img.className = className;
  img.src = symbolUrl(symbol);
  img.alt = '';
  img.setAttribute('aria-hidden', 'true');
  return img;
}
