import {useEffect,useRef,useState} from 'react';
type Result={status:string;version:string;checks:string[];warnings:string[];files:string[];canonical:Record<string,unknown>;zip:string;dynamicExplore?:{entry:string;processId:string;version:string;files:Record<string,string>};explore?:{entry:string;pages:number;files:Record<string,string>}};
export default function Materialization({prepare,baseVersion,onClose}:{prepare:()=>unknown;baseVersion?:string;onClose:()=>void}){
 const now=new Date(),initialVersion=baseVersion?.split('.'),[version,setVersion]=useState(initialVersion?.length===3&&initialVersion.every(v=>/^\d+$/.test(v))?`${initialVersion[0]}.${initialVersion[1]}.${Number(initialVersion[2])+1}`:`${String(now.getFullYear()).slice(-2)}.${now.getMonth()+1}.1`),[busy,setBusy]=useState(false),[result,setResult]=useState<Result|null>(null),[error,setError]=useState(''),[stage,setStage]=useState(''),[elapsed,setElapsed]=useState(0),[downloadUrl,setDownloadUrl]=useState('');
 const worker=useRef<Worker|null>(null),dialog=useRef<HTMLDialogElement>(null),pending=useRef<ReturnType<typeof setTimeout>|null>(null),deadline=useRef<ReturnType<typeof setTimeout>|null>(null),modelRef=useRef<unknown>(null);
 function stop(){worker.current?.terminate();worker.current=null;if(pending.current!==null)clearTimeout(pending.current);pending.current=null;if(deadline.current!==null)clearTimeout(deadline.current);deadline.current=null;}
 useEffect(()=>{dialog.current?.showModal();return stop;},[]);
 useEffect(()=>{if(!busy)return;const start=Date.now();const timer=setInterval(()=>setElapsed(Math.floor((Date.now()-start)/1000)),1000);return ()=>clearInterval(timer);},[busy]);
 useEffect(()=>{if(!result)return;const bytes=Uint8Array.from(atob(result.zip),c=>c.charCodeAt(0));const url=URL.createObjectURL(new Blob([bytes],{type:'application/zip'}));setDownloadUrl(url);return ()=>URL.revokeObjectURL(url);},[result]);
 function run(){
  stop();setBusy(true);setError('');setResult(null);setDownloadUrl('');setElapsed(0);setStage('Preparando a minuta…');
  // Let the status render before the synchronous authoring projection.
  pending.current=setTimeout(()=>{
   pending.current=null;
   try{
    const model=prepare();modelRef.current=model;
    const w=new Worker(new URL('./materializer.worker.ts',import.meta.url),{type:'module'});worker.current=w;
    const fail=(message:string)=>{if(worker.current!==w)return;stop();setBusy(false);setError(message);};
    w.onmessage=({data})=>{if(worker.current!==w)return;if(data.progress){setStage(data.progress);return;}if(data.error){fail(data.error);return;}if(data.result?.status!=='validated-candidate'){fail('O motor não retornou um pacote validado.');return;}stop();setBusy(false);setResult(data.result);};
    w.onerror=()=>fail('Não foi possível iniciar o motor Python. Recarregue a página ou tente novamente.');
    w.onmessageerror=()=>fail('Não foi possível receber o resultado do motor. Tente novamente.');
    deadline.current=setTimeout(()=>fail('O motor não concluiu em 5 minutos. Tente novamente em uma conexão estável ou no desktop.'),300000);
    w.postMessage({model,version,base:new URL(import.meta.env.BASE_URL,document.baseURI).href});
   }catch(e){stop();setBusy(false);setError((e as Error).message);}
  },60);
 }
 function cancel(){stop();setBusy(false);setStage('');setNoticeForCancel();}
 function setNoticeForCancel(){setError('Validação cancelada. Nenhum pacote foi gerado.');}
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
   sessionStorage.setItem('living-studio.create.return-draft',JSON.stringify((modelRef.current as {draft:unknown}).draft));
   const entry=new URL(result.dynamicExplore.entry,preview);
   entry.search=new URLSearchParams({process:result.dynamicExplore.processId,version:result.dynamicExplore.version}).toString();
   location.href=entry.href;
  }catch(e){setError(String(e));}
 }
 return <dialog ref={dialog} className="review-dialog material-dialog" aria-labelledby="material-title" onCancel={e=>{e.preventDefault();onClose();}}>
 <div className="panel-heading"><h2 id="material-title">Gerar e validar JSONs oficiais</h2><button onClick={onClose}>Fechar</button></div>
 <p>Gere uma versão candidata, validada pelo motor Python do Living Studio. Nada é publicado.</p>
 <label>Versão proposta<input value={version} onChange={e=>{setVersion(e.target.value);setResult(null);setDownloadUrl('');setError('');}} disabled={busy}/></label>
 <button className="primary" onClick={run} disabled={busy}>{busy?'Executando motor canônico…':'Gerar e validar pacote'}</button>
 {busy&&<div className="material-progress" role="status" aria-live="polite"><strong>{stage}</strong><progress aria-label="Validação em andamento"/><small>{elapsed}s decorridos. A primeira execução pode levar alguns minutos, especialmente no celular.</small><button onClick={cancel}>Cancelar validação</button></div>}
 {error&&<div className="material-error" role="alert"><strong>Geração não concluída</strong><pre>{error}</pre></div>}
 {result&&<><div role="status"><h3>Pacote candidato validado</h3><p>{String(result.canonical.macroatividades)} macroatividades · {String(result.canonical.subatividades)} atividades · {String(result.canonical.artefatos)} artefatos · {String(result.canonical.papeis)} papéis</p><ul>{result.checks.map(x=><li key={x}>✓ {x}</li>)}</ul><h3>Limites e avisos</h3><ul>{result.warnings.map(x=><li key={x}>{x}</li>)}</ul><details><summary>Arquivos gerados ({result.files.length})</summary><ul>{result.files.map(x=><li key={x}><code>{x}</code></li>)}</ul></details></div><div className="material-download-actions">{downloadUrl&&<a href={downloadUrl} download={'processo-'+result.version+'-minuta.zip'}>Baixar ZIP validado</a>}{result.dynamicExplore&&<button onClick={()=>void openExplore()}>Abrir no Explore dinâmico</button>}</div></>}
 </dialog>;
}
