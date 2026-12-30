import {useEffect,useRef,useState} from 'react';
import {authoringModel} from './extended';
import type {DeletePlan} from './deletion';
import type {Official} from './official';
import type {Draft} from './model';
export default function DeleteDialog({plan,p,onClose,onApply}:{plan:DeletePlan;p:Official|null;onClose:()=>void;onApply:(d:Draft)=>void}){
 const [busy,setBusy]=useState(false),[error,setError]=useState('');const worker=useRef<Worker|null>(null);
 useEffect(()=>()=>worker.current?.terminate(),[]);
 function execute(){
  if(!plan.next||busy)return;
  if(!plan.official){onApply(plan.next);return;}
  try{
   setBusy(true);setError('');
   const next=plan.next,model=authoringModel(p,next);
   const w=new Worker(new URL('./materializer.worker.ts',import.meta.url),{type:'module'});worker.current=w;
   w.onmessage=({data})=>{w.terminate();worker.current=null;setBusy(false);if(data.error)setError(data.error);else if(data.result?.status==='validated-candidate')onApply(next);else setError('Validação canônica não concluída.');};
   w.onerror=()=>{w.terminate();worker.current=null;setBusy(false);setError('Motor de validação indisponível. Nenhuma exclusão foi aplicada.');};
   w.postMessage({model,version:'99.12.999999',base:new URL(import.meta.env.BASE_URL,document.baseURI).href,preflight:true});
  }catch(e){setBusy(false);setError((e as Error).message);}
 }
 return <div className="material-overlay"><section className="material-dialog" role="dialog" aria-modal="true" aria-label="Análise de exclusão"><div className="panel-heading"><h2>Excluir {plan.name}?</h2><button onClick={onClose}>Cancelar</button></div><p>A alteração fica somente na minuta. Versões publicadas e jornadas históricas permanecem intactas.</p>{plan.owned.length>0&&<><h3>Itens próprios incluídos na exclusão</h3><ul>{plan.owned.map((s,i)=><li key={i}>{s}</li>)}</ul></>}{plan.blockers.length>0?<><h3>Dependências que precisam ser resolvidas ({plan.blockers.length})</h3><p>Remova ou substitua as referências no editor antes de tentar novamente.</p><ul>{plan.blockers.map((s,i)=><li key={i}>{s}</li>)}</ul></>:<><p>{plan.official?'O motor canônico verificará também as fontes integrais e a renderização do candidato antes de aplicar a exclusão.':'Não foram encontradas dependências impeditivas na minuta.'}</p><button className="danger" disabled={busy||!plan.next} onClick={execute}>{busy?'Validando exclusão…':'Validar e excluir da minuta'}</button></>}{error&&<div className="material-error" role="alert"><strong>Exclusão não aplicada</strong><pre>{error}</pre></div>}</section></div>;
}
