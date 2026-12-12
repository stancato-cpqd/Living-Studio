/* Guided onboarding: presentation-only; never seeks or applies business events. */
(function(root){'use strict';
const domainTitle=typeof DATA!=='undefined'?DATA.terminology?.processTitle:null;
const domainLevel=typeof DATA!=='undefined'?DATA.terminology?.levelLabel:null;
const defaultSteps=[
 [null,'Bem-vindo à jornada',`Conheça o processo ${domainTitle||'Desenvolver Software'} em uma história interativa. Acompanhe pessoas e agentes de IA, explore os tickets e documentos e observe os resultados. Este breve tour apresenta os controles da experiência.`],
 ['#journey','Onde estamos?','As etapas no topo mostram o contexto do processo. Os capítulos da história são independentes das etapas.'],
 ['#stage','Acompanhe a história','O palco apresenta os personagens, seus diálogos e as ações realizadas. Os avisos contextualizam a jornada.'],
 ['.chat','Explore a conversa','Consulte o histórico e selecione as ações para abrir os tickets ou documentos disponíveis naquele momento.'],
 ['.transport','Controle seu ritmo','Reproduza, pause, navegue pela timeline, ajuste a velocidade ou acesse diretamente um capítulo.'],
 ['.board-panel','Acompanhe o trabalho',`Alterne entre Kanban por ${domainLevel||'Flight Level'} e Plano hierárquico com cronograma. Abra os tickets para ver seus detalhes.`],
 ['.metrics-panel','Entenda os resultados','Os indicadores refletem os eventos executados. Selecione uma métrica para explorar sua evolução.'],
 ['#soundSettings','Personalize sua experiência','Nas configurações, ajuste os sons, o volume e o movimento reduzido.'],
 ['#help','Ajuda sempre disponível','Reabra este tour quando quiser. Ao terminar, a jornada permanece pausada para você começar no seu ritmo.']
];
const profile=typeof DATA!=='undefined'?(DATA.presentation.onboarding||{}):{};
const steps=profile.steps?profile.steps.map(s=>[s.target,s.title,s.description]):defaultSteps;
function mount({pause, reduced,onStart,onFinish}){
 const available=steps.filter(s=>!s[0]||document.querySelector(s[0])?.getClientRects().length);const activeSteps=available.length?available:[[null,'Conheça a jornada','Use os controles para acompanhar a história.']];
 const key='soft-glass.onboarding.v2'+(profile.steps?'.'+DATA.presentation.id:''),shell=document.querySelector('.shell');let step=0,active=false,previous=null,scrollY=0,seen=false,animations=[];
 try{seen=localStorage.getItem(key)==='seen'}catch{}
 const layer=document.createElement('div');layer.id='guidedTour';layer.hidden=true;layer.innerHTML=`<div class="tour-spot" aria-hidden="true"></div><section class="tour-card" role="dialog" aria-modal="true" aria-labelledby="tourTitle" aria-describedby="tourDescription" tabindex="-1"><div class="tour-top"><span id="tourCount" class="eyebrow"></span><button id="tourClose" type="button" aria-label="Fechar tour">×</button></div><h2 id="tourTitle"></h2><p id="tourDescription"></p><div id="tourDots" aria-hidden="true"></div><div class="tour-buttons"><button id="tourSkip" type="button" class="pill">Pular tour</button><button id="tourPrev" type="button" class="pill">Anterior</button><button id="tourNext" type="button" class="chapter-continue">Próximo</button></div></section>`;document.body.append(layer);
 const get=id=>document.getElementById(id),card=layer.querySelector('.tour-card'),spot=layer.querySelector('.tour-spot');
 function position(){if(!active)return;if(!activeSteps[step][0]){spot.hidden=true;card.style.width=Math.min(480,innerWidth-24)+'px';card.style.left=Math.max(12,(innerWidth-card.offsetWidth)/2)+'px';card.style.top=Math.max(12,(innerHeight-card.offsetHeight)/2)+'px';return;}spot.hidden=false;const target=document.querySelector(activeSteps[step][0]);if(!target)return;const r=target.getBoundingClientRect(),w=innerWidth,h=innerHeight,pad=5;const x=Math.max(4,r.left-pad),y=Math.max(4,r.top-pad),right=Math.min(w-4,r.right+pad),bottom=Math.min(h-4,r.bottom+pad);Object.assign(spot.style,{left:x+'px',top:y+'px',width:Math.max(0,right-x)+'px',height:Math.max(0,bottom-y)+'px'});const cw=Math.min(380,w-24);card.style.width=cw+'px';const ch=card.offsetHeight;let cy=bottom+12;if(cy+ch>h-12)cy=y-ch-12;if(cy<12)cy=Math.max(12,h-ch-12);let cx=Math.max(12,Math.min(w-cw-12,x+(right-x-cw)/2));Object.assign(card.style,{left:cx+'px',top:cy+'px'});}
 function paint(){const [selector,title,description]=activeSteps[step];get('tourCount').textContent=`CONHEÇA A JORNADA · ${step+1} DE ${activeSteps.length}`;get('tourTitle').textContent=title;get('tourDescription').textContent=description;get('tourPrev').disabled=step===0;get('tourNext').textContent=step===0?'Conhecer a experiência':step===activeSteps.length-1?'Concluir':'Próximo →';get('tourDots').replaceChildren(...activeSteps.map((_,i)=>{const e=document.createElement('i');e.classList.toggle('current',i===step);return e}));layer.classList.toggle('welcome',!selector);const target=selector?document.querySelector(selector):null;target?.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});position();card.focus({preventScroll:true});
  // Keep the tour independent of the paused journey; animate only its presentation.
  animations.forEach(a=>a.cancel());animations=[];
  if(!reduced?.()&&!matchMedia('(prefers-reduced-motion: reduce)').matches&&typeof card.animate==='function'){
   animations=[card.animate([{opacity:.72,transform:'translateY(5px)'},{opacity:1,transform:'translateY(0)'}],{duration:180,easing:'cubic-bezier(.2,.7,.3,1)'}),spot.animate([{borderColor:'#cbbaf6'},{borderColor:'#9271e8'}],{duration:220,easing:'ease-out'})];
  }
 }
 function finish(){if(!active)return;active=false;animations.forEach(a=>a.cancel());animations=[];seen=true;try{localStorage.setItem(key,'seen')}catch{}layer.hidden=true;shell.inert=false;document.body.classList.remove('tour-active');onFinish?.();window.scrollTo({top:scrollY,behavior:'instant'});previous?.focus({preventScroll:true});}
 function start(){if(active)return;pause();previous=document.activeElement;scrollY=window.scrollY;step=0;active=true;document.body.classList.add('tour-active');onStart?.();shell.inert=true;layer.hidden=false;paint();}
 get('tourClose').onclick=finish;get('tourSkip').onclick=finish;get('tourPrev').onclick=()=>{if(step>0){step--;paint()}};get('tourNext').onclick=()=>{if(step===activeSteps.length-1)finish();else{step++;paint()}};
 layer.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();finish()}else if(e.key==='Tab'){const buttons=[...card.querySelectorAll('button:not(:disabled)')];const i=buttons.indexOf(document.activeElement);if(i<0||(!e.shiftKey&&i===buttons.length-1)||(e.shiftKey&&i===0)){e.preventDefault();buttons[e.shiftKey?buttons.length-1:0].focus()}}e.stopPropagation()});
 window.addEventListener('resize',position);window.addEventListener('scroll',position,{passive:true});
 if(profile.autoStart!==false&&!seen&&!new URLSearchParams(location.search).has('skipTour'))start();return {start,finish,get active(){return active}};
}
root.SGOnboarding={mount,steps};})(globalThis);
