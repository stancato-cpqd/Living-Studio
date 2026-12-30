import {catalogTypes,removeMacro,removeNode,type Draft,type Removal} from './model.ts';
import {catalogRows,lookup,fieldsFor,fieldValue,validateOfficialDraft,type Official} from './official.ts';
import {entries,links,validateCatalogs,removeRecord} from './catalogs.ts';
import {sections,records,detailForCatalog,validateExtended,associated,saveExtended} from './extended.ts';

export type DeleteTarget=Removal|{kind:'control';id:string};
export type DeletePlan={name:string;owned:string[];blockers:string[];next?:Draft;official:boolean};
const contains=(v:unknown,id:string):boolean=>v===id||!!v&&typeof v==='object'&&(Object.hasOwn(v,id)||Object.values(v).some(x=>contains(x,id)));
const targetRows=(d:Draft)=>d.macros.flatMap(m=>[m,...m.activities]);
const ownSections=['activityDetails','relevance','macroPresentation','operationClassification'];
export function planDeletion(p:Official|null,d:Draft,target:DeleteTarget):DeletePlan{
 const catalog=catalogTypes.includes(target.kind as typeof catalogTypes[number]);
 const kind=target.kind, id=target.id;
 const m=d.macros.find(m=>m.id===id);
 const entity=catalog?entries(p,d,kind as typeof catalogTypes[number]).find(r=>r.id===id):targetRows(d).find(r=>r.id===id)??d.controls.find(c=>c.id===id);
 const result:DeletePlan={name:entity?.name??id,owned:[],blockers:[],official:false};
 if(!entity){result.blockers.push('Registro não encontrado.');return result;}
 const removedNodes=new Set(catalog?[]:kind==='macro'?[id,...(m?.activities??[]).map(a=>a.id),...d.controls.filter(c=>c.macroId===id).map(c=>c.id)]:[id]);
 const keys:Removal[]=catalog?([{kind,id}] as Removal[]):[...removedNodes].flatMap(n=>p&&lookup(p,n)?[{kind:lookup(p,n)!.activity?'activity':'macro',id:n}]:[]);
 const officialKeys=keys.filter(r=>p&&(r.kind==='macro'||r.kind==='activity'?!!lookup(p,r.id):catalogRows(p,r.kind).some(x=>x.id===r.id)));
 result.official=officialKeys.length>0;
 const ids=catalog?[id]:[...removedNodes];
 const graph=!catalog&&kind==='macro'?records(p,d,'macroBpmn')[0]:undefined;
 const graphNodes=graph?(graph.fields.nodes as {id:string;macro?:string}[]):[];
 const graphIds=new Set(graphNodes.filter(n=>n.macro===id).map(n=>n.id));
 const graphEdges=graph?(graph.fields.flows as {source:string;target:string}[]):[];
 if(graphIds.size){result.owned.push('Representação da macroatividade no fluxo macro');for(const e of graphEdges.filter(e=>graphIds.has(e.source)||graphIds.has(e.target))){if(graphIds.has(e.source)&&graphIds.has(e.target))result.owned.push('Conexão macro interna: '+e.source+' → '+e.target);else result.blockers.push('Conexão macro: '+e.source+' → '+e.target+' (remova ou redirecione).');}}

 const add=(s:string)=>{if(!result.blockers.includes(s))result.blockers.push(s);};
 if(!catalog){
  if(kind==='macro'&&d.macros.length<=1)add('O processo precisa de pelo menos uma macroatividade.');
  if(kind==='activity'&&d.macros.some(m=>m.activities.length===1&&m.activities[0].id===id))add('A macroatividade precisa de pelo menos uma subatividade. Mova ou adicione outra antes.');
  for(const n of removedNodes){const t=targetRows(d).find(t=>t.id===n);if(t){result.owned.push(t.name+' — conteúdo e vínculos próprios');for(const k of catalogTypes){const list=links(p,d,n,k);if(list.length)result.owned.push(t.name+' — '+k+': '+list.map(l=>l.entityId).join(', '));}const extra=associated(p,d,n);if(extra.length)result.owned.push(t.name+' — vínculos complementares: '+extra.map(l=>l.recordId).join(', '));}}
  for(const e of d.transitions.filter(e=>removedNodes.has(e.source)||removedNodes.has(e.target))){if(removedNodes.has(e.source)&&removedNodes.has(e.target))result.owned.push('Transição interna: '+e.source+' → '+e.target);else add('Transição: '+e.source+' → '+e.target+' (remova ou redirecione).');}
 }else{
  for(const t of targetRows(d))for(const k of catalogTypes){for(const l of links(p,d,t.id,k))if(k===kind&&l.entityId===id||kind==='roles'&&contains(l.detail,id))add(t.name+' ('+t.id+') — associação '+k);}
 }
 const section=catalog?detailForCatalog(kind as typeof catalogTypes[number]):'';
 for(const def of sections)for(const r of records(p,d,def.id)){
  if(catalog&&def.id===section&&r.id===id||!catalog&&ownSections.includes(def.id)&&removedNodes.has(r.id)||def.id==='operationClassification'||!catalog&&def.id==='mapSettings'||!!graph&&def.id==='macroBpmn')continue;
  if(ids.some(n=>contains(r.fields,n)))add(def.label+' — '+r.name+' ('+r.id+')');
 }
 // Formal graph and source properties not covered by extended records. Prefer
 // effective values and avoid associations already reported from their own editor.
 if(p)for(const survivor of targetRows(d).filter(t=>!removedNodes.has(t.id))){
  const info=lookup(p,survivor.id);if(!info)continue;
  for(const f of fieldsFor(p,{kind:info.activity?'activity':'macro',id:survivor.id},d).flatMap(g=>g.fields)){
   const key=f.key.split('::')[2];
   if(['artifactLinks','guias','papeis_contextuais','responsabilidades_contextuais','classificacao_operacoes','flow_contexts','transversais'].includes(key)||key.startsWith('gain:')||key.startsWith('orientation:'))continue;
   if(ids.some(n=>contains(fieldValue(d,f),n)))add(survivor.name+' — '+f.label);
  }
 }
 if(result.blockers.length)return result;
 try{
  let next:Draft;
  if(catalog&&!result.official){next=removeRecord(p,d,kind as typeof catalogTypes[number],id);}
  else if(catalog){next={...d,...(d.extended?{extended:{...d.extended,records:d.extended.records.filter(r=>r.section!==section||r.id!==id)}}:{})};result.owned.push('Ficha e propriedades próprias de '+id);}
  else next=kind==='macro'?removeMacro(d,id):removeNode(d,id);
  if(officialKeys.length&&next.authoring){
   const edits=Object.fromEntries(Object.entries(next.authoring.edits).filter(([key])=>!officialKeys.some(r=>key.startsWith(r.kind+'::'+r.id+'::'))));
   next={...next,authoring:{...next.authoring,edits,removed:[...next.authoring.removed??[],...officialKeys]}};
  }
  if(graph&&graphIds.size&&(p||d.extended?.records.some(r=>r.section==='macroBpmn'))){
   next=saveExtended(p,next,{...graph,fields:{...graph.fields,nodes:graphNodes.filter(n=>!graphIds.has(n.id)),flows:graphEdges.filter(e=>!graphIds.has(e.source)&&!graphIds.has(e.target))}});
  }
  validateCatalogs(next,p);validateExtended(next,p);if(p)validateOfficialDraft(next,p);
  result.next=next;
 }catch(e){add((e as Error).message);}
 return result;
}
