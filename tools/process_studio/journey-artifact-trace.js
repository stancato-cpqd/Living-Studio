/* Read-only projection of structured events at the engine's committed beat. */
(() => {
  const view = document.getElementById('artifactTraceView');
  if (!view) return;
  const data = JSON.parse(view.dataset.trace);
  const records = new Map(data.records.map(r => [r.id, r]));
  const expected = new Map(data.expected.map(r => [r.id, r]));
  const dialog = document.getElementById('artifactTraceDialog');
  const detail = document.getElementById('traceDetail');
  const context = document.getElementById('sceneProcessLinks');
  const search = document.getElementById('traceSearch');
  let committed = -1, activity = null, selected = null, opener = null;

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function button(text, cls, fn) {
    const b = el('button', cls, text); b.type = 'button'; b.addEventListener('click', fn); return b;
  }
  function icon(markup) {
    const node = el('span', 'trace-icon');
    // Only the fixed server-generated SVG from the process icon registry.
    node.innerHTML = markup;
    return node;
  }
  function badge(label, tone = 'unspecified') {
    return el('span', 'artifact-action action-' + tone, label);
  }
  function expectedBadge(a, name, tone, artifact) {
    const item = a.operationDetails?.find(d => d.label === name && d.tone === tone);
    return window.LivingArtifactConditions?.badge(item, artifact) || badge(name, tone);
  }
  const occurred = r => r.events.filter(e => e.index <= committed);
  const latest = r => occurred(r).filter(e => e.lifecycle).at(-1);
  const state = r => latest(r) || {label: 'A percorrer', tone: 'unspecified'};
  const canOpen = r => Boolean(occurred(r).some(e => e.lifecycle) && r.viewer);
  function recordRow(r) {
    const b = button('', 'trace-record', () => openDetail(r.id, b));
    b.dataset.traceInstance = r.id;
    const s = state(r);
    b.dataset.traceState = s.label;
    b.append(icon(r.icon));
    const copy = el('span', 'trace-record-copy');
    copy.append(el('strong', '', r.id + ' · ' + r.kind), el('small', '', r.title === r.kind ? (r.reason || '') : r.title));
    b.append(copy);
    const status = el('span', 'trace-status');
    status.append(badge(s.label, s.tone));
    if (occurred(r).some(e => e.review)) status.append(badge('Revisar aderência', 'updated'));
    if (!r.type) status.append(el('small', '', 'Contextual'));
    b.append(status, el('span', 'trace-chevron', '›'));
    return b;
  }
  function expectedRows(items, container) {
    container.replaceChildren();
    if (!items.length) return;
    container.append(el('h3', '', 'Tipos previstos sem instância vinculada'),
      el('p', 'formal-context-note', 'Referências do processo; não indicam criação nem execução na jornada.'));
    for (const r of items) {
      const item = el('div', 'trace-expected-row');
      item.append(icon(r.icon));
      const copy = el('div', 'trace-record-copy');
      const link = el('a', '', r.name); link.href = r.source;
      copy.append(link);
      for (const a of r.activities) {
        const row = el('div', 'trace-expected-activity');
        row.append(el('small', '', a.label), badge(a.status === 'planned' ? 'Planejada' : 'Sem evidência'));
        for (const [name, tone] of a.operations) row.append(expectedBadge(a, name, tone, r.name));
        copy.append(row);
      }
      item.append(copy); container.append(item);
    }
  }
  function matches(r) {
    const needle = search.value.trim().toLocaleLowerCase('pt-BR');
    return [r.id,r.kind,r.title,r.name,r.reason].filter(Boolean).join(' ').toLocaleLowerCase('pt-BR').includes(needle);
  }
  function renderLists() {
    const list = document.getElementById('traceList');
    list.replaceChildren();
    const filtered = data.records.filter(matches);
    const seen = filtered.filter(r => latest(r));
    const future = filtered.filter(r => !latest(r));
    for (const [title, values] of [['Observados até aqui', seen], ['A percorrer', future]]) {
      if (!values.length) continue;
      list.append(el('h3', '', title));
      for (const r of values) list.append(recordRow(r));
    }
    if (!filtered.length) list.append(el('p', 'formal-context-note', 'Nenhuma instância encontrada.'));
    const mapped = new Set(data.records.map(r => r.type));
    expectedRows(data.expected.filter(r => !mapped.has(r.id) && matches(r)), document.getElementById('traceExpected'));
    for (const container of context.querySelectorAll('[data-trace-context]')) {
      const aid = container.dataset.traceContext;
      const types = new Set(data.expected.filter(r => r.activities.some(a => a.id === aid)).map(r => r.id));
      const relevant = data.records.filter(r => types.has(r.type) || r.activities.includes(aid));
      container.replaceChildren(el('h3', '', 'Instâncias na jornada'),
        el('p', 'formal-context-note', 'Última ação observada até o cursor. Selecione para ver o histórico.'));
      if (!relevant.length) container.append(el('p', 'formal-context-note', 'Nenhuma instância vinculada a esta atividade.'));
      for (const r of relevant) container.append(recordRow(r));
    }
  }
  function closeForNavigation() {
    opener = null;
    dialog.close();
    if (context.open) context.close();
  }
  function selectRelated(id) {
    selected = records.get(id);
    renderDetail();
    detail.scrollTop = 0;
    dialog.querySelector('.journey-dialog-close').focus();
  }
  function renderDetail() {
    const r = selected;
    if (!r) return;
    document.getElementById('traceTitle').textContent = r.id + ' · ' + r.kind;
    document.getElementById('traceSubtitle').textContent = r.type ? 'Artefato formal · ' + r.type : 'Artefato contextual';
    detail.replaceChildren(el('h3', '', r.title));
    const s = state(r);
    detail.append(badge(s.label, s.tone));
    if (r.reason) detail.append(el('p', 'formal-context-note', r.reason));
    if (canOpen(r)) detail.append(button('Abrir ' + (r.viewer === 'artifact' ? 'documento' : 'registro'), 'trace-open-record', () => {
      closeForNavigation();
      document.dispatchEvent(new CustomEvent('living-studio:trace-record', {detail: {id:r.id, kind:r.viewer}}));
    }));
    if (r.source) {
      const link = el('a', 'trace-source', 'Ver definição no Process Studio'); link.href = r.source; detail.append(link);
    }
    const history = occurred(r);
    detail.append(el('h3', 'trace-section-title', 'Histórico até aqui'));
    if (!history.length) detail.append(el('p', 'formal-context-note', 'Nenhum evento observado até este momento.'));
    const timeline = el('ol', 'trace-timeline');
    for (const e of history) {
      const item = el('li', 'trace-event'); item.dataset.traceEvent = e.id;
      const top = el('div', 'trace-event-top');
      top.append(badge(e.label, e.tone), el('small', '', 'Dia ' + e.day + ' · ' + e.id));
      item.append(top, el('strong', '', e.activityLabel), el('p', 'trace-event-actor', e.actor));
      if (e.requestedBy) item.append(el('p', 'formal-context-note', 'Solicitado por: ' + e.requestedBy));
      if (!e.formal) item.append(el('small', 'trace-event-kind', r.type ? 'Evento complementar · não é operação formal' : 'Evento contextual · não é operação formal'));
      if (e.detail) item.append(el('p', '', e.detail));
      if (e.review) {
        const warning = el('div', 'trace-warning');
        warning.append(badge('Revisar aderência', 'updated'), el('p', '', e.review.message + '. ' + e.review.reason));
        item.append(warning);
      }
      item.append(button('Ir para cena ' + e.beat + ' →', 'trace-jump', () => {
        closeForNavigation();
        document.dispatchEvent(new CustomEvent('living-studio:trace-seek', {detail:e.beat}));
      }));
      timeline.append(item);
    }
    detail.append(timeline);
    const remaining = r.events.length - history.length;
    if (remaining) detail.append(el('p', 'formal-context-note', remaining + ' evento(s) ainda a percorrer na narrativa.'));
    const related = new Set(history.flatMap(e => e.related));
    for (const other of data.records) if (other.id !== r.id && occurred(other).some(e => e.related.includes(r.id))) related.add(other.id);
    if (related.size) {
      detail.append(el('h3', 'trace-section-title', 'Relacionados até aqui'));
      for (const id of related) if (records.has(id)) detail.append(button(id + ' · ' + records.get(id).kind + ' ›', 'trace-related', () => selectRelated(id)));
    }
    const definition = expected.get(r.type);
    if (definition) {
      detail.append(el('h3', 'trace-section-title', 'Operações previstas no processo'),
        el('p', 'formal-context-note', 'Previsão por atividade do recorte; não significa que ocorreu nesta instância.'));
      for (const a of definition.activities) {
        const block = el('div', 'trace-expected-activity');
        block.append(el('strong', '', a.label));
        if (a.status === 'planned') block.append(badge('Planejada'));
        for (const [name,tone] of a.operations) block.append(expectedBadge(a, name, tone, r.kind));
        detail.append(block);
      }
    }
  }
  function openDetail(id, source) {
    opener = source;
    selected = records.get(id);
    document.dispatchEvent(new Event('living-studio:process-pause'));
    renderDetail();
    dialog.showModal();
    detail.scrollTop = 0;
  }
  dialog.addEventListener('close', () => {
    if (!opener) return;
    if (opener.isConnected) opener.focus();
    else if (context.open) context.querySelector('[data-formal-tab=artifacts]').focus();
    else document.getElementById('openArtifacts').focus();
    opener = null;
  });
  search.addEventListener('input', renderLists);
  document.getElementById('traceOpenLegacy').addEventListener('click', () => document.dispatchEvent(new Event('living-studio:trace-legacy')));
  document.addEventListener('living-studio:process-frame', event => {
    activity = event.detail.kind === 'dialogue' ? event.detail.index : null;
    syncObservation();
  });
  function syncObservation() {
    for (const section of context.querySelectorAll('[data-scene-process-beat]')) {
      const actions = section.querySelector('[data-trace-observed]');
      const pending = section.querySelector('[data-trace-pending]');
      if (actions && pending) {
        actions.hidden = activity === null || committed < activity;
        pending.hidden = !actions.hidden;
      }
    }
  }
  document.addEventListener('living-studio:trace-cursor', ({detail: index}) => {
    if (index === committed) return;
    committed = index;
    syncObservation();
    renderLists();
    if (dialog.open) renderDetail();
    const count = data.records.filter(r => latest(r)).length;
    const badge = document.getElementById('artifactCount');
    badge.textContent = count; badge.hidden = !count;
    const nav = document.getElementById('openArtifacts');
    nav.title = 'Artefatos da jornada · ' + count + ' observados';
    nav.setAttribute('aria-label', nav.title);
  });
  renderLists();
})();
