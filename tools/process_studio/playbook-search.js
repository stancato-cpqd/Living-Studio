(() => {
  const dialog = document.querySelector('[data-map-finder]');
  const trigger = document.querySelector('[data-map-search]');
  if (!dialog || !trigger || !dialog.showModal) return;

  const form = dialog.querySelector('form');
  const input = form.elements.q;
  const filters = dialog.querySelector('.map-search-filters');
  const body = dialog.querySelector('.map-search-body');
  const status = dialog.querySelector('.map-search-status');
  const results = dialog.querySelector('[data-map-search-results]');
  const more = dialog.querySelector('[data-map-search-more]');
  const classic = dialog.querySelector('[data-classic-search]');
  const home = dialog.closest('.playbook-home');
  const storageKey = 'living-studio.playbook-search:' + location.pathname;
  const types = ['Todos', 'Definição', 'IA', 'Fase', 'Regra', 'Atividade', 'Artefato', 'Papel', 'Critério', 'Seção', 'Trecho'];
  const fold = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR');
  const words = text => fold(text).match(/[\p{L}\p{N}]+/gu) || [];
  const shortText = text => text.replace(/\s+/g, ' ').trim();
  let rows = null;
  let loading;
  let filter = types[0];
  let limit = 40;
  let recent = [];
  let selected = null;
  let returnFocus = trigger;
  try {
    const stored = JSON.parse(localStorage.getItem(storageKey) || '[]');
    if (Array.isArray(stored)) recent = stored.filter(item => typeof item === 'string').slice(0, 6);
  } catch {}

  function storeRecent() {
    try { localStorage.setItem(storageKey, JSON.stringify(recent)); } catch {}
  }

  function remember() {
    const q = input.value.trim();
    if (!q) return;
    recent = [q, ...recent.filter(item => fold(item) !== fold(q))].slice(0, 6);
    storeRecent();
  }

  function element(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (tag === 'button') node.type = 'button';
    return node;
  }

  function highlight(node, text, terms, snippet = false) {
    const clean = shortText(text);
    const folded = fold(clean);
    const ranges = [];
    for (const term of terms) {
      for (let at = folded.indexOf(term); at !== -1; at = folded.indexOf(term, at + term.length)) {
        ranges.push([at, at + term.length]);
      }
    }
    ranges.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
    const start = snippet ? Math.max(0, (ranges[0]?.[0] ?? 0) - 55) : 0;
    const end = snippet ? Math.min(clean.length, start + 200) : clean.length;
    let cursor = start;
    if (start) node.append('…');
    for (const [from, to] of ranges) {
      if (from < cursor || to > end) continue;
      node.append(clean.slice(cursor, from), element('mark', '', clean.slice(from, to)));
      cursor = to;
    }
    node.append(clean.slice(cursor, end) + (end < clean.length ? '…' : ''));
  }

  function matches(query, terms) {
    const phrase = fold(query);
    const candidates = [];
    for (const row of rows) {
      const info = row.mapa || {};
      const kind = info.tipo || row.tipo;
      const title = info.titulo || row.titulo;
      const text = info.texto || row.texto;
      const options = info.ia ? [kind, 'IA'] : [kind];
      if (filter !== 'Todos' && !options.includes(filter)) continue;
      const label = fold(title);
      const id = fold(row.id);
      const searchable = row.tipo === 'Trecho' ? fold(text) : [id, label, fold(text)].join(' ');
      const tokens = terms.some(term => term.length < 3) ? new Set(words(searchable)) : null;
      const exact = row.tipo !== 'Trecho' && (label === phrase || id === phrase);
      if (!exact && !terms.every(term => term.length < 3 ? tokens.has(term) : searchable.includes(term))) continue;
      const rank = exact ? 0 : row.tipo === 'Trecho' ? 4 : label.startsWith(phrase) ? 1 : label.includes(phrase) ? 2 : 3;
      candidates.push({row, info, title, text, kind: filter === 'IA' ? 'IA' : kind, rank});
    }
    const activities = new Set();
    return candidates.sort((a, b) => a.rank - b.rank).filter(({info}) => {
      if (!info.atividade) return true;
      if (activities.has(info.atividade)) return false;
      activities.add(info.atividade);
      return true;
    });
  }

  function openResult(result, opener) {
    remember();
    if (result.info.estacao) {
      returnFocus = null;
      dialog.close();
      home.dispatchEvent(new CustomEvent('playbook:search-result', {detail: result.info}));
    } else {
      selected = {result, opener};
      renderDetail();
    }
  }

  function renderDetail() {
    const {result} = selected;
    results.replaceChildren();
    more.hidden = true;
    status.textContent = result.kind;
    const back = element('button', 'map-search-back', '‹ Voltar aos resultados');
    back.addEventListener('click', () => {
      const {opener} = selected;
      selected = null;
      render();
      [...results.querySelectorAll('button')].find(button => button.dataset.result === opener)?.focus();
    });
    const title = element('h2', 'map-search-detail-title', result.title);
    const text = element('p', 'map-search-detail', result.text || 'Consulte a ficha para ver mais informações.');
    const link = element('a', 'map-search-back', 'Abrir na navegação clássica');
    link.href = result.row.href;
    results.append(back, title, text, link);
    body.scrollTop = 0;
    back.focus();
  }

  function showRecent() {
    status.textContent = recent.length ? 'Buscas recentes' : 'Busque por atividade, artefato, papel ou termo.';
    for (const query of recent) {
      const button = element('button', 'map-search-recent', query);
      button.addEventListener('click', () => {
        input.value = query;
        renderNew();
        input.focus();
      });
      results.append(button);
    }
    if (recent.length) {
      const clear = element('button', 'map-search-recent', 'Limpar histórico');
      clear.addEventListener('click', () => {
        recent = [];
        storeRecent();
        render();
        input.focus();
      });
      results.append(clear);
    }
  }

  function render() {
    const query = input.value.trim();
    const terms = words(query);
    classic.href = classic.pathname + (query ? '?' + new URLSearchParams({q: query}) : '');
    results.replaceChildren();
    more.hidden = true;
    if (!terms.length) {
      showRecent();
      return;
    }
    if (!rows) {
      status.textContent = loading ? 'Carregando busca…' : 'O índice de busca está indisponível. Tente abrir a busca novamente.';
      return;
    }
    const found = matches(query, terms);
    status.textContent = found.length ? found.length + (found.length === 1 ? ' resultado' : ' resultados') : 'Nenhum resultado';
    more.hidden = found.length <= limit;
    const groups = groupResults(found);
    let remaining = limit;
    for (const [name, entries] of groups) {
      if (!remaining) break;
      const group = element('section', 'map-search-group');
      const heading = element('h2', '', name);
      heading.append(element('small', '', String(entries.length)));
      group.append(heading);
      for (const result of entries.slice(0, remaining)) {
        const button = element('button', 'map-search-result');
        button.dataset.result = result.row.href;
        const title = element('strong');
        highlight(title, result.title, terms);
        button.append(element('small', '', result.kind), title);
        if (result.text) {
          const detail = element('span');
          highlight(detail, result.text, terms, true);
          button.append(detail);
        }
        button.addEventListener('click', () => openResult(result, button.dataset.result));
        group.append(button);
        remaining--;
      }
      results.append(group);
    }
  }

  function groupName({info, row}) {
    if (info.grupo) return info.grupo;
    return ({Artefato: 'Catálogo de artefatos', Papel: 'Papéis e responsabilidades'})[row.tipo] || 'Documentação';
  }

  function groupResults(found) {
    const groups = new Map();
    for (const result of found) {
      const group = groupName(result);
      if (!groups.has(group)) groups.set(group, []);
      groups.get(group).push(result);
    }
    return groups;
  }

  function renderNew() {
    selected = null;
    limit = 40;
    body.scrollTop = 0;
    render();
  }

  function show() {
    if (dialog.open) {
      input.focus();
      return;
    }
    returnFocus = document.activeElement;
    dialog.showModal();
    input.focus();
    if (!rows && !loading) {
      loading = fetch(new URL('indice-busca.json?modo=mapa', location.href), {cache: 'no-cache'}).then(response => {
        if (!response.ok) throw Error('Índice indisponível');
        return response.json();
      }).then(index => { rows = index; }).catch(() => {}).finally(() => {
        loading = null;
        if (dialog.open && !selected) render();
      });
    }
    renderNew();
  }

  for (const type of types) {
    const chip = element('button', '', type);
    chip.setAttribute('aria-pressed', String(filter === type));
    chip.addEventListener('click', () => {
      filter = type;
      for (const button of filters.children) button.setAttribute('aria-pressed', String(button === chip));
      renderNew();
    });
    filters.append(chip);
  }
  input.addEventListener('input', renderNew);
  form.addEventListener('submit', event => {
    event.preventDefault();
    remember();
    results.querySelector('.map-search-result')?.focus();
  });
  more.addEventListener('click', () => { limit += 40; render(); if (more.hidden) results.querySelector('.map-search-result:last-child')?.focus(); });
  trigger.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    show();
  });
  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && !event.altKey && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      show();
    }
  }, true);
  dialog.querySelector('[data-search-close]').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener('close', () => {
    if (dialog.open) return;
    remember();
    input.value = '';
    returnFocus?.focus({preventScroll: true});
  });
})();
