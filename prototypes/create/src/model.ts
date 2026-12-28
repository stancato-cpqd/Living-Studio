export type Activity = { id: string; name: string; description: string };
export type Macro = Activity & { activities: Activity[] };
export type Draft = { format: 'living-studio.create-experimental/1'; id: string; name: string; description: string; macros: Macro[] };
export type Selection = { kind:'process' } | { kind:'macro'; id:string } | { kind:'activity'; id:string };
export type History = { past: Draft[]; current: Draft; future: Draft[] };
const format = 'living-studio.create-experimental/1' as const;
const id = () => crypto.randomUUID();
export const blank = (): Draft => ({format,id:id(),name:'Novo processo',description:'',macros:[]});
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
{id:'a-encerrar',name:'Encerrar atendimento',description:'Registrar a conclusão da manutenção.'}]}]});
const exact = (value:unknown, keys:string[]): value is Record<string,unknown> => !!value && typeof value==='object' && !Array.isArray(value) && Object.keys(value).length===keys.length && keys.every(k=>Object.hasOwn(value,k));
export function parseDraft(raw: string): Draft {
 if(raw.length>1_000_000) throw Error('Arquivo excede 1 MB.');
 const x:unknown=JSON.parse(raw); const ids=new Set<string>();
 const str=(v:unknown,max:number,required=false):v is string=>typeof v==='string' && v.length<=max && (!required||!!v.trim());
 const common=(v:Record<string,unknown>)=>{if(!str(v.id,120,true)||ids.has(v.id)||!str(v.name,160,true)||!str(v.description,8000)) throw Error('ID duplicado ou campo inválido.');ids.add(v.id);};
 if(!exact(x,['format','id','name','description','macros'])||x.format!==format||!Array.isArray(x.macros)||x.macros.length>100) throw Error('Formato experimental não reconhecido. Não importe JSONs oficiais.');
 common(x);
 for(const m of x.macros){if(!exact(m,['id','name','description','activities'])||!Array.isArray(m.activities)||m.activities.length>200) throw Error('Macroatividade inválida ou campos não suportados.');common(m);for(const a of m.activities){if(!exact(a,['id','name','description'])) throw Error('Atividade inválida ou campos não suportados.');common(a);}}
 return x as Draft;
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
export function changes(base:Draft,d:Draft){const flatten=(p:Draft)=>new Map([p,...p.macros.flatMap(m=>[m,...m.activities])].map(x=>[x.id,{name:x.name,description:x.description}]));const before=flatten(base),after=flatten(d);return [...after].flatMap(([id,v])=>!before.has(id)?[{id,name:v.name,kind:'Criado'}]:JSON.stringify(before.get(id))!==JSON.stringify(v)?[{id,name:v.name,kind:'Editado'}]:[]);}
