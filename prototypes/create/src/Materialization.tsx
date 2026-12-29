import {useEffect,useRef,useState} from 'react';
type Result={status:string;version:string;checks:string[];warnings:string[];files:string[];canonical:Record<string,unknown>;zip:string;dynamicExplore?:{entry:string;processId:string;version:string;files:Record<string,string>};explore?:{entry:string;pages:number;files:Record<string,string>}};
export default function Materialization({model,onClose}:{model:unknown;onClose:()=>void}){
 const now=new Date(),initialVersion=(model as {base?:{processVersion:string}}).base?.processVersion.split('.'),[version,setVersion]=useState(initialVersion?`${initialVersion[0]}.${initialVersion[1]}.${Number(initialVersion[2])+1}`:`${String(now.getFullYear()).slice(-2)}.${now.getMonth()+1}.1`),[busy,setBusy]=useState(false),[result,setResult]=useState<Result|null>(null),[error,setError]=useState('');
 const worker=useRef<Worker|null>(null);
 useEffect(()=>()=>worker.current?.terminate(),[]);
 function run(){worker.current?.terminate();setBusy(true);setError('');setResult(null);const w=new Worker(new URL('./materializer.worker.ts',import.meta.url),{type:'module'});worker.current=w;
 w.onmessage=({data})=>{setBusy(false);if(data.error)setError(data.error);else setResult(data.result);w.terminate();};w.onerror=()=>{setBusy(false);setError('Não foi possível iniciar o motor Python.');w.terminate();};
 w.postMessage({model,version,base:new URL(import.meta.env.BASE_URL,document.baseURI).href});}
 async function openExplore(){
  if(!result?.dynamicExplore)return;
  try{
   if(!('serviceWorker' in navigator)||!('caches' in window))throw Error('Navegador sem suporte à prévia local; o Explore completo está no ZIP.');
   const root=new URL('candidate-explore/',new URL(import.meta.env.BASE_URL,document.baseURI));
   const preview=new URL('preview/'+crypto.randomUUID()+'/',root);
   const cache=await caches.open('living-studio-explore-candidates-v2');
   const mime=(path:string)=>path.endsWith('.html')?'text/html; charset=utf-8':path.endsWith('.json')?'application/json':path.endsWith('.svg')?'image/svg+xml':path.endsWith('.md')?'text/plain; charset=utf-8':path.endsWith('.webp')?'image/webp':path.endsWith('.png')?'image/png':path.endsWith('.jpg')||path.endsWith('.jpeg')?'image/jpeg':path.endsWith('.bpmn')?'application/xml':'application/octet-stream';
   const entries=Object.entries(result.dynamicExplore.files);
   for(let i=0;i<entries.length;i+=16)await Promise.all(entries.slice(i,i+16).map(async ([path,data])=>{const bytes=Uint8Array.from(atob(data),c=>c.charCodeAt(0));await cache.put(new URL(path,preview).href,new Response(bytes,{headers:{'Content-Type':mime(path)}}));}));
   const reg=await navigator.serviceWorker.register(new URL('sw.js',root).href,{scope:root.href});
   if(reg.active?.state!=='activated')await new Promise<void>((resolve,reject)=>{const w=reg.installing??reg.waiting??reg.active;if(!w){reject(Error('Prévia não registrada'));return;}const state=()=>{if(w.state==='activated')resolve();if(w.state==='redundant')reject(Error('Prévia não registrada'));};w.addEventListener('statechange',state);state();});
   // Preserve the current draft when returning from the candidate reader.
   sessionStorage.setItem('living-studio.create.return-draft',JSON.stringify((model as {draft:unknown}).draft));
   const entry=new URL(result.dynamicExplore.entry,preview);
   entry.search=new URLSearchParams({process:result.dynamicExplore.processId,version:result.dynamicExplore.version}).toString();
   location.href=entry.href;
  }catch(e){setError(String(e));}
 }
 function download(){if(!result)return;const bytes=Uint8Array.from(atob(result.zip),c=>c.charCodeAt(0));const url=URL.createObjectURL(new Blob([bytes],{type:'application/zip'}));const a=document.createElement('a');a.href=url;a.download='processo-'+result.version+'-minuta.zip';a.click();setTimeout(()=>URL.revokeObjectURL(url),500);}
 return <div className="material-overlay"><section className="material-dialog" role="dialog" aria-modal="true" aria-label="Gerar JSONs oficiais"><div className="panel-heading"><h2>Gerar e validar JSONs oficiais</h2><button onClick={onClose}>Fechar</button></div><p>Gere uma versão candidata, validada pelo motor Python do Living Studio. Nada é publicado.</p><label>Versão proposta<input value={version} onChange={e=>{setVersion(e.target.value);setResult(null)}} disabled={busy}/></label><button className="primary" onClick={run} disabled={busy}>{busy?'Executando motor canônico…':'Gerar e validar pacote'}</button>{error&&<div className="material-error" role="alert"><strong>Geração bloqueada</strong><pre>{error}</pre></div>}{result&&<div role="status"><h3>Pacote candidato validado</h3><p>{String(result.canonical.macroatividades)} macroatividades · {String(result.canonical.subatividades)} atividades · {String(result.canonical.artefatos)} artefatos · {String(result.canonical.papeis)} papéis</p><ul>{result.checks.map(x=><li key={x}>✓ {x}</li>)}</ul><h3>Limites e avisos</h3><ul>{result.warnings.map(x=><li key={x}>{x}</li>)}</ul><details><summary>Arquivos gerados ({result.files.length})</summary><ul>{result.files.map(x=><li key={x}><code>{x}</code></li>)}</ul></details>{result.dynamicExplore&&<button className="primary" onClick={()=>void openExplore()}>Abrir no Explore dinâmico</button>}<button onClick={download}>Baixar ZIP validado</button></div>}</section></div>
}
