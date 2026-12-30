// The macro graph and detailed draft share a canvas/transition editor, not a storage contract.
import {records,saveExtended} from './extended.ts';
import {officialBpmn,type Official,type Row} from './official.ts';
import {validateTransition,setPositions,type Draft,type Json,type TransitionInput,type Position,type ControlKind} from './model.ts';
export const macroGraph=(p:Official|null,d:Draft)=>records(p,d,'macroBpmn')[0];
export const macroFlow=(p:Official|null,d:Draft)=>officialBpmn(p,d,macroGraph(p,d).fields);
const rows=(v:Json)=>v as Row[];
export function editMacro(p:Official|null,d:Draft,edit:(fields:Record<string,Json>)=>Record<string,Json>):Draft{
 const record=macroGraph(p,d);
 return saveExtended(p,d,{...record,fields:edit(structuredClone(record.fields))});
}
export function saveMacroTransition(p:Official|null,d:Draft,input:TransitionInput,editingId?:string):[Draft,string]{
 const projected=macroFlow(p,d);
 validateTransition(projected,input,editingId);
 const index=editingId===undefined?-1:projected.transitions.findIndex(t=>t.id===editingId);
 if(editingId!==undefined&&index<0)throw Error('Transição não encontrada.');
 const next=editMacro(p,d,f=>{
  const flows=rows(f.flows);const edge:Row={...flows[index],source:input.source,target:input.target};
  if(input.kind==='direct')delete edge.condition;
  else edge.condition=input.kind==='otherwise'?'Senão':input.condition;
  if(index<0)flows.push(edge);else flows[index]=edge;
  return {...f,flows};
 });
 return [next,'bpmn-'+(index<0?projected.transitions.length:index)];
}
export function deleteMacroTransition(p:Official|null,d:Draft,id:string):Draft{
 const index=macroFlow(p,d).transitions.findIndex(t=>t.id===id);
 if(index<0)throw Error('Transição não encontrada.');
 return editMacro(p,d,f=>({...f,flows:rows(f.flows).filter((_,i)=>i!==index)}));
}
export function moveMacroNodes(p:Official|null,d:Draft,positions:Position[]):Draft{
 return editMacro(p,d,f=>({...f,nodes:rows(f.nodes).map(n=>{
  const pos=positions.find(x=>x.id===n.id);
  return pos?{...n,column:Math.max(0,Math.min(100,Math.round(pos.x/280*2)/2)),row:Math.max(0,Math.min(100,Math.round(pos.y/145*2)/2))}:n;
 })}));
}
const types:Record<ControlKind,{kind:string;direction?:string}>={start:{kind:'startEvent'},end:{kind:'endEvent'},decision:{kind:'exclusiveGateway'},'parallel-split':{kind:'parallelGateway',direction:'Diverging'},'parallel-join':{kind:'parallelGateway',direction:'Converging'}};
export function addMacroNode(p:Official|null,d:Draft,kind:ControlKind|'task',label:string,macro?:string):[Draft,string]{
 const id='node-'+crypto.randomUUID();
 const next=editMacro(p,d,f=>{
  const nodes=rows(f.nodes);
  if(macro&&nodes.some(n=>n.macro===macro))throw Error('Macroatividade já representada no fluxo.');
  return {...f,nodes:[...nodes,{id,...(kind==='task'?{kind:'task'}:types[kind]),...(macro?{macro}:{label}),column:0,row:Math.min(100,nodes.length?Math.max(...nodes.map(n=>n.row))+1:0)}]};
 });
 return [next,id];
}
export function updateMacroNode(p:Official|null,d:Draft,id:string,label:string,kind?:ControlKind|'task',macro?:string):Draft{
 if(!label.trim())throw Error('Informe o nome do elemento.');
 return editMacro(p,d,f=>({...f,nodes:rows(f.nodes).map(n=>{
  if(n.id!==id)return n;
  const next:Row={...n,label:label.trim()};
  if(kind){delete next.direction;Object.assign(next,kind==='task'?{kind:'task'}:types[kind]);}
  if(macro!==undefined){if(macro)next.macro=macro;else delete next.macro;}
  if(next.macro&&rows(f.nodes).some(other=>other.id!==id&&other.macro===next.macro))throw Error('Macroatividade já representada no fluxo.');
  return next;
 })}));
}
export function renameMacroNode(p:Official|null,d:Draft,id:string,label:string):Draft{return updateMacroNode(p,d,id,label);}
export function deleteMacroNode(p:Official|null,d:Draft,id:string):Draft{
 return editMacro(p,d,f=>({...f,nodes:rows(f.nodes).filter(n=>n.id!==id),flows:rows(f.flows).filter(e=>e.source!==id&&e.target!==id)}));
}

// Scope is a view projection only. Persist edits against the complete Draft.
export function detailedFlow(d:Draft,macroId:string):Draft{
 const macros=d.macros.filter(m=>m.id===macroId);
 const controls=d.controls.filter(c=>c.macroId===macroId);
 const ids=new Set([...macros.flatMap(m=>m.activities),...controls].map(n=>n.id));
 return {...d,macros,controls,transitions:d.transitions.filter(t=>ids.has(t.source)&&ids.has(t.target)),layout:d.layout.filter(p=>ids.has(p.id))};
}
export function detailOwner(d:Draft,id:string):string|undefined{
 return d.macros.find(m=>m.activities.some(a=>a.id===id))?.id??d.controls.find(c=>c.id===id)?.macroId??undefined;
}
export function detailNeedsGlobalView(d:Draft):boolean{
 return d.controls.some(c=>!c.macroId)||d.transitions.some(t=>detailOwner(d,t.source)!==detailOwner(d,t.target));
}

export function setScopedPositions(d:Draft,macroId:string,positions:Position[]):Draft{
 const scoped=detailedFlow(d,macroId);
 const ids=new Set([...scoped.macros.flatMap(m=>m.activities),...scoped.controls].map(n=>n.id));
 if(positions.some(p=>!ids.has(p.id)))throw Error('Posição fora da macroatividade selecionada.');
 const retain=new Set([...d.layout.map(p=>p.id),...positions.map(p=>p.id)]);
 const updated=setPositions(d,positions);
 return {...updated,layout:updated.layout.filter(p=>retain.has(p.id))};
}
