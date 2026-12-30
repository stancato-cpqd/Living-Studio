// Data-only reader. Normative validation remains in Python.
const base = new URL("process-data/", import.meta.url);
const segment = value => typeof value === "string" && /^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$/.test(value);
const hash = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
const record = value => value !== null && typeof value === "object" && !Array.isArray(value);

function requireData(condition, message) {
  if (!condition) throw new Error(message);
}

async function response(path, cache) {
  const result = await fetch(new URL(path, base), {cache, redirect: "error"});
  requireData(result.ok, `Dados indisponíveis (HTTP ${result.status})`);
  return result;
}

function validResource(resource, prefix) {
  return record(resource) && hash(resource.sha256) &&
    Number.isSafeInteger(resource.bytes) && resource.bytes > 0 &&
    resource.url === prefix + resource.sha256 + ".json";
}

async function verifiedResource(resource) {
  const bytes = await (await response(resource.url, "default")).arrayBuffer();
  requireData(bytes.byteLength === resource.bytes, "Tamanho do pacote divergente");
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
    value => value.toString(16).padStart(2, "0")).join("");
  requireData(digest === resource.sha256, "Integridade do pacote divergente");
  return JSON.parse(new TextDecoder("utf-8", {fatal: true}).decode(bytes));
}

export async function loadCatalog() {
  const catalog = await (await response("catalog.json", "no-cache")).json();
  requireData(catalog?.schemaVersion === 1 && Array.isArray(catalog.processes) &&
    catalog.processes.length > 0, "Catálogo incompatível");
  const identities = new Set();
  for (const family of catalog.processes) {
    requireData(record(family) && segment(family.processId) && typeof family.name === "string" &&
      !identities.has(family.processId.toLowerCase()) && Array.isArray(family.versions),
      "Família de processo inválida");
    identities.add(family.processId.toLowerCase());
    const versions = new Set();
    for (const revision of family.versions) {
      requireData(record(revision) && segment(revision.version) && hash(revision.sha256) &&
        Number.isSafeInteger(revision.bytes) && revision.bytes > 0 &&
        revision.url === `packages/${family.processId}/${revision.version}/${revision.sha256}.json` &&
        !versions.has(revision.version.toLowerCase()), "Revisão ou caminho inválido");
      if (revision.relationshipMap !== undefined) {
        requireData(validResource(revision.relationshipMap,
          `relationships/${family.processId}/${revision.version}/`), "Mapa de relacionamentos inválido");
      }
      if (revision.illustratedMap !== undefined) {
        requireData(validResource(revision.illustratedMap,
          `illustrated/${family.processId}/${revision.version}/`), "Mapa ilustrado inválido");
      }
      if (revision.classic !== undefined) requireData(validResource(revision.classic,
        `classic/${family.processId}/${revision.version}/`), "Clássico inválido");
      versions.add(revision.version.toLowerCase());
    }
    requireData(family.versions.some(row => row.version === family.currentVersion), "Vigência inválida");
  }
  return catalog;
}

export async function loadRevision(catalog, processId, version) {
  const family = catalog.processes.find(row => row.processId === processId);
  const revision = family?.versions.find(row => row.version === (version ?? family.currentVersion));
  requireData(revision && segment(processId) && segment(revision.version) && hash(revision.sha256) &&
    revision.url === `packages/${processId}/${revision.version}/${revision.sha256}.json`,
    "Processo ou revisão não publicada");
  const data = await verifiedResource(revision);
  requireData(data?.schemaVersion === 1 && data.processId === processId &&
    data.processVersion === revision.version && data.process?.id === processId &&
    data.process?.versao_proposta === revision.version &&
    hash(data.sourceSha256) && record(data.catalog) && Array.isArray(data.catalog.macroatividades) &&
    record(data.structure) && record(data.semantic) && record(data.resources),
    "Pacote ou identidade incompatível");
  return data;
}

export async function loadRelationshipMap(catalog, processId, version) {
  const family = catalog.processes.find(row => row.processId === processId);
  const revision = family?.versions.find(row => row.version === (version ?? family.currentVersion));
  const resource = revision?.relationshipMap;
  requireData(revision && segment(processId) && segment(revision.version) &&
    validResource(resource, `relationships/${processId}/${revision.version}/`),
    "Mapa indisponível nesta revisão");
  const graph = await verifiedResource(resource);
  requireData(graph?.schemaVersion === 1 && graph.processId === processId &&
    graph.processVersion === revision.version && record(graph.nodeTypes) &&
    record(graph.edgeTypes) && Array.isArray(graph.nodes) && Array.isArray(graph.edges),
    "Mapa ou identidade incompatível");
  const keys = new Set();
  const site = new URL("../", base);
  const legacy = new URL(`processes/${processId.toLowerCase()}/${revision.version}/mapa-3d.html`, site);
  for (const node of graph.nodes) {
    requireData(record(node) && typeof node.key === "string" && !keys.has(node.key) &&
      typeof node.id === "string" && typeof node.name === "string" &&
      Object.hasOwn(graph.nodeTypes, node.kind) && record(node.fields) &&
      Array.isArray(node.parents) && typeof node.url === "string" &&
      record(node.visual) && /^[a-z0-9-]+$/.test(node.visual.symbol),
      "Nó incompatível");
    keys.add(node.key);
    const destination = new URL(node.url, legacy);
    requireData(destination.origin === site.origin && destination.pathname.startsWith(site.pathname) &&
      !destination.username && !destination.password, "Link de documentação inválido");
    node.url = destination.href;
    if (node.visual.portraits !== undefined) {
      requireData(Array.isArray(node.visual.portraits) && node.visual.portraits.every(path =>
        typeof path === "string" && /^assets\/[a-f0-9]{64}\.(png|jpg|jpeg|webp|gif)$/.test(path)),
        "Retrato inválido");
      node.visual.portraits = node.visual.portraits.map(path => new URL(path, base).href);
    }
  }
  const edgeKeys = new Set();
  for (const edge of graph.edges) {
    requireData(record(edge) && typeof edge.key === "string" && !edgeKeys.has(edge.key) &&
      keys.has(edge.start) && keys.has(edge.end) && Object.hasOwn(graph.edgeTypes, edge.kind) &&
      Array.isArray(edge.records), "Conexão incompatível");
    edgeKeys.add(edge.key);
  }
  return graph;
}

