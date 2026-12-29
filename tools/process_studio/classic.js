// Classic-only direct links and reading index. Never rewrite the URL on scroll.
(() => {
  const sameDocument = link => {
    const url = new URL(link.href);
    return url.pathname === location.pathname && url.search === location.search;
  };
  const index = document.querySelector('.classic-index');
  const details = index?.querySelector('details');
  const nav = index?.querySelector('nav');
  const small = matchMedia('(max-width: 900px)');
  const links = [...(nav?.querySelectorAll('[data-classic-target]') || [])]
    .filter(link => sameDocument(link))
    .map(link => ({link, target: document.getElementById(link.dataset.classicTarget)}))
    .filter(item => item.target);
  let current;
  let pending = false;

  let indexOpened = false;
  function highlight() {
    pending = false;
    const offset = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 56;
    let next = links.findLast(item => item.target.getBoundingClientRect().top <= offset + 32);
    // The final heading may be unable to reach the top on a short page.
    if (links.length && Math.ceil(scrollY + innerHeight) >= document.documentElement.scrollHeight - 2) {
      next = links.at(-1);
    }
    const changed = next !== current;
    if (changed) {
      current?.link.removeAttribute('aria-current');
      current = next;
      current?.link.setAttribute('aria-current', 'location');
    }
    if (!current || (!changed && !indexOpened)) return;
    indexOpened = false;
    if (nav && (!small.matches || details.open)) {
      const pos = current.link.getBoundingClientRect();
      const box = nav.getBoundingClientRect();
      if (pos.top < box.top) nav.scrollTop -= box.top - pos.top;
      else if (pos.bottom > box.bottom) nav.scrollTop += pos.bottom - box.bottom;
    }
  }

  function schedule() {
    if (!pending) {
      pending = true;
      requestAnimationFrame(highlight);
    }
  }

  function reveal() {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const target = document.getElementById(id);
    if (!target) return;
    let opened = false;
    for (let parent = target.parentElement; parent; parent = parent.parentElement) {
      if (parent.matches('details.classic-detail') && !parent.open) {
        parent.open = true;
        opened = true;
      }
    }
    if (opened) target.scrollIntoView({block: 'start'});
    schedule();
  }

  function resizeIndex() {
    if (details) details.open = !small.matches;
    schedule();
  }
  if (details) {
    resizeIndex();
    small.addEventListener('change', resizeIndex);
    nav.addEventListener('click', event => {
      const link = event.target.closest('a');
      if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      if (small.matches) details.open = false;
      // Same-document links move keyboard focus to the destination.
      if (sameDocument(link) && link.dataset.classicTarget) {
        const target = document.getElementById(link.dataset.classicTarget);
        if (target) {
          target.tabIndex = -1;
          target.focus({preventScroll: true});
        }
      }
    });
    details.addEventListener('keydown', event => {
      if (event.key === 'Escape' && small.matches && details.open) {
        details.open = false;
        details.querySelector('summary').focus();
      }
    });
    details.addEventListener('toggle', () => { indexOpened = details.open; schedule(); });
    window.addEventListener('scroll', schedule, {passive: true});
    window.addEventListener('resize', schedule);
    window.addEventListener('pageshow', schedule);
    document.addEventListener('toggle', schedule, true);
  }
  window.addEventListener('hashchange', reveal);
  reveal();
  schedule();
})();
