import {catalogTypes,parseDraft,isRemoved,type CatalogType,type CatalogRecord,type CatalogLink,type Draft,type Json} from './model.ts';
import {catalogRows,lookup,fieldsFor,fieldValue,type Official,type Row} from './official.ts';
import {records,sections,detailForCatalog} from './extended.ts';
export const labels:Record<CatalogType,string>={enablers:'Habilitadores',roles:'Papéis',artifacts:'Artefatos',guides:'Guias e técnicas'};
export const singular:Record<CatalogType,string>={enablers:'habilitador',roles:'papel',artifacts:'artefato',guides:'guia'};
export type Entry=CatalogRecord&{official:boolean};
const state=(d:Draft)=>d.catalogs??{records:[],links:[]};
const recordField=(p:Official,d:Draft,kind:CatalogType,id:string,key:string)=>{const f=fieldsFor(p,{kind,id}).flatMap(g=>g.fields).find(f=>f.key.endsWith('::'+key));return f?fieldValue(d,f):undefined;};
export function entries(p:Official|null,d:Draft,kind:CatalogType):Entry[]{
 return [...(p?catalogRows(p,kind).filter(r=>!isRemoved(d,kind,r.id)).map(r=>({kind,id:r.id,name:String(recordField(p,d,kind,r.id,kind==='guides'?'title':'nome')??r.nome??r.title??r.id),description:String(recordField(p,d,kind,r.id,'descricao')??recordField(p,d,kind,r.id,'description')??r.summary??r.finalidade??''),content:'',official:true})):[]),...state(d).records.filter(r=>r.kind===kind).map(r=>({...r,official:false}))];
}
const target=(d:Draft,id:string)=>d.macros.find(m=>m.id===id||m.activities.some(a=>a.id===id));
function sourceField(p:Official,d:Draft,id:string,key:string):Json|undefined{const r=lookup(p,id);if(!r)return;const f=fieldsFor(p,{kind:r.activity?'activity':'macro',id}).flatMap(g=>g.fields).find(f=>f.key.endsWith('::'+key));return f?fieldValue(d,f):undefined;}
export function enablerContext(p:Official|null,d:Draft,id:string,eid:string):string{
 if(!p)return '';const e=p.extensions.enablers;const r=lookup(p,id);if(!r)return '';
 if(e?.orientacoes_processo?.[id]?.[eid])return 'Orientação disponível na seção Orientações do processo.';
 if(eid==='ai-assisted'&&r.activity){const sm=p.semanticMacros.find(m=>m.macroatividade_id===r.macro.id)?.subatividades.find((a:Row)=>a.atividade_id===id);if(sm?.conteudo_bloco_ids?.some((b:string)=>String(p.blocks[b]?.texto??'').startsWith('Apoio AI-Assisted:')))return 'Apoio descrito nas Orientações do processo.';}
 return String(sourceField(p,d,id,'orientation:'+eid)??'');
}
function baseLinks(p:Official|null,d:Draft,id:string,kind:CatalogType):CatalogLink[]{
 if(!p||!lookup(p,id))return [];
 if(kind==='enablers')return catalogRows(p,kind).flatMap(r=>{const gain=String(sourceField(p,d,id,'gain:'+r.id)??'');const guidance=String(p.extensions.enablers?.orientacoes?.[id]?.[r.id]??'');return gain||guidance||enablerContext(p,d,id,r.id)?[{entityId:r.id,description:gain||guidance}]:[];});
 if(kind==='guides')return ((sourceField(p,d,id,'guias')??[]) as string[]).map(entityId=>({entityId,description:''}));
 if(kind==='artifacts'&&!lookup(p,id)?.activity)return (p.catalog.associacoes_autoria?.find((r:Row)=>r.targetId===id)?.catalogs?.artifacts??[]).filter((r:Row)=>r.detail);
 if(kind==='artifacts')return ((sourceField(p,d,id,'artifactLinks')??[]) as Row[]).map(r=>({entityId:r.artefato_id,description:'',detail:r as Json}));
 const context=(sourceField(p,d,id,'responsabilidades_contextuais')??{}) as Record<string,string>;
 const ids=new Set([...(sourceField(p,d,id,'papeis_contextuais')??[]) as string[],...Object.keys(context)]);
 return [...ids].map(entityId=>({entityId,description:context[entityId]??''}));
}
export function requiredRoles(p:Official|null,d:Draft,id:string):Map<string,string>{
 const result=new Map<string,string>();const extra=d.extended?.records.find(r=>r.section==='activityDetails'&&r.id===id)?.fields;const a=extra?.accountable??(p&&sourceField(p,d,id,'accountable'));if(typeof a==='string'&&a)result.set(a,'A — responde pelo resultado');for(const [key,label] of [['consulted','C — consultado'],['informed','I — informado']])for(const r of (Array.isArray(extra?.[key])?extra![key] as string[]:p?.extensions.raci?.[key]?.[id]??[]))if(!result.has(r))result.set(r,label);
 for(const link of links(p,d,id,'artifacts')){const detail=link.detail as Row|undefined;for(const o of detail?.ocorrencias??[]){for(const role of o.papel_ids??[])if(!result.has(role))result.set(role,'Participa de operação');for(const op of o.por_operacao??[])for(const r of op.responsabilidades??[])if(r.papel_id&&!result.has(r.papel_id))result.set(r.papel_id,'Responsabilidade por operação');}}
 return result;
}
export function links(p:Official|null,d:Draft,id:string,kind:CatalogType):CatalogLink[]{
 const saved=p?.catalog.associacoes_autoria?.find((r:Row)=>r.targetId===id);
 const notes=new Map<string,string>((saved?.catalogs?.[kind]??[]).map((r:Row)=>[r.entityId,r.description??'']));
 const list=state(d).links.find(l=>l.targetId===id&&l.kind===kind)?.items??baseLinks(p,d,id,kind).map(l=>kind!=='enablers'&&notes.has(l.entityId)?{...l,description:notes.get(l.entityId)!}:l);
 if(kind!=='roles')return list;
 return [...list,...[...requiredRoles(p,d,id)].filter(([id])=>!list.some(l=>l.entityId===id)).map(([entityId])=>({entityId,description:''}))];
}
const contains=(x:unknown,id:string):boolean=>x===id||!!x&&typeof x==='object'&&(Object.hasOwn(x,id)||Object.values(x).some(v=>contains(v,id)));
export function validateCatalogs(d:Draft,p:Official|null,onIssue?:(error:unknown,context:{kind:CatalogType;id:string;targetId?:string})=>void){
 parseDraft(JSON.stringify(d));
 const known=Object.fromEntries(catalogTypes.map(k=>[k,new Set(entries(p,d,k).map(r=>r.id))])) as Record<CatalogType,Set<string>>;
 for(const r of state(d).records)if(p&&catalogRows(p,r.kind).some(x=>x.id===r.id))throw Error('ID de catálogo colide com a fonte oficial.');
 if(d.authoring?.removed?.length)for(const m of d.macros)for(const t of [m,...m.activities])for(const k of catalogTypes)for(const l of links(p,d,t.id,k))if(!known[k].has(l.entityId))throw Error('Referência remanescente: '+t.name+' / '+l.entityId);
 for(const group of state(d).links)for(const l of group.items){try{
  if(!known[group.kind].has(l.entityId))throw Error('Referência de catálogo inexistente: '+l.entityId);
  if(group.kind==='artifacts'){
   const a=l.detail as Row|undefined;if(!a||a.artefato_id!==l.entityId||!Array.isArray(a.papeis_fluxo)||!a.papeis_fluxo.length||a.papeis_fluxo.some((x:string)=>!['entrada','saida','intermediario','referencia_contextual'].includes(x))||new Set(a.papeis_fluxo).size!==a.papeis_fluxo.length||!Array.isArray(a.ocorrencias)||!a.ocorrencias.length)throw Error('Informe direção e operações do artefato.');
   for(const o of a.ocorrencias){if(!Array.isArray(o.operacoes)||!o.operacoes.length||o.operacoes.some((x:string)=>!['C','A','U','V','P'].includes(x))||new Set(o.operacoes).size!==o.operacoes.length||!Array.isArray(o.por_operacao)||o.por_operacao.length!==o.operacoes.length||o.operacoes.some((x:string)=>o.por_operacao.filter((r:Row)=>r.operacao===x).length!==1))throw Error('Operações e detalhes devem corresponder.');for(const id of [...(o.papel_ids??[]),...o.por_operacao.flatMap((r:Row)=>(r.responsabilidades??[]).map((x:Row)=>x.papel_id))])if(!known.roles.has(id))throw Error('Papel inexistente na operação: '+id);}
  }else if(l.detail!==undefined)throw Error('Detalhe não suportado nesta associação.');
 }catch(e){if(!onIssue)throw e;onIssue(e,{kind:group.kind,id:l.entityId,targetId:group.targetId});}}
}
export function saveRecord(p:Official|null,d:Draft,r:CatalogRecord):Draft{
 if(!r.name.trim()||!r.id.trim())throw Error('Informe nome e ID.');if(p&&catalogRows(p,r.kind).some(x=>x.id===r.id))throw Error('ID pertence ao catálogo oficial.');
 const records=state(d).records.filter(x=>!(x.kind===r.kind&&x.id===r.id));const next={...d,catalogs:{...state(d),records:[...records,{...r,name:r.name.trim()}]}};validateCatalogs(next,p);return next;
}
export function removeRecord(p:Official|null,d:Draft,kind:CatalogType,id:string):Draft{
 if(!state(d).records.some(r=>r.kind===kind&&r.id===id))throw Error('Registro oficial protegido.');
 if(state(d).links.some(g=>g.items.some(l=>g.kind===kind&&l.entityId===id||kind==='roles'&&contains(l.detail,id)))||contains(d.authoring?.edits,id))throw Error('Desassocie o registro de todas as atividades antes de excluí-lo.');
 const section=detailForCatalog(kind);
 // Check effective (including derived RACI, relevance and nested records), not
 // just persisted link overlays. Own details disappear together with the record.
 const usedBy=d.macros.flatMap(m=>[m,...m.activities]).filter(t=>links(p,d,t.id,kind).some(l=>l.entityId===id));
 const other=sections.flatMap(s=>records(p,d,s.id)).find(r=>(r.section!==section||r.id!==id)&&contains(r.fields,id));
 if(usedBy.length||other)throw Error('Desassocie o registro antes de excluí-lo: '+(usedBy[0]?.name??other?.name));const next={...d,...(d.extended?{extended:{...d.extended,records:d.extended.records.filter(r=>r.section!==section||r.id!==id)}}:{}),catalogs:{...state(d),records:state(d).records.filter(r=>r.kind!==kind||r.id!==id)}};validateCatalogs(next,p);return next;
}
export function saveLinks(p:Official|null,d:Draft,id:string,kind:CatalogType,items:CatalogLink[]):Draft{
 if(!target(d,id))throw Error('Atividade não encontrada.');
 if(kind==='enablers'&&p&&Object.keys(p.extensions.enablers?.orientacoes_processo?.[id]??{}).some(eid=>!items.some(l=>l.entityId===eid)))throw Error('Remova primeiro a referência formal à orientação do habilitador.');
 if(kind==='roles'&&[...requiredRoles(p,d,id).keys()].some(r=>!items.some(l=>l.entityId===r)))throw Error('O papel ainda é necessário na RACI ou em uma operação de artefato.');
 const next={...d,catalogs:{...state(d),links:[...state(d).links.filter(g=>g.targetId!==id||g.kind!==kind),{targetId:id,kind,items}]}};
 validateCatalogs(next,p);return next;
}
export function defaultArtifact(id:string,direction:string,op:string):Json{return {artefato_id:id,papeis_fluxo:[direction],ocorrencias:[{operacoes:[op],condicional:false,papel_ids:[],contexto:'',por_operacao:[{operacao:op,condicional:false,condicao:'',responsabilidades:[]}]}]};}