export async function loadIllustratedMap(catalog, processId, version) {
  const family = catalog.processes.find(row => row.processId === processId);
  const revision = family?.versions.find(row => row.version === (version ?? family.currentVersion));
  requireData(revision && segment(processId) && segment(revision.version) &&
    validResource(revision.illustratedMap, `illustrated/${processId}/${revision.version}/`),
    "Mapa ilustrado indisponível nesta revisão");
  const data = await verifiedResource(revision.illustratedMap);
  requireData(data?.schemaVersion === 1 && data.processId === processId &&
    data.processVersion === revision.version && typeof data.title === "string" &&
    typeof data.header === "string" && typeof data.body === "string" &&
    typeof data.relationships === "boolean" && record(data.assets) &&
    validResource(data.search, `illustrated-search/${processId}/${revision.version}/`),
    "Projeção do mapa incompatível");
  for (const [path, url] of Object.entries(data.assets)) {
    requireData(path.split("/").every(segment) &&
      typeof url === "string" && /^assets\/[a-f0-9]{64}\.(png|jpg|jpeg|webp|gif)$/.test(url),
      "Recurso do mapa incompatível");
  }
  return data;
}

export async function loadIllustratedSearch(data) {
  requireData(segment(data.processId) && segment(data.processVersion) &&
    validResource(data.search, `illustrated-search/${data.processId}/${data.processVersion}/`),
    "Índice de busca incompatível");
  const rows = await verifiedResource(data.search);
  requireData(Array.isArray(rows) && rows.every(row => record(row) &&
    typeof row.href === "string" && typeof row.titulo === "string" &&
    typeof row.texto === "string"), "Índice de busca inválido");
  return rows;
}

const routePath = value => typeof value === "string" && value.split("/").every(segment);
const classicIdentity = (data, id, version) => data?.schemaVersion === 1 &&
  data.processId === id && data.processVersion === version;

export async function loadClassic(catalog, id, version) {
  const revision = catalog.processes.find(f => f.processId === id)?.versions.find(v => v.version === version);
  requireData(revision && validResource(revision.classic, `classic/${id}/${version}/`), "Clássico indisponível");
  const data = await verifiedResource(revision.classic);
  requireData(classicIdentity(data, id, version) && record(data.pages) && record(data.assets) &&
    Object.hasOwn(data.pages, data.index) && validResource(data.search, `illustrated-search/${id}/${version}/`) &&
    (data.snapshot === null || validResource(data.snapshot, `classic-snapshot/${id}/${version}/`)), "Índice clássico incompatível");
  for (const [route, resource] of Object.entries(data.pages))
    requireData(routePath(route) && route.endsWith(".html") &&
      validResource(resource, `classic-pages/${id}/${version}/`), "Rota clássica inválida");
  for (const [route, path] of Object.entries(data.assets))
    requireData(routePath(route) && typeof path === "string" &&
      /^assets\/[a-f0-9]{64}\.(png|jpg|jpeg|webp|gif|svg|md|zip|bpmn|pdf|docx|xlsx|txt|json)$/.test(path), "Recurso clássico inválido");
  return data;
}

export async function loadClassicPage(data, route) {
  requireData(Object.hasOwn(data.pages, route), "Documento não publicado nesta revisão");
  const page = await verifiedResource(data.pages[route]);
  requireData(classicIdentity(page, data.processId, data.processVersion) && page.page === route &&
    typeof page.title === "string" && typeof page.body === "string" && typeof page.classic === "boolean" &&
    Array.isArray(page.scripts) && Array.isArray(page.styles), "Documento incompatível");
  return page;
}

export async function loadClassicSnapshot(catalog, id, version) {
  const data = await loadClassic(catalog, id, version);
  requireData(data.snapshot !== null, "Snapshot indisponível");
  const snapshot = await verifiedResource(data.snapshot);
  requireData(snapshot?.version === version, "Snapshot de outra revisão");
  return snapshot;
}
