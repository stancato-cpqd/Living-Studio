import {catalogTypes,controlLabels,type Draft,type Selection,type CatalogType} from './model.ts';
import {catalogRows,catalogLabels,fieldsFor,fieldValue,pretty,type Official,type CatalogSelection} from './official.ts';
import {links} from './catalogs.ts';
import {associated,records,sectionById} from './extended.ts';

export type ReviewTarget={kind:'selection';selection:Selection}|{kind:'catalog';selection:CatalogSelection}|{kind:'extended';section:string;id:string}|{kind:'transition';id:string};
type Values=Record<string,unknown>;
export type ReviewField={label:string;before:unknown;after:unknown};
export type ReviewChange={id:string;group:string;title:string;context:string;type:'add'|'edit'|'remove';fields:ReviewField[];target?:ReviewTarget};
type Snapshot={id:string;group:string;title:string;context:string;values:Values;target?:ReviewTarget};
const key=(...parts:string[])=>JSON.stringify(parts);
function canonical(value:unknown):unknown {
 if(Array.isArray(value))return value.map(canonical);
 if(value&&typeof value==='object')return Object.fromEntries(Object.entries(value).sort(([a],[b])=>a.localeCompare(b)).map(([k,v])=>[k,canonical(v)]));
 return value;
}
const equal=(a:unknown,b:unknown)=>JSON.stringify(canonical(a))===JSON.stringify(canonical(b));
const union=<T,>(a:Iterable<T>,b:Iterable<T>)=>new Set([...a,...b]);
const byId=<T extends {id:string},>(rows:T[])=>new Map(rows.map(r=>[r.id,r]));
const sel=(selection:Selection):ReviewTarget=>({kind:'selection',selection});
const cat=(kind:CatalogSelection['kind'],id:string):ReviewTarget=>({kind:'catalog',selection:{kind,id}});
const ext=(section:string,id:string):ReviewTarget=>({kind:'extended',section,id});
const detailCatalog:Record<string,CatalogType>={roleDetails:'roles',artifactDetails:'artifacts',enablerDetails:'enablers',guideDetails:'guides'};
const nodeMap=(d:Draft)=>new Map(d.macros.flatMap(m=>[[m.id,m.name] as const,...m.activities.map(a=>[a.id,a.name] as const)]).concat(d.controls.map(c=>[c.id,c.name] as const)));
const nodeTarget=(d:Draft,id:string):ReviewTarget|undefined=>d.macros.some(m=>m.id===id)?sel({kind:'macro',id}):d.macros.some(m=>m.activities.some(a=>a.id===id))?sel({kind:'activity',id}):d.controls.some(c=>c.id===id)?sel({kind:'control',id}):undefined;
const labels:Record<string,string>={name:'Nome',description:'Descrição',content:'Conteúdo',entityId:'Registro',recordId:'Registro',detail:'Detalhes do vínculo',categoryId:'Categoria',activityIds:'Atividades',primaryRoleIds:'Papéis principais',secondaryRoleIds:'Papéis complementares',primaryArtifactIds:'Artefatos principais',secondaryArtifactIds:'Artefatos complementares',sourceId:'Origem',targetId:'Destino',roleIds:'Papéis',artifactIds:'Artefatos',templateIds:'Templates',referenceIds:'Referências'};
export const reviewLabel=(k:string)=>labels[k]??pretty(k.replace(/([a-z])([A-Z])/g,'$1_$2'));
function labeled(v:Values):Values{
 const out:Values={};for(const [k,val] of Object.entries(v)){const label=reviewLabel(k);out[Object.hasOwn(out,label)?label+' ('+k+')':label]=val;}return out;
}
const object=(v:unknown):v is Values=>!!v&&typeof v==='object'&&!Array.isArray(v);
function keyed(rows:unknown[]):Map<string,unknown>|undefined{
 const map=new Map<string,unknown>();
 for(const r of rows){
  if(!object(r))return;
  const id=['id','artefato_id','entityId','papel_id','operacao','recordId'].map(k=>r[k]).find(x=>typeof x==='string'&&x);
  if(typeof id!=='string'||map.has(id))return;
  map.set(id,r);
 }
 return map;
}
function compareField(label:string,before:unknown,after:unknown,depth=0):ReviewField[]{
 if(equal(before,after))return [];
 if(depth<4&&object(before)&&object(after)){
  const keys=[...union(Object.keys(before),Object.keys(after))];
  return keys.flatMap(k=>{const l=reviewLabel(k);return compareField(label+' › '+l+(keys.filter(x=>reviewLabel(x)===l).length>1?' ('+k+')':''),before[k],after[k],depth+1);});
 }
 if(depth<4&&Array.isArray(before)&&Array.isArray(after)){
  const a=keyed(before),b=keyed(after);
  if(a&&b){
   const fields=[...union(a.keys(),b.keys())].flatMap(id=>compareField(label+' › '+id,a.get(id),b.get(id),depth+1));
   const sameOrder=[...a.keys()].filter(id=>b.has(id)).join('\0')===[...b.keys()].filter(id=>a.has(id)).join('\0');
   if(!sameOrder)fields.push({label:label+' › Ordem',before:[...a.keys()],after:[...b.keys()]});
   if(fields.length)return fields;
  }
 }
 return [{label,before,after}];
}

