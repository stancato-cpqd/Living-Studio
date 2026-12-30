import {isRemoved} from './model.ts';
import type {Draft,Json,Selection,ControlKind,ExtendedRecord} from './model.ts';
export type Row = Record<string,any>;
export type Official = {schemaVersion:1;processId:string;processVersion:string;name:string;processFields:Row;catalog:Row;semanticMacros:Row[];blocks:Record<string,Row>;extensions:Row;flow:Row|null;sourceFiles:Record<string,string>;guideText:Record<string,string>;raciFocus:Record<string,Row>;sha256:string;legacySha256?:string;previousSha256?:string;authoringRecords?:Record<string,(ExtendedRecord&{source?:Row})[]>};
export type Option={id:string;name:string};
export type Field={key:string;label:string;source:string;value:Json;options?:Option[];multiple?:boolean;template?:Json;readonly?:boolean;help?:string;rich?:boolean};
export type Group={name:string;fields:Field[]};
export type CatalogKind='roles'|'artifacts'|'enablers'|'guides'|'flow';
export type CatalogSelection={kind:CatalogKind;id:string};
const obj=(x:unknown):x is Row=>!!x&&typeof x==='object'&&!Array.isArray(x);
const rows=(x:unknown):Row[]=>Array.isArray(x)?x:[];
const named=(x:Row[])=>x.map(r=>({id:String(r.id),name:String(r.nome??r.title??r.name??r.id)}));
const str=(v:unknown)=>typeof v==='string'?v:'';
const sha=(v:unknown)=>typeof v==='string'&&/^[a-f0-9]{64}$/.test(v);
export type OfficialEntry={processId:string;processVersion:string;name:string;macroCount:number;sha256:string;package:string};
export interface OfficialRepository { list():Promise<OfficialEntry[]>;load(entry?:OfficialEntry):Promise<Official> }
export function validateOfficialCatalog(input:unknown):OfficialEntry[]{
 if(!obj(input)||input.schemaVersion!==1||!Array.isArray(input.processes)||!input.processes.length)throw Error('Catálogo de processos oficiais incompatível.');
 const ids=new Set<string>();return input.processes.map((e:unknown)=>{
  if(!obj(e)||!str(e.processId)||!str(e.processVersion)||!str(e.name)||!Number.isSafeInteger(e.macroCount)||e.macroCount<0||!sha(e.sha256)||e.package!=='packages/'+e.sha256+'.json'||ids.has(e.processId.toLowerCase()))throw Error('Entrada de processo oficial inválida.');
  ids.add(e.processId.toLowerCase());return e as OfficialEntry;
 });
}
export class StaticOfficialRepository implements OfficialRepository {
 private base:string;
 constructor(base:string=(import.meta as ImportMeta & {env?:{BASE_URL:string}}).env?.BASE_URL??'/'){this.base=base;}
 async list():Promise<OfficialEntry[]>{
  const r=await fetch(this.base+'official/catalog.json');if(!r.ok)throw Error('Catálogo oficial indisponível ('+r.status+').');return validateOfficialCatalog(await r.json());
 }
 async load(entry?:OfficialEntry):Promise<Official>{
  const read=async(path:string)=>{const r=await fetch(this.base+'official/'+path);if(!r.ok)throw Error('Pacote oficial indisponível ('+r.status+').');return r;};
  const m=entry??await (await read('manifest.json')).json();
  if(entry){validateOfficialCatalog({schemaVersion:1,processes:[entry]});}else if(!obj(m)||m.schemaVersion!==1||m.package!=='package.json'||!sha(m.sha256))throw Error('Manifesto oficial incompatível.');
  const bytes=await (await read(m.package)).arrayBuffer();
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(n=>n.toString(16).padStart(2,'0')).join('');
  if(hash!==m.sha256)throw Error('Integridade do pacote oficial inválida.');
  const p=JSON.parse(new TextDecoder().decode(bytes));if(p.processId!==m.processId||p.processVersion!==m.processVersion)throw Error('Revisão divergente.');
  return validatePackage({...p,sha256:hash});
 }
}
export function validatePackage(p:any):Official{
 if(!obj(p)||p.schemaVersion!==1||!str(p.processId)||!str(p.processVersion)||!str(p.name)||!sha(p.sha256)||!obj(p.catalog)||!obj(p.extensions)||!obj(p.blocks)||!obj(p.sourceFiles)||!obj(p.guideText)||!obj(p.raciFocus)||!Object.values(p.sourceFiles).every(sha)||!Array.isArray(p.semanticMacros)||!Array.isArray(p.catalog.macroatividades)||!Array.isArray(p.catalog.papeis)||!Array.isArray(p.catalog.artefatos))throw Error('Contrato de autoria incompatível.');
 const ids=new Set<string>([p.processId]);for(const m of p.catalog.macroatividades){if(!str(m.id)||!str(m.nome)||ids.has(m.id)||!Array.isArray(m.subatividades))throw Error('Macroatividade inválida.');ids.add(m.id);for(const a of m.subatividades){if(!str(a.id)||!str(a.nome)||ids.has(a.id))throw Error('Atividade inválida.');ids.add(a.id);}}
 for(const [k,e] of Object.entries(p.extensions)){if(e&&k!=='presentation'&&(!obj(e)||(e.processId??e.processo_id)!==p.processId||(e.processVersion??e.versao)!==p.processVersion))throw Error('Extensão de outra revisão: '+k);}
 return p as Official;
}
export function officialDraft(p:Official):Draft{
 const detailed=p.catalog.grafo_execucao?.bpmn_detalhado;
 return {format:'living-studio.create-experimental/3',id:p.processId,name:p.name,description:str(p.processFields.modelo_execucao),macros:p.catalog.macroatividades.map((m:Row)=>({id:m.id,name:m.nome,description:rows(p.semanticMacros).find(x=>x.macroatividade_id===m.id)?.objetivo_bloco_ids.map((id:string)=>str(p.blocks[id]?.texto)).filter(Boolean).join('\n')??'',activities:m.subatividades.map((a:Row)=>({id:a.id,name:a.nome,description:str(a.resultado_esperado)}))})),controls:detailed?.controls??[],transitions:rows(detailed?.flows).map(t=>({id:t.id,source:t.source,target:t.target,kind:t.kind,condition:t.kind==='conditional'?t.condition:''})),layout:detailed?.layout??[],authoring:{processId:p.processId,processVersion:p.processVersion,sha256:p.sha256,edits:{}}};
}
const catalogLabels:Record<CatalogKind,string>={roles:'Papéis',artifacts:'Artefatos',enablers:'Habilitadores',guides:'Guias e técnicas',flow:'Gestão do fluxo / Jira'};
export const catalogKinds=Object.keys(catalogLabels) as CatalogKind[];
export {catalogLabels};
export function catalogRows(p:Official,k:CatalogKind):Row[]{return rows(k==='roles'?p.catalog.papeis:k==='artifacts'?p.catalog.artefatos:k==='enablers'?p.extensions.enablers?.habilitadores:k==='guides'?p.extensions.guides?.guides:p.flow?.entities);}
export const optionRows=(p:Official,k:CatalogKind,d?:Draft)=>[...named(catalogRows(p,k).filter(r=>k==='flow'||!isRemoved(d,k,r.id))).map(o=>({...o,name:String(d?.authoring?.edits[k+'::'+o.id+'::'+(k==='guides'?'title':'nome')]??o.name)})),...(d?.catalogs?.records??[]).filter(r=>r.kind===k).map(r=>({id:r.id,name:r.name}))];
export function lookup(p:Official,id:string){for(const m of rows(p.catalog.macroatividades)){if(m.id===id)return {record:m,macro:m,activity:false};const a=rows(m.subatividades).find(a=>a.id===id);if(a)return {record:a,macro:m,activity:true};}return undefined;}
function f(scope:string,id:string,key:string,label:string,value:unknown,source:string,extra:Partial<Field>={}):Field{return {key:scope+'::'+id+'::'+key,label,value:(value??'') as Json,source,...extra};}
const options=(values:string[])=>values.map(id=>({id,name:id}));
export function fieldsFor(p:Official,s:Selection|CatalogSelection,d?:Draft):Group[]{
 const c=p.catalog,e=p.extensions,proc='process.json / catalogo';
 const roles=optionRows(p,'roles',d),artifacts=optionRows(p,'artifacts',d),guides=optionRows(p,'guides',d),enablers=optionRows(p,'enablers'),flow=optionRows(p,'flow',d),macros=named(rows(c.macroatividades).filter(m=>!isRemoved(d,'macro',m.id)));
 if(s.kind==='process')return [{name:'Metadados oficiais',fields:[f('process',p.processId,'modelo_execucao','Modelo de execução',p.processFields.modelo_execucao,'process.json / processo',{readonly:true}),f('process',p.processId,'regra_transicao','Regra de transição editorial',p.processFields.regra_transicao,'process.json / processo',{readonly:true})]}];
 if(s.kind==='control')return [];
 if(s.kind!=='macro'&&s.kind!=='activity'){
  const k=s.kind,record=catalogRows(p,k).find(x=>x.id===s.id);if(!record)return [];
  const source=k==='roles'||k==='artifacts'?proc:k==='enablers'?'enablers.json':k==='guides'?'guides.json':'Catálogo FLSA';
  const omit=new Set(['id','tipo_visual','interacoes','sourcePages','sourceNote','content','legacyIds','expectedName','kind','itemType','categoria_id','status_inventario','status_ficha']);
  const defaults:Record<string,Row>={artifacts:{finalidade:'',tipo:'',escopo:'',aplicabilidade:'',conteudo_minimo:[],criterios_suficiencia:[],representacoes:'',observacoes:'',referencias_processo:[]},enablers:{descricao:'',proposito:'',capacidades:[],beneficios:[],indicadores:[],orientacao:'',icone:'',tom:''},guides:{summary:'',keywords:[],sources:[],roleIds:[],artifactIds:[],showFlow:false}};
  const fs=Object.entries({...defaults[k],...record}).filter(([key,value])=>!omit.has(key)&&value!==null).map(([key,value])=>f(k,s.id,key,pretty(key),value,source,{readonly:/Id$|Ids$|_id$|_ids$|^relations$|^transitions$|^states$|^statusMappings$|^fields$/.test(key) && !['roleIds','artifactIds'].includes(key),...(key==='roleIds'?{options:roles,multiple:true}:key==='artifactIds'?{options:artifacts,multiple:true}:{})}));
  if(k==='guides')fs.push(f(k,s.id,'content_text','Conteúdo do guia (Markdown)',p.guideText[s.id]??'','Guia Markdown original'));
  if(k==='roles'&&e['role-profiles']?.descriptions?.[s.id])fs.push(f(k,s.id,'description','Descrição do papel',e['role-profiles'].descriptions[s.id],'role-profiles.json'));
  if(k==='enablers'){for(const method of rows(e['enabler-methods']?.metodos).filter(m=>m.habilitador===s.id)){for(const [key,value] of Object.entries(method).filter(([k])=>!['id','habilitador'].includes(k)))fs.push(f(k,s.id,'method:'+method.id+':'+key,method.nome+' · '+pretty(key),value,'enabler-methods.json'));}}
  if(k==='artifacts'){fs.push(f(k,s.id,'tipo_visual','Classificação visual',e['artifact-types']?.tipos?.[s.id]??'registro','artifact-types.json',{options:options(['registro','documento','diagrama','codigo','configuracao','evidencia','pacote','dados','ticket','outro'])}));const mapped=rows(p.flow?.references).filter(r=>r.targetKind==='artifact'&&r.targetId===s.id&&r.representation);fs.push(f(k,s.id,'jira','Representações Jira',mapped,'Catálogo FLSA / references',{readonly:true}));}
  return [{name:catalogLabels[k],fields:fs}];
 }
 const v=lookup(p,s.id);if(!v)return [];
 const {record,macro,activity}=v;const scope=s.kind,id=s.id;
 const sem=p.semanticMacros.find(m=>m.macroatividade_id===macro.id);const semA=sem?.subatividades.find((a:Row)=>a.atividade_id===id);
 const blockIds:string[]=activity?semA?.conteudo_bloco_ids??[]:[...(sem?.objetivo_bloco_ids??[]),...(sem?.responsabilidades_contextuais_bloco_ids??[])];
 const docField=(i:string,label:string)=>{const b=p.blocks[i];const segments=rows(b.trechos);return segments.length&& (segments.length>1||segments.some(r=>Object.keys(r).some(k=>k!=='texto'))) ? f(scope,id,'rich:'+i,label,segments.map(r=>({texto:r.texto??'',...((r.link||r.imagem_id)?{referencia:r.imagem_id?'Imagem incorporada':'Link preservado'}:{})})),'process.json / estrutura.blocos/'+i,{rich:true,help:'Edite cada trecho de texto. Links, imagens e formatação originais permanecem associados ao trecho.'}):f(scope,id,'block:'+i,label,b.texto,'process.json / estrutura.blocos/'+i);};
 const doc=blockIds.filter(i=>p.blocks[i]?.tipo==='paragrafo'&&str(p.blocks[i].texto)&&(!activity||p.blocks[i].texto!==record.resultado_esperado)&&(!activity||!p.blocks[i].texto.startsWith('Aplicabilidade:'))).map(i=>docField(i,'Orientação · '+i));
 const general=activity?[f(scope,id,'aplicabilidade_execucao','Aplicabilidade',record.aplicabilidade_execucao,proc,{options:options(['essencial_no_escopo','condicional'])}),f(scope,id,'nota_aplicabilidade','Nota de aplicabilidade',record.nota_aplicabilidade,proc),f(scope,id,'referencias_externas_contextuais','Referências externas contextuais',record.referencias_externas_contextuais,proc),...blockIds.filter(i=>str(p.blocks[i]?.texto).startsWith('Aplicabilidade:')).map(i=>docField(i,'Texto de aplicabilidade'))]:[f(scope,id,'natureza','Natureza',record.natureza,proc),f(scope,id,'escopo_execucao','Escopo de execução',record.escopo_execucao,proc)];
 const groups:Group[]=[{name:'Aplicabilidade e escopo',fields:general},{name:'Orientações do processo',fields:[...doc,f(scope,id,'novas_orientacoes','Orientações adicionais da minuta',[],'Minuta experimental',{template:''})]}];
 if(activity){
  const acc=e.raci?.accountable?.[id];const note=e.raci?.notes?.[id]??'';
  const links=rows(record.fluxo_artefatos).map(r=>{const art=rows(c.artefatos).find(a=>a.id===r.artefato_id);const i=rows(art?.interacoes).find(i=>i.atividade_id===id);return {...r,ocorrencias:i?.ocorrencias??[]};});
  groups.push({name:'Papéis e RACI',fields:[f(scope,id,'accountable','A — Responde pelo resultado',acc??'','raci/'+p.processVersion+'.json',{options:roles,help:'R e R* provêm das responsabilidades por operação dos artefatos. C e I podem ser editados em Propriedades formais.'}),f(scope,id,'raci_note','Nota da RACI',note,'raci/'+p.processVersion+'.json')]});
  groups.push({name:'Artefatos, entradas e resultados',fields:[f(scope,id,'artifactLinks','Vínculos e operações',links,'process.json / fluxo_artefatos e artefatos.interacoes',{template:{artefato_id:'',papeis_fluxo:['entrada'],ocorrencias:[{operacoes:['U'],condicional:false,papel_ids:[],contexto:'',por_operacao:[{operacao:'U',condicional:false,condicao:'',responsabilidades:[{papel_id:'',tipo:'executa'}]}]}]},help:'A direção informacional é independente da operação. Alterações são propostas conjuntas; a materialização bidirecional é futura.'}),f(scope,id,'classificacao_operacoes','Classificação normal ou alternativa (base)',Object.fromEntries(Object.entries(e['operation-flows']?.operations??{}).filter(([key])=>key.split('/')[1]===id)),'operation-flows/'+p.processVersion+'.json',{readonly:true}),f(scope,id,'transversais','Interações transversais',rows(c.interacoes_transversais).filter(r=>r.atividade_ids?.includes(id)),proc,{readonly:true})]});
 }else{
  groups.push({name:'Papéis e responsabilidades',fields:[f(scope,id,'papeis_contextuais','Papéis contextuais',record.papeis_contextuais??[],proc,{options:roles,multiple:true}),f(scope,id,'responsabilidades_contextuais','Responsabilidades contextuais',c.responsabilidades_contextuais_macro?.[id]??{},proc)]});
  groups.push({name:'Relações do fluxo oficial',fields:[f(scope,id,'grafo_relacoes','Relações de saída',rows(c.grafo_execucao?.relacoes).filter(r=>r.origem===id),proc+'/grafo_execucao',{template:{id:'',origem:id,destino:'',tipo:'sequencia',condicao:''}}),f(scope,id,'regras_mapa','Regras declaradas do mapa',rows(c.regras_mapa_macroatividades).filter(r=>r.macroatividade_id===id),proc,{readonly:true})]});
 }
 const gains=e.enablers?.ganhos?.[id]??{},orient=e.enablers?.orientacoes?.[id]??{};
 groups.push({name:'Habilitadores',fields:[...enablers.map(o=>f(scope,id,'gain:'+o.id,'Ganho · '+o.name,gains[o.id]??'','enablers.json / ganhos')),...(!activity?enablers.map(o=>f(scope,id,'orientation:'+o.id,'Apoio · '+o.name,orient[o.id]??'','enablers.json / orientacoes')):[])]});
 groups.push({name:'Guias e técnicas',fields:[f(scope,id,'guias','Guias vinculados',record.guias??[],proc,{options:guides,multiple:true})]});
 if(p.flow)groups.push({name:'Tickets Jira e gestão do fluxo',fields:[f(scope,id,'flow_contexts','Vínculos com entidades de fluxo',rows(p.flow.contexts).filter(r=>r.activityId===id),'Catálogo FLSA / contexts',{template:{activityId:id,entityId:'',description:''}})]});
 return groups;
}
export function pretty(k:string){const labels:Record<string,string>={nome:'Nome',title:'Título',description:'Descrição',descricao:'Descrição',artefato_id:'Artefato',papeis_fluxo:'Direção informacional',ocorrencias:'Ocorrências',operacoes:'Operações',operacao:'Operação',por_operacao:'Detalhes por operação',responsabilidades:'Responsabilidades',papel_id:'Papel',papel_ids:'Papéis participantes',condicao:'Condição',condicional:'Condicional',contexto:'Contexto',tipo:'Tipo',entityId:'Entidade de fluxo',activityId:'Atividade',origem:'Origem',destino:'Destino',id:'ID estável',finalidade:'Finalidade',aplicabilidade:'Aplicabilidade',conteudo_minimo:'Conteúdo mínimo',summary:'Resumo'};return labels[k]??k.replace(/([a-z])([A-Z])/g,'$1 $2').replaceAll('_',' ').replace(/^./,s=>s.toUpperCase());}
export function nestedOptions(p:Official,key:string,d?:Draft):Option[]|undefined{
 if(['artefato_id','artefato_ids','artifactIds'].includes(key))return optionRows(p,'artifacts',d);if(['papel_id','papel_ids','roleIds','papeis_contextuais'].includes(key))return optionRows(p,'roles',d);if(key==='entityId')return optionRows(p,'flow',d);
 if(['origem','destino','macroatividade_id'].includes(key))return named(rows(p.catalog.macroatividades));
 if(key==='papeis_fluxo')return options(['entrada','saida','intermediario','referencia_contextual']);if(key==='operacao'||key==='operacoes')return named(rows(p.catalog.operacoes));
 return undefined;
}
export function fieldValue(d:Draft,f:Field):Json{return d.authoring&&Object.hasOwn(d.authoring.edits,f.key)?d.authoring.edits[f.key]:f.value;}
export function validateField(p:Official,f:Field,value:Json,d?:Draft){
 if(f.readonly)throw Error('Campo somente de referência.');
 if(f.rich){const original=f.value;if(!Array.isArray(value)||!Array.isArray(original)||value.length!==original.length||value.some((v,i)=>!obj(v)||Array.isArray(v)||typeof v.texto!=='string'||v.texto.length>12000||JSON.stringify({...v,texto:''})!==JSON.stringify({...original[i] as Row,texto:''})))throw Error('Trechos ricos: mantenha a estrutura e as referências originais.');return;}
 const check=(v:Json,key:string,opts?:Option[])=>{
  if(opts){if(Array.isArray(v)){if(v.some(x=>typeof x!=='string'||!opts.some(o=>o.id===x))||new Set(v).size!==v.length)throw Error('Referência inválida ou repetida: '+pretty(key));}else if(typeof v!=='string'||!opts.some(o=>o.id===v))throw Error('Selecione uma referência válida: '+pretty(key));return;}
  if(Array.isArray(v)){if(v.length>500)throw Error('Lista muito extensa.');for(const x of v)check(x,key);}
  else if(obj(v)){for(const [k,x] of Object.entries(v))check(x as Json,k,nestedOptions(p,k,d));}
  else if(typeof v==='string'&&v.length>12000)throw Error('Texto muito longo.');
 };
 if(Array.isArray(f.value)!==Array.isArray(value)||obj(f.value)!==obj(value)||(!obj(f.value)&&!Array.isArray(f.value)&&typeof f.value!==typeof value))throw Error('Tipo de propriedade incompatível.');
 check(value,f.label,f.options);
 const groups=Array.isArray(value)?value.filter(obj):[];
 const unique=(key:string)=>{const xs=groups.map(x=>x[key]);if(xs.some(x=>typeof x!=='string'||!x.trim())||new Set(xs).size!==xs.length)throw Error('Identificadores vazios ou duplicados.');};
 if(f.key.endsWith('::artifactLinks')){unique('artefato_id');for(const a of groups){if(!a.papeis_fluxo?.length||!a.ocorrencias?.length)throw Error('Informe direção e ocorrência de cada artefato.');for(const o of a.ocorrencias){if(!o.operacoes?.length||!Array.isArray(o.por_operacao)||o.operacoes.some((op:string)=>!o.por_operacao.some((x:Row)=>x.operacao===op))||o.por_operacao.some((x:Row)=>!o.operacoes.includes(x.operacao)))throw Error('Operações e detalhes por operação devem corresponder.');}}}
 if(f.key.endsWith('::flow_contexts')){unique('entityId');if(groups.some(x=>x.activityId!==f.key.split('::')[1]||!str(x.description).trim()))throw Error('Informe descrição e mantenha a referência à atividade.');}
 if(f.key.endsWith('::grafo_relacoes')){unique('id');if(groups.some(x=>x.origem!==f.key.split('::')[1]||!['sequencia','habilitacao','acionamento','consolidacao','retorno','ciclo'].includes(x.tipo)))throw Error('Origem ou tipo de relação inválido.');}
}
export function setField(d:Draft,p:Official,f:Field,value:Json):Draft{
 validateOfficialIdentity(d,p);validateField(p,f,value,d);const edits={...d.authoring!.edits};if(JSON.stringify(value)===JSON.stringify(f.value))delete edits[f.key];else edits[f.key]=value;const next={...d,authoring:{...d.authoring!,edits}};validateOfficialDraft(next,p);return next;
}
function validateOfficialIdentity(d:Draft,p:Official){if(!d.authoring||d.authoring.processId!==p.processId||d.authoring.processVersion!==p.processVersion||d.authoring.sha256!==p.sha256&&d.authoring.sha256!==p.legacySha256&&d.authoring.sha256!==p.previousSha256)throw Error('Minuta vinculada a outro pacote/revisão.');}
export function validateOfficialDraft(d:Draft,p:Official,onIssue?:(error:unknown,key:string)=>void){
 validateOfficialIdentity(d,p);const base=officialDraft(p);
 const currentMacros=new Set(d.macros.map(m=>m.id)),currentActivities=new Set(d.macros.flatMap(m=>m.activities.map(a=>a.id)));
 for(const m of base.macros){if(!currentMacros.has(m.id)!==isRemoved(d,'macro',m.id))throw Error('Remoção de macroatividade oficial exige análise de referências.');for(const a of m.activities)if(!currentActivities.has(a.id)!==isRemoved(d,'activity',a.id))throw Error('Remoção de atividade oficial exige análise de referências.');}
 for(const r of d.authoring?.removed??[]){const known=r.kind==='macro'?base.macros.some(m=>m.id===r.id):r.kind==='activity'?base.macros.some(m=>m.activities.some(a=>a.id===r.id)):catalogRows(p,r.kind).some(x=>x.id===r.id);if(!known)throw Error('Exclusão não pertence à fonte oficial: '+r.id);}

 const all=[...base.macros.flatMap(m=>[...(!isRemoved(d,'macro',m.id)?fieldsFor(p,{kind:'macro',id:m.id},d):[]),...m.activities.filter(a=>!isRemoved(d,'activity',a.id)).flatMap(a=>fieldsFor(p,{kind:'activity',id:a.id},d))]),...catalogKinds.flatMap(k=>catalogRows(p,k).filter(r=>k==='flow'||!isRemoved(d,k,r.id)).flatMap(r=>fieldsFor(p,{kind:k,id:r.id},d)))].flatMap(g=>g.fields);const map=new Map(all.map(f=>[f.key,f]));
 const rels=all.filter(f=>f.key.endsWith('::grafo_relacoes')).flatMap(f=>fieldValue(d,f) as Row[]);if(new Set(rels.map(r=>r.id)).size!==rels.length)throw Error('ID de relação repetido entre macroatividades.');
 for(const [key,value] of Object.entries(d.authoring!.edits)){try{const f=map.get(key);if(!f)throw Error('Propriedade não reconhecida: '+key);validateField(p,f,value,d);}catch(e){if(!onIssue)throw e;onIssue(e,key);}}
}
export function officialProtected(p:Official,s:Selection){return (s.kind==='macro'||s.kind==='activity')&&!!lookup(p,s.id);}
export function officialBpmn(p:Official|null,d:Draft,graph?:Row):Draft{
 const b=graph??p?.catalog.grafo_execucao?.bpmn;const activities:Draft['macros'][0]['activities']=[],controls:Draft['controls']=[],layout:Draft['layout']=[];
 const kinds:Record<string,ControlKind>={startEvent:'start',endEvent:'end',exclusiveGateway:'decision'};
 for(const n of rows(b?.nodes)){const name=n.label??d.macros.find(m=>m.id===n.macro)?.name??n.id;const kind=n.kind==='parallelGateway'?(n.direction==='Converging'?'parallel-join':'parallel-split'):kinds[n.kind];if(kind)controls.push({id:n.id,name,description:'',kind,macroId:null});else activities.push({id:n.id,name,description:''});layout.push({id:n.id,x:n.column*280,y:n.row*145});}
 return {format:'living-studio.create-experimental/3',id:d.id+'-bpmn',name:'BPMN macro da minuta',description:'',macros:[{id:'@bpmn',name:'Fluxo macro formal',description:'',activities}],controls,layout,transitions:rows(b?.flows).map((r,i)=>({id:'bpmn-'+i,source:r.source,target:r.target,kind:r.condition?.trim().toLocaleLowerCase()==='senão'?'otherwise':r.condition?'conditional':'direct',condition:r.condition?.trim().toLocaleLowerCase()==='senão'?'':r.condition??''}))};
}
