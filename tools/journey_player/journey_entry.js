// Institutional navigation never redirects automatically. The index is generated
// from the same published inputs as the process reader and journey player.
(() => {
  const entries = JSON.parse(document.getElementById('entry-data').textContent);
  const searchForm = document.getElementById('entry-search-form');
  const search = document.getElementById('entry-search');
  const catalog = document.getElementById('entry-catalog');
  const results = document.getElementById('entry-results');
  const list = document.getElementById('entry-results-list');
  const status = document.getElementById('entry-status');
  const resume = document.getElementById('entry-resume');
  const resumeLink = document.getElementById('entry-resume-link');
  const norm = value => (value || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('pt-BR');
  const context = row => (row.contexts || []).map(c => `${c.title} · v${c.version}`).join(' / ');
  function destination(href, journey) {
    const url = new URL(href, location.href);
    if (journey) {
      // Legacy root bookmarks may carry a player query/fragment. Preserve them
      // on the chosen destination; an explicit search hit may select its beat.
      const params = new URLSearchParams(location.search);
      params.delete('q');
      for (const [key, value] of url.searchParams) params.set(key, value);
      url.search = params.toString();
      if (!url.hash) url.hash = location.hash;
    }
    return url.href;
  }
  for (const link of document.querySelectorAll('a[data-entry-journey][href]')) {
    link.href = destination(link.getAttribute('href'), true);
  }
  function updateResume() {
    let last;
    try { last = localStorage.getItem('living-studio.last-journey'); } catch {}
    const match = entries.find(row => row.kind === 'Jornada' && row.id === last);
    resume.hidden = !match;
    if (!match) { resumeLink.removeAttribute('href'); return; }
    resumeLink.href = destination(match.href, true);
    resumeLink.querySelector('strong').textContent = match.title;
  }
  updateResume();
  addEventListener('pageshow', updateResume);
  addEventListener('storage', updateResume);
  document.getElementById('theme').addEventListener('click', () => SGTheme.open());
  const indexed = entries.map(row => ({row, primary: norm([row.title, row.description, row.aliases, context(row)].join(' ')),
    passages: row.passages.map(p => ({...p, normalized: norm(p.text)}))}));
  function filter() {
    const terms = norm(search.value).trim().split(/\s+/).filter(Boolean);
    catalog.hidden = terms.length > 0;
    results.hidden = !terms.length;
    list.replaceChildren();
    if (!terms.length) return;
    const matches = [];
    for (const {row, primary, passages} of indexed) {
      const primaryMatch = terms.every(t => primary.includes(t));
      const passage = passages.find(p => terms.every(t => `${primary} ${p.normalized}`.includes(t)));
      if (!primaryMatch && !passage && !terms.every(t => primary.includes(t) || passages.some(p => p.normalized.includes(t)))) continue;
      matches.push({row, primaryMatch, passage});
    }
    matches.sort((a,b) => Number(b.primaryMatch) - Number(a.primaryMatch) || a.row.title.localeCompare(b.row.title, 'pt-BR'));
    for (const {row, primaryMatch, passage} of matches) {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.className = 'entry-result';
      a.href = destination(row.href, row.kind === 'Jornada');
      const kind = document.createElement('small');
      kind.textContent = [row.kind, row.version ? `v${row.version}` : context(row)].filter(Boolean).join(' · ');
      const title = document.createElement('strong'); title.textContent = row.title;
      const description = document.createElement('span'); description.textContent = row.description;
      a.append(kind, title, description);
      li.append(a);
      if (!primaryMatch && passage?.href) {
        const detail = document.createElement('a'); detail.className = 'entry-match';
        detail.href = destination(passage.href, row.kind === 'Jornada');
        detail.textContent = passage.title ? `Abrir trecho · ${passage.title}` : 'Abrir cena correspondente';
        li.append(detail);
      }
      list.append(li);
    }
    status.textContent = matches.length ? `${matches.length} ${matches.length === 1 ? 'resultado' : 'resultados'}` : 'Nenhum processo ou jornada encontrado.';
  }
  searchForm.hidden = false;
  search.value = new URLSearchParams(location.search).get('q') || '';
  search.addEventListener('input', filter);
  searchForm.addEventListener('submit', event => { event.preventDefault(); filter(); list.querySelector('a')?.focus(); });
  search.addEventListener('keydown', event => {
    if (event.key === 'Escape' && search.value) { event.preventDefault(); search.value = ''; filter(); }
  });
  filter();
})();
