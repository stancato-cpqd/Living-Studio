/* The tour previews navigation, not execution or formal process content. */
(() => {
  const home = document.querySelector('.playbook-home'), help = document.querySelector('[data-process-tour]');
  if (!home || !help || !window.SGTour) return;
  const send = detail => home.dispatchEvent(new CustomEvent('playbook:tour-preview', {detail}));
  const index = () => send({mode:'preview', station:null});
  const first = home.querySelector('.playbook-phases [data-map-select]');
  const station = () => send({mode:'preview', station:first?.dataset.mapSelect});
  const steps = [
    [null, 'Bem-vindo ao Process Studio', 'Use o mapa para explorar as atividades e ver como papéis, artefatos e habilitadores se relacionam com elas.', index],
    ['.map-viewport', 'Conheça o mapa', 'Cada estação representa uma macroatividade. Selecione uma estação para abrir os detalhes. Use os controles para ajustar o zoom.', index],
    [first ? '[data-station-detail="' + CSS.escape(first.dataset.mapSelect) + '"] .phase-heading' : null, 'Explore as atividades', 'Abra uma macroatividade para ver o objetivo, as atividades, os papéis, os artefatos, as orientações e os critérios de conclusão.', station],
    ['.playbook-card.playbook-team', 'Conheça os papéis', 'Veja o que cada papel faz e em quais atividades ele participa.', index],
    ['.playbook-card.playbook-artifacts', 'Acompanhe os artefatos', 'Abra a ficha de um artefato para ver seu tipo e onde ele pode ser criado, consultado, atualizado, validado ou publicado.', index],
    ['.playbook-support-links .playbook-enablers', 'Descubra os habilitadores', 'Veja como os habilitadores apoiam o trabalho e em quais atividades se aplicam.', index],
    ['.playbook-support-links .playbook-guides', 'Explore os guias e técnicas', 'Encontre orientações práticas, exemplos e o guia FLSA. Use os links para abrir as atividades relacionadas.', index],
    ['.playbook-context-links', 'Consulte as referências', 'Consulte os termos no glossário. Abra a documentação formal para ver o índice completo, o BPMN e os arquivos disponíveis.', index],
    ['[data-map-search]', 'Encontre o que precisa', 'Busque uma atividade, papel, artefato, habilitador, guia ou termo. Selecione um resultado para abri-lo.', index],
    ['.studio-global-nav a[href]:not([aria-current])', 'Veja o processo na prática', 'Abra Jornadas para ver simulações de como o processo funciona na prática.', index],
    ['[data-process-tour]', 'Ajuda sempre disponível', 'Use o ícone de ajuda para reabrir este tour a qualquer momento.', index],
  ];
  // A missing feature is omitted for processes whose catalog does not expose it.
  if (!first) steps.splice(2,1);
  help.hidden = false;
  const tour = SGTour.mount({steps, key:'living-studio.onboarding.process.v1', label:'CONHEÇA O PROCESSO',
    autoStart:!location.hash && !document.querySelector("[data-release-notice]:not([hidden])"),
    onStart:() => send({mode:'start'}),
    onFinish:() => send({mode:'finish'})});
  help.addEventListener('click', () => { help.focus({preventScroll:true}); tour.start(); });
})();
