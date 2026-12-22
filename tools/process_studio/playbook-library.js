(() => {
  const home = document.querySelector('.playbook-home');
  const dialogs = new Map([...home.querySelectorAll('[data-map-library]')].map(dialog => [dialog.dataset.mapLibrary, dialog]));
  const roleDialog = dialogs.get('playbook-team');
  const glossary = dialogs.get('playbook-book');
  const enablers = dialogs.get('playbook-enablers');
  const enablerGallery = enablers?.querySelector('[data-enabler-gallery]');
  const enablerBack = enablers?.querySelector('[data-enabler-back]');
  const enablerTitle = enablers?.querySelector('[data-enabler-title]');
  const enablerDetails = new Map([...(enablers?.querySelectorAll('[data-enabler-detail]') || [])]
    .map(item => [item.dataset.enablerDetail, item]));
  const enablerStatus = home.querySelector('[data-enabler-map-status]');
  let enablerOrigin;
  function showEnablers(key = null, origin = null, hash = "") {
    if (!enablers) return;
    if (origin) enablerOrigin = origin;
    const profile = enablerDetails.get(key);
    for (const dialog of dialogs.values()) if (dialog !== enablers && dialog.open) dialog.close();
    if (reader.open) reader.close();
    if (!enablers.open) enablers.showModal();
    enablerGallery.hidden = enablerTitle.hidden = Boolean(profile);
    enablerBack.hidden = !profile;
    for (const item of enablerDetails.values()) item.hidden = item !== profile;
    enablers.querySelector('.map-library-body').scrollTop = 0;
    (profile ? enablerBack : enablerGallery.querySelector('a'))?.focus();
    const method = hash.startsWith('#method-') && profile?.querySelectorAll('.enabler-method-detail');
    const target = method && [...method].find(node => '#' + node.id === hash);
    if (target) {
      target.focus({preventScroll:true});
      target.scrollIntoView({block:'start'});
    }
  }
  function clearEnablerHighlight() {
    for (const node of home.querySelectorAll('.enabler-related,.enabler-unrelated,.enabler-activity-unrelated')) {
      node.classList.remove('enabler-related','enabler-unrelated','enabler-activity-unrelated');
    }
    if (enablerStatus) enablerStatus.hidden = true;
  }
  enablerBack?.addEventListener('click', () => showEnablers());
  enablers?.addEventListener('close', () => {
    if (enablerOrigin?.isConnected && !enablerOrigin.closest('[hidden]')) enablerOrigin.focus({preventScroll:true});
  });
  home.querySelector('[data-enabler-clear]')?.addEventListener('click', () => {
    clearEnablerHighlight();
    home.querySelector('[data-map-action=fit]')?.focus({preventScroll:true});
  });
  home.addEventListener('click', event => {
    const button = event.target.closest('[data-enabler-highlight]');
    if (!button) return;
    const ids = new Set(button.dataset.enablerMacros.split(' '));
    const activities = new Set(button.dataset.enablerActivities.split(' '));
    clearEnablerHighlight();
    for (const station of home.querySelectorAll('.map-world [data-station]')) {
      station.classList.add(ids.has(station.dataset.station) ? 'enabler-related' : 'enabler-unrelated');
    }
    for (const activity of home.querySelectorAll('[data-search-activity]')) {
      activity.classList.toggle('enabler-activity-unrelated', !activities.has(activity.dataset.searchActivity));
    }
    enablerStatus.querySelector('[data-enabler-map-label]').textContent =
      'Destaque: ' + (enablerDetails.get(button.dataset.enablerHighlight)?.querySelector('h2')?.textContent || '');
    enablerStatus.hidden = false;
    enablerOrigin = null;
    enablers.close();
    const backToIndex = home.querySelector('[data-map-selection]:not([hidden]) [data-map-clear]');
    backToIndex?.click();
    home.querySelector('[data-map-action=fit]')?.click();
    home.querySelector('[data-enabler-clear]').focus({preventScroll:true});
  });
  const gallery = roleDialog.querySelector('[data-role-gallery]');
  const galleryTitle = roleDialog.querySelector('[data-library-title]');
  const back = roleDialog.querySelector('[data-role-back]');
  const profiles = new Map([...roleDialog.querySelectorAll('[data-map-role-detail]')]
    .map(profile => [profile.dataset.mapRoleDetail, profile]));
  const filter = glossary.querySelector('[data-glossary-filter]');
  const entries = [...glossary.querySelectorAll('[data-map-term]')];
  const count = glossary.querySelector('[data-glossary-count]');
  const reader = home.querySelector('[data-map-reader]');
  const readerBody = reader.querySelector('[data-reader-body]');
  const readerTitle = reader.querySelector('#map-reader-title');
  const readerBack = reader.querySelector('[data-reader-back]');
  const readerClose = reader.querySelector('[data-library-close]');
  const readerHeader = readerTitle.parentElement;
  const sidebarReader = home.querySelector('[data-sidebar-reader]');
  const selection = home.querySelector('[data-map-selection]');
  const phasePaths = new Map();
  for (const phase of selection.querySelectorAll('[data-station-detail]')) {
    const full = phase.querySelector('[data-station-open]');
    if (full) phasePaths.set(new URL(full.href).pathname, phase);
  }
  const documentation = document.querySelector('#documentacao');
  const documentSections = [...documentation.children].filter(node => !node.matches('form'));
  const processRoot = new URL('.', location.href);
  const trail = [];
  let pending;
  let sidebarOrigin;
  const fold = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR');
  const entryTexts = entries.map(entry => fold(
    entry.querySelector('summary').textContent + ' ' + entry.querySelector('p').textContent
  ));
  let currentRole;
  let roleOrigin;
  const roleBody = roleDialog.querySelector('.map-library-body');

  function rememberRoleOrigin(link) {
    if (roleDialog.contains(link)) return;
    const sidebar = link.closest('.map-sidebar');
    roleOrigin = {link, sidebar, scroll: sidebar?.scrollTop, x: window.scrollX, y: window.scrollY};
  }

  roleDialog.addEventListener('close', () => {
    if (roleDialog.open) return;
    const origin = roleOrigin;
    roleOrigin = null;
    if (!origin?.link.isConnected || origin.link.closest('[hidden]') || !origin.link.getClientRects().length) return;
    origin.link.focus({preventScroll: true});
    if (origin.sidebar) origin.sidebar.scrollTop = origin.scroll;
    window.scrollTo({left: origin.x, top: origin.y, behavior: 'auto'});
  });

  function showGallery(restoreFocus = false) {
    for (const profile of profiles.values()) profile.hidden = true;
    gallery.hidden = galleryTitle.hidden = false;
    back.hidden = true;
    if (restoreFocus) {
      (gallery.contains(currentRole) ? currentRole : gallery.querySelector('[data-map-role]'))?.focus();
    }
    else roleDialog.querySelector('.map-library-body').scrollTop = 0;
  }

  function showRole(link, profile) {
    rememberRoleOrigin(link);
    currentRole = link;
    gallery.hidden = galleryTitle.hidden = true;
    for (const other of profiles.values()) other.hidden = other !== profile;
    back.hidden = false;
    const phases = [...profile.querySelectorAll('[data-role-macro-detail]')];
    const activities = [...profile.querySelectorAll('[data-role-activity-detail]')];
    for (const item of [...phases, ...activities]) {
      item.open = false;
      item.removeAttribute('data-role-current');
      item.querySelector(':scope > summary .map-role-current').hidden = true;
    }
    const macro = link.dataset.roleMacro || link.closest('[data-station-detail]')?.dataset.stationDetail;
    const activity = link.dataset.roleActivity;
    const phase = phases.find(item => item.dataset.roleMacroDetail === macro);
    const detail = activity && (activities.find(item => item.dataset.roleActivityDetail === activity &&
      (!phase || phase.contains(item))) || activities.find(item => item.dataset.roleActivityDetail === activity));
    const parent = detail?.closest('[data-role-macro-detail]') || phase;
    if (parent) parent.open = true;
    if (detail) detail.open = true;
    const target = detail || parent;
    if (target) {
      target.setAttribute('data-role-current', '');
      target.querySelector(':scope > summary .map-role-current').hidden = false;
    }
    if (!roleDialog.open) roleDialog.showModal();
    roleBody.scrollTop = 0;
    if (target) {
      const heading = target.querySelector(':scope > summary');
      heading.focus({preventScroll: true});
      // Scroll only the dialog body, not the underlying process or the whole expanded card.
      roleBody.scrollTop += heading.getBoundingClientRect().top - roleBody.getBoundingClientRect().top - 12;
      heading.dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
    } else back.focus({preventScroll: true});
  }

  function filterGlossary() {
    const query = fold(filter.value.trim());
    let found = 0;
    entries.forEach((entry, i) => {
      entry.hidden = !!query && !entryTexts[i].includes(query);
      if (!entry.hidden) found++;
    });
    count.textContent = found === 1 ? '1 verbete' : found ? found + ' verbetes' : 'Nenhum verbete encontrado';
  }

  function normalClick(event) {
    return !event.button && !event.ctrlKey && !event.metaKey && !event.altKey && !event.shiftKey;
  }

  async function readDocument(url) {
    pending?.abort();
    const request = new AbortController();
    pending = request;
    if (sidebarReader.hidden && !reader.open) reader.showModal();
    readerBack.hidden = trail.length < 2;
    readerTitle.textContent = 'Documentação';
    readerTitle.focus();
    readerBody.textContent = 'Carregando…';
    try {
      if (url.pathname === location.pathname || url.pathname === processRoot.pathname) {
        readerBody.replaceChildren(...documentSections.map(node => node.cloneNode(true)));
      } else {
        const response = await fetch(url, {signal: request.signal});
        if (!response.ok) throw new Error(response.status);
        const html = new DOMParser().parseFromString(await response.text(), 'text/html');
        if (request.signal.aborted) return;
        const content = html.querySelector('main[data-process-root]');
        if (!content) throw new Error('Conteúdo ausente');
        readerTitle.textContent = content.querySelector('h1').textContent;
        content.querySelector('.page-heading').remove();
        const embeddedMap = content.querySelector('.map-panel:has(.map-world)');
        if (embeddedMap) {
          embeddedMap.dataset.paused = 'true';
          content.querySelector('[data-map-selection]')?.remove();
          for (const node of embeddedMap.querySelectorAll('[id]')) node.id = 'reader-' + node.id;
          for (const edge of embeddedMap.querySelectorAll('[marker-end]')) {
            edge.setAttribute('marker-end', edge.getAttribute('marker-end').replace('url(#', 'url(#reader-'));
          }
        }
        for (const node of content.querySelectorAll('a[href], img[src]')) {
          const attribute = node.matches('a') ? 'href' : 'src';
          node.setAttribute(attribute, new URL(node.getAttribute(attribute), url).href);
        }
        readerBody.replaceChildren(...content.children);
      }
      home.dispatchEvent(new CustomEvent('playbook:content', {detail: readerBody}));
      readerBody.scrollTop = 0;
      if (!sidebarReader.hidden) sidebarReader.parentElement.scrollTop = 0;
      const id = decodeURIComponent(url.hash.slice(1));
      const target = [...readerBody.querySelectorAll('[id]')].find(node => node.id === id);
      if (target) {
        target.tabIndex = -1;
        target.focus({preventScroll: true});
        target.scrollIntoView({block: 'nearest'});
        target.dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
      }
    } catch {
      if (request.signal.aborted) return;
      const retry = document.createElement('button');
      retry.type = 'button';
      retry.textContent = 'Tentar novamente';
      retry.addEventListener('click', () => readDocument(url));
      readerBody.replaceChildren('O conteúdo está indisponível. ', retry);
    }
  }

  documentation.remove();
  function closeSidebar({restoreFocus = true} = {}) {
    if (sidebarReader.hidden) return;
    pending?.abort();
    trail.length = 0;
    readerBody.replaceChildren();
    reader.append(readerHeader, readerBody);
    sidebarReader.hidden = true;
    readerClose.setAttribute('aria-label', 'Fechar documentação');
    if (restoreFocus && sidebarOrigin) {
      sidebarOrigin.link.focus({preventScroll: true});
      selection.parentElement.scrollTop = sidebarOrigin.scroll;
    }
    sidebarOrigin = null;
  }
  home.addEventListener('playbook:reset-reader', () => {
    closeSidebar({restoreFocus: false});
    if (reader.open) reader.close();
  });
  readerBack.addEventListener('click', () => {
    trail.pop();
    readDocument(trail.at(-1));
  });
  reader.addEventListener('close', () => {
    if (reader.open) return;
    pending?.abort();
    trail.length = 0;
    readerBody.replaceChildren();
  });
  readerClose.addEventListener('click', () => {
    if (sidebarReader.hidden) reader.close();
    else closeSidebar();
  });

  document.addEventListener('click', event => {
    if (!normalClick(event) || event.defaultPrevented) return;
    const link = event.target.closest('.playbook-home a[href]');
    if (!link || link.hasAttribute("data-document-navigation")) return;
    const url = new URL(link.href);
    const inProcess = url.origin === processRoot.origin && url.pathname.startsWith(processRoot.pathname);
    const trigger = event.target.closest('[data-map-library-open]');
    const enablerKey = link.dataset.enablerLink || (inProcess && [...enablerDetails.keys()]
      .find(key => url.pathname === new URL('habilitadores/' + key + '.html', processRoot).pathname));
    if (enablerDetails.has(enablerKey) || trigger?.dataset.mapLibraryOpen === 'playbook-enablers' ||
        (enablers && inProcess && url.pathname === new URL('habilitadores/index.html', processRoot).pathname)) {
      event.preventDefault();
      showEnablers(enablerKey || null, enablers.contains(link) ? null : link, url.hash);
      return;
    }
    const glossaryLink = inProcess && url.pathname === new URL('glossario.html', processRoot).pathname;
    const dialog = trigger ? dialogs.get(trigger.dataset.mapLibraryOpen) : glossaryLink ? glossary : null;
    if (dialog?.showModal) {
      event.preventDefault();
      if (dialog === roleDialog) { rememberRoleOrigin(link); showGallery(); }
      if (!dialog.open) dialog.showModal();
      if (dialog === glossary) {
        if (url.hash) filter.value = '';
        filterGlossary();
        const entry = entries.find(item => item.id === 'map-term-' + decodeURIComponent(url.hash.slice(1)));
        if (entry) {
          entry.open = true;
          entry.querySelector('summary').focus();
          entry.dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
        } else filter.focus();
      }
      return;
    }
    const role = event.target.closest('[data-map-role]');
    const profile = role && profiles.get(role.dataset.mapRole);
    if (profile) {
      event.preventDefault();
      showRole(role, profile);
      return;
    }
    const result = event.target.closest('[data-map-jump]');
    if (result) {
      event.preventDefault();
      if (result.closest('dialog') === enablers) enablerOrigin = null;
      if (result.closest('dialog') === roleDialog) roleOrigin = null;
      result.closest('dialog')?.close();
      if (reader.open) reader.close();
      if (roleDialog.open) roleDialog.close();
      home.dispatchEvent(new CustomEvent('playbook:activate', {detail: {
        estacao: result.dataset.mapJump,
        atividade: result.dataset.mapActivity,
        bloco: result.dataset.mapBlock,
      }}));
      return;
    }
    const phase = inProcess && phasePaths.get(url.pathname);
    if (phase) {
      const block = decodeURIComponent(url.hash.slice(1));
      const destination = block ? [...phase.querySelectorAll('[id]')].find(node => node.id.endsWith('-' + block)) : null;
      if (!block || destination) {
        event.preventDefault();
        const activity = destination?.closest('[data-search-activity]')?.dataset.searchActivity;
        link.closest('dialog')?.close();
        home.dispatchEvent(new CustomEvent('playbook:activate', {detail: {
          estacao: phase.dataset.stationDetail, atividade: activity, bloco: block,
        }}));
        if (link.matches('[data-station-open]')) phase.querySelectorAll('details').forEach(item => { item.open = true; });
        return;
      }
    }
    if (inProcess && (url.pathname !== location.pathname || (url.hash && !url.hash.startsWith('#estacao-')))) {
      event.preventDefault();
      if (sidebarReader.hidden && !selection.hidden && link.closest('.map-sidebar')) {
        sidebarOrigin = {link, scroll: selection.parentElement.scrollTop};
        sidebarReader.append(readerHeader, readerBody);
        sidebarReader.hidden = false;
        readerClose.setAttribute('aria-label', 'Voltar à fase');
      }
      trail.push(url);
      readDocument(url);
    } else if (!inProcess && ['http:', 'https:'].includes(url.protocol)) {
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
    }
  });

  back.addEventListener('click', () => showGallery(true));
  filter.addEventListener('input', filterGlossary);
  for (const dialog of dialogs.values()) {
    dialog.querySelector('[data-library-close]').addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  }
})();

