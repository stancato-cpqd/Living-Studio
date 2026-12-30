import {useState} from 'react';
import {ReactFlow,Background,Controls,MarkerType,type Node,type Edge} from '@xyflow/react';
import type {Draft,ExtendedRecord} from './model';
import type {Official,Row} from './official';
import type {ExtendedSelection} from './Extended';
import {records,saveExtended} from './extended';

const list=(v:unknown):string[]=>Array.isArray(v)?v.filter(x=>typeof x==='string'):[];
const rows=(v:unknown):Row[]=>Array.isArray(v)?v:[];
const kind=(r:ExtendedRecord)=>String(r.fields.kind);
export default function FlowManagementCanvas({p,d,selected,onSelect,onApply,onError}:{p:Official|null;d:Draft;selected:ExtendedSelection|null;onSelect:(s:ExtendedSelection)=>void;onApply:(d:Draft)=>boolean;onError:(error:string)=>void}){
 const entities=records(p,d,'flowEntities'), byId=new Map(entities.map(e=>[e.id,e]));
 const current=selected?.section==='flowEntities'?byId.get(selected.id):undefined;
 const open=(id:string)=>onSelect({section:'flowEntities',id});
 const name=(id:string)=>byId.get(id)?.name??id;
 const ofKind=(k:string)=>entities.filter(e=>kind(e)===k);
 const boards=ofKind('board'), levels=ofKind('level');
 const relations=records(p,d,'flowRelations').filter(r=>!current||r.fields.sourceId===current.id||r.fields.targetId===current.id||boards.some(b=>b.fields.levelId===current.id&&(r.fields.sourceId===b.id||r.fields.targetId===b.id)));
 const write=(r:ExtendedRecord,fields:ExtendedRecord['fields'])=>{try{return onApply(saveExtended(p,d,{...r,fields}));}catch(e){onError((e as Error).message);return false;}};
 const card=(r:ExtendedRecord)=> <button className="flow-config-card" key={r.id} onClick={()=>open(r.id)}><strong>{r.name}</strong><small>{r.id}</small></button>;
 const board=(r:ExtendedRecord)=>{
  const ids=list(r.fields.columnIds);
  return <><div className="flow-config-heading"><h3>{r.name}</h3><p>{name(String(r.fields.levelId))} · {name(String(r.fields.profileId))}</p><div className="flow-chips">{list(r.fields.itemIds).map(id=><button key={id} onClick={()=>open(id)}>{name(id)}</button>)}</div></div><p className="hint">Colunas na ordem configurada. Selecione uma coluna ou workflow para editar os mapeamentos; as setas alteram a ordem.</p><div className="jira-board-config" aria-label="Colunas do board">{ids.map((id,i)=>{
   const c=byId.get(id);if(!c)return null;
   const move=(step:number)=>{const next=[...ids];[next[i],next[i+step]]=[next[i+step],next[i]];write(r,{...r.fields,columnIds:next});};
   return <article className="jira-column-config" key={id}><div className="jira-column-head"><button className="flow-config-card" onClick={()=>open(id)}><strong>{c.name}</strong></button><div className="column-order"><button disabled={i===0} aria-label={'Mover '+c.name+' para esquerda'} onClick={()=>move(-1)}>←</button><button disabled={i===ids.length-1} aria-label={'Mover '+c.name+' para direita'} onClick={()=>move(1)}>→</button></div></div>{rows(c.fields.statusMappings).map((m,j)=>{const wf=byId.get(m.workflowId);return <div className="jira-mapping" key={j}><button onClick={()=>open(m.workflowId)}>{name(m.workflowId)}</button>{list(m.stateIds).map(s=><span key={s}>{rows(wf?.fields.states).find(st=>st.id===s)?.title??s}</span>)}</div>})}{!rows(c.fields.statusMappings).length&&<p className="hint">Sem estados mapeados</p>}</article>
  })}</div>{!ids.length&&<p>Nenhuma coluna configurada.</p>}</>;
 };
 if(current&&kind(current)==='workflow')return <WorkflowCanvas key={current.id} record={current} onWrite={fields=>write(current,fields)} onItem={open} name={name}/>;
 return <div className="context-canvas flow-config" aria-label="Configuração visual da gestão de fluxo">
 {current&&kind(current)==='board'?board(current):current&&kind(current)==='column'?<><h3>{current.name}</h3><p>Boards que utilizam esta coluna</p><div className="flow-config-grid">{boards.filter(b=>list(b.fields.columnIds).includes(current.id)).map(card)}</div><h4>Mapeamentos de estados</h4>{rows(current.fields.statusMappings).map((m,i)=><div className="jira-mapping" key={i}><button onClick={()=>open(m.workflowId)}>{name(m.workflowId)}</button>{list(m.stateIds).map(id=><span key={id}>{rows(byId.get(m.workflowId)?.fields.states).find(s=>s.id===id)?.title??id}</span>)}</div>)}</>:current&&kind(current)==='item'?<><h3>{current.name}</h3><p>{String(current.fields.description??'')}</p><h4>Workflows associados</h4><div className="flow-config-grid">{ofKind('workflow').filter(w=>list(w.fields.itemIds).includes(current.id)).map(card)}</div><h4>Boards associados</h4><div className="flow-config-grid">{boards.filter(b=>list(b.fields.itemIds).includes(current.id)||list(b.fields.relatedItemIds).includes(current.id)).map(card)}</div></>:<>
 <h3>{current?.name??'Flight Levels e boards'}</h3>{current?.fields.description&&<p>{String(current.fields.description)}</p>}
 {(current&&kind(current)==='level'?[current]:levels).map(level=><section className="flight-level-config" key={level.id}><button className="flow-config-card" onClick={()=>open(level.id)}><strong>{level.name}</strong><small>{level.id}</small></button><div className="flow-config-grid">{boards.filter(b=>b.fields.levelId===level.id&&(!current||kind(current)!=='profile'||b.fields.profileId===current.id)).map(card)}</div></section>)}
 {relations.length>0&&<><h4>Relações configuradas</h4><div className="flow-relations">{relations.map(r=><div key={r.id}><button onClick={()=>open(String(r.fields.sourceId))}>{name(String(r.fields.sourceId))}</button><span>→ {String(r.fields.label??r.name)}</span><button onClick={()=>open(String(r.fields.targetId))}>{name(String(r.fields.targetId))}</button></div>)}</div></>}
 <h4>Workflows</h4><div className="flow-config-grid">{ofKind('workflow').map(card)}</div>
 {!entities.length&&<p>Cadastre entidades de Gestão de fluxo na estrutura.</p>}
 </>}
 </div>;
}
function WorkflowCanvas({record,onWrite,onItem,name}:{record:ExtendedRecord;onWrite:(fields:ExtendedRecord['fields'])=>boolean;onItem:(id:string)=>void;name:(id:string)=>string}){
 const states=rows(record.fields.states), transitions=rows(record.fields.transitions);
 const [from,setFrom]=useState(''),[to,setTo]=useState(''),[edge,setEdge]=useState<number|null>(null);
 const ids=[...states.map(s=>String(s.id)),...(transitions.some(t=>t.from==='*')?['*']:[])];
 const nodes:Node[]=ids.map((id,i)=>({id,position:{x:(i%4)*210,y:Math.floor(i/4)*140},data:{label:id==='*'?'Qualquer estado':states.find(s=>s.id===id)?.title??id},draggable:false,connectable:false,style:{width:175}}));
 const edges:Edge[]=transitions.map((t,i)=>({id:String(i),source:t.from,target:t.to,markerEnd:{type:MarkerType.ArrowClosed},type:'smoothstep',selected:edge===i,style:{strokeWidth:edge===i?3:1.5}}));
 function add(){if(!from||!to||transitions.some(t=>t.from===from&&t.to===to))return;if(onWrite({...record.fields,transitions:[...transitions,{from,to}]})){setFrom('');setTo('');}}
 function remove(){if(edge===null)return;if(onWrite({...record.fields,transitions:transitions.filter((_,i)=>i!==edge)}))setEdge(null);}
 return <div className="workflow-config"><div className="flow-config-heading"><h3>{record.name}</h3><div className="flow-chips">{list(record.fields.itemIds).map(id=><button key={id} onClick={()=>onItem(id)}>{name(id)}</button>)}</div></div><div className="workflow-controls"><label>Origem<select value={from} onChange={e=>setFrom(e.target.value)}><option value="">Selecione</option><option value="*">Qualquer estado</option>{states.map(s=><option key={s.id} value={s.id}>{s.title}</option>)}</select></label><label>Destino<select value={to} onChange={e=>setTo(e.target.value)}><option value="">Selecione</option>{states.map(s=><option key={s.id} value={s.id}>{s.title}</option>)}</select></label><button disabled={!from||!to||transitions.some(t=>t.from===from&&t.to===to)} onClick={add}>Adicionar transição</button><button disabled={edge===null} onClick={remove}>Excluir transição selecionada</button></div><div className="workflow-graph" aria-label="Diagrama de estados e transições"><ReactFlow nodes={nodes} edges={edges} fitView nodesDraggable={false} nodesConnectable={false} onEdgeClick={(_,e)=>setEdge(Number(e.id))} onPaneClick={()=>setEdge(null)} deleteKeyCode={null}><Background/><Controls showInteractive={false}/></ReactFlow></div><details className="workflow-edges"><summary>Transições ({transitions.length})</summary>{transitions.map((t,i)=><button key={i} aria-pressed={edge===i} onClick={()=>setEdge(i)}>{t.from==='*'?'Qualquer estado':states.find(s=>s.id===t.from)?.title??t.from} → {states.find(s=>s.id===t.to)?.title??t.to}</button>)}</details></div>;
}
