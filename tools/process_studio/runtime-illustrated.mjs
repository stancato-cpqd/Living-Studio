// Runtime mounting of the canonical 2D projection. Existing map scripts own all
// interactions, zoom, animation, selection, accessibility, search and dialogs.
import {dynamicLink, classicContent} from './runtime-classic-links.mjs';
import {loadCatalog, loadIllustratedMap, loadIllustratedSearch} from './runtime-process.mjs';

const $ = selector => document.querySelector(selector);
const site = new URL('./', import.meta.url);
const dataRoot = new URL('process-data/', site);
const params = new URLSearchParams(location.search);
const processPicker = $('#runtime-process');
const revisionPicker = $('#runtime-revision');
const picker = $('#runtime-picker');
const status = $('#runtime-status');
const main = $('#conteudo');
const target = (identity, version, page = 'explore-2d.html') => {
  const url = new URL(page, site);
  url.search = new URLSearchParams({process: identity, ...(version ? {version} : {})});
  return url;
};
function select(control, options) {
  control.replaceChildren(...options.map(([label, value]) => new Option(label, value)));
  control.disabled = false;
}
function message(text) {
  status.textContent = text;
}
function loadScript(name) {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = new URL('processes/static/' + name, site);
    script.onload = resolve;
    script.onerror = () => reject(new Error('Motor indisponível: ' + name));
    document.head.append(script);
  });
}

