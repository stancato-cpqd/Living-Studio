import {useState} from 'react';
import {controlLabels,type Draft,type TransitionInput,type TransitionKind} from './model';
export default function TransitionEditor({draft,initial,editing,onSave,onCancel,onDelete}:{draft:Draft;initial:TransitionInput;editing:boolean;onSave:(input:TransitionInput)=>void;onCancel:()=>void;onDelete?:()=>void}){
 const [source,setSource]=useState(initial.source);const [target,setTarget]=useState(initial.target);const [kind,setKind]=useState(initial.kind);const [condition,setCondition]=useState(initial.condition);
 const options=(direction:'source'|'target')=><>{draft.macros.map(m=><optgroup key={m.id} label={m.name}>{m.activities.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</optgroup>)}<optgroup label="Eventos e pontos de controle">{draft.controls.filter(c=>direction==='source'?c.kind!=='end':c.kind!=='start').map(c=><option key={c.id} value={c.id}>{controlLabels[c.kind]} · {c.name}</option>)}</optgroup></>;
 return <form className="transition-editor" onSubmit={e=>{e.preventDefault();onSave({source,target,kind,condition:kind==='conditional'?condition.trim():''});}}>
  <label>Origem<select required value={source} onChange={e=>setSource(e.target.value)}><option value="">Selecione um elemento</option>{options('source')}</select></label>
  <div className="transition-direction" aria-hidden="true">↓</div>
  <label>Destino<select required value={target} onChange={e=>setTarget(e.target.value)}><option value="">Selecione um elemento</option>{options('target')}</select></label>
  <label>Tipo de transição<select value={kind} onChange={e=>setKind(e.target.value as TransitionKind)}><option value="direct">Sem condição</option><option value="conditional">Condicional</option><option value="otherwise">Senão (alternativa)</option></select></label>
  {kind==='conditional'&&<label>Condição<textarea placeholder="Ex.: orçamento autorizado" required maxLength={300} rows={4} value={condition} onChange={e=>setCondition(e.target.value)}/></label>}
  {kind==='otherwise'&&<p className="hint">Alternativa quando as condições da mesma origem não se verificam. Esta minuta não executa regras automaticamente.</p>}
  <button className="primary save" disabled={!source||!target||source===target||(kind==='conditional'&&!condition.trim())}>{editing?'Aplicar transição':'Criar transição'}</button>
  <div className="editor-actions"><button type="button" onClick={onCancel}>Fechar</button>{editing&&<button className="danger" type="button" onClick={onDelete}>Remover conexão</button>}</div>
 </form>;
}
