(() => {
  const home = document.querySelector('.playbook-home');
  const dialogs = new Map([...home.querySelectorAll('[data-map-library]')].map(dialog => [dialog.dataset.mapLibrary, dialog]));
  const glossary = dialogs.get('playbook-book');
  const enablerStatus = home.querySelector('[data-enabler-map-status]');
  let highlightedActivities = null;
  function clearEnablerHighlight() {
    highlightedActivities = null;
    for (const node of home.querySelectorAll('.enabler-related,.enabler-unrelated,.enabler-activity-unrelated')) {
      node.classList.remove('enabler-related','enabler-unrelated','enabler-activity-unrelated');
    }
    if (enablerStatus) enablerStatus.hidden = true;
  }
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
    highlightedActivities = activities;
    for (const station of home.querySelectorAll('.map-world [data-station]')) {
      station.classList.add(ids.has(station.dataset.station) ? 'enabler-related' : 'enabler-unrelated');
    }
    for (const activity of home.querySelectorAll('[data-search-activity]')) {
      activity.classList.toggle('enabler-activity-unrelated', !activities.has(activity.dataset.searchActivity));
    }
    enablerStatus.querySelector('[data-enabler-map-label]').textContent =
      'Destaque: ' + entityDialogHeading.querySelector('[data-entity-title]').textContent;
    enablerStatus.hidden = false;
    closeEntity(false);
    const backToIndex = home.querySelector('[data-map-selection]:not([hidden]) [data-map-clear]');
    backToIndex?.click();
    home.querySelector('[data-map-action=fit]')?.click();
    home.querySelector('[data-enabler-clear]').focus({preventScroll:true});
  });
  home.addEventListener('playbook:content', ({detail}) => {
    if (!highlightedActivities) return;
    for (const activity of detail.querySelectorAll('[data-search-activity]')) {
      activity.classList.toggle('enabler-activity-unrelated', !highlightedActivities.has(activity.dataset.searchActivity));
    }
  });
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
  const runtime = window.livingStudioMapRuntime;
  const processRoot = runtime?.processRoot || new URL('.', location.href);
  const trail = [];
  let pending;
  let sidebarOrigin;
  const fold = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR');
  const entryTexts = entries.map(entry => fold(
    entry.querySelector('summary').textContent + ' ' + entry.querySelector('p').textContent
  ));
  const entityDialog = home.querySelector('[data-entity-dialog]');
  const entityDialogHeading = entityDialog.querySelector('[data-entity-heading]');
  const entityDialogBody = entityDialog.querySelector('[data-entity-body]');
  const entityDialogBack = entityDialog.querySelector('[data-entity-back]');
  const entityDialogNavigation = entityDialog.querySelector('.entity-header-navigation');
  const breadcrumb = entityDialog.querySelector('.entity-trail');
  const entityRoutes = new Map([...home.querySelectorAll('template[data-entity-route]')]
    .map(template => [new URL(template.dataset.entityRoute, processRoot).pathname, template]));
  const galleryRoutes = new Map([...dialogs.values()].filter(dialog => dialog.dataset.libraryRoute)
    .map(dialog => [new URL(dialog.dataset.libraryRoute, processRoot).pathname, dialog]));
  const entityTrail = [];
  let entityOrigin;

  function contextualizeRole(article, link) {
    if (!article.matches('[data-map-role-detail]')) return null;
    const macro = link.dataset.roleMacro || entityOrigin.macro;
    const activity = link.dataset.roleActivity || entityOrigin.activity;
    const phases = [...article.querySelectorAll('[data-role-macro-detail]')];
    const phase = phases.find(item => item.dataset.roleMacroDetail === macro);
    const activities = [...(phase || article).querySelectorAll('[data-role-activity-detail]')];
    const detail = activities.find(item => item.dataset.roleActivityDetail === activity);
    if (phase) phase.open = true;
    if (detail) {
      const parent = detail.parentElement.closest('[data-role-macro-detail]');
      if (parent) parent.open = true;
      detail.open = true;
    }
    const target = detail || phase;
    if (!target) return null;
    target.setAttribute('data-role-current', '');
    target.querySelector(':scope > summary .map-role-current').hidden = false;
    return target.querySelector(':scope > summary');
  }

  // Tabs are local to the artifact article, so Back restores the existing DOM,
  // selected tab, disclosures, focus and scroll without changing entity routing.
  function initializeArtifactTabs(article) {
    const fiche = article.querySelector('[data-artifact-fiche]');
    if (!fiche) return;
    const panels = [...fiche.querySelectorAll(':scope > [data-artifact-panel]')];
    if (panels.length < 2) return;
    const bar = document.createElement('div');
    bar.className = 'artifact-fiche-tabs';
    bar.setAttribute('role', 'tablist');
    bar.setAttribute('aria-label', 'Seções do artefato');
    const tabs = panels.map(panel => {
      const tab = document.createElement('button');
      tab.type = 'button';
      tab.id = 'artifact-tab-' + panel.dataset.artifactPanel;
      tab.textContent = panel.dataset.tabLabel;
      tab.setAttribute('role', 'tab');
      panel.id = 'artifact-panel-' + panel.dataset.artifactPanel;
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tab.id);
      panel.tabIndex = 0;
      tab.setAttribute('aria-controls', panel.id);
      bar.append(tab);
      return tab;
    });
    function activate(index, userInitiated = false) {
      tabs.forEach((tab, i) => {
        tab.setAttribute('aria-selected', String(i === index));
        tab.tabIndex = i === index ? 0 : -1;
        panels[i].hidden = i !== index;
      });
      if (userInitiated) {
        entityDialogBody.scrollTop = 0;
        tabs[index].focus({preventScroll: true});
      }
    }
    tabs.forEach((tab, index) => {
      tab.addEventListener('click', () => activate(index, true));
      tab.addEventListener('keydown', event => {
        const target = {ArrowLeft: (index + tabs.length - 1) % tabs.length,
          ArrowRight: (index + 1) % tabs.length, Home: 0, End: tabs.length - 1}[event.key];
        if (target === undefined) return;
        event.preventDefault();
        activate(target, true);
      });
    });
    fiche.prepend(bar);
    activate(0);
  }

  function showEntity(entry, {restoring = false} = {}) {
    const title = entry.heading.querySelector('[data-entity-title]');
    title.id = 'entity-dialog-title';
    entityDialog.setAttribute('aria-labelledby', title.id);
    entityDialogHeading.replaceChildren(entry.heading);
    entityDialogBody.replaceChildren(entry.article);
    entityDialogNavigation.hidden = entityDialogBack.hidden = breadcrumb.hidden = entityTrail.length < 2;
    const crumbs = entityTrail.map((item, index) => {
      const crumb = document.createElement('li');
      crumb.textContent = item.heading.querySelector('[data-entity-title]').textContent;
      if (index === entityTrail.length - 1) crumb.setAttribute('aria-current', 'page');
      return crumb;
    });
    breadcrumb.querySelector('ol').replaceChildren(...crumbs);
    if (!entityDialog.open) entityDialog.showModal();
    if (!restoring) home.dispatchEvent(new CustomEvent('playbook:content', {detail: entityDialogBody}));
    const target = restoring ? entry.focus : entry.target;
    (target || title).focus({preventScroll: true});
    entityDialogBody.scrollTop = restoring ? entry.scroll : 0;
    if (!restoring && target) {
      entityDialogBody.scrollTop += target.getBoundingClientRect().top - entityDialogBody.getBoundingClientRect().top - 12;
      target.dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
    }
  }

  let entityRequest = 0;
  home.addEventListener('playbook:reset-reader', () => { ++entityRequest; });
  async function openEntity(link, template, url) {
    const request = ++entityRequest;
    if (template.hasAttribute('data-runtime-fragment')) {
      link.setAttribute('aria-busy', 'true');
      const loaded = await window.livingStudioFragments.ensure(template);
      link.removeAttribute('aria-busy');
      if (request !== entityRequest || !link.isConnected) return;
      if (!loaded) { if (!runtime || runtime.legacyAvailable || runtime.classicAvailable) location.assign(runtime?.classicAvailable ? runtime.classicLink(url) : url.href); return; }
    }
    const previous = entityTrail.at(-1);
    if (previous?.url === url.href) return;
    if (previous) {
      previous.scroll = entityDialogBody.scrollTop;
      previous.focus = link;
    } else {
      const scroller = link.closest('.map-library-body, .map-sidebar');
      const dialog = link.closest('dialog');
      entityOrigin = {link, scroller, dialog, scroll: scroller?.scrollTop,
        x: window.scrollX, y: window.scrollY,
        macro: link.closest('[data-station-detail]')?.dataset.stationDetail,
        activity: link.closest('[data-search-activity]')?.dataset.searchActivity};
      dialog?.close();
    }
    const article = template.content.firstElementChild.cloneNode(true);
    initializeArtifactTabs(article);
    const roleContext = contextualizeRole(article, link);
    const contextLink = article.querySelector('[data-role-context-link]');
    if (roleContext && contextLink) {
      contextLink.hidden = false;
      contextLink.addEventListener('click', () => {
        roleContext.focus({preventScroll: true});
        entityDialogBody.scrollTop += roleContext.getBoundingClientRect().top
          - entityDialogBody.getBoundingClientRect().top - 12;
        roleContext.dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
      });
    }
    let target;
    if (url.hash.startsWith('#method-')) {
      const method = [...article.querySelectorAll('[id^="method-"]')].find(node => '#' + node.id === url.hash);
      if (method) {
        for (let detail = method.closest('details'); detail; detail = detail.parentElement.closest('details')) {
          detail.open = true;
        }
        method.tabIndex = -1;
        target = method;
      }
    }
    entityTrail.push({article, heading: article.querySelector('.entity-heading'), target, url: url.href});
    showEntity(entityTrail.at(-1));
  }

  function closeEntity(restore = true) {
    ++entityRequest;
    if (!restore) entityOrigin = null;
    if (entityDialog.open) entityDialog.close();
  }

  entityDialogBack.addEventListener('click', () => {
    ++entityRequest;
    entityTrail.pop();
    showEntity(entityTrail.at(-1), {restoring: true});
  });
  entityDialog.querySelector('[data-entity-close]').addEventListener('click', () => closeEntity());
  entityDialog.addEventListener('click', event => {
    if (event.target !== entityDialog) return;
    const {left, right, top, bottom} = entityDialog.getBoundingClientRect();
    if (event.clientX < left || event.clientX > right || event.clientY < top || event.clientY > bottom) closeEntity();
  });
  entityDialog.addEventListener('close', () => {
    if (entityDialog.open) return;
    const origin = entityOrigin;
    entityOrigin = null;
    entityTrail.length = 0;
    entityDialogHeading.replaceChildren();
    entityDialogBody.replaceChildren();
    if (!origin?.link.isConnected) return;
    const restoreOrigin = () => {
      origin.link.focus({preventScroll: true});
      if (origin.scroller) origin.scroller.scrollTop = origin.scroll;
      window.scrollTo({left: origin.x, top: origin.y, behavior: 'instant'});
    };
    if (origin.dialog && !origin.dialog.open) {
      origin.dialog.showModal();
      // WebKit can finish setting initial focus on the reopened modal after showModal().
      requestAnimationFrame(() => {
        if (origin.dialog.open && !entityDialog.open) restoreOrigin();
      });
    } else restoreOrigin();
  });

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
      if (url.pathname === location.pathname || url.pathname === processRoot.pathname ||
          url.pathname === runtime?.virtualIndex.pathname) {
        readerBody.replaceChildren(...documentSections.map(node => node.cloneNode(true)));
      } else {
        if (runtime && !runtime.legacyAvailable && !runtime.classicAvailable) {
          readerBody.textContent = 'Esta página clássica ainda não foi publicada.';
          return;
        }
        let content;
        if (runtime?.classicContent) content = await runtime.classicContent(url);
        else {
          const response = await fetch(url, {signal: request.signal});
          if (!response.ok) throw new Error(response.status);
          const html = new DOMParser().parseFromString(await response.text(), 'text/html');
          content = html.querySelector('main[data-process-root]');
        }
        if (request.signal.aborted) return;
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
    closeEntity(false);
    closeSidebar({restoreFocus: false});
    if (reader.open) reader.close();
  });
  readerBack.addEventListener('click', () => {
    trail.pop();
    readDocument(trail.at(-1));
  });
  reader.addEventListener('close', () => {
    if (reader.open || entityOrigin?.dialog === reader) return;
    pending?.abort();
    trail.length = 0;
    readerBody.replaceChildren();
  });
  readerClose.addEventListener('click', () => {
    if (sidebarReader.hidden) reader.close();
    else closeSidebar();
  });

  let navigationRequest = 0;
  document.addEventListener('click', async event => {
    const request = ++navigationRequest;
    ++entityRequest;
    if (!normalClick(event) || event.defaultPrevented) return;
    const link = event.target.closest('.playbook-home a[href]');
    if (!link || link.hasAttribute("data-document-navigation")) return;
    const url = new URL(link.href);
    const inProcess = url.origin === processRoot.origin && url.pathname.startsWith(processRoot.pathname);
    const trigger = event.target.closest('[data-map-library-open]');
    const entity = inProcess && entityRoutes.get(url.pathname);
    if (entity) {
      event.preventDefault();
      openEntity(link, entity, url);
      return;
    }
    const glossaryLink = inProcess && url.pathname === new URL('glossario.html', processRoot).pathname;
    const dialog = glossaryLink ? glossary :
      (trigger && dialogs.get(trigger.dataset.mapLibraryOpen)) || (inProcess && galleryRoutes.get(url.pathname));
    if (dialog?.showModal) {
      event.preventDefault();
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
    const result = event.target.closest('[data-map-jump]');
    if (result) {
      event.preventDefault();
      closeEntity(false);
      result.closest('dialog[open]')?.close();
      if (reader.open) reader.close();
      home.dispatchEvent(new CustomEvent('playbook:activate', {detail: {
        estacao: result.dataset.mapJump,
        atividade: result.dataset.mapActivity,
        bloco: result.dataset.mapBlock,
      }}));
      return;
    }
    const phase = inProcess && phasePaths.get(url.pathname);
    if (phase) {
      if (phase.querySelector('[data-runtime-fragment]')) {
        event.preventDefault();
        const loaded = await window.livingStudioFragments.station(phase);
        if (request !== navigationRequest || !link.isConnected) return;
        if (!loaded) { if (!runtime || runtime.legacyAvailable || runtime.classicAvailable) location.assign(runtime?.classicAvailable ? runtime.classicLink(url) : url.href); return; }
      }
      const block = decodeURIComponent(url.hash.slice(1));
      const destination = block ? [...phase.querySelectorAll('[id]')].find(node =>
        node.id === block || node.id.endsWith('-' + block)) : null;
      if (!block || destination) {
        event.preventDefault();
        const activity = destination?.closest('[data-search-activity]')?.dataset.searchActivity;
        closeEntity(false);
        link.closest('dialog[open]')?.close();
        home.dispatchEvent(new CustomEvent('playbook:activate', {detail: {
          estacao: phase.dataset.stationDetail, atividade: activity, bloco: block,
        }}));
        if (link.matches('[data-station-open]')) phase.querySelectorAll('details').forEach(item => {
          item.open = !item.matches('.flow-disclosure');
        });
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

  filter.addEventListener('input', filterGlossary);
  for (const dialog of dialogs.values()) {
    dialog.querySelector('[data-library-close]').addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  }
})();
