export type Activity = { id: string; name: string; description: string };
export type Macro = Activity & { activities: Activity[] };
export type TransitionKind = 'direct' | 'conditional' | 'otherwise';
export type Transition = { id:string; source:string; target:string; kind:TransitionKind; condition:string };
export type TransitionInput = Omit<Transition,'id'>;
export type Draft = { format: 'living-studio.create-experimental/2'; id: string; name: string; description: string; macros: Macro[]; transitions:Transition[] };
export type Selection = { kind:'process' } | { kind:'macro'; id:string } | { kind:'activity'; id:string };
export type History = { past: Draft[]; current: Draft; future: Draft[] };
const format = 'living-studio.create-experimental/2' as const;
const legacy = 'living-studio.create-experimental/1';
const id = () => crypto.randomUUID();
export const blank = (): Draft => ({format,id:id(),name:'Novo processo',description:'',macros:[],transitions:[]});
export const example = (): Draft => ({format,id:'oficina-demonstracao',name:'Manutenção de bicicletas',description:'Exemplo fictício de estrutura de processo, da recepção à entrega da bicicleta.',macros:[
{id:'m-receber',name:'Receber bicicleta',description:'Entender a necessidade e registrar o atendimento.',activities:[
{id:'a-registrar',name:'Registrar atendimento',description:'Registrar os dados necessários e a solicitação do cliente.'},
{id:'a-inspecionar',name:'Inspecionar bicicleta',description:'Verificar a condição inicial e identificar necessidades de manutenção.'}]},
{id:'m-manter',name:'Realizar manutenção',description:'Planejar e executar os serviços acordados.',activities:[
{id:'a-orcamento',name:'Preparar orçamento',description:'Estimar os serviços e materiais necessários.'},
{id:'a-executar',name:'Executar manutenção',description:'Realizar os serviços autorizados.'},
{id:'a-verificar',name:'Verificar resultado',description:'Conferir a qualidade dos serviços realizados.'}]},
{id:'m-entregar',name:'Entregar bicicleta',description:'Encerrar o atendimento.',activities:[
{id:'a-entregar',name:'Entregar ao cliente',description:'Apresentar os serviços realizados e orientar o cliente.'},
{id:'a-encerrar',name:'Encerrar atendimento',description:'Registrar a conclusão da manutenção.'}]}],transitions:[
{id:'t-registrar-inspecionar',source:'a-registrar',target:'a-inspecionar',kind:'direct',condition:''},
{id:'t-inspecionar-orcamento',source:'a-inspecionar',target:'a-orcamento',kind:'conditional',condition:'Manutenção necessária'},
{id:'t-inspecionar-entregar',source:'a-inspecionar',target:'a-entregar',kind:'otherwise',condition:''},
{id:'t-orcamento-executar',source:'a-orcamento',target:'a-executar',kind:'conditional',condition:'Orçamento autorizado'},
{id:'t-orcamento-entregar',source:'a-orcamento',target:'a-entregar',kind:'otherwise',condition:''},
{id:'t-executar-verificar',source:'a-executar',target:'a-verificar',kind:'direct',condition:''},
{id:'t-verificar-entregar',source:'a-verificar',target:'a-entregar',kind:'conditional',condition:'Serviço aprovado'},
{id:'t-verificar-retorno',source:'a-verificar',target:'a-executar',kind:'otherwise',condition:''},
{id:'t-entregar-encerrar',source:'a-entregar',target:'a-encerrar',kind:'direct',condition:''}]});
const exact = (value:unknown, keys:string[]): value is Record<string,unknown> => !!value && typeof value==='object' && !Array.isArray(value) && Object.keys(value).length===keys.length && keys.every(k=>Object.hasOwn(value,k));
export function parseDraft(raw: string): Draft {
 if(raw.length>1_000_000) throw Error('Arquivo excede 1 MB.');
 const x:unknown=JSON.parse(raw); const ids=new Set<string>();
 const str=(v:unknown,max:number,required=false):v is string=>typeof v==='string' && v.length<=max && (!required||!!v.trim());
 const common=(v:Record<string,unknown>)=>{if(!str(v.id,120,true)||ids.has(v.id)||!str(v.name,160,true)||!str(v.description,8000)) throw Error('ID duplicado ou campo inválido.');ids.add(v.id);};
 if(!((exact(x,['format','id','name','description','macros'])&&x.format===legacy)||(exact(x,['format','id','name','description','macros','transitions'])&&x.format===format))||!Array.isArray(x.macros)||x.macros.length>100) throw Error('Formato experimental não reconhecido. Não importe JSONs oficiais.');
 common(x);
 for(const m of x.macros){if(!exact(m,['id','name','description','activities'])||!Array.isArray(m.activities)||m.activities.length>200) throw Error('Macroatividade inválida ou campos não suportados.');common(m);for(const a of m.activities){if(!exact(a,['id','name','description'])) throw Error('Atividade inválida ou campos não suportados.');common(a);}}
 if(x.format===legacy)return {format,id:x.id as string,name:x.name as string,description:x.description as string,macros:x.macros as Macro[],transitions:[]};
 if(!Array.isArray(x.transitions)||x.transitions.length>2000)throw Error('Lista de transições inválida.');
 const d=x as Draft;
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
 return d.macros.flatMap(m=>m.activities).find(a=>a.id===s.id);
}
export const parentOf=(d:Draft,s:Selection)=>s.kind==='macro'?d.macros.find(m=>m.id===s.id):s.kind==='activity'?d.macros.find(m=>m.activities.some(a=>a.id===s.id)):undefined;
export function update(d:Draft,s:Selection,name:string,description:string):Draft {
 const item=selected(d,s);if(!item)throw Error('Elemento não encontrado.');
 name=name.trim();if(!name||name.length>160||description.length>8000)throw Error('Informe um nome válido e até 8.000 caracteres na descrição.');
 if(item.name===name&&item.description===description)return d;
 if(s.kind==='process')return {...d,name,description};
 return {...d,macros:d.macros.map(m=>s.kind==='macro'&&m.id===s.id?{...m,name,description}:s.kind==='activity'&&m.activities.some(a=>a.id===s.id)?{...m,activities:m.activities.map(a=>a.id===s.id?{...a,name,description}:a)}:m)};
}
export function addMacro(d:Draft):[Draft,Selection]{if(d.macros.length>=100)throw Error('Limite de 100 macroatividades.');const m:Macro={id:id(),name:'Nova macroatividade',description:'',activities:[]};return [{...d,macros:[...d.macros,m]},{kind:'macro',id:m.id}];}
export function addActivity(d:Draft,macroId:string):[Draft,Selection]{const m=d.macros.find(m=>m.id===macroId);if(!m)throw Error('Selecione uma macroatividade.');if(m.activities.length>=200)throw Error('Limite de 200 atividades por macroatividade.');const a:Activity={id:id(),name:'Nova atividade',description:''};return [{...d,macros:d.macros.map(m=>m.id===macroId?{...m,activities:[...m.activities,a]}:m)},{kind:'activity',id:a.id}];}
export const history=(current:Draft):History=>({past:[],current,future:[]});
export function commit(h:History,d:Draft):History{return d===h.current?h:{past:[...h.past.slice(-49),h.current],current:d,future:[]};}
export function undo(h:History):History{return h.past.length?{past:h.past.slice(0,-1),current:h.past.at(-1)!,future:[h.current,...h.future]}:h;}
export function redo(h:History):History{return h.future.length?{past:[...h.past,h.current],current:h.future[0],future:h.future.slice(1)}:h;}
export const allActivities=(d:Draft)=>d.macros.flatMap(m=>m.activities);
export function transitionLabel(t:TransitionInput){return t.kind==='conditional'?t.condition:t.kind==='otherwise'?'Senão':'Sem condição';}
export function validateTransition(d:Draft,t:TransitionInput,editingId?:string){
 const activities=new Set(allActivities(d).map(a=>a.id));
 if(typeof t.source!=='string'||typeof t.target!=='string'||!activities.has(t.source)||!activities.has(t.target))throw Error('Escolha atividades existentes como origem e destino.');
 if(t.source===t.target)throw Error('O protótipo exige origem e destino distintos.');
 if(!['direct','conditional','otherwise'].includes(t.kind)||typeof t.condition!=='string'||t.condition.length>300)throw Error('Tipo ou condição inválida (máximo de 300 caracteres).');
 if(t.kind==='conditional'&&!t.condition.trim())throw Error('Descreva a condição da transição.');
 if(t.kind!=='conditional'&&t.condition!=='')throw Error('Apenas transições condicionais têm texto de condição.');
 const other=d.transitions.filter(e=>e.id!==editingId);
 if(other.some(e=>e.source===t.source&&e.target===t.target))throw Error('Já existe uma conexão nessa direção entre essas atividades.');
 if(t.kind==='otherwise'&&other.some(e=>e.source===t.source&&e.kind==='otherwise'))throw Error('A origem já tem uma alternativa Senão.');
}
export function addTransition(d:Draft,input:TransitionInput):[Draft,string]{
 if(d.transitions.length>=2000)throw Error('Limite de 2.000 transições.');
 validateTransition(d,input);const t={...input,id:id()};return [{...d,transitions:[...d.transitions,t]},t.id];
}
export function updateTransition(d:Draft,tid:string,input:TransitionInput):Draft{
 const current=d.transitions.find(t=>t.id===tid);if(!current)throw Error('Transição não encontrada.');
 validateTransition(d,input,tid);
 if(current.source===input.source&&current.target===input.target&&current.kind===input.kind&&current.condition===input.condition)return d;
 return {...d,transitions:d.transitions.map(t=>t.id===tid?{...input,id:tid}:t)};
}
export function removeTransition(d:Draft,tid:string):Draft{return d.transitions.some(t=>t.id===tid)?{...d,transitions:d.transitions.filter(t=>t.id!==tid)}:d;}
export function flowWarnings(d:Draft):string[]{
 const warnings:string[]=[];
 for(const a of allActivities(d)){
  const out=d.transitions.filter(t=>t.source===a.id);
  if(out.some(t=>t.kind==='otherwise')&&!out.some(t=>t.kind==='conditional'))warnings.push(a.name+': Senão sem uma condição alternativa.');
  if(out.length>1&&out.some(t=>t.kind==='direct'))warnings.push(a.name+': saída sem condição combina com outras saídas; a regra de escolha não está definida.');
 }
 return warnings;
}
export function changes(base:Draft,d:Draft){const flatten=(p:Draft)=>new Map([p,...p.macros.flatMap(m=>[m,...m.activities])].map(x=>[x.id,{name:x.name,description:x.description}]));const before=flatten(base),after=flatten(d);
const names=new Map(allActivities(d).map(a=>[a.id,a.name]));
const baseNames=new Map(allActivities(base).map(a=>[a.id,a.name]));
const edgeName=(t:Transition,n:Map<string,string>)=>(n.get(t.source)??t.source)+' → '+(n.get(t.target)??t.target)+' · '+transitionLabel(t);
const oldEdges=new Map(base.transitions.map(t=>[t.id,t]));
const newEdges=new Map(d.transitions.map(t=>[t.id,t]));
const edgeChanges=[...newEdges.values()].flatMap(t=>!oldEdges.has(t.id)?[{id:t.id,name:edgeName(t,names),kind:'Conexão criada'}]:JSON.stringify(oldEdges.get(t.id))!==JSON.stringify(t)?[{id:t.id,name:edgeName(t,names),kind:'Conexão editada'}]:[]).concat([...oldEdges.values()].filter(t=>!newEdges.has(t.id)).map(t=>({id:t.id,name:edgeName(t,baseNames),kind:'Conexão removida'})));
return edgeChanges.concat([...after].flatMap(([id,v])=>!before.has(id)?[{id,name:v.name,kind:'Criado'}]:JSON.stringify(before.get(id))!==JSON.stringify(v)?[{id,name:v.name,kind:'Editado'}]:[]));}
