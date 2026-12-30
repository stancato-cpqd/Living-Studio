import {useEffect,useRef,useState} from 'react';
import {canonicalMessage,canonicalTarget,hasErrors,type Diagnostic,type ValidationReport} from './validation';
type Result={status:string;version:string;checks:string[];warnings:string[];files:string[];canonical:Record<string,unknown>;zip:string;dynamicExplore?:{entry:string;processId:string;version:string;files:Record<string,string>};explore?:{entry:string;pages:number;files:Record<string,string>}};
export default function Materialization({report,mode,onClose,onNavigate,onGenerate}:{onGenerate:()=>void;report:ValidationReport;mode:'validate'|'generate';onClose:()=>void;onNavigate:(target:NonNullable<Diagnostic['target']>)=>void}){
 const model=report.model;const blocked=hasErrors(report)||!model;
 const now=new Date(),initialVersion=model?.base?.processVersion.split('.'),[version,setVersion]=useState(initialVersion?`${initialVersion[0]}.${initialVersion[1]}.${Number(initialVersion[2])+1}`:`${String(now.getFullYear()).slice(-2)}.${now.getMonth()+1}.1`),[busy,setBusy]=useState(false),[result,setResult]=useState<Result|null>(null),[error,setError]=useState('');
 const worker=useRef<Worker|null>(null);const dialog=useRef<HTMLDialogElement>(null);const [filter,setFilter]=useState<'all'|'error'|'warning'>('all');const [runtimeFailure,setRuntimeFailure]=useState(false);
 const [stage,setStage]=useState('');const [elapsed,setElapsed]=useState(0);const [cancelled,setCancelled]=useState(false);
 const deadline=useRef<ReturnType<typeof setTimeout>|null>(null);
 function stop(){
  worker.current?.terminate();worker.current=null;
  if(deadline.current!==null)clearTimeout(deadline.current);
  deadline.current=null;
 }
 useEffect(()=>{dialog.current?.showModal();if(mode==='validate'&&!blocked)run();return stop;},[]);
 useEffect(()=>{
  if(!busy)return;
  const started=Date.now();
  const timer=setInterval(()=>setElapsed(Math.floor((Date.now()-started)/1000)),1000);
  return ()=>clearInterval(timer);
 },[busy]);
 function run(){
  if(blocked)return;
  stop();setBusy(true);setError('');setRuntimeFailure(false);setResult(null);setCancelled(false);setElapsed(0);setStage('Preparando a minuta…');
  const fail=(message:string,runtime=true)=>{stop();setBusy(false);setError(message);setRuntimeFailure(runtime);};
  try{
   const w=new Worker(new URL('./materializer.worker.ts',import.meta.url),{type:'module'});
   worker.current=w;
   w.onmessage=({data})=>{
    if(worker.current!==w)return;
    if(data.progress){setStage(data.progress);return;}
    if(data.error){fail(data.error,data.stage!=='canonical');return;}
    if(data.result?.status!=='validated-candidate'){fail('O motor não retornou um relatório de candidato validado.');return;}
    stop();setBusy(false);setResult(data.result);
   };
   w.onerror=()=>{if(worker.current===w)fail('Não foi possível iniciar o motor Python.');};
   w.onmessageerror=()=>{if(worker.current===w)fail('Não foi possível receber o resultado do motor.');};
   deadline.current=setTimeout(()=>fail('O motor não concluiu em 5 minutos.'),300000);
   w.postMessage({model,version,base:new URL(import.meta.env.BASE_URL,document.baseURI).href});
  }catch(e){fail((e as Error).message);}
 }
 function cancel(){stop();setBusy(false);setCancelled(true);}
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
   sessionStorage.setItem('living-studio.create.return-draft',JSON.stringify(model?.draft));
   const entry=new URL(result.dynamicExplore.entry,preview);
   entry.search=new URLSearchParams({process:result.dynamicExplore.processId,version:result.dynamicExplore.version}).toString();
   location.href=entry.href;
  }catch(e){setError(String(e));}
 }
 const [downloadUrl,setDownloadUrl]=useState('');
 useEffect(()=>{
  setDownloadUrl('');
  if(!result)return;
  const bytes=Uint8Array.from(atob(result.zip),c=>c.charCodeAt(0));
  const url=URL.createObjectURL(new Blob([bytes],{type:'application/zip'}));
  setDownloadUrl(url);
  return ()=>URL.revokeObjectURL(url);
 },[result]);
 const localErrors=report.diagnostics.filter(d=>d.severity==='error').length;
 const localWarnings=report.diagnostics.filter(d=>d.severity==='warning').length;
 const canonicalLocation=error&&!runtimeFailure?canonicalTarget(model,canonicalMessage(error)):undefined;
 const issues=report.diagnostics.filter(d=>filter==='all'||d.severity===filter);
 return <dialog ref={dialog} className="material-dialog validation-dialog" aria-label={mode==='validate'?'Validar minuta':'Gerar JSONs oficiais'} onCancel={e=>{e.preventDefault();onClose();}}>
 <div className="panel-heading"><div><h2>{mode==='validate'?'Validação do processo':'Gerar e validar JSONs oficiais'}</h2><p>{model?.process.name??'Minuta em edição'} · Nenhuma publicação automática</p></div><button onClick={onClose}>Fechar</button></div>
 <div className="validation-content">
 <div className="validation-summary" aria-label="Resumo das verificações"><div className="validation-count error"><strong>{localErrors+(error&&!runtimeFailure?1:0)}</strong><span>Erros detectados</span></div><div className="validation-count warning"><strong>{localWarnings}</strong><span>Avisos editoriais</span></div><div className="validation-count"><strong>{report.checks.length+(result?.checks.length??0)}</strong><span>Verificações concluídas</span></div></div>
 <div className="validation-status" role="status" aria-live="polite"><strong>{blocked?'Corrija os erros antes de executar o motor canônico.':busy?'Executando motor canônico…':result?'Pacote candidato validado':error?'Validação não concluída':'Validação canônica pendente'}</strong><p>{blocked?'A minuta continua editável e pode ser salva localmente.':result?'O pacote corresponde à minuta e à versão proposta. Use os botões abaixo para baixar ou revisar no Explore.':busy?'Verificando contratos formais, materialização e leitura do processo.':'A validação completa usa o mesmo compilador que gera os JSONs.'}</p></div>
 {report.diagnostics.length>0&&<section aria-label="Diagnósticos da minuta"><div className="validation-filters"><h3>Diagnósticos</h3>{(['all','error','warning'] as const).map(f=><button key={f} className="small" aria-pressed={filter===f} onClick={()=>setFilter(f)}>{f==='all'?'Todos':f==='error'?'Erros':'Avisos'}</button>)}</div>
 <div className="validation-list">{issues.map((issue,i)=><article key={issue.code+'-'+i} className={'validation-issue '+issue.severity}><div><span className="validation-kind">{issue.severity==='error'?'Erro':'Aviso'} · {issue.group}</span><strong>{issue.message}</strong>{issue.context&&<p>{issue.context}</p>}</div>{issue.target&&<button className="small" onClick={()=>onNavigate(issue.target!)}>{issue.target.kind==='macroNode'?'Localizar no mapa':'Abrir elemento'}</button>}</article>)}{!issues.length&&<p>Nenhuma ocorrência neste filtro.</p>}</div></section>}
 <details className="validation-checks"><summary>Verificações da minuta ({report.checks.length})</summary><ul>{report.checks.map(c=><li key={c}>{c}</li>)}</ul></details>
 {mode==='validate'&&!blocked&&<button onClick={onGenerate}>Gerar pacote validado</button>}
 <section className="validation-canonical"><h3>Validação canônica e pacote</h3><label>Versão proposta<input value={version} onChange={e=>{setVersion(e.target.value);setResult(null);setError('');setRuntimeFailure(false);}} disabled={busy}/></label><button className="primary" onClick={run} disabled={busy||blocked}>{busy?'Executando motor canônico…':mode==='validate'?'Validar novamente':'Gerar e validar pacote'}</button>
 {busy&&<div className="material-progress" role="status" aria-live="polite"><strong>{stage}</strong><progress aria-label="Validação em andamento"/><small>{elapsed}s decorridos</small><button onClick={cancel}>Cancelar validação</button></div>}
 {cancelled&&<p role="status">Validação cancelada.</p>}
 {error&&<div className="material-error" role="alert"><strong>{runtimeFailure?'Motor indisponível ou prévia não concluída':'Geração bloqueada pelo motor canônico'}</strong><p>{canonicalMessage(error)}</p>{canonicalLocation&&<button className="small" onClick={()=>onNavigate(canonicalLocation)}>Abrir elemento indicado</button>}<details><summary>Detalhes técnicos</summary><pre>{error}</pre></details></div>}
 {result&&<div><h3>Pacote candidato validado</h3><p>{String(result.canonical.macroatividades)} macroatividades · {String(result.canonical.subatividades)} atividades · {String(result.canonical.artefatos)} artefatos · {String(result.canonical.papeis)} papéis</p><ul>{result.checks.map(x=><li key={x}>✓ {x}</li>)}</ul><h3>Limites e avisos do motor</h3><ul>{result.warnings.map(x=><li key={x}>{x}</li>)}</ul><details><summary>Arquivos gerados ({result.files.length})</summary><ul>{result.files.map(x=><li key={x}><code>{x}</code></li>)}</ul></details><div className="validation-actions material-download-actions">{result.dynamicExplore&&<button className="primary" onClick={()=>void openExplore()}>Abrir no Explore dinâmico</button>}{downloadUrl&&<a href={downloadUrl} download={'processo-'+result.version+'-minuta.zip'}>Baixar ZIP validado</a>}</div></div>}
 </section>
 </div></dialog>
}
