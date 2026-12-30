import {loadCatalog, loadClassic, loadClassicPage, loadClassicSnapshot, loadIllustratedSearch} from './runtime-process.mjs';
import {classicContext, classicURL, dynamicLink} from './runtime-classic-links.mjs';
const site = new URL('./', import.meta.url);
const params = new URLSearchParams(location.search);
const picker = document.querySelector('#runtime-process');
const loading = document.querySelector('#runtime-loading');
const status = document.querySelector('#runtime-status');
const allowedStyles = new Set(['tokens.css','themes.css','preview.css','studio_navigation.css','reader.css',
  'artifact-conditions.css','classic.css','flow-management.css','raci.css','changelog.css','playbook-library.css']);
const allowedScripts = new Set(['process-reading.js','artifact-conditions.js','classic.js','search.js','changelog.js',
  'journey-process-links.js','journey-artifact-trace.js']);
const load = (name, style) => new Promise((resolve,reject) => {
  if (!(style ? allowedStyles : allowedScripts).has(name)) return reject(new Error('Controlador incompatível'));
  const url = new URL('processes/static/' + name, site).href;
  if (style && [...document.querySelectorAll('link[rel=stylesheet]')].some(link=>link.href===url)) return resolve();
  const node = document.createElement(style ? 'link' : 'script');
  if (style) { node.rel='stylesheet'; node.href=url; } else node.src=url;
  node.onload=resolve; node.onerror=()=>reject(new Error('Recurso indisponível: '+name));
  document.head.append(node);
});
async function initialize() {
  try {
    const catalog = await loadCatalog();
    const families = catalog.processes.filter(f=>f.versions.some(v=>v.classic));
    picker.replaceChildren(new Option('Selecionar processo',''), ...families.map(f=>new Option(f.name,f.processId)));
    picker.disabled=false;
    picker.onchange=()=>{ if(picker.value) location.assign(classicURL(picker.value)); };
    const id=params.get('process') ?? (families.length===1 ? families[0].processId : null);
    if (!id) {status.textContent='Selecione um processo.';return;}
    const family=families.find(f=>f.processId===id);
    if (!family) throw new Error('Processo não publicado');
    picker.value=id;
    let version=params.get('version') ?? family.currentVersion;
    if (params.get('page')==='historico.html') version=family.currentVersion;
    const data=await loadClassic(catalog,id,version);
    const route=params.get('page') || data.index;
    const page=await loadClassicPage(data,route);
    const context=classicContext(catalog,data,route);
    const fragment=context.prepare(page.body);
    const main=fragment.querySelector('main[data-process-root]');
    if (!main) throw new Error('Documento ausente');
    main.dataset.processRoot=new URL('index.html',context.root).href;
    const canonical=classicURL(id,version,route,location.search,location.hash);
    history.replaceState(null,'',canonical);
    const searchURL=classicURL(id,version,'busca.html');
    window.livingStudioClassicRuntime={
      identity:id,version,route,searchURL:searchURL.href,searchKey:id+'/'+version,
      link:value=>context.resolve(value), snapshot:v=>loadClassicSnapshot(catalog,id,v),
      inEdition: value => {const u=new URL(value);return u.pathname===canonical.pathname && u.searchParams.get('process')===id && u.searchParams.get('version')===version;},
      search:async()=> (await loadIllustratedSearch(data)).map(row=>({...row,href:dynamicLink(catalog,new URL(row.href,new URL('busca.html',context.root)))})),
    };
    await Promise.all(page.styles.map(name=>load(name,true)));
    document.body.className=page.classic?'classic-reader':'';
    document.body.replaceChildren(fragment);
    document.title=main.querySelector('h1').textContent+' · Living Studio';
    // Preserve native GET form navigation, adding the runtime route identity.
    for(const form of document.querySelectorAll('form.search-form')){
      form.action=new URL('explore-classic.html',site).href;
      for(const [name,value] of [['process',id],['version',version],['page','busca.html']]){
        const input=document.createElement('input');input.type='hidden';input.name=name;input.value=value;form.append(input);
      }
    }
    const theme=document.querySelector('#theme');
    if(theme){theme.hidden=false;theme.addEventListener('click',()=>window.SGTheme.open());}
    for(const name of page.scripts) await load(name,false);
    document.documentElement.dataset.runtimeClassicReady='true';
    if(location.hash){
      const destination=document.getElementById(decodeURIComponent(location.hash.slice(1)));
      destination?.scrollIntoView();
    }
  } catch(error) {
    document.body.replaceChildren(loading);
    status.textContent='Documento indisponível. '+error.message+' ';
    const retry=document.createElement('button');retry.textContent='Tentar novamente';retry.onclick=()=>location.reload();status.append(retry);
  }
}
initialize();
