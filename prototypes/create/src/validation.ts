import {parseDraft,allNodes,flowWarnings,type Draft,type Selection} from './model.ts';
import {entries,links,validateCatalogs} from './catalogs.ts';
import {records,validateExtended,authoringModel} from './extended.ts';
import {validateOfficialDraft,type Official} from './official.ts';
import {macroFlow,macroGraph} from './flowEditing.ts';
import type {ReviewTarget} from './review.ts';

export type Diagnostic={code:string;group:string;severity:'error'|'warning';message:string;context?:string;target?:ReviewTarget|{kind:'macroNode';id:string}};
export type ValidationReport={diagnostics:Diagnostic[];checks:string[];model:ReturnType<typeof authoringModel>|null};
const select=(selection:Selection):ReviewTarget=>({kind:'selection',selection});
export const hasErrors=(r:ValidationReport)=>r.diagnostics.some(d=>d.severity==='error');
export function validateDraft(p:Official|null,d:Draft):ValidationReport{
 const diagnostics:Diagnostic[]=[],checks:string[]=[];
 const add=(code:string,group:string,severity:Diagnostic['severity'],message:string,context?:string,target?:Diagnostic['target'])=>diagnostics.push({code,group,severity,message,context,target});
 const check=(group:string,fn:()=>void)=>{try{const before=diagnostics.filter(d=>d.severity==='error').length;fn();if(diagnostics.filter(d=>d.severity==='error').length===before){checks.push(group);return true;}return false;}catch(e){add('invalid-'+group,group,'error',e instanceof Error?e.message:String(e));return false;}};
 if(!check('Formato, IDs e referências da minuta',()=>{parseDraft(JSON.stringify(d));}))return {diagnostics,checks,model:null};
 const message=(e:unknown)=>e instanceof Error?e.message:String(e);
 const targetFor=(id:string):ReviewTarget=>select(d.macros.some(m=>m.id===id)?{kind:'macro',id}:{kind:'activity',id});
 const catalogsOk=check('Catálogos, associações e operações',()=>validateCatalogs(d,p,(e,r)=>add('catalog-association','Catálogos e operações','error',message(e),r.targetId??r.id,r.targetId?targetFor(r.targetId):{kind:'catalog',selection:{kind:r.kind,id:r.id}})));
 const extendedOk=check('Governança, guias, métodos, relevância, fluxo e apresentação',()=>validateExtended(d,p,(e,r)=>add('extended-record','Registros e referências complementares','error',message(e),r.name,records(p,d,r.section).some(x=>x.id===r.id)?{kind:'extended',section:r.section,id:r.id}:d.macros.some(m=>m.id===r.name||m.activities.some(a=>a.id===r.name))?targetFor(r.name):undefined)));
 const officialOk=check('Proveniência, propriedades e exclusões oficiais',()=>{if(d.authoring){if(!p)throw Error('Revisão base indisponível.');validateOfficialDraft(d,p,(e,key)=>{const [kind,id]=key.split('::');const target:Diagnostic['target']=kind==='activity'||kind==='macro'?targetFor(id):kind==='roles'||kind==='artifacts'||kind==='guides'||kind==='enablers'||kind==='flow'?{kind:'catalog' as const,selection:{kind,id}}:undefined;add('official-property','Propriedades oficiais','error',message(e),key,target);});}});
 if(!d.macros.length)add('empty-process','Estrutura','error','Crie ao menos uma macroatividade.',d.name,select({kind:'process'}));
 for(const m of d.macros){
  if(!m.activities.length)add('empty-macro','Estrutura','error','Crie ao menos uma atividade nesta macroatividade.',m.name,select({kind:'macro',id:m.id}));
  if(!m.description.trim())add('macro-description','Conteúdo','warning','Informe o objetivo da macroatividade.',m.name,select({kind:'macro',id:m.id}));
  for(const a of m.activities)if(!a.description.trim())add('activity-description','Conteúdo','warning','Informe o resultado esperado da atividade.',m.name+' › '+a.name,select({kind:'activity',id:a.id}));
 }
 if(!d.description.trim())add('process-description','Conteúdo','warning','Informe o propósito e o modelo de execução do processo.',d.name,select({kind:'process'}));
 if(catalogsOk&&extendedOk&&officialOk){
  const roles=entries(p,d,'roles');
  const details=records(p,d,'activityDetails');
  // The canonical materializer requires exactly one A when a RACI is in use.
  const requiresRaci=p?!!p.extensions.raci||details.some(x=>!!x.fields.accountable):roles.length>0;
  for(const m of d.macros)for(const a of m.activities){
   const fields=details.find(x=>x.id===a.id)?.fields??{};
   if(requiresRaci&&(!fields.accountable||!roles.some(r=>r.id===fields.accountable)))add('missing-accountable','RACI','error','Defina exatamente um papel accountable (A).',m.name+' › '+a.name,select({kind:'activity',id:a.id}));
   for(const type of ['consulted','informed'] as const){const value=fields[type];if(Array.isArray(value)&&value.some(x=>!roles.some(r=>r.id===x)||type==='consulted'&&x===fields.accountable))add('invalid-raci-'+type,'RACI','error','Revise os papéis '+(type==='consulted'?'consultados':'informados')+'.',m.name+' › '+a.name,select({kind:'activity',id:a.id}));}
  }
  // Unused records and missing descriptions are editorial warnings, not universal requirements.
  const used=new Map<string,Set<string>>();
  for(const kind of ['roles','artifacts','guides','enablers'] as const){
   const ids=new Set(d.macros.flatMap(m=>[m,...m.activities]).flatMap(t=>links(p,d,t.id,kind).map(l=>l.entityId)));used.set(kind,ids);
   for(const r of entries(p,d,kind))if(!r.official&&!r.description.trim())add('catalog-description','Catálogos','warning','Revise a descrição deste cadastro.',r.name,{kind:'catalog',selection:{kind,id:r.id}});
  }
  // A catalog entity can be referenced in governance rather than in the activity flow.
  // Do not label it unused solely from absence of a direct association.
  for(const r of entries(p,d,'artifacts'))if(!r.official&&!used.get('artifacts')?.has(r.id))add('artifact-without-direct-link','Artefatos','warning','Artefato sem associação direta a macroatividade ou atividade. Verifique se é intencional.',r.name,{kind:'catalog',selection:{kind:'artifacts',id:r.id}});
  if(!diagnostics.some(x=>x.group==='RACI'&&x.severity==='error'))checks.push('Responsáveis e participantes RACI');
  check('Projeção dos fluxos',()=>{
   const macro=macroFlow(p,d);
   const explicitMacro=!!d.extended?.records.some(r=>r.section==='macroBpmn')||!!p?.catalog.grafo_execucao?.bpmn;
   inspectGraph(macro,'Fluxo macro','warning',id=>({kind:'macroNode',id}),false);
   // Official historical processes may legitimately have no detailed BPMN. Do not infer edges.
   const hasDetailed=!!d.transitions.length||!!d.controls.length||!!p?.catalog.grafo_execucao?.bpmn_detalhado;
   if(!hasDetailed&&p){add('detail-not-modeled','Fluxo detalhado','warning','A revisão não possui fluxo detalhado explícito. Modele-o se necessário.',d.name,select({kind:'process'}));}
   else inspectGraph(d,'Fluxo detalhado','error',id=>select({kind:d.controls.some(c=>c.id===id)?'control':'activity',id}),true);
   if(explicitMacro){
    const graph=macroGraph(p,d);
    const nodes=Array.isArray(graph.fields.nodes)?graph.fields.nodes:[];
    for(const m of d.macros)if(!nodes.some(n=>n&&typeof n==='object'&&!Array.isArray(n)&&n.macro===m.id))add('macro-unrepresented','Fluxo macro','warning','Macroatividade não representada no BPMN macro.',m.name,select({kind:'macro',id:m.id}));
   }
  });
 }
 function inspectGraph(graph:Draft,group:string,severity:Diagnostic['severity'],target:(id:string)=>Diagnostic['target'],strict:boolean){
  const nodes=allNodes(graph),ids=new Set(nodes.map(n=>n.id));
  const outgoing=new Map<string,string[]>(),incoming=new Map<string,string[]>();
  for(const t of graph.transitions){if(!ids.has(t.source)||!ids.has(t.target)){add('dangling-edge',group,'error','Conexão aponta para elemento inexistente.',t.id);continue;}outgoing.set(t.source,[...(outgoing.get(t.source)??[]),t.target]);incoming.set(t.target,[...(incoming.get(t.target)??[]),t.source]);}
  for(const msg of flowWarnings(graph)){
   const node=nodes.find(n=>msg.startsWith(n.name+': '));
   add('flow-rule',group,severity,msg,node?.name,node?target(node.id):undefined);
  }
  // Macro flow may be an editorial map with support stations; no mandatory start/end there.
  if(!strict&&!graph.transitions.length)return;
  for(const n of nodes)if(!incoming.has(n.id)&&!outgoing.has(n.id))add('isolated-node',group,severity,'Elemento sem nenhuma conexão no fluxo.',n.name,target(n.id));
  const starts=graph.controls.filter(c=>c.kind==='start').map(c=>c.id),ends=graph.controls.filter(c=>c.kind==='end').map(c=>c.id);
  function reachable(from:string[],adj:Map<string,string[]>){const seen=new Set(from),queue=[...from];for(let i=0;i<queue.length;i++)for(const next of adj.get(queue[i])??[])if(!seen.has(next)){seen.add(next);queue.push(next);}return seen;}
  const fromStart=reachable(starts,outgoing),toEnd=reachable(ends,incoming);
  if(strict&&graph.transitions.length&&!starts.length)add('no-start',group,'warning','O fluxo não declara início; não é possível comprovar alcançabilidade.');
  if(strict&&graph.transitions.length&&!ends.length)add('no-end',group,'warning','O fluxo não declara fim; não é possível comprovar conclusão.');
  // Exclude isolated nodes already reported. With no explicit events, avoid inventing normative starts/ends.
  for(const n of nodes){
   if(!incoming.has(n.id)&&!outgoing.has(n.id))continue;
   if(starts.length&&!fromStart.has(n.id))add('unreachable',group,strict?'warning':severity,'Elemento não alcançável a partir de um início declarado.',n.name,target(n.id));
   if(ends.length&&!toEnd.has(n.id))add('no-end-path',group,strict?'warning':severity,'Elemento sem caminho até um fim declarado.',n.name,target(n.id));
  }
 }
 let model:ValidationReport['model']=null;
 if(catalogsOk&&extendedOk&&officialOk)check('Modelo integral de autoria',()=>{model=authoringModel(p,d);});
 return {diagnostics,checks,model};
}
export function canonicalMessage(raw:string):string{
 // Pyodide includes remote/internal stack paths; display the meaningful last exception.
 const lines=raw.split('\n').map(x=>x.trim()).filter(Boolean);
 const last=lines.at(-1)??raw;
 return last.replace(/^(?:PythonError:\s*)?(?:ValueError|TypeError|KeyError|RuntimeError|Error|ValidationError):\s*/,'');
}

export function canonicalTarget(model:ValidationReport['model'],message:string):Diagnostic['target']|undefined{
 if(!model)return undefined;
 const candidates:{id:string;target:NonNullable<Diagnostic['target']>}[]=[];
 for(const m of model.process.macros){
  candidates.push({id:m.id,target:select({kind:'macro',id:m.id})});
  for(const a of m.activities)candidates.push({id:a.id,target:select({kind:'activity',id:a.id})});
 }
 for(const [kind,rows] of Object.entries(model.catalogs)){
  if(!['roles','artifacts','guides','enablers'].includes(kind))continue;
  for(const r of rows)candidates.push({id:r.id,target:{kind:'catalog',selection:{kind:kind as 'roles'|'artifacts'|'guides'|'enablers',id:r.id}}});
 }
 const matches=candidates.filter(c=>message.split(/[\s/:,;()[\]{}'"=]+/).includes(c.id));
 return matches.length===1?matches[0].target:undefined;
}
