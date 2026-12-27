/* Guided onboarding: presentation-only; never seeks or applies business events. */
(function(root){'use strict';
const domainTitle=typeof DATA!=='undefined'?DATA.terminology?.processTitle:null;
const domainLevel=typeof DATA!=='undefined'?DATA.terminology?.levelLabel:null;
const defaultSteps=[
 [null,'Bem-vindo à jornada',`${domainTitle?'Conheça o processo '+domainTitle:'Explore o contexto desta jornada'} em uma história interativa. Acompanhe os participantes, explore os registros disponíveis e observe os resultados. Este breve tour apresenta os controles da experiência.`],
 ['#journey','Onde estamos?','As etapas no topo mostram o contexto do processo. Os capítulos da história são independentes das etapas.'],
 ['#stage','Acompanhe a história','O palco apresenta os personagens, seus diálogos e as ações realizadas. Os avisos contextualizam a jornada.'],
 ['.chat','Explore a conversa','Consulte o histórico e selecione as ações para abrir os tickets ou documentos disponíveis naquele momento.'],
 ['.transport','Controle seu ritmo','Reproduza, pause, navegue pela timeline, ajuste a velocidade ou acesse diretamente um capítulo.'],
 ['.board-panel','Acompanhe o trabalho',`Alterne entre Kanban ${domainLevel?'por '+domainLevel:'por nível'} e Plano hierárquico com cronograma. Abra os tickets para ver seus detalhes.`],
 ['.metrics-panel','Entenda os resultados','Os indicadores refletem os eventos executados. Selecione uma métrica para explorar sua evolução.'],
 ['#soundSettings','Personalize sua experiência','Nas configurações, ajuste os sons, o volume e o movimento reduzido.'],
 ['#help','Ajuda sempre disponível','Reabra este tour quando quiser. Ao terminar, a jornada permanece pausada para você começar no seu ritmo.']
];
const profile=typeof DATA!=='undefined'?(DATA.presentation.onboarding||{}):{};
const steps=profile.steps?profile.steps.map(s=>[s.target,s.title,s.description]):defaultSteps;
// Keep the original journey profile and its storage key, independent of Process Studio.
function mount(options){
  // Safari does not focus a clicked button automatically. Preserve the legacy
  // click handler as an integration marker for scene-linked journeys.
  const help=document.getElementById('help');
  help?.addEventListener('click',()=>help.focus({preventScroll:true}),{capture:true});
  const available=steps.filter(s=>!s[0]||document.querySelector(s[0])?.getClientRects().length);
  return root.SGTour.mount({...options,steps:available.length?available:[[null,'Conheça a jornada','Use os controles para acompanhar a história.']],
    key:'soft-glass.onboarding.v2'+(profile.steps?'.'+DATA.presentation.id:''),
    label:'CONHEÇA A JORNADA',autoStart:profile.autoStart!==false});
}
root.SGOnboarding={mount,steps};})(globalThis);
