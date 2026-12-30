export type Activity = { id: string; name: string; description: string };
export type Macro = Activity & { activities: Activity[] };
export type TransitionKind = 'direct' | 'conditional' | 'otherwise';
export type Transition = { id:string; source:string; target:string; kind:TransitionKind; condition:string };
export type TransitionInput = Omit<Transition,'id'>;
export type ControlKind = 'start'|'end'|'decision'|'parallel-split'|'parallel-join';
export type Control = Activity & { kind:ControlKind; macroId:string|null };
export type Position = { id:string; x:number; y:number };
export type Json = null|boolean|number|string|Json[]|{[key:string]:Json};
export type Removal = {kind:CatalogType|'macro'|'activity';id:string};
export type Authoring = {removed?:Removal[];processId:string;processVersion:string;sha256:string;edits:Record<string,Json>};
export type CatalogType = "enablers"|"roles"|"artifacts"|"guides";
export type CatalogRecord = {kind:CatalogType;id:string;name:string;description:string;content:string};
export type CatalogLink = {entityId:string;description:string;detail?:Json};
export type CatalogState = {records:CatalogRecord[];links:{targetId:string;kind:CatalogType;items:CatalogLink[]}[]};
export const catalogTypes:CatalogType[]=["enablers","roles","artifacts","guides"];
export type ExtendedRecord={section:string;id:string;name:string;fields:Record<string,Json>};
export type ExtendedState={records:ExtendedRecord[];links:{targetId:string;section:string;recordId:string;description:string;removed?:boolean}[]};
export type Draft = { format: 'living-studio.create-experimental/3'; id: string; name: string; description: string; macros: Macro[]; transitions:Transition[]; controls:Control[]; layout:Position[]; authoring?:Authoring; catalogs?:CatalogState; extended?:ExtendedState };
export const isRemoved=(d:Draft|undefined,kind:Removal['kind'],id:string)=>!!d?.authoring?.removed?.some(r=>r.kind===kind&&r.id===id);
export type Selection = { kind:'process' } | { kind:'macro'; id:string } | { kind:'activity'; id:string } | { kind:'control'; id:string };
export type History = { past: Draft[]; current: Draft; future: Draft[] };
const format = 'living-studio.create-experimental/3' as const;
const v2 = 'living-studio.create-experimental/2';
const legacy = 'living-studio.create-experimental/1';
const id = () => crypto.randomUUID();
export const blank = (): Draft => ({format,id:id(),name:'Novo processo',description:'',macros:[],transitions:[],controls:[],layout:[]});
export const example = (): Draft => {const d:Draft=({format,id:'oficina-demonstracao',name:'Manutenção de bicicletas',description:'Exemplo fictício de estrutura de processo, da recepção à entrega da bicicleta.',macros:[
{id:'m-receber',name:'Receber bicicleta',description:'Entender a necessidade e registrar o atendimento.',activities:[
{id:'a-registrar',name:'Registrar atendimento',description:'Registrar os dados necessários e a solicitação do cliente.'},
{id:'a-inspecionar',name:'Inspecionar bicicleta',description:'Verificar a condição inicial e identificar necessidades de manutenção.'}]},
{id:'m-manter',name:'Realizar manutenção',description:'Planejar e executar os serviços acordados.',activities:[
{id:'a-orcamento',name:'Preparar orçamento',description:'Estimar os serviços e materiais necessários.'},
{id:'a-executar',name:'Executar manutenção',description:'Realizar os serviços autorizados.'},
{id:'a-verificar',name:'Verificar resultado',description:'Conferir a qualidade dos serviços realizados.'}]},
{id:'m-entregar',name:'Entregar bicicleta',description:'Encerrar o atendimento.',activities:[
{id:'a-entregar',name:'Entregar ao cliente',description:'Apresentar os serviços realizados e orientar o cliente.'},
{id:'a-documento',name:'Preparar documentação',description:'Preparar o registro do serviço.'},
{id:'a-orientar',name:'Preparar orientações',description:'Preparar orientações de conservação.'},
{id:'a-encerrar',name:'Encerrar atendimento',description:'Registrar a conclusão da manutenção.'}]}],controls:[
{id:'c-inicio',kind:'start',name:'Início',description:'Receber solicitação.',macroId:null},
{id:'c-resultado',kind:'decision',name:'Serviço aprovado?',description:'Selecionar uma saída condicional.',macroId:'m-manter'},
{id:'c-paralelo',kind:'parallel-split',name:'Preparar encerramento',description:'Iniciar as duas atividades em paralelo.',macroId:'m-entregar'},
{id:'c-juntar',kind:'parallel-join',name:'Preparações concluídas',description:'Reunir os dois caminhos.',macroId:'m-entregar'},
{id:'c-fim',kind:'end',name:'Fim',description:'Atendimento encerrado.',macroId:null}],layout:[],transitions:[
{id:'t-inicio',source:'c-inicio',target:'a-registrar',kind:'direct',condition:''},
{id:'t-registrar-inspecionar',source:'a-registrar',target:'a-inspecionar',kind:'direct',condition:''},
{id:'t-inspecionar-orcamento',source:'a-inspecionar',target:'a-orcamento',kind:'conditional',condition:'Manutenção necessária'},
{id:'t-inspecionar-entregar',source:'a-inspecionar',target:'a-entregar',kind:'otherwise',condition:''},
{id:'t-orcamento-executar',source:'a-orcamento',target:'a-executar',kind:'conditional',condition:'Orçamento autorizado'},
{id:'t-orcamento-entregar',source:'a-orcamento',target:'a-entregar',kind:'otherwise',condition:''},
{id:'t-executar-verificar',source:'a-executar',target:'a-verificar',kind:'direct',condition:''},
{id:'t-verificar-decidir',source:'a-verificar',target:'c-resultado',kind:'direct',condition:''},
{id:'t-verificar-entregar',source:'c-resultado',target:'a-entregar',kind:'conditional',condition:'Serviço aprovado'},
{id:'t-verificar-retorno',source:'c-resultado',target:'a-executar',kind:'otherwise',condition:''},
{id:'t-entregar-paralelo',source:'a-entregar',target:'c-paralelo',kind:'direct',condition:''},
{id:'t-paralelo-documento',source:'c-paralelo',target:'a-documento',kind:'direct',condition:''},
{id:'t-paralelo-orientar',source:'c-paralelo',target:'a-orientar',kind:'direct',condition:''},
{id:'t-documento-juntar',source:'a-documento',target:'c-juntar',kind:'direct',condition:''},
{id:'t-orientar-juntar',source:'a-orientar',target:'c-juntar',kind:'direct',condition:''},
{id:'t-juntar-encerrar',source:'c-juntar',target:'a-encerrar',kind:'direct',condition:''},
{id:'t-fim',source:'a-encerrar',target:'c-fim',kind:'direct',condition:''}]});d.layout=[
{id:'c-inicio',x:0,y:0},{id:'a-registrar',x:230,y:0},{id:'a-inspecionar',x:530,y:0},
{id:'a-orcamento',x:530,y:165},{id:'a-executar',x:530,y:330},{id:'a-verificar',x:530,y:495},{id:'c-resultado',x:855,y:495},
{id:'a-entregar',x:855,y:165},{id:'c-paralelo',x:855,y:325},{id:'a-documento',x:1130,y:275},{id:'a-orientar',x:1130,y:435},
{id:'c-juntar',x:1130,y:610},{id:'a-encerrar',x:855,y:610},{id:'c-fim',x:540,y:645}];return d;};
const exact = (value:unknown, keys:string[]): value is Record<string,unknown> => !!value && typeof value==='object' && !Array.isArray(value) && Object.keys(value).length===keys.length && keys.every(k=>Object.hasOwn(value,k));
export const controlLabels:Record<ControlKind,string>={start:'Início',end:'Fim',decision:'Decisão', 'parallel-split':'Abrir paralelo','parallel-join':'Sincronizar paralelo'};
export const controlKinds=Object.keys(controlLabels) as ControlKind[];
export const allNodes=(d:Draft):Activity[]=>[...allActivities(d),...d.controls];
export function parseDraft(raw: string): Draft {
 if(raw.length>1_000_000) throw Error('Arquivo excede 1 MB.');
 const input:unknown=JSON.parse(raw);
 const authoring=(input&&typeof input==='object'&&Object.hasOwn(input,'authoring'))?(input as {authoring:unknown}).authoring:undefined;
 const catalogs=input&&typeof input==='object'&&Object.hasOwn(input,'catalogs')?(input as {catalogs:unknown}).catalogs:undefined;
 const extended=input&&typeof input==='object'&&Object.hasOwn(input,'extended')?(input as {extended:unknown}).extended:undefined;
 const x:unknown=input&&typeof input==='object'&&!Array.isArray(input)?Object.fromEntries(Object.entries(input).filter(([k])=>k!=='authoring'&&k!=='catalogs'&&k!=='extended')):input; const ids=new Set<string>();
 const str=(v:unknown,max:number,required=false):v is string=>typeof v==='string' && v.length<=max && (!required||!!v.trim());
 const common=(v:Record<string,unknown>)=>{if(!str(v.id,120,true)||ids.has(v.id)||!str(v.name,160,true)||!str(v.description,8000)) throw Error('ID duplicado ou campo inválido.');ids.add(v.id);};
 if(!((exact(x,['format','id','name','description','macros'])&&x.format===legacy)||(exact(x,['format','id','name','description','macros','transitions'])&&x.format===v2)||(exact(x,['format','id','name','description','macros','transitions','controls','layout'])&&x.format===format))||!Array.isArray(x.macros)||x.macros.length>100) throw Error('Formato experimental não reconhecido. Não importe JSONs oficiais.');
 common(x);
 for(const m of x.macros){if(!exact(m,['id','name','description','activities'])||!Array.isArray(m.activities)||m.activities.length>200) throw Error('Macroatividade inválida ou campos não suportados.');common(m);for(const a of m.activities){if(!exact(a,['id','name','description'])) throw Error('Atividade inválida ou campos não suportados.');common(a);}}
 const d:Draft={format,id:x.id as string,name:x.name as string,description:x.description as string,macros:x.macros as Macro[],transitions:[],controls:[],layout:[]};
 if(authoring!==undefined){
  if(x.format!==format||!(exact(authoring,['processId','processVersion','sha256','edits'])||exact(authoring,['processId','processVersion','sha256','edits','removed']))||authoring.processId!==d.id||!str(authoring.processVersion,80,true)||typeof authoring.sha256!=='string'||!(/^[a-f0-9]{64}$/).test(authoring.sha256)||!authoring.edits||typeof authoring.edits!=='object'||Array.isArray(authoring.edits))throw Error('Proveniência da minuta inválida.');
  function safe(v:unknown,depth=0):boolean{return depth<20&&(v===null||typeof v==='string'||typeof v==='boolean'||typeof v==='number'&&Number.isFinite(v)||Array.isArray(v)&&v.length<=2000&&v.every(x=>safe(x,depth+1))||!!v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).every(k=>!['__proto__','constructor','prototype'].includes(k)&&safe((v as Record<string,unknown>)[k],depth+1)));}
  if(!safe(authoring.edits)||Object.keys(authoring.edits).length>3000)throw Error('Propriedades da minuta inválidas.');
  if(authoring.removed!==undefined){if(!Array.isArray(authoring.removed)||authoring.removed.length>1000)throw Error('Exclusões inválidas.');const seen=new Set<string>();for(const r of authoring.removed){if(!exact(r,['kind','id'])||!['macro','activity',...catalogTypes].includes(r.kind as Removal['kind'])||!str(r.id,120,true)||seen.has(r.kind+':'+r.id))throw Error('Exclusão inválida ou duplicada.');seen.add(r.kind+':'+r.id);}}
  d.authoring=authoring as Authoring;
 }
 if(extended!==undefined){
  if(x.format!==format||!exact(extended,['records','links'])||!Array.isArray(extended.records)||!Array.isArray(extended.links)||extended.records.length>4000||extended.links.length>10000)throw Error('Registros complementares inválidos.');
  const keys=new Set<string>(),links=new Set<string>(),targets=new Set([d.id,...d.macros.flatMap(m=>[m.id,...m.activities.map(a=>a.id)])]);
  const safe=(v:unknown,depth=0):boolean=>depth<20&&(v===null||typeof v==='boolean'||typeof v==='number'&&Number.isFinite(v)||typeof v==='string'&&v.length<=40000||Array.isArray(v)&&v.length<=2000&&v.every(x=>safe(x,depth+1))||!!v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).every(k=>!['__proto__','constructor','prototype'].includes(k)&&safe((v as Record<string,unknown>)[k],depth+1)));
  for(const r of extended.records){if(!exact(r,['section','id','name','fields'])||!str(r.section,80,true)||!str(r.id,120,true)||!str(r.name,160,true)||!r.fields||typeof r.fields!=='object'||Array.isArray(r.fields)||!safe(r.fields)||keys.has(r.section+':'+r.id))throw Error('Registro complementar inválido ou duplicado.');keys.add(r.section+':'+r.id);}
  for(const l of extended.links){if(!(exact(l,['targetId','section','recordId','description'])||exact(l,['targetId','section','recordId','description','removed'])&&l.removed===true)||!str(l.targetId,120,true)||!targets.has(l.targetId)||!str(l.section,80,true)||!str(l.recordId,120,true)||!str(l.description,12000)||links.has(l.targetId+':'+l.section+':'+l.recordId))throw Error('Vínculo complementar inválido ou duplicado.');links.add(l.targetId+':'+l.section+':'+l.recordId);}
  d.extended=extended as ExtendedState;
 }
 if(catalogs!==undefined){
  if(x.format!==format||!exact(catalogs,['records','links'])||!Array.isArray(catalogs.records)||!Array.isArray(catalogs.links)||catalogs.records.length>1000||catalogs.links.length>4000)throw Error('Catálogos inválidos.');
  const keys=new Set<string>(), targets=new Set(d.macros.flatMap(m=>[m.id,...m.activities.map(a=>a.id)])), groups=new Set<string>();
  for(const r of catalogs.records){if(!exact(r,['kind','id','name','description','content'])||!catalogTypes.includes(r.kind as CatalogType)||!str(r.id,120,true)||!str(r.name,160,true)||!str(r.description,12000)||!str(r.content,12000)||keys.has(r.kind+':'+r.id))throw Error('Registro de catálogo inválido ou duplicado.');keys.add(r.kind+':'+r.id);}
  for(const l of catalogs.links){if(!exact(l,['targetId','kind','items'])||typeof l.targetId!=='string'||!targets.has(l.targetId)||!catalogTypes.includes(l.kind as CatalogType)||!Array.isArray(l.items)||l.items.length>1000||groups.has(l.targetId+':'+l.kind))throw Error('Grupo de associações inválido.');groups.add(l.targetId+':'+l.kind);const seen=new Set<string>();for(const i of l.items){if(!(exact(i,['entityId','description'])||exact(i,['entityId','description','detail']))||!str(i.entityId,120,true)||!str(i.description,12000)||seen.has(i.entityId)||(!d.authoring&&!keys.has(l.kind+':'+i.entityId)))throw Error('Associação inválida ou duplicada.');seen.add(i.entityId);}}
  d.catalogs=catalogs as CatalogState;
 }
 if(x.format===legacy)return d;
 if(!Array.isArray(x.transitions)||x.transitions.length>2000)throw Error('Lista de transições inválida.');
 if(x.format===format){
  if(!Array.isArray(x.controls)||x.controls.length>500||!Array.isArray(x.layout))throw Error('Nós de controle ou layout inválidos.');
  for(const c of x.controls){if(!exact(c,['id','name','description','kind','macroId'])||!controlKinds.includes(c.kind as ControlKind)||(c.macroId!==null&&!d.macros.some(m=>m.id===c.macroId)))throw Error('Elemento de controle inválido.');common(c);d.controls.push(c as Control);}
  const nodeIds=new Set(allNodes(d).map(n=>n.id)),positionIds=new Set<string>();
  for(const p of x.layout){if(!exact(p,['id','x','y'])||typeof p.id!=='string'||!nodeIds.has(p.id)||positionIds.has(p.id)||!validCoordinate(p.x)||!validCoordinate(p.y))throw Error('Posição inválida ou sem nó correspondente.');positionIds.add(p.id);d.layout.push(p as Position);}
 }
 d.transitions=x.transitions as Transition[];
 const checked:Draft={...d,transitions:[]};
 for(const t of x.transitions){
  if(!exact(t,['id','source','target','kind','condition'])||!str(t.id,120,true)||ids.has(t.id))throw Error('Identidade de transição inválida ou duplicada.');
  ids.add(t.id);validateTransition(checked,t as Transition);checked.transitions.push(t as Transition);
 }
 return d;
}
export function selected(d:Draft,s:Selection): Activity|Draft|undefined {
 if(s.kind==='process')return d;
 if(s.kind==='macro')return d.macros.find(m=>m.id===s.id);
 if(s.kind==='control')return d.controls.find(c=>c.id===s.id);
 return d.macros.flatMap(m=>m.activities).find(a=>a.id===s.id);
}
export const parentOf=(d:Draft,s:Selection)=>s.kind==='macro'?d.macros.find(m=>m.id===s.id):s.kind==='activity'?d.macros.find(m=>m.activities.some(a=>a.id===s.id)):undefined;
export function update(d:Draft,s:Selection,name:string,description:string):Draft {
 const item=selected(d,s);if(!item)throw Error('Elemento não encontrado.');
 name=name.trim();if(!name||name.length>160||description.length>8000)throw Error('Informe um nome válido e até 8.000 caracteres na descrição.');
 if(item.name===name&&item.description===description)return d;
 if(s.kind==='process')return {...d,name,description};
 if(s.kind==='control')return {...d,controls:d.controls.map(c=>c.id===s.id?{...c,name,description}:c)};
 return {...d,macros:d.macros.map(m=>s.kind==='macro'&&m.id===s.id?{...m,name,description}:s.kind==='activity'&&m.activities.some(a=>a.id===s.id)?{...m,activities:m.activities.map(a=>a.id===s.id?{...a,name,description}:a)}:m)};
}
export function addMacro(d:Draft):[Draft,Selection]{if(d.macros.length>=100)throw Error('Limite de 100 macroatividades.');const m:Macro={id:id(),name:'Nova macroatividade',description:'',activities:[]};return [{...d,macros:[...d.macros,m]},{kind:'macro',id:m.id}];}
export function addActivity(d:Draft,macroId:string):[Draft,Selection]{const m=d.macros.find(m=>m.id===macroId);if(!m)throw Error('Selecione uma macroatividade.');if(m.activities.length>=200)throw Error('Limite de 200 atividades por macroatividade.');const a:Activity={id:id(),name:'Nova atividade',description:''};return [appendPosition({...d,macros:d.macros.map(m=>m.id===macroId?{...m,activities:[...m.activities,a]}:m)},d,a.id),{kind:'activity',id:a.id}];}
export const history=(current:Draft):History=>({past:[],current,future:[]});
export function commit(h:History,d:Draft):History{return d===h.current?h:{past:[...h.past.slice(-49),h.current],current:d,future:[]};}
export function undo(h:History):History{return h.past.length?{past:h.past.slice(0,-1),current:h.past.at(-1)!,future:[h.current,...h.future]}:h;}
export function redo(h:History):History{return h.future.length?{past:[...h.past,h.current],current:h.future[0],future:h.future.slice(1)}:h;}
export const allActivities=(d:Draft)=>d.macros.flatMap(m=>m.activities);
export function transitionLabel(t:TransitionInput){return t.kind==='conditional'?t.condition:t.kind==='otherwise'?'Senão':'Sem condição';}
export function validateTransition(d:Draft,t:TransitionInput,editingId?:string){
 const activities=new Set(allNodes(d).map(a=>a.id));
 if(typeof t.source!=='string'||typeof t.target!=='string'||!activities.has(t.source)||!activities.has(t.target))throw Error('Escolha elementos de fluxo existentes como origem e destino.');
 if(t.source===t.target)throw Error('O protótipo exige origem e destino distintos.');
 if(!['direct','conditional','otherwise'].includes(t.kind)||typeof t.condition!=='string'||t.condition.length>300)throw Error('Tipo ou condição inválida (máximo de 300 caracteres).');
 if(t.kind==='conditional'&&!t.condition.trim())throw Error('Descreva a condição da transição.');
 if(t.kind!=='conditional'&&t.condition!=='')throw Error('Apenas transições condicionais têm texto de condição.');
 const source=d.controls.find(c=>c.id===t.source),target=d.controls.find(c=>c.id===t.target);
 if(source?.kind==='end')throw Error('Um evento de fim não pode ter saídas.');
 if(target?.kind==='start')throw Error('Um evento de início não pode ter entradas.');
 if((source?.kind==='parallel-split'||source?.kind==='parallel-join'||source?.kind==='start')&&t.kind!=='direct')throw Error('Saídas de início ou paralelo são sem condição.');
 const other=d.transitions.filter(e=>e.id!==editingId);
 if(other.some(e=>e.source===t.source&&e.target===t.target))throw Error('Já existe uma conexão nessa direção entre essas atividades.');
 if(t.kind==='otherwise'&&other.some(e=>e.source===t.source&&e.kind==='otherwise'))throw Error('A origem já tem uma alternativa Senão.');
}
export function addTransition(d:Draft,input:TransitionInput):[Draft,string]{
 if(d.transitions.length>=2000)throw Error('Limite de 2.000 transições.');
 validateTransition(d,input);const t={...input,id:id()};return [{...d,layout:resolvedPositions(d),transitions:[...d.transitions,t]},t.id];
}
export function updateTransition(d:Draft,tid:string,input:TransitionInput):Draft{
 const current=d.transitions.find(t=>t.id===tid);if(!current)throw Error('Transição não encontrada.');
 validateTransition(d,input,tid);
 if(current.source===input.source&&current.target===input.target&&current.kind===input.kind&&current.condition===input.condition)return d;
 return {...d,layout:resolvedPositions(d),transitions:d.transitions.map(t=>t.id===tid?{...input,id:tid}:t)};
}
export function removeTransition(d:Draft,tid:string):Draft{return d.transitions.some(t=>t.id===tid)?{...d,transitions:d.transitions.filter(t=>t.id!==tid)}:d;}
export function flowWarnings(d:Draft):string[]{
 const warnings:string[]=[];
 for(const a of allNodes(d)){
  const out=d.transitions.filter(t=>t.source===a.id);
  if(out.some(t=>t.kind==='otherwise')&&!out.some(t=>t.kind==='conditional'))warnings.push(a.name+': Senão sem uma condição alternativa.');
  if(d.controls.find(c=>c.id===a.id)?.kind!=='parallel-split'&&out.length>1&&out.some(t=>t.kind==='direct'))warnings.push(a.name+': saída sem condição combina com outras saídas; a regra de escolha não está definida.');
 }
 for(const c of d.controls){
  const incoming=d.transitions.filter(t=>t.target===c.id),out=d.transitions.filter(t=>t.source===c.id);
  if(c.kind==='start'&&out.length!==1)warnings.push(c.name+': início deve ter uma saída.');
  if(c.kind==='end'&&incoming.length===0)warnings.push(c.name+': fim deve ter entrada.');
  if(c.kind==='decision'&&(incoming.length!==1||out.length<2||out.some(t=>t.kind==='direct')))warnings.push(c.name+': decisão deve ter uma entrada e ao menos duas saídas condicionais ou Senão.');
  if(c.kind==='parallel-split'&&(incoming.length!==1||out.length<2))warnings.push(c.name+': abertura paralela deve ter uma entrada e ao menos duas saídas.');
  if(c.kind==='parallel-join'&&(incoming.length<2||out.length!==1))warnings.push(c.name+': sincronização paralela deve ter ao menos duas entradas e uma saída.');
 }
 return warnings;
}
export function addControl(d:Draft,kind:ControlKind,macroId:string|null=null):[Draft,Selection]{
 if(!controlKinds.includes(kind)||macroId!==null&&!d.macros.some(m=>m.id===macroId))throw Error('Tipo ou macroatividade inválida.');
 if(d.controls.length>=500)throw Error('Limite de 500 elementos de controle.');
 const c:Control={id:id(),kind,macroId,name:controlLabels[kind],description:''};
 return [appendPosition({...d,controls:[...d.controls,c]},d,c.id),{kind:'control',id:c.id}];
}
export function moveActivity(d:Draft,aid:string,target:string):Draft{
 const from=d.macros.find(m=>m.activities.some(a=>a.id===aid)),to=d.macros.find(m=>m.id===target);
 if(!from||!to)throw Error('Atividade ou macroatividade não encontrada.');
 if(from.id===target)return d;if(to.activities.length>=200)throw Error('Macroatividade de destino cheia.');
 const a=from.activities.find(a=>a.id===aid)!;
 return {...d,macros:d.macros.map(m=>m.id===from.id?{...m,activities:m.activities.filter(a=>a.id!==aid)}:m.id===target?{...m,activities:[...m.activities,a]}:m)};
}
function reorder<T>(items:T[],index:number,delta:-1|1):T[]{if(index<0||index+delta<0||index+delta>=items.length)return items;const a=[...items];[a[index],a[index+delta]]=[a[index+delta],a[index]];return a;}
export function reorderEntity(d:Draft,s:Selection,delta:-1|1):Draft{
 if(s.kind==='macro'){const macros=reorder(d.macros,d.macros.findIndex(m=>m.id===s.id),delta);return macros===d.macros?d:{...d,macros};}
 if(s.kind!=='activity')return d;const m=parentOf(d,s);if(!m)return d;const activities=reorder(m.activities,m.activities.findIndex(a=>a.id===s.id),delta);if(activities===m.activities)return d;return {...d,macros:d.macros.map(x=>x.id===m.id?{...x,activities}:x)};
}
export function duplicateActivity(d:Draft,aid:string):[Draft,Selection]{
 const m=d.macros.find(m=>m.activities.some(a=>a.id===aid));if(!m)throw Error('Atividade não encontrada.');if(m.activities.length>=200)throw Error('Macroatividade cheia.');
 const idx=m.activities.findIndex(a=>a.id===aid),a=m.activities[idx];const copy={...a,id:id(),name:a.name.slice(0,152)+' (cópia)'};
 const activities=[...m.activities.slice(0,idx+1),copy,...m.activities.slice(idx+1)];
 return [appendPosition({...d,macros:d.macros.map(x=>x.id===m.id?{...x,activities}:x)},d,copy.id),{kind:'activity',id:copy.id}];
}
export function removeNode(d:Draft,nid:string):Draft{
 if(!allNodes(d).some(n=>n.id===nid))return d;
 return {...d,...(d.extended?{extended:{records:d.extended.records.filter(r=>!(["activityDetails","relevance","macroPresentation","operationClassification"].includes(r.section)&&r.id===nid)),links:d.extended.links.filter(l=>l.targetId!==nid)}}:{}),...(d.catalogs?{catalogs:{...d.catalogs,links:d.catalogs.links.filter(l=>l.targetId!==nid)}}:{}),macros:d.macros.map(m=>({...m,activities:m.activities.filter(a=>a.id!==nid)})),controls:d.controls.filter(c=>c.id!==nid),transitions:d.transitions.filter(t=>t.source!==nid&&t.target!==nid),layout:d.layout.filter(p=>p.id!==nid)};
}
export function removeMacro(d:Draft,mid:string):Draft{
 const m=d.macros.find(m=>m.id===mid);if(!m)return d;
 const ids=new Set([...m.activities.map(a=>a.id),...d.controls.filter(c=>c.macroId===mid).map(c=>c.id)]);
 return {...d,...(d.extended?{extended:{records:d.extended.records.filter(r=>!(["activityDetails","relevance","macroPresentation","operationClassification"].includes(r.section)&&(r.id===mid||ids.has(r.id)))),links:d.extended.links.filter(l=>l.targetId!==mid&&!ids.has(l.targetId))}}:{}),...(d.catalogs?{catalogs:{...d.catalogs,links:d.catalogs.links.filter(l=>l.targetId!==mid&&!ids.has(l.targetId))}}:{}),macros:d.macros.filter(m=>m.id!==mid),controls:d.controls.filter(c=>!ids.has(c.id)),transitions:d.transitions.filter(t=>!ids.has(t.source)&&!ids.has(t.target)),layout:d.layout.filter(p=>!ids.has(p.id))};
}
export function resolvedPositions(d:Draft):Position[]{const map=new Map(automaticPositions(d).map(p=>[p.id,p]));for(const p of d.layout)map.set(p.id,p);return [...map.values()];}
function appendPosition(next:Draft,previous:Draft,nid:string):Draft{const layout=resolvedPositions(previous);const y=layout.length?Math.max(...layout.map(p=>p.y))+155:0;return {...next,layout:[...layout,{id:nid,x:0,y}]};}
function validCoordinate(v:unknown):v is number{return typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1_000_000;}
export function setPositions(d:Draft,positions:Position[]):Draft{
 const ids=new Set(allNodes(d).map(n=>n.id));const map=new Map(resolvedPositions(d).map(p=>[p.id,p]));
 for(const p of positions){if(!ids.has(p.id)||!validCoordinate(p.x)||!validCoordinate(p.y))throw Error('Posição inválida.');map.set(p.id,{id:p.id,x:Math.round(p.x),y:Math.round(p.y)});}
 const layout=[...map.values()];return JSON.stringify(layout)===JSON.stringify(d.layout)?d:{...d,layout};
}
/* Breadth-first ranks from explicit roots; compact alternating four-column bands, return edges and detached nodes in a separate grid. */
export function automaticPositions(d:Draft):Position[]{
 const nodes=allNodes(d),ids=nodes.map(n=>n.id),out=new Map(ids.map(i=>[i,[] as string[]])),incoming=new Map(ids.map(i=>[i,0]));
 for(const t of d.transitions){out.get(t.source)?.push(t.target);if(incoming.has(t.target))incoming.set(t.target,incoming.get(t.target)!+1);}
 const roots=[...d.controls.filter(c=>c.kind==='start').map(c=>c.id),...ids.filter(i=>incoming.get(i)===0&&(out.get(i)?.length??0)>0)];
 const rank=new Map<string,number>(),q:string[]=[];
 for(const i of roots)if(!rank.has(i)){rank.set(i,0);q.push(i);}
 for(let k=0;k<q.length;k++){const i=q[k];for(const j of out.get(i)??[])if(!rank.has(j)){rank.set(j,rank.get(i)!+1);q.push(j);}}
 const columns=4,levelCounts=new Map<number,number>(),bandHeights=new Map<number,number>(),bandY=new Map<number,number>();
 for(const i of q){const level=rank.get(i)!;const n=(levelCounts.get(level)??0)+1;levelCounts.set(level,n);const band=Math.floor(level/columns);bandHeights.set(band,Math.max(bandHeights.get(band)??0,n));}
 let y=0;for(const band of [...bandHeights.keys()].sort((a,b)=>a-b)){bandY.set(band,y);y+=(bandHeights.get(band)!+1)*155;}
 const rows=new Map<number,number>(),result:Position[]=[];
 for(const i of q){const level=rank.get(i)!,band=Math.floor(level/columns),slot=level%columns,col=band%2?columns-1-slot:slot;const row=rows.get(level)??0;rows.set(level,row+1);result.push({id:i,x:col*320,y:bandY.get(band)!+row*155});}
 const unplaced=ids.filter(i=>!rank.has(i));
 unplaced.forEach((i,k)=>result.push({id:i,x:(k%columns)*320,y:y+Math.floor(k/columns)*155}));
 return result;
}
export function autoLayout(d:Draft):Draft{return {...d,layout:automaticPositions(d)};}
export function changes(base:Draft,d:Draft){
 const records=(p:Draft)=>new Map<string,{name:string;value:string}>([
  [p.id,{name:p.name,value:JSON.stringify([p.name,p.description])}],
  ...p.macros.flatMap((m,mi):[string,{name:string;value:string}][]=>[[m.id,{name:m.name,value:JSON.stringify([m.name,m.description,mi])}],...m.activities.map((a,ai):[string,{name:string;value:string}]=>[a.id,{name:a.name,value:JSON.stringify([a.name,a.description,m.id,ai])}])]),
  ...p.controls.map((c):[string,{name:string;value:string}]=>[c.id,{name:c.name,value:JSON.stringify(c)}]),
 ]);
 const before=records(base),after=records(d),names=new Map(allNodes(d).map(a=>[a.id,a.name])),baseNames=new Map(allNodes(base).map(a=>[a.id,a.name]));
 const edgeName=(t:Transition,n:Map<string,string>)=>(n.get(t.source)??t.source)+' → '+(n.get(t.target)??t.target)+' · '+transitionLabel(t);
 const oldEdges=new Map(base.transitions.map(t=>[t.id,t])),newEdges=new Map(d.transitions.map(t=>[t.id,t]));
 const edgeChanges=[...newEdges.values()].flatMap(t=>!oldEdges.has(t.id)?[{id:t.id,name:edgeName(t,names),kind:'Conexão criada'}]:JSON.stringify(oldEdges.get(t.id))!==JSON.stringify(t)?[{id:t.id,name:edgeName(t,names),kind:'Conexão editada'}]:[]).concat([...oldEdges.values()].filter(t=>!newEdges.has(t.id)).map(t=>({id:t.id,name:edgeName(t,baseNames),kind:'Conexão removida'})));
 const entityChanges=[...after].flatMap(([id,v])=>!before.has(id)?[{id,name:v.name,kind:'Criado'}]:before.get(id)?.value!==v.value?[{id,name:v.name,kind:'Editado'}]:[]).concat([...before].filter(([id])=>!after.has(id)).map(([id,v])=>({id,name:v.name,kind:'Removido'})));
 const sortedLayout=(p:Draft)=>JSON.stringify([...p.layout].sort((a,b)=>a.id.localeCompare(b.id)));
 const layout=sortedLayout(base)!==sortedLayout(d)?[{id:'@layout',name:'Posicionamento do canvas',kind:'Layout alterado'}]:[];
 const editsBefore=base.authoring?.edits??{},editsAfter=d.authoring?.edits??{};
 const propertyChanges=[...new Set([...Object.keys(editsBefore),...Object.keys(editsAfter)])].filter(k=>JSON.stringify(editsBefore[k])!==JSON.stringify(editsAfter[k])).map(k=>({id:'property:'+k,name:k.replaceAll('::',' · '),kind:'Propriedade editada'}));
 const catalogChanges=JSON.stringify(base.catalogs??null)!==JSON.stringify(d.catalogs??null)?[{id:'@catalogs',name:'Cadastros e associações',kind:'Catálogos editados'}]:[];
 const extChanges=JSON.stringify(base.extended??null)!==JSON.stringify(d.extended??null)?[{id:"@extended",name:"Conteúdo, governança, fluxo e apresentação",kind:"Modelagem editada"}]:[];
 return [...edgeChanges,...entityChanges,...layout,...propertyChanges,...catalogChanges,...extChanges];
}
