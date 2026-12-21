(() => {
  const main = document.querySelector('[data-process-root]');
  const root = new URL(main.dataset.processRoot, location.href);

  // A browser may treat programmatic focus after a tap as :focus-visible
  // (notably Safari). Keep the destination focused for semantics and scrolling,
  // but prevent the global keyboard outline from appearing on pointer navigation.
  // Text entry retains its normal focus indicator, regardless of modality.
  let pointerNavigation = false;
  let pointerFocus = null;
  function clearPointerFocus() {
    pointerFocus?.removeAttribute('data-process-pointer-focus');
    pointerFocus = null;
  }
  function markPointerFocus(target) {
    clearPointerFocus();
    if (!pointerNavigation || !(target instanceof HTMLElement) ||
        target.matches('input, textarea, select, [contenteditable]:not([contenteditable="false"])')) return;
    pointerFocus = target;
    target.setAttribute('data-process-pointer-focus', '');
  }
  function usePointer() {
    pointerNavigation = true;
    markPointerFocus(document.activeElement);
  }
  document.addEventListener('pointerdown', usePointer, {capture: true, passive: true});
  document.addEventListener('touchstart', usePointer, {capture: true, passive: true});
  document.addEventListener('click', event => {
    if (event.detail > 0) usePointer();
  }, true);
  document.addEventListener('keydown', () => {
    pointerNavigation = false;
    clearPointerFocus();
  }, true);
  document.addEventListener('focusin', event => markPointerFocus(event.target), true);
  document.addEventListener('focusout', clearPointerFocus, true);

  const releasePicker = main.querySelector('.release-picker');
  function closeReleasePickerOutside(event) {
    if (releasePicker?.open && !releasePicker.contains(event.target)) releasePicker.open = false;
  }
  if (releasePicker) {
    document.addEventListener('click', closeReleasePickerOutside);
    document.addEventListener('focusin', closeReleasePickerOutside);
  }

  // One transient destination cue for the reader, map, roles and glossary.
  // Keep focus/scroll behavior independent (including keyboard focus-visible).
  let illuminated = null;
  let glowTimeout;
  function clearGlow() {
    clearTimeout(glowTimeout);
    illuminated?.removeAttribute('data-navigation-highlight');
    illuminated = null;
  }
  function illuminate(target) {
    clearGlow();
    if (!(target instanceof HTMLElement) || !main.contains(target)) return;
    // Restart the effect even if the same destination is opened repeatedly.
    void target.offsetWidth;
    illuminated = target;
    target.setAttribute('data-navigation-highlight', '');
    glowTimeout = setTimeout(clearGlow, 2800);
  }
  main.addEventListener('process:navigation-highlight', event => illuminate(event.target));
  main.addEventListener('process:clear-navigation-highlight', clearGlow);

  function illuminateFragment() {
    // The playbook map owns its station fragment and selection.
    if (main.querySelector('.playbook-home')) return;
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const target = document.getElementById(id);
    if (target?.closest('.document, .glossary-group')) illuminate(target);
    else clearGlow();
  }
  window.addEventListener('hashchange', illuminateFragment);
  illuminateFragment();
  const dialog = document.createElement('dialog');
  dialog.className = 'process-definition';
  dialog.setAttribute('aria-labelledby', 'process-definition-title');
  dialog.innerHTML = '<h2 id="process-definition-title"></h2><p></p><a>Ver no glossário</a>' +
    '<form method="dialog"><button class="theme-button">Fechar</button></form>';
  document.body.append(dialog);
  let trigger;
  dialog.addEventListener('close', () => trigger?.focus());
  main.addEventListener('click', event => {
    const link = event.target.closest('[data-definition]');
    if (!link || event.defaultPrevented || link.closest('.playbook-home') ||
        event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    trigger = link;
    dialog.querySelector('h2').textContent = link.textContent;
    dialog.querySelector('p').textContent = link.dataset.definition;
    dialog.querySelector('a').href = link.href;
    dialog.showModal();
  });
  const searchURL = new URL('busca.html', root);
  if (location.pathname !== searchURL.pathname) {
    try {
      const state = JSON.parse(sessionStorage.getItem('living-studio.process-results:' + searchURL.pathname) || 'null');
      const at = state?.urls.indexOf(location.href) ?? -1;
      if (at >= 0) {
        const nav = document.createElement('nav');
        nav.className = 'process-result-nav';
        nav.setAttribute('aria-label', 'Resultados da busca');
        const directory = new URL('.', root).href;
        for (const [name, value] of [
          ['Resultado anterior', state.urls[at - 1]], ['Voltar à busca', state.search], ['Próximo resultado', state.urls[at + 1]],
        ]) {
          if (!value?.startsWith(directory)) continue;
          const link = document.createElement('a');
          link.href = value;
          link.textContent = name;
          nav.append(link);
        }
        main.querySelector('.page-heading').after(nav);
      }
    } catch {}
  }
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented) return;
    if (event.key === 'Escape' && releasePicker?.open) {
      event.preventDefault();
      releasePicker.open = false;
      releasePicker.querySelector('summary').focus({preventScroll: true});
      return;
    }
    if ((event.ctrlKey || event.metaKey) && !event.altKey && event.key.toLowerCase() === 'k') {
      const search = document.querySelector('a[href$="busca.html"]');
      if (!search) return;
      event.preventDefault();
      location.assign(search.href);
    }
  });
})();