/** Compare effective saved values, never mutation history or positions in arrays as identities. */
export function reviewChanges(base:Draft,d:Draft,p:Official|null):ReviewChange[]{
 const result:ReviewChange[]=[];
 const names=nodeMap(base),current=nodeMap(d);
 const name=(id:string)=>current.get(id)??names.get(id)??id;
 const references=new Map<string,string>();
 for(const kind of catalogTypes){
  for(const r of p?catalogRows(p,kind):[])references.set(key(kind,r.id),String(r.nome??r.title??r.id));
  for(const r of [...base.catalogs?.records??[],...d.catalogs?.records??[]].filter(r=>r.kind===kind))references.set(key(kind,r.id),r.name);
 }
 const catalogName=(kind:CatalogType,id:string)=>references.get(key(kind,id))??id;
 function compare(a:Snapshot|undefined,b:Snapshot|undefined){
  const r=b??a;if(!r)return;
  const fields:ReviewField[]=[];
  for(const label of union(Object.keys(a?.values??{}),Object.keys(b?.values??{}))){
   const before=a?.values[label],after=b?.values[label];
   fields.push(...compareField(label,before,after));
  }
  if(!fields.length)return;
  result.push({id:r.id,group:r.group,title:r.title,context:r.context,type:!a?'add':!b?'remove':'edit',fields,target:b?.target});
 }
 function compareRows(a:Snapshot[],b:Snapshot[]){
  const old=byId(a),next=byId(b);
  for(const id of union(old.keys(),next.keys()))compare(old.get(id),next.get(id));
 }
 // Only relative order among common siblings counts as a reorder.
 const commonOrder=(a:string[],b:string[])=>[a.filter(x=>b.includes(x)),b.filter(x=>a.includes(x))];
 const [oldMacros,newMacros]=commonOrder(base.macros.map(m=>m.id),d.macros.map(m=>m.id));
 function structure(x:Draft,order:string[],other:Draft):Snapshot[]{
  return [
   {id:key('process',x.id),group:'Processo',title:x.name,context:x.id,values:{Nome:x.name,Descrição:x.description},target:sel({kind:'process'})},
   ...x.macros.flatMap(m=>{
    const otherMacro=other.macros.find(mm=>mm.id===m.id);
    const [activityOrder]=commonOrder(m.activities.map(a=>a.id),otherMacro?.activities.map(a=>a.id)??[]);
    return [
     {id:key('macro',m.id),group:'Macroatividades',title:m.name,context:m.id,values:{Nome:m.name,Descrição:m.description,...(order.includes(m.id)?{'Ordem entre macroatividades existentes':order.indexOf(m.id)+1}:{})},target:sel({kind:'macro',id:m.id})},
     ...m.activities.map(a=>({id:key('activity',a.id),group:'Atividades',title:a.name,context:m.name+' · '+a.id,values:{Nome:a.name,Descrição:a.description,Macroatividade:m.id,...(activityOrder.includes(a.id)?{'Ordem entre atividades existentes':activityOrder.indexOf(a.id)+1}:{})},target:sel({kind:'activity',id:a.id})})),
    ];
   }),
   ...x.controls.map(c=>({id:key('control',c.id),group:'Fluxo de execução',title:c.name,context:'Evento ou controle · '+c.id,values:{Nome:c.name,Descrição:c.description,Tipo:controlLabels[c.kind],Macroatividade:c.macroId},target:sel({kind:'control',id:c.id})})),
   ...x.transitions.map(t=>({id:key('transition',t.id),group:'Fluxo de execução',title:name(t.source)+' → '+name(t.target),context:'Transição · '+t.id,values:{Origem:t.source,Destino:t.target,Tipo:({direct:'Direta',conditional:'Condicional',otherwise:'Caso contrário'})[t.kind],Condição:t.condition},target:{kind:'transition',id:t.id} as ReviewTarget})),
   ...x.layout.map(l=>({id:key('position',l.id),group:'Apresentação',title:name(l.id),context:'Posição no canvas · '+l.id,values:{X:l.x,Y:l.y},target:nodeTarget(x,l.id)})),
  ];
 }
 compareRows(structure(base,oldMacros,d),structure(d,newMacros,base));
 const localCatalog=(x:Draft):Snapshot[]=>(x.catalogs?.records??[]).map(r=>({id:key('catalog',r.kind,r.id),group:catalogLabels[r.kind],title:r.name,context:r.id,values:{Nome:r.name,Descrição:r.description,Conteúdo:r.content},target:cat(r.kind,r.id)}));
 compareRows(localCatalog(base),localCatalog(d));
 if(p)for(const kind of catalogTypes){const rows=catalogRows(p,kind);const snap=(x:Draft):Snapshot[]=>rows.filter(r=>!x.authoring?.removed?.some(m=>m.kind===kind&&m.id===r.id)).map(r=>({id:key('catalog',kind,r.id),group:catalogLabels[kind],title:catalogName(kind,r.id),context:r.id,values:{Nome:catalogName(kind,r.id)},target:cat(kind,r.id)}));compareRows(snap(base),snap(d));}
 // Official edits are sparse overrides; use the source value, not absence of an override.
 const editKeys=union(Object.keys(base.authoring?.edits??{}),Object.keys(d.authoring?.edits??{}));
 const propertyGroups=new Map<string,string[]>();
 for(const k of editKeys){const [scope,id]=k.split('::');const group=key(scope,id);propertyGroups.set(group,[...propertyGroups.get(group)??[],k]);}
 for(const [group,keys] of propertyGroups){
  const [scope,id]=JSON.parse(group) as [string,string];
  const selection=scope==='process'?{kind:'process'} as const:{kind:scope,id} as Selection|CatalogSelection;
  const fs=p?fieldsFor(p,selection,base).flatMap(g=>g.fields):[];
  const before:Values={},after:Values={};
  for(const k of keys){
   const f=fs.find(f=>f.key===k);const label=f?.label??reviewLabel(k.split('::').slice(2).join('::'));
   // Keep distinct fields even if their presentation labels happen to coincide.
   const unique=Object.hasOwn(before,label)?label+' · '+k.split('::').at(-1):label;
   before[unique]=f?fieldValue(base,f):base.authoring?.edits[k];
   after[unique]=f?fieldValue(d,f):d.authoring?.edits[k];
  }
  const catalog=scope in catalogLabels;
  const title=catalog?(scope==='flow'?p&&catalogRows(p,'flow').find(r=>r.id===id)?.title:catalogName(scope as CatalogType,id))??id:scope==='process'?d.name:name(id);
  const target=catalog?(scope==='flow'?ext('flowEntities',id):cat(scope as CatalogType,id)):sel(selection as Selection);
  const shared={id:key('properties',scope,id),group:catalog?catalogLabels[scope as keyof typeof catalogLabels]:scope==='process'?'Processo':scope==='macro'?'Macroatividades':'Atividades',title,context:'Propriedades oficiais · '+id,target};
  compare({...shared,values:before},{...shared,values:after});
 }
 // Compare actual relationships against official defaults, not whole override arrays.
 const linkGroups=union((base.catalogs?.links??[]).map(l=>key(l.targetId,l.kind)),(d.catalogs?.links??[]).map(l=>key(l.targetId,l.kind)));
 for(const group of linkGroups){
  const [id,kind]=JSON.parse(group) as [string,CatalogType];
  const snapshot=(x:Draft):Snapshot[]=>links(p,x,id,kind).map(l=>({id:key('link',id,kind,l.entityId),group:'Relacionamentos',title:name(id)+' · '+catalogName(kind,l.entityId),context:catalogLabels[kind]+' · '+id+' / '+l.entityId,values:{Registro:l.entityId,Descrição:l.description,'Detalhes do vínculo':l.detail},target:nodeTarget(x,id)}));
  compareRows(snapshot(base),snapshot(d));
 }
 const extendedSections=union((base.extended?.records??[]).map(r=>r.section),(d.extended?.records??[]).map(r=>r.section));
 for(const section of extendedSections){
  const touched=union((base.extended?.records??[]).filter(r=>r.section===section).map(r=>r.id),(d.extended?.records??[]).filter(r=>r.section===section).map(r=>r.id));
  const def=sectionById(section);
  const snapshot=(x:Draft):Snapshot[]=>records(p,x,section).filter(r=>touched.has(r.id)).map(r=>{
   const target=detailCatalog[section]?cat(detailCatalog[section],r.id):section==='processSettings'?sel({kind:'process'}):['activityDetails','relevance','operationClassification'].includes(section)?nodeTarget(x,r.id):ext(section,r.id);
   return {id:key('extended',section,r.id),group:detailCatalog[section]?catalogLabels[detailCatalog[section]]:section==='processSettings'?'Processo':section==='activityDetails'||section==='relevance'?'Atividades':def?.area==='presentation'?'Apresentação':def?.area==='governance'?'Governança':def?.area==='flow'?'Gestão de fluxo':def?.label??section,title:r.name,context:(def?.label??section)+' · '+r.id,values:{'Nome do registro':r.name,...labeled(r.fields)},target};
  });
  compareRows(snapshot(base),snapshot(d));
 }
 const linkedTargets=union((base.extended?.links??[]).map(l=>l.targetId),(d.extended?.links??[]).map(l=>l.targetId));
 for(const id of linkedTargets){
  const snapshot=(x:Draft):Snapshot[]=>associated(p,x,id).map(l=>({id:key('extended-link',id,l.section,l.recordId),group:'Relacionamentos',title:name(id)+' · '+(records(p,x,l.section).find(r=>r.id===l.recordId)?.name??l.recordId),context:(sectionById(l.section)?.label??l.section)+' · '+id+' / '+l.recordId,values:{Registro:l.recordId,Descrição:l.description},target:nodeTarget(x,id)}));
  compareRows(snapshot(base),snapshot(d));
 }
 return result;
}
