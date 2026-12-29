(() => {
  const runtime = window.livingStudioClassicRuntime;
  const searchKey = runtime?.searchKey || location.pathname;
  const form = document.querySelector('.search-form');
  const status = document.getElementById('search-status');
  const list = document.getElementById('search-results');
  const more = document.getElementById('more-results');
  const params = new URLSearchParams(location.search);
  const query = (params.get('q') || '').trim();
  form.elements.q.value = query;
  const filter = form.elements.tipo;
  if (filter && [...filter.options].some(option => option.value === params.get('tipo'))) {
    filter.value = params.get('tipo');
  }
  const recentKey = 'living-studio.process-search:' + searchKey;
  const history = document.getElementById('search-history');
  let recent = [];
  try {
    const stored = JSON.parse(localStorage.getItem(recentKey) || '[]');
    if (Array.isArray(stored)) recent = stored.filter(q => typeof q === 'string').slice(0, 6);
    if (query) localStorage.setItem(recentKey, JSON.stringify([query, ...recent.filter(q => q !== query)].slice(0, 6)));
  } catch {}
  if (!query) {
    form.elements.q.focus();
    if (recent.length) {
      const label = document.createElement('p');
      label.textContent = 'Buscas recentes';
      history.append(label);
      for (const previous of recent) {
        const link = document.createElement('a');
        link.className = 'theme-button';
        const url = new URL(runtime?.searchURL || location.href);
        url.searchParams.set('q',previous);
        link.href = url.href;
        link.textContent = previous;
        history.append(link, ' ');
      }
      const clear = document.createElement('button');
      clear.className = 'theme-button';
      clear.textContent = 'Limpar histórico';
      clear.addEventListener('click', () => {
        try { localStorage.removeItem(recentKey); } catch {}
        history.replaceChildren();
        form.elements.q.focus();
      });
      history.append(clear);
    }
    return;
  }

  const fold = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR');
  const folded = fold(query);
  const words = folded.match(/[\p{L}\p{N}]+/gu) || [];
  const shortWords = words.filter(word => word.length < 3);

  function near(a, b) {
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0;
    while (i < a.length && a[i] === b[i]) i++;
    if (a.length !== b.length) return a.slice(i + Number(a.length > b.length)) === b.slice(i + Number(b.length > a.length));
    return a.slice(i + 1) === b.slice(i + 1)
      || (a[i] === b[i + 1] && b[i] === a[i + 1] && a.slice(i + 2) === b.slice(i + 2));
  }

  function score(row) {
    const id = fold(row.id);
    const title = fold(row.titulo);
    const text = fold(row.texto);
    if (id === folded) return 0;
    if (row.tipo !== 'Trecho' && title === folded) return 1;
    if (row.tipo !== 'Trecho' && title.startsWith(folded) && !shortWords.length) return 2;
    const haystack = row.tipo === 'Trecho' ? [id, text].join(' ') : [id, title, text].join(' ');
    const tokens = shortWords.length ? new Set(haystack.match(/[\p{L}\p{N}]+/gu)) : null;
    if (!words.length) return null;
    if (!words.every(word => word.length < 3 ? tokens.has(word) : haystack.includes(word))) {
      const candidates = [...haystack.matchAll(/[\p{L}\p{N}-]+/gu)].map(word => word[0]);
      return words.every(word => word.length < 5
        ? candidates.includes(word)
        : candidates.some(candidate => near(word, candidate))) ? 6 : null;
    }
    if (row.tipo === 'Trecho') return 5;
    const titleTokens = shortWords.length ? new Set(title.match(/[\p{L}\p{N}]+/gu)) : null;
    if (words.every(word => word.length < 3 ? titleTokens.has(word) : title.includes(word))) return 3;
    return 4;
  }

  function resultNode(row) {
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.className = 'card-link';
    a.href = row.href;
    const meta = document.createElement('span');
    meta.className = 'record-id';
    meta.textContent = row.tipo + ' · ' + row.id;
    const title = document.createElement('span');
    title.className = row.tipo === 'Ticket' ? 'card-title flow-ticket-result' : 'card-title';
    title.textContent = row.titulo;
    a.append(meta, title);
    if (row.texto) {
      const detail = document.createElement('span');
      detail.className = 'card-detail';
      const clean = row.texto.replace(/\s+/g, ' ').trim();
      const at = fold(clean).indexOf(folded);
      const start = Math.max(0, at - 55);
      const end = Math.min(clean.length, start + 220);
      if (at >= 0) {
        const mark = document.createElement('mark');
        mark.textContent = clean.slice(at, at + query.length);
        detail.append((start ? '…' : '') + clean.slice(start, at), mark, clean.slice(at + query.length, end) + (end < clean.length ? '…' : ''));
      } else {
        detail.textContent = clean.slice(start, end).trim() + (end < clean.length ? '…' : '');
      }
      a.append(detail);
    }
    li.append(a);
    return li;
  }

  (runtime ? runtime.search() : fetch(new URL('indice-busca.json', location).href)
    .then(response => {
      if (!response.ok) throw new Error('Índice indisponível');
      return response.json();
    }))
    .then(rows => {
      const results = rows
        .filter(row => !filter?.value || row.tipo === filter.value || row.grupoFluxo === filter.value)
        .map(row => ({row, rank: score(row)}))
        .filter(entry => entry.rank !== null)
        .sort((a, b) => a.rank - b.rank);
      try {
        sessionStorage.setItem('living-studio.process-results:' + searchKey, JSON.stringify({
          search: location.href,
          urls: [...new Set(results.map(({row}) => new URL(row.href, location).href))],
        }));
      } catch {}
      let shown = 0;
      function showNext() {
        const next = results.slice(shown, shown + 30).map(({row}) => resultNode(row));
        list.append(...next);
        shown += next.length;
        more.hidden = shown >= results.length;
        if (more.hidden && document.activeElement === more) next[0]?.firstElementChild.focus();
        status.textContent = results.length
          ? `${shown} de ${results.length} ${results.length === 1 ? 'resultado' : 'resultados'} para “${query}”.`
          : `Nenhum resultado para “${query}”.`;
      }
      showNext();
      more.addEventListener('click', showNext);
    })
    .catch(() => {
      status.textContent = 'Não foi possível carregar o índice de busca local.';
    });
})();
