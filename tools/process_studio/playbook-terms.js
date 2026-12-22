(() => {
  const home = document.querySelector('.playbook-home');
  const terms = new Map();
  const entries = new Map();
  const fold = text => text.toLocaleLowerCase('pt-BR');
  for (const entry of home.querySelectorAll('[data-map-term]')) {
    const name = entry.querySelector('summary').textContent;
    const term = {name, definition: entry.querySelector('p').textContent};
    entries.set(entry.id.slice('map-term-'.length), term);
    terms.set(fold(name), term);
    // Verbetes como "DevEx (Developer Experience)" também aparecem pelo nome curto.
    const alias = name.match(/^(.+?) \((.+)\)$/);
    for (const text of alias?.slice(1) || []) {
      if (!terms.has(fold(text))) terms.set(fold(text), term);
    }
  }
  if (!terms.size) return;
  for (const [alias, name] of [
    ['entregas de valor', 'entrega de valor'], ['riscos', 'risco'], ['controles', 'controle'],
  ]) {
    if (!terms.has(alias) && terms.has(name)) terms.set(alias, terms.get(name));
  }

  const names = [...terms.keys()].sort((a, b) => b.length - a.length)
    .map(text => text.replace(/[.*+?^{}()|[\]\\]/g, '\\$&'));
  const pattern = new RegExp('(?<![\\p{L}\\p{N}_])(?:' + names.join('|') + ')(?![\\p{L}\\p{N}_])', 'giu');
  const definitions = new WeakMap();
  const HOVER_DELAY = 450;
  const HIDE_DELAY = 180;
  const selector = '[data-map-definition], [data-definition]';
  const excluded = [
    selector,
    'svg, script, style, noscript, template, [aria-hidden="true"]',
    'h1, h2, h3, h4, h5, h6, summary, thead, th, caption',
    'a, button, nav, form, label, input, textarea, select, option',
    'code, pre, kbd, samp',
    '.artifact-actions, .artifact-action, [data-operation-conditions]',
    '.role-responsibility-badges, .role-responsibility-badge, [data-responsibility]',
    '.phase-heading, .phase-count, .phase-step-number, .phase-context-label, .phase-artifact-file, .phase-lifecycle-link',
    '.phase-footer, .phase-options, .phase-roles, .playbook-directory, .playbook-panel-header, .guide-links',
    '.map-role-hero, .map-role-gallery, .map-role-current, .enabler-count',
    '.release-nav, .release-options, .release-label, .release-status, .playbook-meta',
  ].join(', ');

  function annotate(scope) {
    const walker = document.createTreeWalker(scope, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const parent = node.parentElement;
      if (!parent || parent.closest(excluded)) continue;
      const matches = [...node.data.matchAll(pattern)];
      if (!matches.length) continue;
      const selfEntry = parent.closest('[data-map-term]');
      const selfTerm = selfEntry ? entries.get(selfEntry.id.slice('map-term-'.length)) : null;
      const replacement = document.createDocumentFragment();
      let end = 0;
      let annotated = false;
      for (const match of matches) {
        const term = terms.get(fold(match[0]));
        if (!term || term === selfTerm) continue;
        const span = document.createElement('span');
        span.dataset.mapDefinition = '';
        span.textContent = match[0];
        span.tabIndex = 0;
        definitions.set(span, term);
        replacement.append(node.data.slice(end, match.index), span);
        end = match.index + match[0].length;
        annotated = true;
      }
      if (!annotated) continue;
      replacement.append(node.data.slice(end));
      node.replaceWith(replacement);
    }
  }
  for (const scope of home.querySelectorAll('.map-sidebar, .map-role-content, [data-map-term]')) annotate(scope);
  home.addEventListener('playbook:content', ({detail}) => annotate(detail));

  const tooltip = document.createElement('div');
  tooltip.className = 'map-definition-tooltip';
  tooltip.id = 'map-definition-tooltip';
  tooltip.setAttribute('role', 'tooltip');
  tooltip.setAttribute('popover', 'manual');
  const title = document.createElement('strong');
  const body = document.createElement('div');
  tooltip.append(title, body);
  let trigger;
  let owner;
  let hideTimer;
  let openTimer;
  let pendingTerm;
  let tabIntent = false;
  let keyboardOwner;
  let touchTerm;
  let pointerPosition;

  function cancelOpen() {
    clearTimeout(openTimer);
    openTimer = pendingTerm = null;
  }

  function scheduleOpen(term) {
    if (pendingTerm === term) return;
    cancelOpen();
    pendingTerm = term;
    openTimer = setTimeout(() => {
      const target = pendingTerm;
      openTimer = pendingTerm = null;
      if (target?.isConnected && target.getClientRects().length) show(target);
    }, HOVER_DELAY);
  }

  // Safari may consider focus() after a tap or keyboard activation focus-visible.
  // Only an actual Tab traversal opts in to the keyboard focus tooltip.
  document.addEventListener('keydown', event => {
    tabIntent = event.isTrusted && event.key === 'Tab';
  }, true);
  document.addEventListener('keyup', event => {
    if (event.key === 'Tab') tabIntent = false;
  }, true);
  document.addEventListener('pointerdown', event => {
    tabIntent = false;
    keyboardOwner = null;
    cancelOpen();
    pointerPosition = [event.clientX, event.clientY];
    touchTerm = event.pointerType === 'touch' && event.target instanceof Element
      ? event.target.closest('[data-map-definition][tabindex]') : null;
  }, true);

  function hide() {
    clearTimeout(hideTimer);
    cancelOpen();
    if (!trigger) return;
    owner.removeAttribute('aria-describedby');
    tooltip.hidePopover();
    tooltip.remove();
    trigger = owner = null;
  }

  function place() {
    const rect = trigger.getBoundingClientRect();
    const width = tooltip.offsetWidth;
    const height = tooltip.offsetHeight;
    const top = rect.bottom + height + 8 <= innerHeight ? rect.bottom + 4 : rect.top - height - 4;
    tooltip.style.left = Math.max(8, Math.min(rect.left, innerWidth - width - 8)) + 'px';
    tooltip.style.top = Math.max(8, Math.min(top, innerHeight - height - 8)) + 'px';
  }

  function show(termNode, focusOwner = termNode) {
    clearTimeout(hideTimer);
    cancelOpen();
    if (trigger === termNode && owner === focusOwner) return;
    hide();
    const definition = definitions.get(termNode) || entries.get(decodeURIComponent(termNode.hash?.slice(1) || ''));
    if (!definition) return;
    trigger = termNode;
    owner = focusOwner;
    owner.setAttribute('aria-describedby', tooltip.id);
    title.textContent = definition.name;
    body.textContent = definition.definition;
    (trigger.closest('dialog') || home).append(tooltip);
    tooltip.showPopover();
    place();
  }

  function focusTerm(node) {
    return node?.matches?.(selector) ? node : null;
  }

  // A pointerover can be synthesized when a dialog opens under a stationary
  // pointer. Require actual mouse/pen movement instead of a layout transition.
  home.addEventListener('pointermove', event => {
    if (!event.isTrusted || !['mouse', 'pen'].includes(event.pointerType)) return;
    const position = [event.clientX, event.clientY];
    const stationary = pointerPosition && pointerPosition[0] === position[0] && pointerPosition[1] === position[1];
    pointerPosition = position;
    // WebKit can emit trusted pointermove on a stationary pointer during layout.
    if (stationary) return;
    if (tooltip.contains(event.target)) {
      clearTimeout(hideTimer);
      return;
    }
    const term = event.target.closest(selector);
    if (!term) {
      cancelOpen();
      return;
    }
    if (term === trigger) {
      clearTimeout(hideTimer);
      cancelOpen();
      return;
    }
    scheduleOpen(term);
  });
  home.addEventListener('pointerout', event => {
    if (pendingTerm && pendingTerm.contains(event.target) && !pendingTerm.contains(event.relatedTarget)) {
      cancelOpen();
    }
    const term = event.target.closest(selector);
    if ((!term || term.contains(event.relatedTarget)) && !tooltip.contains(event.target)) return;
    if (tooltip.contains(event.relatedTarget)) return;
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => {
      const active = document.activeElement;
      const focused = focusTerm(active);
      if (focused && keyboardOwner === active && home.contains(focused)) show(focused, active);
      else hide();
    }, HIDE_DELAY);
  });
  home.addEventListener('focusin', event => {
    const intentional = tabIntent;
    tabIntent = false;
    cancelOpen();
    const term = focusTerm(event.target);
    keyboardOwner = intentional && term ? event.target : null;
    if (keyboardOwner) show(term, keyboardOwner);
    else if (term !== trigger) hide();
  });
  home.addEventListener('click', event => {
    const term = event.target.closest('[data-map-definition][tabindex]');
    const explicitTouch = event.pointerType === 'touch' || term && term === touchTerm;
    touchTerm = null;
    if (event.isTrusted && explicitTouch && term) {
      cancelOpen();
      show(term);
    }
  });
  home.addEventListener('focusout', () => {
    keyboardOwner = null;
    hide();
  });
  home.addEventListener('process:navigation-highlight', () => {
    keyboardOwner = null;
    tabIntent = false;
    hide();
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    cancelOpen();
    if (!trigger) return;
    event.preventDefault();
    keyboardOwner = null;
    hide();
  }, true);
  home.addEventListener('scroll', event => {
    if (event.target === tooltip) return;
    cancelOpen();
    if (!trigger) return;
    if (owner === document.activeElement) place();
    else hide();
  }, true);
  home.addEventListener('close', hide, true);
  addEventListener('resize', hide);
})();
