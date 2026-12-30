/* Presentation-only guided tour shared by the two published studios. */
(function (root) {
  'use strict';
  function mount({steps, key, label, autoStart = true, pause, reduced, onStart, onFinish}) {
    const available = steps.filter(step => !step[0] || document.querySelector(step[0]));
    if (!available.length) return {start(){}, finish(){}, get active(){return false}};
    let current = 0, active = false, seen = false, previous, scroll, inert = [], animation, frame;
    try { seen = localStorage.getItem(key) === 'seen'; } catch {}
    const layer = document.createElement('div');
    layer.id = 'guidedTour';
    layer.hidden = true;
    layer.innerHTML = `<div class="tour-spot" aria-hidden="true"></div>
<section class="tour-card" role="dialog" aria-modal="true" aria-labelledby="tourTitle" aria-describedby="tourDescription" tabindex="-1">
<div class="tour-top"><span id="tourCount" class="eyebrow"></span><button id="tourClose" type="button" aria-label="Fechar tour">×</button></div>
<h2 id="tourTitle"></h2><p id="tourDescription"></p><div id="tourDots" aria-hidden="true"></div>
<div class="tour-buttons"><button id="tourSkip" type="button" class="pill">Pular tour</button><button id="tourPrev" type="button" class="pill">Anterior</button><button id="tourNext" type="button" class="chapter-continue">Próximo</button></div></section>`;
    document.body.append(layer);
    const get = id => layer.querySelector('#' + id);
    const card = layer.querySelector('.tour-card'), spot = layer.querySelector('.tour-spot');
    const target = () => available[current][0] && document.querySelector(available[current][0]);
    function position() {
      if (!active) return;
      const w = innerWidth, h = innerHeight, el = target();
      let r = el?.getBoundingClientRect();
      // Clip the spotlight to scrollable ancestors, not hidden parts of a station/card.
      if (r) {
        r = {left: r.left, top: r.top, right: r.right, bottom: r.bottom};
        for (let parent = el.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
          const style = getComputedStyle(parent), bounds = parent.getBoundingClientRect();
          if (/(auto|scroll|hidden|clip)/.test(style.overflowX)) {
            r.left = Math.max(r.left, bounds.left); r.right = Math.min(r.right, bounds.right);
          }
          if (/(auto|scroll|hidden|clip)/.test(style.overflowY)) {
            r.top = Math.max(r.top, bounds.top); r.bottom = Math.min(r.bottom, bounds.bottom);
          }
        }
      }
      const x = r ? Math.max(4, r.left - 5) : 0, y = r ? Math.max(4, r.top - 5) : 0;
      const right = r ? Math.min(w - 4, r.right + 5) : 0, bottom = r ? Math.min(h - 4, r.bottom + 5) : 0;
      const visible = !!(el?.getClientRects().length && right > x && bottom > y);
      spot.hidden = !visible;
      layer.classList.toggle('welcome', !visible);
      const cw = Math.min(visible ? 380 : 480, w - 24);
      card.style.width = cw + 'px';
      const ch = card.offsetHeight;
      if (!visible) {
        card.style.left = Math.max(12, (w - cw) / 2) + 'px';
        card.style.top = Math.max(12, (h - ch) / 2) + 'px';
        return;
      }
      Object.assign(spot.style, {left:x+'px', top:y+'px', width:(right-x)+'px', height:(bottom-y)+'px'});
      let cy = bottom + 12;
      if (cy + ch > h - 12) cy = y - ch - 12;
      let cx = Math.max(12, Math.min(w-cw-12, x+(right-x-cw)/2));
      if (cy < 12 && right + cw + 12 <= w - 12) { cx = right+12; cy = y; }
      else if (cy < 12 && x-cw-12 >= 12) { cx = x-cw-12; cy = y; }
      else if (cy < 12) cy = Math.max(12, h-ch-12);
      Object.assign(card.style,{left:cx+'px', top:Math.max(12,Math.min(h-ch-12,cy))+'px'});
    }
    function paint() {
      const [, title, description, prepare] = available[current];
      prepare?.();
      get('tourCount').textContent = label + ' · ' + (current+1) + ' DE ' + available.length;
      get('tourTitle').textContent = title;
      get('tourDescription').textContent = description;
      get('tourPrev').disabled = current === 0;
      get('tourNext').textContent = current === available.length-1 ? 'Concluir' : current === 0 ? 'Conhecer a experiência' : 'Próximo →';
      get('tourDots').replaceChildren(...available.map((_, i) => {
        const dot = document.createElement('i'); dot.classList.toggle('current', i === current); return dot;
      }));
      target()?.scrollIntoView({block:'center', inline:'nearest', behavior:'instant'});
      position();
      card.focus({preventScroll:true});
      // Layout may still change due to observers, fonts, responsive transitions
      // or a newly opened preview. Track the actual target for the settling period.
      cancelAnimationFrame(frame);
      const until = performance.now() + 600;
      function settle(now) {
        if (!active) return;
        position();
        if (now < until) frame = requestAnimationFrame(settle);
      }
      frame = requestAnimationFrame(settle);
      animation?.cancel();
      if (!reduced?.() && !matchMedia('(prefers-reduced-motion: reduce)').matches && card.animate)
        animation = card.animate([{opacity:.72, transform:'translateY(5px)'},{opacity:1, transform:'none'}], {duration:180, easing:'ease-out'});
    }
    function finish() {
      if (!active) return;
      active = false;
      cancelAnimationFrame(frame);
      animation?.cancel();
      seen = true;
      try { localStorage.setItem(key, 'seen'); } catch {}
      layer.hidden = true;
      for (const [el, wasInert] of inert) el.inert = wasInert;
      onFinish?.();
      document.body.classList.remove('tour-active');
      window.scrollTo({left:scroll[0], top:scroll[1], behavior:'instant'});
      previous?.focus({preventScroll:true});
    }
    function start() {
      if (active || document.querySelector('dialog[open]')) return;
      pause?.();
      previous = document.activeElement;
      scroll = [scrollX, scrollY];
      current = 0; active = true;
      document.body.classList.add('tour-active');
      onStart?.();
      inert = [...document.body.children].filter(el => el !== layer && !el.matches('script,style,link'))
        .map(el => [el, el.inert]);
      for (const [el] of inert) el.inert = true;
      layer.hidden = false;
      paint();
    }
    get('tourClose').onclick = get('tourSkip').onclick = finish;
    get('tourPrev').onclick = () => { if (current > 0) { current--; paint(); } };
    get('tourNext').onclick = () => { if (current === available.length-1) finish(); else { current++; paint(); } };
    layer.addEventListener('keydown', e => {
      if (e.key === 'Escape') { e.preventDefault(); finish(); }
      else if (e.key === 'Tab') {
        const buttons = [...card.querySelectorAll('button:not(:disabled)')];
        const i = buttons.indexOf(document.activeElement);
        if (i < 0 || (!e.shiftKey && i === buttons.length-1) || (e.shiftKey && i === 0)) {
          e.preventDefault(); buttons[e.shiftKey ? buttons.length-1 : 0].focus();
        }
      }
      e.stopPropagation();
    });
    window.addEventListener('resize', () => {
      if (!active) return;
      target()?.scrollIntoView({block:'center', inline:'nearest', behavior:'instant'});
      position();
    });
    window.addEventListener('scroll', position, {passive:true, capture:true});
    if (autoStart && !seen && !new URLSearchParams(location.search).has('skipTour')) start();
    return {start,finish,get active(){return active}};
  }
  root.SGTour = {mount};
})(globalThis);
