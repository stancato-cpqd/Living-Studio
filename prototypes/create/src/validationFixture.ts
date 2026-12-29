import {blank,addMacro,addActivity,update,addTransition,addControl,type Draft} from './model.ts';
import {saveRecord,saveLinks} from './catalogs.ts';
import {saveExtended,records,setAssociation} from './extended.ts';
export function validationFixture():Draft{
 let d=update(blank(),{kind:'process'},'Atendimento de manutenção predial','Processo fictício independente para testar geração do pacote oficial.');
 function macro(name:string,description:string){const [next,s]=addMacro(d);d=update(next,s,name,description);return d.macros.at(-1)!.id;}
 function activity(mid:string,name:string,description:string){const [next,s]=addActivity(d,mid);d=update(next,s,name,description);return d.macros.find(m=>m.id===mid)!.activities.at(-1)!.id;}
 const m1=macro('Receber solicitação','Registrar demanda e priorizar.'),m2=macro('Executar atendimento','Solucionar e confirmar atendimento.');
 const a1=activity(m1,'Registrar solicitação','Registrar local, necessidade e contato.'),a2=activity(m1,'Triar solicitação','Determinar prioridade e possibilidade de atendimento.'),a3=activity(m2,'Executar manutenção','Registrar serviço e verificar resultado.');
 for(const r of [{kind:'roles',id:'solicitante',name:'Atendente',description:'Registra e tria solicitações.',content:''},{kind:'roles',id:'tecnico',name:'Técnico',description:'Realiza manutenção.',content:''},{kind:'artifacts',id:'registro',name:'Registro de solicitação',description:'Informações sobre a demanda.',content:''},{kind:'guides',id:'checklist-triagem',name:'Checklist de triagem',description:'Confirme os dados mínimos.',content:'## Triagem\n- Local\n- Necessidade'}, {kind:'enablers',id:'central-atendimento',name:'Central de atendimento',description:'Organiza solicitações.',content:''}] as const)d=saveRecord(null,d,r);
 const patch=(section:string,id:string,fields:Record<string,import('./model.ts').Json>)=>{const row=records(null,d,section).find(r=>r.id===id)!;d=saveExtended(null,d,{...row,fields:{...row.fields,...fields}});};
 for(const mid of [m1,m2])patch('activityDetails',mid,{natureza:'fluxo_principal',escopo_execucao:'item'});
 for(const [aid,role] of [[a1,'solicitante'],[a2,'solicitante'],[a3,'tecnico']])patch('activityDetails',aid,{accountable:role,orientacoes:['Mantenha o registro atualizado.']});
 d=saveExtended(null,d,{section:'guideCategories',id:'atendimento',name:'Atendimento',fields:{description:'Orientações operacionais'}});
 patch('guideDetails','checklist-triagem',{categoryId:'atendimento',sources:['Exemplo fictício de homologação'],roleIds:['solicitante'],artifactIds:['registro'],content:'## Triagem\n- Conferir local\n- Confirmar necessidade'});
 d=saveLinks(null,d,a2,'guides',[{entityId:'checklist-triagem',description:'Consultar na triagem.'}]);
 patch('artifactDetails','registro',{classification:'registro',finalidade:'Rastrear a solicitação',conteudo_minimo:['Local','Necessidade']});
 patch('enablerDetails','central-atendimento',{proposito:'Concentrar informações',capacidades:['Registro central'],beneficios:['Rastreabilidade'],indicadores:['Tempo de resposta'],orientacao:'Usar a central autorizada.',icone:'blocks',tom:'neutral'});
 for(const [aid,role,op,direction] of [[a1,'solicitante','C','saida'],[a2,'solicitante','U','entrada'],[a3,'tecnico','A','intermediario']]){
  d=saveLinks(null,d,aid,'artifacts',[{entityId:'registro',description:'Registro mantido durante o atendimento.',detail:{artefato_id:'registro',papeis_fluxo:[direction],ocorrencias:[{operacoes:[op],condicional:false,papel_ids:[role],contexto:'',por_operacao:[{operacao:op,condicional:false,condicao:'',responsabilidades:[{papel_id:role,tipo:'executa'}]}]}]}}]);
 }
 patch('activityDetails',a1,{consulted:['tecnico']});patch('activityDetails',a3,{informed:['solicitante']});
 d=saveExtended(null,d,{section:'flowGroups',id:'item',name:'Tipos de item',fields:{itemLabel:'Item'}});
 d=saveExtended(null,d,{section:'flowEntities',id:'chamado',name:'Chamado de manutenção',fields:{kind:'item',description:'Registro de trabalho para a manutenção.',itemType:'ticket',sourcePages:[],sourceNote:'Exemplo fictício'}});
 d=setAssociation(null,d,a1,'flowEntities','chamado','Registrar o chamado.');
 d=saveLinks(null,d,a1,'enablers',[{entityId:'central-atendimento',description:'Evita perda de solicitações.'}]);
 let next=addControl(d,'start',null);d=next[0];const start=d.controls.at(-1)!.id;
 next=addControl(d,'end',null);d=next[0];const end=d.controls.at(-1)!.id;
 for(const [source,target,kind,condition] of [[start,a1,'direct',''],[a1,a2,'direct',''],[a2,a3,'conditional','Solicitação aprovada'],[a2,end,'otherwise',''],[a3,end,'direct','']] as const)d=addTransition(d,{source,target,kind,condition})[0];
 return d;
}
