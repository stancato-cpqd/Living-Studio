import {loadClassic, loadClassicPage} from './runtime-process.mjs';
const site = new URL('./', import.meta.url);
const dataRoot = new URL('process-data/', site);
const staticRoot = new URL('processes/static/', site);
export const classicURL = (id, version, page, query = '', fragment = '') => {
  const url = new URL('explore-classic.html', site);
  url.search = new URLSearchParams({process:id, ...(version ? {version} : {}), ...(page ? {page} : {})});
  for (const [key, value] of new URLSearchParams(query))
    if (!['process', 'version', 'page'].includes(key)) url.searchParams.set(key, value);
  url.hash = fragment;
  return url;
};
export function locate(catalog, destination) {
  for (const family of catalog.processes) {
    const root = new URL('processes/' + family.processId.toLowerCase() + '/', site);
    if (destination.origin !== root.origin || !destination.pathname.startsWith(root.pathname)) continue;
    const [version, ...pieces] = destination.pathname.slice(root.pathname.length).split('/');
    const revision = family.versions.find(v => v.version === version);
    if (revision) return {family, revision, page: pieces.join('/')};
  }
  return null;
}
export function dynamicLink(catalog, destination) {
  const hit = locate(catalog, destination);
  if (!hit) return destination.href;
  const {family, revision, page} = hit;
  const id = family.processId;
  if ((page === 'index.html' || page === 'mapa.html') && revision.illustratedMap ||
      page === 'mapa-3d.html' && revision.relationshipMap) {
    const url = new URL(page === 'mapa-3d.html' ? 'explore-3d.html' : 'explore-2d.html', site);
    url.search = new URLSearchParams({process:id, version:revision.version});
    url.hash = destination.hash;
    return url.href;
  }
  if (revision.classic && page.endsWith('.html'))
    return classicURL(id, page === 'historico.html' ? family.currentVersion : revision.version,
      page, destination.search, destination.hash).href;
  return destination.href;
}

export function classicContext(catalog, data, route, {virtualLinks = false} = {}) {
  const root = new URL(`processes/${data.processId.toLowerCase()}/${data.processVersion}/`, site);
  const virtual = new URL(route, root);
  function resolve(value, asset = false) {
    if (!asset && value.startsWith('#')) return value;
    const url = new URL(value, virtual);
    if (url.username || url.password || !['http:', 'https:', 'mailto:'].includes(url.protocol))
      throw new Error('URL incompatível');
    if (url.origin !== site.origin || !url.pathname.startsWith(site.pathname)) {
      if (asset) throw new Error('Recurso externo incompatível');
      return url.href;
    }
    if (url.pathname.startsWith(root.pathname)) {
      const relative = decodeURIComponent(url.pathname.slice(root.pathname.length));
      if (Object.hasOwn(data.assets, relative)) return new URL(data.assets[relative], dataRoot).href;
    }
    if (asset && !url.pathname.startsWith(staticRoot.pathname)) throw new Error('Recurso não publicado');
    return virtualLinks || asset ? url.href : dynamicLink(catalog, url);
  }
  function prepare(markup) {
    const template = document.createElement('template');
    template.innerHTML = markup;
    function visit(rootNode) {
      for (const node of rootNode.querySelectorAll('*')) {
        if (node.matches('script') && node.getAttribute('type') === 'application/json' && node.hasAttribute('data-cl-meta')) {
          const rows = JSON.parse(node.textContent);
          node.textContent = JSON.stringify(rows.map(row => ({...row, url:resolve(row.url)})));
          continue;
        }
        if (node.matches('script, iframe, object, embed, base, meta, link, style, foreignObject'))
          throw new Error('Elemento clássico incompatível: ' + node.localName);
        for (const {name, value} of [...node.attributes]) {
          if (/^on/i.test(name) || ['srcdoc','srcset','formaction'].includes(name)) throw new Error('Atributo incompatível');
          if (name === 'src') node.setAttribute(name, resolve(value, true));
          if (name === 'href' || name === 'action') {
            if (node.hasAttribute('download') && !node.getAttribute('download'))
              node.setAttribute('download', decodeURIComponent(new URL(value, virtual).pathname.split('/').pop()));
            const resolved = resolve(value);
            node.setAttribute(name, virtualLinks && name === "href" && node.hasAttribute("data-document-navigation") && !resolved.startsWith("#")
              ? dynamicLink(catalog, new URL(resolved, virtual)) : resolved);
          }
          if (['data-release-target','data-release-index','data-release-family'].includes(name))
            node.setAttribute(name, resolve(value));
          if (name === 'data-release-fragments')
            node.setAttribute(name, JSON.stringify(Object.fromEntries(Object.entries(JSON.parse(value)).map(([k,v])=>[k,resolve(v)]))));
          if (name === 'style' && value.includes('url('))
            node.setAttribute(name, value.replace(/url\(([^)]+)\)/g, (_, path) =>
              'url("' + resolve(path.replace(/^['"]|['"]$/g, ''), true) + '")'));
          if (name === 'xlink:href' && !value.startsWith('#')) throw new Error('Referência SVG incompatível');
        }
        if (node.matches('template')) visit(node.content);
      }
    }
    visit(template.content);
    return template.content;
  }
  return {root, virtual, resolve, prepare};
}
export async function classicContent(catalog, url) {
  const hit = locate(catalog, url);
  if (!hit?.revision.classic) throw new Error('Documento indisponível');
  const version = hit.page === 'historico.html' ? hit.family.currentVersion : hit.revision.version;
  const data = await loadClassic(catalog, hit.family.processId, version);
  const page = await loadClassicPage(data, hit.page);
  const content = classicContext(catalog, data, hit.page, {virtualLinks:true}).prepare(page.body).querySelector('main');
  if (!content) throw new Error('Conteúdo ausente');
  return content;
}
