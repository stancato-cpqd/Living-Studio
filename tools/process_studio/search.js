(() => {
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
  if (!query) return;

  const fold = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR');
  const folded = fold(query);
  const words = folded.match(/[\p{L}\p{N}]+/gu) || [];
  const shortWords = words.filter(word => word.length < 3);

  function score(row) {
    const id = fold(row.id);
    const title = fold(row.titulo);
    const text = fold(row.texto);
    if (id === folded) return 0;
    if (row.tipo !== 'Trecho' && title === folded) return 1;
    if (row.tipo !== 'Trecho' && title.startsWith(folded) && !shortWords.length) return 2;
    const haystack = row.tipo === 'Trecho' ? [id, text].join(' ') : [id, title, text].join(' ');
    const tokens = shortWords.length ? new Set(haystack.match(/[\p{L}\p{N}]+/gu)) : null;
    if (!words.length || !words.every(word => word.length < 3 ? tokens.has(word) : haystack.includes(word))) return null;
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
    title.className = 'card-title';
    title.textContent = row.titulo;
    a.append(meta, title);
    if (row.texto) {
      const detail = document.createElement('span');
      detail.className = 'card-detail';
      const clean = row.texto.replace(/\s+/g, ' ').trim();
      const at = fold(clean).indexOf(folded);
      const start = Math.max(0, at - 55);
      const end = Math.min(clean.length, start + 220);
      detail.textContent = (start ? '…' : '') + clean.slice(start, end).trim() + (end < clean.length ? '…' : '');
      a.append(detail);
    }
    li.append(a);
    return li;
  }

  fetch(new URL('indice-busca.json', location).href)
    .then(response => {
      if (!response.ok) throw new Error('Índice indisponível');
      return response.json();
    })
    .then(rows => {
      const results = rows
        .filter(row => !filter?.value || row.tipo === filter.value)
        .map(row => ({row, rank: score(row)}))
        .filter(entry => entry.rank !== null)
        .sort((a, b) => a.rank - b.rank);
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
