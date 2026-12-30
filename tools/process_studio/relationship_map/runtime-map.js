// Single 3D shell. Catalog/revision resolution stays in the shared data reader.
import {dynamicLink} from '../../../runtime-classic-links.mjs';
import {loadCatalog, loadRelationshipMap} from '../../../runtime-process.mjs';
import {startRelationshipMap} from './relationship-map.js';

const $ = selector => document.querySelector(selector);
const processSelect = $('#process');
const revisionSelect = $('#revision');
const status = $('#runtime-status');
const params = new URLSearchParams(location.search);
const route = (id, version) => {
  const url = new URL(location.href);
  url.search = new URLSearchParams({process: id, ...(version ? {version} : {})});
  url.hash = '';
  return url.href;
};
const option = (label, value) => new Option(label, value);

async function initialize() {
  revisionSelect.disabled = true;
  try {
    const catalog = await loadCatalog();
    processSelect.replaceChildren(option('Selecionar processo', ''), ...catalog.processes.map(
      row => option(row.name, row.processId)));
    processSelect.disabled = false;
    processSelect.addEventListener('change', () => {
      if (processSelect.value) location.assign(route(processSelect.value));
    });
    const identity = params.get('process') ?? (catalog.processes.length === 1
      ? catalog.processes[0].processId : null);
    if (!identity) {
      status.textContent = 'Selecione um processo para explorar seu mapa.';
      return;
    }
    const family = catalog.processes.find(row => row.processId === identity);
    if (!family) throw new Error('Processo não publicado');
    processSelect.value = identity;
    $('.process-name').textContent = family.name;
    document.title = 'Mapa do Processo · ' + family.name;
    const version = params.get('version') ?? family.currentVersion;
    revisionSelect.replaceChildren(option('Selecionar revisão', ''), ...family.versions.map(row =>
      option(row.version + (row.version === family.currentVersion ? ' · Vigente' : ' · Histórica'),
        route(identity, row.version))));
    revisionSelect.disabled = false;
    revisionSelect.addEventListener('change', () => {
      if (revisionSelect.value) location.assign(revisionSelect.value);
    });
    if (!family.versions.some(row => row.version === version)) throw new Error('Revisão não publicada');
    revisionSelect.value = route(identity, version);

    const legacy = new URL(`processes/${identity.toLowerCase()}/${version}/index.html`, location.href);
    const graph = await loadRelationshipMap(catalog, identity, version);
    // The data-only route can run before legacy documentation is compiled.
    // Existing publications keep their exact revision links, including journeys.
    const classic = family.versions.find(row=>row.version===version)?.classic;
    if (classic) for (const node of graph.nodes) node.url = dynamicLink(catalog, new URL(node.url));
    const documentation = classic || await fetch(legacy, {method: 'HEAD', redirect: 'error'})
      .then(response => response.ok).catch(() => false);
    const illustrated = family.versions.find(row => row.version === version)?.illustratedMap;
    if (illustrated || documentation) {
      const back = illustrated ? new URL('explore-2d.html', location.href) : legacy;
      if (illustrated) back.search = new URLSearchParams({process: identity, version});
      $('#map-back').href = back.href;
      $('#map-back').textContent = 'Voltar ao mapa ilustrado';
    }
    $('.workspace').hidden = false;
    startRelationshipMap(graph, {documentation, revisionNavigation: false});
    document.documentElement.dataset.runtimeRelationshipReady = 'true';
    document.documentElement.dataset.runtimeProcess = identity;
    document.documentElement.dataset.runtimeVersion = version;
    status.hidden = true;
  } catch (error) {
    $('.workspace').hidden = true;
    status.textContent = 'Mapa indisponível. ' + error.message + '. ';
    const retry = document.createElement('button');
    retry.type = 'button';
    retry.textContent = 'Tentar novamente';
    retry.addEventListener('click', () => location.reload());
    status.append(retry);
  }
}
initialize();
