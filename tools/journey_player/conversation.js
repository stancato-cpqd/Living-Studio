function mountFloatingConversation(stage, panel, tourSteps) {
  if (panel.classList.contains('profile-hidden')) return;

  const middle = panel.closest('.middle');
  middle.classList.add('floating-conversation');
  panel.id = 'squadConversation';
  panel.classList.add('conversation-panel');
  panel.setAttribute('aria-labelledby', 'chatTitle');
  panel.hidden = true;

  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.id = 'chatToggle';
  toggle.className = 'conversation-toggle';
  toggle.setAttribute('aria-controls', panel.id);
  toggle.innerHTML = '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M20 4H4a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h3v3l4-3h9a1 1 0 0 0 1-1V5a1 1 0 0 0-1-1Z"/><path d="M7 9h10M7 13h7"/></svg>';
  stage.append(toggle, panel);

  const bubble = document.getElementById('bubble');
  const tailPath = document.getElementById('tailPath');
  const messages = document.getElementById('messages');
  const gap = 10;
  let open = false;
  let preview = false;
  let followLatest = true;

  function placePanel() {
    if (panel.hidden) return;

    const stageRect = stage.getBoundingClientRect();
    const width = stage.clientWidth;
    const height = stage.clientHeight;
    const top = toggle.offsetTop + toggle.offsetHeight + 8;
    const bottom = height - gap;
    const right = width - gap;
    const maxWidth = Math.min(352, width - 2 * gap);
    const area = (x, y, w, h) => ({x, y, width: w, height: h});

    let candidates = [area(right - maxWidth, top, maxWidth, bottom - top)];
    if (!bubble.hidden) {
      const tail = tailPath.getBoundingClientRect();
      const hasTail = tail.width > 0 && tail.height > 0;
      const speechLeft = Math.min(bubble.offsetLeft, hasTail ? tail.left - stageRect.left : Infinity);
      const speechRight = Math.max(bubble.offsetLeft + bubble.offsetWidth, hasTail ? tail.right - stageRect.left : 0);
      const speechTop = Math.min(bubble.offsetTop, hasTail ? tail.top - stageRect.top : Infinity);
      const speechBottom = Math.max(bubble.offsetTop + bubble.offsetHeight, hasTail ? tail.bottom - stageRect.top : 0);
      const rightWidth = Math.min(maxWidth, right - speechRight - gap);
      const leftWidth = Math.min(maxWidth, speechLeft - 2 * gap);
      candidates = [
        area(right - rightWidth, top, rightWidth, bottom - top),
        area(right - maxWidth, top, maxWidth, Math.min(bottom, speechTop - gap) - top),
        area(right - maxWidth, Math.max(top, speechBottom + gap), maxWidth, bottom - Math.max(top, speechBottom + gap)),
        area(speechLeft - gap - leftWidth, top, leftWidth, bottom - top),
      ];
    }

    // Prefer the right edge whenever it provides room for a scrollable history.
    const box = candidates.find(candidate => candidate.width >= 215 && candidate.height >= 150)
      ?? candidates.find(candidate => candidate.width >= 200 && candidate.height >= 95)
      ?? candidates.filter(candidate => candidate.width > 0 && candidate.height > 0)
        .sort((a, b) => b.width * b.height - a.width * a.height)[0];
    if (!box) return;

    Object.assign(panel.style, {
      left: `${box.x}px`, top: `${box.y}px`,
      width: `${box.width}px`, height: `${box.height}px`,
    });
    if (followLatest) messages.scrollTop = messages.scrollHeight;
  }

  function updatePanel() {
    panel.hidden = !(open || preview);
    toggle.setAttribute('aria-expanded', String(!panel.hidden));
    toggle.title = panel.hidden ? 'Mostrar conversa' : 'Recolher conversa';
    toggle.setAttribute('aria-label', toggle.title);
    if (!inIntro) layoutSpeech(currentBeat);
    placePanel();
  }

  messages.addEventListener('scroll', () => {
    if (!panel.hidden) followLatest = messages.scrollHeight - messages.scrollTop - messages.clientHeight < 25;
  });
  toggle.addEventListener('click', () => {
    open = !open;
    updatePanel();
  });
  panel.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || document.getElementById('drawer').open) return;
    event.stopPropagation();
    open = false;
    updatePanel();
    toggle.focus();
  });

  const resize = new ResizeObserver(placePanel);
  resize.observe(stage);
  resize.observe(bubble);
  const speech = new MutationObserver(placePanel);
  speech.observe(bubble, {attributes: true, attributeFilter: ['style', 'hidden']});
  speech.observe(tailPath, {attributes: true, attributeFilter: ['d']});

  const previewTitles = new Set();
  for (const step of tourSteps) {
    if (step[0] !== '.chat') continue;
    step[0] = '#chatToggle';
    step[2] = 'Use o ícone no canto da cena para abrir ou recolher a conversa. No painel, consulte o histórico e abra os tickets e documentos disponíveis.';
    previewTitles.add(step[1]);
  }

  // The tour owns focus. Preview the panel while its conversation step is active.
  const watchTour = () => {
    const tour = document.getElementById('guidedTour');
    const title = document.getElementById('tourTitle');
    const sync = () => {
      const active = !tour.hidden && previewTitles.has(title.textContent);
      if (preview === active) return;
      preview = active;
      updatePanel();
    };
    const observer = new MutationObserver(sync);
    observer.observe(tour, {attributes: true, attributeFilter: ['hidden']});
    observer.observe(title, {childList: true, characterData: true, subtree: true});
    sync();
  };
  queueMicrotask(watchTour);
  updatePanel();
}