function context(data, family, version, legacyAvailable, catalog, classicAvailable) {
  const processRoot = new URL(`processes/${family.processId.toLowerCase()}/${version}/`, site);
  const virtualIndex = new URL('index.html', processRoot);
  const dynamicIndex = target(family.processId, version);
  function resolve(value, {asset = false} = {}) {
    if (!asset && value.startsWith('#')) return value;
    const url = new URL(value, virtualIndex);
    if (url.origin !== site.origin || !url.pathname.startsWith(site.pathname)) {
      if (!asset && ['http:', 'https:', 'mailto:'].includes(url.protocol) && !url.username && !url.password)
        return url.href;
      throw new Error('Recurso externo incompatível');
    }
    if (url.username || url.password) throw new Error('URL incompatível');
    if (asset && url.pathname.startsWith(processRoot.pathname)) {
      const relative = decodeURIComponent(url.pathname.slice(processRoot.pathname.length));
      if (!Object.hasOwn(data.assets, relative)) throw new Error('Recurso não publicado: ' + relative);
      return new URL(data.assets[relative], dataRoot).href;
    }
    if (asset && !url.pathname.startsWith(new URL('processes/static/', site).pathname))
      throw new Error('Recurso fora da biblioteca de apresentação');
    if (!asset && url.pathname === new URL('mapa-3d.html', processRoot).pathname && data.relationships)
      return target(family.processId, version, 'explore-3d.html').href;
    return url.href;
  }
  function prepare(markup) {
    const template = document.createElement('template');
    template.innerHTML = markup;
    function visit(root) {
      for (const node of root.querySelectorAll('*')) {
        if (node.matches('script, iframe, object, embed, base, meta, link, style, foreignObject'))
          throw new Error('Elemento de apresentação incompatível');
        for (const {name, value} of [...node.attributes]) {
          if (/^on/i.test(name) || name === 'srcdoc' || name === 'srcset')
            throw new Error('Atributo de apresentação incompatível');
          if (name === 'src' || ['data-mascot-body', 'data-mascot-travel', 'data-mascot-attention'].includes(name))
            node.setAttribute(name, resolve(value, {asset: true}));
          if (name === 'href' || name === 'action') {
            const resolved = resolve(value);
            node.setAttribute(name, classicAvailable && name === 'href' && node.hasAttribute('data-document-navigation') && !resolved.startsWith('#')
              ? dynamicLink(catalog, new URL(resolved, virtualIndex)) : resolved);
          }
          if (name === 'style' && value.includes('url('))
            node.setAttribute(name, value.replace(/url\(([^)]+)\)/g, (_, path) =>
              'url("' + resolve(path.replace(/^['"]|['"]$/g, ''), {asset: true}) + '")'));
          if (name === 'xlink:href' && !value.startsWith('#'))
            throw new Error('Referência SVG incompatível');
        }
        if (node.matches('template')) visit(node.content);
      }
    }
    visit(template.content);
    return template.content;
  }
  return {
    processRoot, virtualIndex, dynamicIndex, legacyAvailable, prepare,
    classicAvailable, classicContent: classicAvailable ? url => classicContent(catalog, url) : null,
    classicLink: url => dynamicLink(catalog, url),
    fragmentURL(relative) {
      if (!/^fragments\/[a-f0-9]{64}\.json$/.test(relative))
        throw new Error('Fragmento inválido');
      return new URL(`illustrated-fragments/${data.processId}/${data.processVersion}/${relative.split('/')[1]}`, dataRoot);
    },
    async search() {
      const rows = await loadIllustratedSearch(data);
      return rows.map(row => ({...row, href: resolve(row.href)}));
    }
  };
}

async function initialize() {
  try {
    const catalog = await loadCatalog();
    const families = catalog.processes.filter(family => family.versions.some(row => row.illustratedMap));
    select(processPicker, [['Selecionar processo', ''], ...families.map(row => [row.name, row.processId])]);
    processPicker.addEventListener('change', () => {
      if (processPicker.value) location.assign(target(processPicker.value));
    });
    const identity = params.get('process') ?? (families.length === 1 ? families[0].processId : null);
    if (!identity) { message('Selecione um processo para explorar seu mapa.'); return; }
    const family = families.find(row => row.processId === identity);
    if (!family) throw new Error('Processo não publicado no mapa ilustrado');
    processPicker.value = identity;
    const version = params.get('version') ?? family.currentVersion;
    select(revisionPicker, [['Selecionar revisão', ''], ...family.versions.filter(row => row.illustratedMap)
      .map(row => [row.version + (row.version === family.currentVersion ? ' · Vigente' : ' · Histórica'), row.version])]);
    revisionPicker.value = version;
    revisionPicker.addEventListener('change', () => {
      if (revisionPicker.value) location.assign(target(identity, revisionPicker.value));
    });
    const data = await loadIllustratedMap(catalog, identity, version);
    const legacy = new URL(`processes/${identity.toLowerCase()}/${version}/indice.html`, site);
    const available = await fetch(legacy, {method: 'HEAD', redirect: 'error'})
      .then(response => response.ok).catch(() => false);
    const classicAvailable = Boolean(family.versions.find(row=>row.version===version)?.classic);
    const runtime = context(data, family, version, available, catalog, classicAvailable);
    const header = runtime.prepare(data.header);
    const body = runtime.prepare(data.body);
    if (!body.querySelector('.playbook-home .map-world') || !body.querySelector('#documentacao'))
      throw new Error('Estrutura de mapa ausente');
    window.livingStudioMapRuntime = runtime;
    // Mount directly (no iframe, no per-process document). Legacy targets stay
    // valid for card routing; only actual navigation to the classic needs HTML.
    $('#runtime-header').replaceWith(header);
    main.dataset.processRoot = runtime.virtualIndex.href;
    $('#runtime-view').replaceWith(body);
    const panelHeader = $('.playbook-panel-header');
    panelHeader.querySelector('.release-nav, .release-label')?.remove();
    panelHeader.append(picker);
    if ($('.studio-process-link')) $('.studio-process-link').href = runtime.dynamicIndex.href;
    document.title = data.title + ' · Living Studio';
    main.querySelector('.page-heading h1').textContent = data.title;
    if (version !== family.currentVersion) {
      const notice = document.createElement('span');
      notice.className = 'release-label';
      notice.textContent = 'Versão histórica';
      picker.append(notice);
    }
    message('');
    // The classic/exports aren't materialized for a data-only family. Keep all
    // map interactions available; explicit document links provide feedback.
    if (!available && !classicAvailable) {
      const documentation = document.createElement('p');
      documentation.className = 'phase-record-note';
      documentation.textContent = 'Documentação clássica e downloads ainda não publicados nesta prévia.';
      $('.playbook-directory').prepend(documentation);
      document.addEventListener('click', event => {
        const link = event.target.closest('a[data-document-navigation]');
        if (!link || !link.href.startsWith(runtime.processRoot.href)) return;
        // Map stations are opened in-place by the existing controller.
        if (link.matches('[data-station-open]')) return;
        event.preventDefault();
        const feedback = document.createElement('p');
        feedback.setAttribute('role', 'status');
        feedback.className = 'phase-record-note';
        feedback.textContent = 'Esta página clássica ainda não foi publicada.';
        if (!link.nextElementSibling?.matches('[data-runtime-document-feedback]')) {
          feedback.dataset.runtimeDocumentFeedback = '';
          link.after(feedback);
        }
      });
    }
    for (const name of ['process-reading.js', 'artifact-conditions.js', 'runtime-fragments.js',
      'process-map.js', 'playbook-search.js', 'playbook-library.js', 'map-mascots.js',
      'flow-live.js', 'playbook-terms.js', 'onboarding.js', 'process-onboarding.js']) await loadScript(name);
    $('#theme')?.addEventListener('click', () => window.SGTheme.open());
    document.documentElement.dataset.runtimeMapReady = 'true';
  } catch (error) {
    main.querySelector('.playbook-home')?.remove();
    main.prepend(picker, status);
    message('Mapa indisponível. ' + error.message + '. ');
    const retry = document.createElement('button');
    retry.type = 'button';
    retry.textContent = 'Tentar novamente';
    retry.addEventListener('click', () => location.reload());
    status.append(retry);
  }
}
initialize();
