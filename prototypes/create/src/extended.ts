import {parseDraft,type Draft,type ExtendedRecord,type Json,type CatalogType} from './model.ts';
import {catalogRows,fieldValue,fieldsFor,lookup,type Official,type Row} from './official.ts';
import {entries,links,saveRecord,type Entry} from './catalogs.ts';
import type {CatalogRecord} from './model.ts';
type Fields=Record<string,Json>;
export type Section={id:string;label:string;area:'catalog'|'governance'|'flow'|'presentation';template:Fields;linkable?:boolean;fixed?:boolean};
const columns=(...labels:string[])=>labels.map(label=>({label,text:''}));
export const sections:Section[]=[
 {id:'glossary',label:'Glossário',area:'catalog',template:{description:''},linkable:true},
 {id:'templates',label:'Templates',area:'catalog',template:{artefato_ids:[],secoes_ou_perfis:[{nome:'',artefato_ids:[]}],referencia:''},linkable:true},
 {id:'playbooks',label:'Playbooks',area:'catalog',template:{activityIds:[],content:''},linkable:true},
 {id:'references',label:'Referências externas',area:'catalog',template:{orientacao:'',artefato_ids:[],referencias_processo:[],url:''},linkable:true},
 {id:'artifactCategories',label:'Categorias de artefatos',area:'catalog',template:{description:''}},
 {id:'guideCategories',label:'Categorias de guias',area:'catalog',template:{description:''}},
 {id:'principles',label:'Princípios',area:'governance',template:{description:''},linkable:true},
 {id:'guidelines',label:'Diretrizes',area:'governance',template:{group:'',natureza:'R',columns:columns('Diretriz')},linkable:true},
 {id:'risks',label:'Riscos',area:'governance',template:{categoria:'',columns:columns('Consequência potencial','Controle de referência','Macroatividade')},linkable:true},
 {id:'opportunities',label:'Oportunidades',area:'governance',template:{categoria:'',columns:columns('Benefício esperado','Ação de potencialização')},linkable:true},
 {id:'indicators',label:'Indicadores',area:'governance',template:{columns:columns('Indicadores e drivers'),formula:'',unit:'',frequency:'',source:''},linkable:true},
 {id:'criteria',label:'Critérios DoR e DoD',area:'governance',template:{tipo:'DoR',nivel_item:'',columns:columns('Condições de referência')},linkable:true},
 {id:'policies',label:'Políticas e regras comuns',area:'governance',template:{regra:''},linkable:true},
 {id:'contexts',label:'Contextos operacionais',area:'governance',template:{tipo:'contexto_operacional_externo',macro_ids:[],nota:'',resultado_esperado:'',nota_aplicabilidade:'',referencia:'',referencias_externas_contextuais:'',fluxo_artefatos:[]},linkable:true},
 {id:'macroBpmn',label:'BPMN macro — minuta',area:'flow',template:{nodes:[],flows:[],notes:''},fixed:true},
 {id:'flowEntities',label:'Entidades, níveis, tickets e workflows',area:'flow',template:{kind:'item',description:'',itemType:'',levelId:'',profileId:'',aliases:[],fields:[],states:[],transitions:[],statusMappings:[],columnIds:[],itemIds:[],relatedItemIds:[],markers:[],sourcePages:[],sourceNote:'',legacyIds:[]},linkable:true},
 {id:'flowGroups',label:'Grupos de entidades',area:'flow',template:{itemLabel:''}},
 {id:'flowRelations',label:'Relações entre entidades',area:'flow',template:{sourceId:'',targetId:'',label:''}},
 {id:'flowReferences',label:'Representações Jira / referências',area:'flow',template:{targetKind:'artifact',targetId:'',entityId:'',parentId:'',representation:''}},
 {id:'flowPolicies',label:'Políticas e seções do fluxo',area:'flow',template:{targetKind:'section',reference:'',content:''},linkable:true},
 {id:'transversal',label:'Interações transversais',area:'flow',template:{artefato_id:'',atividade_ids:[],operacao:'U',condicional:false,condicao:'',responsabilidade:''}},
 {id:'mapSettings',label:'Configuração do mapa',area:'presentation',template:{world:{width:400,height:800},recordKinds:{},glossaryLinks:{},reviews:[],topology:{},projecao_grafo:{},paths:[]},fixed:true},
 {id:'macroPresentation',label:'Apresentação das macroatividades',area:'presentation',template:{shortTitle:'',coordinates:[0,0,160],color:'',icon:''},fixed:true},
 {id:'processSettings',label:'Configurações do processo',area:'catalog',template:{modelo_execucao:'',regra_transicao:'',description:''},fixed:true},
 {id:'activityDetails',label:'Propriedades formais',area:'catalog',template:{aplicabilidade_execucao:'',nota_aplicabilidade:'',referencias_externas_contextuais:'',natureza:'',escopo_execucao:'',orientacoes:[],accountable:'',raci_note:'',consulted:[],informed:[]},fixed:true},
 {id:'relevance',label:'Relevância',area:'catalog',template:{primaryRoleIds:[],secondaryRoleIds:[],primaryArtifactIds:[],secondaryArtifactIds:[]},fixed:true},
 {id:'operationClassification',label:'Classificação de operações',area:'flow',template:{operations:[]},fixed:true},
 {id:'roleDetails',label:'Complemento do papel',area:'catalog',template:{description:'',responsibilities:[],avatar:'',roleMapping:[]},fixed:true},
 {id:'artifactDetails',label:'Complemento do artefato',area:'catalog',template:{categoryId:'',classification:'',finalidade:'',conteudo_minimo:[],criterios_suficiencia:[],relatedArtifactIds:[],templateIds:[],referenceIds:[],representacoes:'',observacoes:'',tipo:'',escopo:'',aplicabilidade:'',referencias_processo:[]},fixed:true},
 {id:'enablerDetails',label:'Complemento do habilitador',area:'catalog',template:{proposito:'',capacidades:[],beneficios:[],indicadores:[],orientacao:'',icone:'',tom:'',methods:[]},fixed:true},
 {id:'guideDetails',label:'Complemento do guia',area:'catalog',template:{categoryId:'',keywords:[],sources:[],roleIds:[],artifactIds:[],content:'',showFlow:false},fixed:true},
];
export const sectionById=(id:string)=>sections.find(s=>s.id===id);
const state=(d:Draft)=>d.extended??{records:[],links:[]};
const arr=(x:unknown):Row[]=>Array.isArray(x)?x:[];
const copy=(v:unknown)=>structuredClone(v) as Fields;
const strip=(v:Row,keys:string[])=>Object.fromEntries(Object.entries(v).filter(([k])=>!keys.includes(k))) as Fields;
const row=(section:string,id:string,name:string,fields:Fields):ExtendedRecord=>({section,id,name:name.slice(0,160),fields});
const targets=(d:Draft)=>[...d.macros.flatMap(m=>[{id:m.id,name:m.name},...m.activities.map(a=>({id:a.id,name:a.name}))])];
function original(p:Official|null,d:Draft,section:string):ExtendedRecord[]{
 const def=sectionById(section);if(!def)return [];
 if(p?.authoringRecords?.[section])return p.authoringRecords[section].map(r=>row(section,r.id,r.name,r.fields));
 const flow=p?.flow;const ext=p?.extensions;const presentation=ext?.presentation??{};
 if(section==='guideCategories')return arr(ext?.guides?.categories).map(r=>row(section,r.id,r.title,strip(r,['id','title'])));
 if(section==='macroBpmn'){const b=p?.catalog.grafo_execucao?.bpmn;return [row(section,d.id,'BPMN macro — minuta',b?copy(b):{nodes:d.macros.map((m,i)=>({id:'macro-'+m.id,macro:m.id,column:0,row:i})),flows:[],notes:''})];}
 if(section==='flowEntities')return arr(flow?.entities).map(r=>{const fields=strip(r,['id','title']);for(const [k,v] of Object.entries(d.authoring?.edits??{}))if(k.startsWith('flow::'+r.id+'::')&&!k.endsWith('::title'))fields[k.split('::')[2]]=v;return row(section,r.id,String(d.authoring?.edits['flow::'+r.id+'::title']??r.title??r.id),fields);});
 if(section==='flowGroups')return arr(flow?.groups).map(r=>row(section,r.id,r.title,strip(r,['id','title'])));
 if(section==='flowRelations')return arr(flow?.relations).map((r,i)=>row(section,'relation-'+i,r.label??'Relação',copy(r)));
 if(section==='flowReferences')return arr(flow?.references).map((r,i)=>row(section,'reference-'+i,r.representation??r.targetId,copy(r)));
 if(section==='flowPolicies')return [...arr(flow?.formalSections).map((r,i)=>row(section,'formal-'+i,String(r),{targetKind:'section',reference:r})),...arr(flow?.guides).map((r,i)=>row(section,'flow-guide-'+i,String(r),{targetKind:'guide',reference:r}))];
 if(section==='transversal')return arr(p?.catalog.interacoes_transversais).map((r,i)=>row(section,'transversal-'+i,r.artefato_id,copy(r)));
 if(section==='processSettings')return [row(section,d.id,d.name,{modelo_execucao:p?.processFields.modelo_execucao??'',regra_transicao:p?.processFields.regra_transicao??'',description:d.description})];
 if(section==='mapSettings')return [row(section,d.id,'Mapa do processo',copy(strip(presentation,['shortTitles','coordinates'])))];
 if(section==='macroPresentation')return d.macros.map(m=>row(section,m.id,m.name,{shortTitle:presentation.shortTitles?.[m.id]??m.name,coordinates:presentation.coordinates?.[m.id]??[0,0,160],color:'',icon:''}));
 if(section==='relevance')return targets(d).map(t=>{const r=ext?.relevance?.contexts?.[t.id];return row(section,t.id,t.name,{primaryRoleIds:r?.roles?.primary??[],secondaryRoleIds:r?.roles?.secondary??[],primaryArtifactIds:r?.artifacts?.primary??[],secondaryArtifactIds:r?.artifacts?.secondary??[]});});
 if(section==='operationClassification')return targets(d).map(t=>row(section,t.id,t.name,{operations:Object.entries(ext?.['operation-flows']?.operations??{}).filter(([k])=>k.split('/')[1]===t.id).map(([id,classification])=>({reference:id,classification:classification as Json})),transversal:Object.entries(ext?.['operation-flows']?.transversal??{}).filter(([k])=>k.split('/')[1]===t.id).map(([id,classification])=>({reference:id,classification:classification as Json}))}));
 if(section==='activityDetails')return targets(d).map(t=>{const r=p&&lookup(p,t.id);const fields=structuredClone(def.template);if(r){fields.consulted=ext?.raci?.consulted?.[t.id]??[];fields.informed=ext?.raci?.informed?.[t.id]??[];for(const k of ['aplicabilidade_execucao','nota_aplicabilidade','referencias_externas_contextuais','natureza','escopo_execucao','accountable','raci_note','novas_orientacoes']){const f=fieldsFor(p!,{kind:r.activity?'activity':'macro',id:t.id},d).flatMap(g=>g.fields).find(f=>f.key.endsWith('::'+k));if(f)fields[k==='novas_orientacoes'?'orientacoes':k]=fieldValue(d,f);}}return row(section,t.id,t.name,fields);});
 const corresponding:Record<string,CatalogType>={roleDetails:'roles',artifactDetails:'artifacts',enablerDetails:'enablers',guideDetails:'guides'};
 if(corresponding[section])return entries(p,d,corresponding[section]).map(r=>{
  const source=p&&catalogRows(p,corresponding[section]).find(x=>x.id===r.id);let f=structuredClone(def.template);
  if(source){
   for(const k of Object.keys(f)){const field=fieldsFor(p!,{kind:corresponding[section],id:r.id},d).flatMap(g=>g.fields).find(x=>x.key.endsWith('::'+k));if(field)f[k]=fieldValue(d,field);else if(source[k]!==undefined)f[k]=source[k];}
   if(section==='roleDetails'){f.description=d.authoring?.edits['roles::'+r.id+'::description']??p?.extensions['role-profiles']?.descriptions?.[r.id]??source.description??r.description; f.responsibilities=source.responsabilidades??[];}
   if(section==='roleDetails')f.roleMapping=ext?.['role-map']?.roles?.[r.id]??[];
   if(section==='artifactDetails'){f.categoryId=source.categoria_id??'';f.classification=d.authoring?.edits['artifacts::'+r.id+'::tipo_visual']??ext?.['artifact-types']?.tipos?.[r.id]??'';f.templateIds=source.template_ids??[];f.referenceIds=source.referencia_ids_externas??[];f.relatedArtifactIds=arr(source.relacionamentos).flatMap(x=>x.artefato_id?[x.artefato_id]:[]);}
   if(section==='enablerDetails')f.methods=arr(ext?.['enabler-methods']?.metodos).filter(m=>m.habilitador===r.id).map(m=>Object.fromEntries(Object.entries(strip(m,['habilitador'])).map(([k,v])=>[k,d.authoring?.edits['enablers::'+r.id+'::method:'+m.id+':'+k]??v])));
   if(section==='guideDetails'){f.categoryId=source.category??'';f.content=d.authoring?.edits['guides::'+r.id+'::content_text']??p?.guideText[r.id]??'';}
  }else {
   if(section==='roleDetails'){f.description=r.description; if(r.content)f.responsibilities=[r.content];}
   if(section==='artifactDetails')f.finalidade=r.content||r.description;
   if(section==='enablerDetails')f.proposito=r.content;
   if(section==='guideDetails')f.content=r.content;
  }
  return row(section,r.id,r.name,f);
 });
 return [];
}
export function records(p:Official|null,d:Draft,section:string):ExtendedRecord[]{
 const base=original(p,d,section);const edits=state(d).records.filter(r=>r.section===section);const map=new Map(base.map(r=>[r.id,r]));for(const r of edits){const old=map.get(r.id);map.set(r.id,old?{...r,fields:{...old.fields,...r.fields}}:r);}let result=[...map.values()];
 if(['activityDetails','relevance','macroPresentation','operationClassification'].includes(section)){const ids=new Set(targets(d).map(t=>t.id));result=result.filter(r=>ids.has(r.id));}
 const k=({roleDetails:'roles',artifactDetails:'artifacts',enablerDetails:'enablers',guideDetails:'guides'} as Record<string,CatalogType>)[section];
 if(k){const names=new Map(entries(p,d,k).map(r=>[r.id,r.name]));return result.filter(r=>names.has(r.id)).map(r=>({...r,name:names.get(r.id)??r.name}));}
 return result;
}
export const isOfficialRecord=(p:Official|null,d:Draft,section:string,id:string)=>original(p,d,section).some(r=>r.id===id);
export function newRecord(section:string):ExtendedRecord{const def=sectionById(section);if(!def||def.fixed)throw Error('Cadastro derivado.');return row(section,section.toLowerCase()+'-'+crypto.randomUUID(),'',{...structuredClone(def.template)});}
function sourceAssociations(p:Official|null,d:Draft,targetId:string){
 if(!p)return [];
 const m=lookup(p,targetId);
 const context=m?fieldsFor(p,{kind:m.activity?'activity':'macro',id:targetId},d).flatMap(g=>g.fields).find(f=>f.key.endsWith('::flow_contexts')):undefined;
 const source=context?fieldValue(d,context):arr(p.flow?.contexts).filter(x=>x.activityId===targetId);
 const saved=arr(p.catalog.associacoes_autoria).find(x=>x.targetId===targetId);
 return [...arr(source).map(x=>({targetId,section:'flowEntities',recordId:x.entityId,description:x.description??''})),...(saved?arr(saved.links).filter(l=>l.section!=='flowEntities').map(l=>({targetId,section:l.section,recordId:l.recordId,description:l.description??''})):records(p,d,'playbooks').filter(r=>Array.isArray(r.fields.activityIds)&&r.fields.activityIds.includes(targetId)).map(r=>({targetId,section:'playbooks',recordId:r.id,description:''})))];
}
export function associated(p:Official|null,d:Draft,targetId:string){
 const map=new Map(sourceAssociations(p,d,targetId).map(l=>[l.section+':'+l.recordId,l]));
 for(const l of state(d).links.filter(l=>l.targetId===targetId)){const key=l.section+':'+l.recordId;if(l.removed)map.delete(key);else map.set(key,l);}return [...map.values()];
}
export function refOptions(p:Official|null,d:Draft,key:string,section:string,fields?:Fields):{id:string;name:string}[]|undefined{
 if(section==='macroBpmn'){
  if(key==='macro')return d.macros.map(m=>({id:m.id,name:m.name}));
  if(key==='source'||key==='target')return arr(fields?.nodes).map(n=>({id:n.id,name:n.label||d.macros.find(m=>m.id===n.macro)?.name||n.id}));
  if(key==='kind')return ['task','startEvent','endEvent','exclusiveGateway','parallelGateway'].map(id=>({id,name:({task:'Tarefa',startEvent:'Início',endEvent:'Fim',exclusiveGateway:'Decisão',parallelGateway:'Paralelismo'} as Record<string,string>)[id]}));
  if(key==='direction')return ['Diverging','Converging','Unspecified'].map(id=>({id,name:({Diverging:'Divisão',Converging:'Junção',Unspecified:'Não especificado'} as Record<string,string>)[id]}));
  return undefined;
 }
 if(section==='flowPolicies'&&key==='reference')return fields?.targetKind==='guide'?entries(p,d,'guides').map(r=>({id:r.id,name:r.name})):p?.authoringRecords?.flowSections?.map(r=>({id:r.id,name:r.name}));
 if(section==='flowReferences'&&key==='targetId'&&fields?.targetKind==='section')return p?.authoringRecords?.flowSections?.map(r=>({id:r.id,name:r.name}));
 if(section==='flowReferences'&&key==='targetKind')return ['section','guide','artifact','role','enabler'].map(id=>({id,name:id}));
 if(section==='flowPolicies'&&key==='targetKind')return ['section','guide'].map(id=>({id,name:id}));
 if(section==='flowReferences'&&key==='targetId'&&fields?.targetKind==='enabler')return entries(p,d,'enablers').map(r=>({id:r.id,name:r.name}));
 if(section==='flowEntities'||section==='flowReferences'){
  const types:Record<string,string>={profileId:'profile',levelId:'level',itemIds:'item',relatedItemIds:'item',columnIds:'column',workflowId:'workflow',parentId:'item'};
  if(types[key])return records(p,d,'flowEntities').filter(r=>r.fields.kind===types[key]&&(key!=='parentId'||r.fields.itemType==='ticket')).map(r=>({id:r.id,name:r.name}));
 }
 const cat:Record<string,CatalogType>={roleIds:'roles',papel_ids:'roles',papel_id:'roles',accountable:'roles',consulted:'roles',informed:'roles',primaryRoleIds:'roles',secondaryRoleIds:'roles',artifactIds:'artifacts',artefato_ids:'artifacts',artefato_id:'artifacts',primaryArtifactIds:'artifacts',secondaryArtifactIds:'artifacts',relatedArtifactIds:'artifacts'};
 if(cat[key])return entries(p,d,cat[key]).map(r=>({id:r.id,name:r.name}));
 if(['activityIds','atividade_ids','macro_ids','apoio_complementar'].includes(key))return [...targets(d).filter(t=>key!=='macro_ids'||d.macros.some(m=>m.id===t.id)),...(key==='macro_ids'?[]:records(p,d,'contexts').map(r=>({id:r.id,name:r.name})))];
 const refs:Record<string,string>={templateIds:'templates',referenceIds:'references',entityId:'flowEntities',parentId:'flowEntities',sourceId:'flowEntities',targetId:fields?.targetKind==='artifact'?'@artifacts':fields?.targetKind==='role'?'@roles':fields?.targetKind==='guide'?'@guides':fields?.targetKind==='activity'||fields?.targetKind==='macro'?'@activity':fields?.targetKind==='section'?'':'flowEntities',levelId:'flowEntities',profileId:'flowEntities',workflowId:'flowEntities',itemIds:'flowEntities',relatedItemIds:'flowEntities',columnIds:'flowEntities',categoryId:section==='guideDetails'?'guideCategories':'artifactCategories'};
 const rs=refs[key];if(rs==='@activity')return targets(d);if(rs?.startsWith('@'))return entries(p,d,rs.slice(1) as CatalogType).map(r=>({id:r.id,name:r.name}));if(rs){return records(p,d,rs).map(r=>({id:r.id,name:r.name}));} if(['from','to'].includes(key)&&section==='flowEntities'){const states=arr(fields?.states).map(s=>({id:s.id,name:s.title??s.id}));return key==='from'?[...states,{id:'*',name:'Qualquer estado'}]:states;}
 const enums:Record<string,string[]>={targetKind:['artifact','role','activity','section','guide','macro'],kind:['profile','level','item','workflow','column','board','policy','class','cadence','metric','technique'],itemType:['ticket','checklist'],representation:['direct','subtask','description'],natureza:['O','C','R'],aplicabilidade_execucao:['essencial_no_escopo','condicional'],operacao:['C','A','U','V','P'],classification:['registro','documento','diagrama','codigo','configuracao','evidencia','pacote','dados','ticket','outro']};
 if(key==='kind'&&section==='guidelines')return undefined;
 if(key==='natureza'&&section==='activityDetails')return undefined;
 if(key==='classification'&&section!=='artifactDetails')return undefined;
 return enums[key]?.map(id=>({id,name:id}));
}
export function validateExtended(d:Draft,p:Official|null,onIssue?:(error:unknown,record:{section:string;id:string;name:string})=>void){
 parseDraft(JSON.stringify(d));
 const st=state(d);const has=(section:string,id:string)=>records(p,d,section).some(r=>r.id===id);
 for(const r of st.records){try{const def=sectionById(r.section);if(!def)throw Error('Tipo de cadastro desconhecido: '+r.section);if(def.fixed&&!original(p,d,r.section).some(x=>x.id===r.id))throw Error('Registro complementar sem entidade correspondente: '+r.id);
  // Check editable references; keep untouched official legacy values intact.
  const source=original(p,d,r.section).find(x=>x.id===r.id);
  const check=(value:Json,key:string,old?:Json)=>{if(value===null||JSON.stringify(value)===JSON.stringify(old))return;const opts=refOptions(p,d,key,r.section,r.fields);if(opts&&(typeof value==='string'||Array.isArray(value)&&value.every(x=>typeof x==='string'))){const list=Array.isArray(value)?value:[value];if(new Set(list).size!==list.length||list.some(v=>v!==''&&!opts.some(o=>o.id===v)))throw Error('Referência inválida em '+r.name+' / '+key);return;}if(Array.isArray(value))value.forEach((v,i)=>check(v,'',Array.isArray(old)?old[i]:undefined));else if(typeof value==='object')Object.entries(value).forEach(([k,v])=>check(v,k,old&&typeof old==='object'&&!Array.isArray(old)?old[k]:undefined));};
  Object.entries(r.fields).forEach(([k,v])=>check(v,k,source?.fields[k]));
  if(r.section==='enablerDetails'&&Array.isArray(r.fields.methods)){
   const methods=r.fields.methods as Row[];const ids=methods.map(m=>m.id);
   const otherIds=records(p,d,'enablerDetails').filter(x=>x.id!==r.id).flatMap(x=>arr(x.fields.methods).map(m=>m.id));
   if(ids.some(id=>typeof id!=='string'||!/^[a-z][a-z0-9-]*$/.test(id))||new Set(ids).size!==ids.length||ids.some(id=>otherIds.includes(id)||entries(p,d,'enablers').some(e=>e.id===id)))throw Error('Métodos precisam de IDs válidos e únicos.');
   for(const m of methods){if(!['nome','descricao','orientacao'].every(k=>typeof m[k]==='string'&&m[k].trim()))throw Error('Informe nome, descrição e orientação do método.');
    const targetsSet=new Set(targets(d).map(t=>t.id));for(const [id,v] of Object.entries(m.orientacoes??{}))if(!targetsSet.has(id)||typeof v!=='string'||!v.trim())throw Error('Orientação de método inválida.');
    for(const [id,v] of Object.entries(m.artefatos??{}))if(!targetsSet.has(id)||!Array.isArray(v)||!v.every(a=>entries(p,d,'artifacts').some(r=>r.id===a)))throw Error('Artefato de método inválido.');
    if(!Array.isArray(m.fontes)||!m.fontes.length||m.fontes.some((f:Row)=>!f.titulo?.trim()||typeof f.url!=='string'||!/^https:\/\/[^\s]+$/.test(f.url)))throw Error('Informe fontes HTTPS válidas para o método.');
   }
  }
  if(['guidelines','risks','opportunities','indicators','criteria'].includes(r.section)&&Array.isArray(r.fields.columns)){
   const cols=r.fields.columns as Row[];if(cols.some(c=>typeof c.label!=='string'||!c.label.trim()||typeof c.text!=='string')||new Set(cols.map(c=>c.label)).size!==cols.length)throw Error('Colunas devem ter nomes únicos e conteúdo textual.');
   if(source&&Array.isArray(source.fields.columns)&&JSON.stringify(cols.map(c=>c.label))!==JSON.stringify((source.fields.columns as Row[]).map(c=>c.label)))throw Error('Cabeçalhos da tabela oficial são protegidos.');
  }
  if(r.section==='macroBpmn'){
   const nodes=arr(r.fields.nodes),edges=arr(r.fields.flows),ids=new Set(nodes.map(n=>n.id));
   if(!nodes.length||ids.size!==nodes.length||nodes.some(n=>typeof n.id!=='string'||!/^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$/.test(n.id)||!['task','startEvent','endEvent','exclusiveGateway','parallelGateway'].includes(n.kind??'task')||!Number.isFinite(n.column)||!Number.isFinite(n.row)||n.column<0||n.row<0||n.column>100||n.row>100||n.macro&&(!d.macros.some(m=>m.id===n.macro)||(n.kind??'task')!=='task')||n.kind==='parallelGateway'&&!['Diverging','Converging','Unspecified'].includes(n.direction??'Unspecified')))throw Error('BPMN macro: nós, referências ou coordenadas inválidos.');
   const pairs=edges.map(e=>e.source+'>'+e.target);if(new Set(pairs).size!==pairs.length||edges.some(e=>!ids.has(e.source)||!ids.has(e.target)||e.source===e.target||nodes.find(n=>n.id===e.source)?.kind==='endEvent'||nodes.find(n=>n.id===e.target)?.kind==='startEvent'||e.condition!==undefined&&typeof e.condition!=='string'))throw Error('BPMN macro: conexão inválida ou duplicada.');
  }
  if(r.section==='flowEntities'){
   if(source&&r.fields.kind!==undefined&&r.fields.kind!==source.fields.kind)throw Error('Tipo da entidade oficial é protegido.');
   const states=Array.isArray(r.fields.states)?r.fields.states as Row[]:[];
   const transitions=Array.isArray(r.fields.transitions)?r.fields.transitions as Row[]:[];
   if(states.some(x=>!x.id||!x.title)||new Set(states.map(x=>x.id)).size!==states.length)throw Error('Estados precisam de ID e título únicos.');
   if(transitions.some(x=>!states.some(s=>s.id===x.to)||x.from!=='*'&&!states.some(s=>s.id===x.from)))throw Error('Transição de workflow aponta a estado inexistente.');
  }
  if(r.section==='relevance'){for(const [a,b] of [['primaryRoleIds','secondaryRoleIds'],['primaryArtifactIds','secondaryArtifactIds']])if((r.fields[a] as string[]??[]).some(id=>(r.fields[b] as string[]??[]).includes(id)))throw Error('Uma entidade não pode ser principal e secundária simultaneamente.');}
 }catch(e){if(!onIssue)throw e;onIssue(e,r);}}
 for(const l of st.links)if(!sectionById(l.section)?.linkable||!has(l.section,l.recordId)){const error=Error('Associação complementar sem cadastro: '+l.recordId);if(!onIssue)throw error;onIssue(error,{section:l.section,id:l.recordId,name:l.targetId});}
}
export function saveExtended(p:Official|null,d:Draft,r:ExtendedRecord):Draft{
 const prev=state(d).records.find(x=>x.section===r.section&&x.id===r.id);const next={...d,extended:{...state(d),records:[...state(d).records.filter(x=>x.section!==r.section||x.id!==r.id),{...r,fields:{...prev?.fields,...r.fields}}]}};validateExtended(next,p);return next;
}
export function removeExtended(p:Official|null,d:Draft,section:string,id:string):Draft{
 if(isOfficialRecord(p,d,section,id))throw Error('Registro da fonte oficial protegido; alteração por minuta permitida.');
 const st=state(d);const contains=(v:unknown):boolean=>v===id||!!v&&typeof v==='object'&&(Object.hasOwn(v,id)||Object.values(v).some(contains));
 if(targets(d).some(t=>associated(p,d,t.id).some(l=>l.section===section&&l.recordId===id))||sections.flatMap(s=>records(p,d,s.id)).some(r=>(r.section!==section||r.id!==id)&&contains(r.fields)))throw Error('Remova as referências antes de excluir o cadastro.');
 const next={...d,extended:{...st,records:st.records.filter(r=>r.section!==section||r.id!==id)}};validateExtended(next,p);return next;
}
export function setAssociation(p:Official|null,d:Draft,targetId:string,section:string,recordId:string,description:string|null):Draft{
 const old=state(d);const list=old.links.filter(l=>l.targetId!==targetId||l.section!==section||l.recordId!==recordId);
 const next={...d,extended:{...old,links:description===null?(sourceAssociations(p,d,targetId).some(l=>l.section===section&&l.recordId===recordId)?[...list,{targetId,section,recordId,description:'',removed:true}]:list):[...list,{targetId,section,recordId,description}]}};validateExtended(next,p);return next;
}
// One transaction: creation/edit of the catalog and its complete fields.
export function saveCompleteRecord(p:Official|null,d:Draft,r:CatalogRecord,fields:Fields):Draft{
 const next=saveRecord(p,d,r);
 return saveExtended(p,next,{section:detailForCatalog(r.kind),id:r.id,name:r.name.trim(),fields});
}
export function catalogFormFields(p:Official|null,d:Draft,kind:CatalogType,entry?:Entry):Fields{
 const section=detailForCatalog(kind);
 const base=entry?records(p,d,section).find(r=>r.id===entry.id)?.fields:undefined;
 return structuredClone({...sectionById(section)!.template,...base});
}
export function detailForCatalog(kind:CatalogType){return ({roles:'roleDetails',artifacts:'artifactDetails',enablers:'enablerDetails',guides:'guideDetails'})[kind];}

export function authoringModel(p:Official|null,d:Draft){
 validateExtended(d,p);
 return {schemaVersion:1,format:'living-studio.authoring-model/1',publicationStatus:'draft',processId:d.id,base:p?{processVersion:p.processVersion,sha256:p.sha256,sourceFiles:p.sourceFiles}:null,
 process:{name:d.name,description:d.description,macros:d.macros,controls:d.controls,transitions:d.transitions,layout:d.layout},
 catalogs:Object.fromEntries((['roles','artifacts','enablers','guides'] as const).map(k=>[k,entries(p,d,k).map(r=>({id:r.id,name:r.name,description:r.description,content:r.content,official:r.official,details:records(p,d,detailForCatalog(k)).find(x=>x.id===r.id)?.fields??{},source:p?catalogRows(p,k).find(x=>x.id===r.id)??null:null}))])),
 sections:Object.fromEntries(sections.map(s=>[s.id,records(p,d,s.id)])),
 associations:targets(d).map(t=>({targetId:t.id,catalogs:Object.fromEntries((['roles','artifacts','enablers','guides'] as const).map(k=>[k,links(p,d,t.id,k)])),additional:associated(p,d,t.id)})),
 authoringEdits:d.authoring?.edits??{},draft:d};
}
