// Presentation only: switching documents leaves the pinned player isolated.
function mountJourneySelector(pausePlayback) {
  const trigger = document.getElementById('journeySwitch');
  const dialog = document.getElementById('journeySelector');
  const search = document.getElementById('journeySearch');
  const empty = document.getElementById('journeySearchEmpty');
  const rows = [...dialog.querySelectorAll('[data-journey-search]')];
  const active = dialog.querySelector('[aria-current="page"]');
  const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('pt-BR');
  const filter = () => {
    const terms = normalize(search.value).trim().split(/\s+/).filter(Boolean);
    for (const row of rows) row.hidden = !terms.every(term => normalize(row.dataset.journeySearch).includes(term));
    empty.hidden = rows.some(row => !row.hidden);
  };
  const remember = () => {
    try { if (active) localStorage.setItem('living-studio.last-journey', active.dataset.journeyId); } catch {}
  };
  remember();
  // Browsers may restore a previously visited document from the back/forward cache.
  window.addEventListener('pageshow', remember);
  const place = () => {
    const rect = trigger.getBoundingClientRect();
    const width = Math.min(760, innerWidth - 24);
    dialog.style.setProperty('--selector-left', Math.max(12, Math.min(rect.left, innerWidth - width - 12)) + 'px');
    dialog.style.setProperty('--selector-top', Math.max(12, Math.min(rect.bottom + 8, innerHeight / 3)) + 'px');
  };
  trigger.addEventListener('click', () => {
    if (dialog.open) return;
    pausePlayback();
    search.value = '';
    filter();
    place();
    dialog.querySelector('.journey-results').scrollTop = 0;
    trigger.setAttribute('aria-expanded', 'true');
    dialog.showModal();
    // On touch screens, keep the cards visible until the user asks to type.
    if (!matchMedia('(pointer: coarse)').matches) search.focus({preventScroll: true});
  });
  window.addEventListener('resize', () => { if (dialog.open) place(); });
  search.addEventListener('input', filter);
  search.addEventListener('keydown', event => {
    if (event.key !== 'Enter') return;
    event.preventDefault();
    const visible = rows.filter(row => !row.hidden);
    if (visible.length === 1) visible[0].querySelector('a').click();
    else visible[0]?.querySelector('a').focus();
  });
  // A search input may consume Escape to clear its value. Always dismiss
  // the modal on the first Escape, regardless of which control has focus.
  dialog.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    event.preventDefault();
    event.stopPropagation();
    dialog.close();
  }, true);
  dialog.addEventListener('close', () => {
    trigger.setAttribute('aria-expanded', 'false');
    trigger.focus({preventScroll: true});
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
  active?.addEventListener('click', event => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    dialog.close();
  });
}
