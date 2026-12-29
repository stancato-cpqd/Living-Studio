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
  const bytes = await (await response(revision.url, "default")).arrayBuffer();
  requireData(bytes.byteLength === revision.bytes, "Tamanho do pacote divergente");
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
    value => value.toString(16).padStart(2, "0")).join("");
  requireData(digest === revision.sha256, "Integridade do pacote divergente");
  const data = JSON.parse(new TextDecoder("utf-8", {fatal: true}).decode(bytes));
  requireData(data?.schemaVersion === 1 && data.processId === processId &&
    data.processVersion === revision.version && data.process?.id === processId &&
    data.process?.versao_proposta === revision.version &&
    hash(data.sourceSha256) && record(data.catalog) && Array.isArray(data.catalog.macroatividades) &&
    record(data.structure) && record(data.semantic) && record(data.resources),
    "Pacote ou identidade incompatível");
  return data;
}
