/* The tour previews navigation, not execution or formal process content. */
(() => {
  const home = document.querySelector('.playbook-home'), help = document.querySelector('[data-process-tour]');
  if (!home || !help || !window.SGTour) return;
  const send = detail => home.dispatchEvent(new CustomEvent('playbook:tour-preview', {detail}));
  const index = () => send({mode:'preview', station:null});
  const first = home.querySelector('.playbook-phases [data-map-select]');
  const station = () => send({mode:'preview', station:first?.dataset.mapSelect});
  const steps = [
    [null, 'Bem-vindo ao Process Studio', 'Explore o processo de forma interativa: navegue pelo mapa ou descubra como papéis, artefatos e habilitadores se relacionam às atividades.', index],
    ['.map-viewport', 'Conheça o mapa', 'Cada estação representa uma macroatividade. Selecione uma estação para aproximar o mapa e explorar seus detalhes. Use os controles para mudar o zoom.', index],
    [first ? '[data-station-detail="' + CSS.escape(first.dataset.mapSelect) + '"] .phase-heading' : null, 'Explore as atividades', 'Ao selecionar uma macroatividade, consulte o objetivo, as atividades, seus papéis e artefatos, além dos critérios de conclusão e das orientações.', station],
    ['.playbook-card.playbook-team', 'Conheça os papéis', 'Explore as responsabilidades de cada perfil e encontre as atividades das quais ele participa.', index],
    ['.playbook-card.playbook-artifacts', 'Acompanhe os artefatos', 'Consulte suas fichas, tipos e operações previstas: criação, consulta, atualização, validação e publicação.', index],
    ['.playbook-support-links .playbook-enablers', 'Descubra os habilitadores', 'Explore como os habilitadores apoiam as atividades e ajudam a aumentar a produtividade e a qualidade.', index],
    ['.playbook-support-links .playbook-guides', 'Explore os guias e técnicas', 'Consulte orientações práticas, exemplos e o guia FLSA, com vínculos para as atividades do processo.', index],
    ['.playbook-context-links', 'Consulte as referências', 'O glossário explica os termos do processo. A documentação formal abre o índice completo, com BPMN e arquivos para download.', index],
    ['[data-map-search]', 'Encontre o que precisa', 'Busque atividades, papéis, artefatos, habilitadores, guias ou termos e navegue diretamente até o resultado.', index],
    ['.studio-global-nav a[href]:not([aria-current])', 'Veja o processo na prática', 'Nas Jornadas, acompanhe simulações que mostram como o processo funciona em situações reais.', index],
    ['[data-process-tour]', 'Ajuda sempre disponível', 'Reabra este tour pelo ícone de ajuda a qualquer momento. Depois, continue explorando o processo no seu ritmo.', index],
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
