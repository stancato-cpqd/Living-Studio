/* Reuse the history's event projection and the player's virtual clock. */
function mountTimelineChanges(seekWrap) {
  const markers = [];
  frames.forEach((frame, index) => {
    if (frame.kind !== 'dialogue') return;
    const changes = beatActions[frame.i].flatMap(action => {
      const event = sc.events[action.j];
      if (!['issue', 'solution', 'defect', 'artifact'].includes(action.kind) ||
          ['issue.request', 'evidence.record', 'experiment.record'].includes(event.type)) return [];
      if (event.type === 'issue.move') {
        return [action.id + ' → ' + states[action.j + 1].issues[action.id].status];
      }
      if (event.type === 'issue.update') {
        const change = projectSceneJira(event, states[action.j], states[action.j + 1]);
        return change ? [action.id + ' · ' + change.detail] : [];
      }
      return [action.id + ' · ' + action.label];
    });
    if (changes.length) {
      markers.push({index, time:frame.start + frame.plan.commit, changes:[...new Set(changes)]});
    }
  });
  if (!markers.length) return;

  const rail = document.createElement('div');
  rail.className = 'timeline-changes';
  const summary = document.createElement('div');
  summary.id = 'timelineChangeSummary';
  summary.className = 'timeline-change-summary';
  summary.hidden = true;
  seekWrap.after(rail);
  const clusterNearby = matchMedia('(max-width: 700px), (pointer: coarse)');
  let active = null, pinned = false, groupKey = '';

  function close() {
    active?.setAttribute('aria-expanded', 'false');
    active = null;
    pinned = false;
    summary.hidden = true;
  }

  const summaryFor = marker => 'Quadro ' + (marker.index + 1) + ' · ' + marker.changes.join(' / ');

  function show(button, group) {
    if (active === button) return;
    close();
    active = button;
    button.setAttribute('aria-expanded', 'true');
    summary.replaceChildren(...group.map(marker => {
      const line = document.createElement('div');
      line.textContent = summaryFor(marker);
      return line;
    }));
    summary.hidden = false;
    summary.style.left = Math.max(0, Math.min(
      rail.clientWidth - summary.offsetWidth, button.offsetLeft - summary.offsetWidth / 2
    )) + 'px';
  }

  function render() {
    const width = rail.clientWidth;
    if (!width) return;
    const groups = [];
    for (const marker of markers) {
      const group = groups.at(-1);
      if (clusterNearby.matches && group && (marker.time - group[0].time) / duration * width < 32) {
        group.push(marker);
      } else groups.push([marker]);
    }
    const key = groups.map(group => group.length).join(',');
    if (groupKey === key) return;
    groupKey = key;
    close();
    rail.replaceChildren(...groups.map(group => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'timeline-change-dot';
      button.style.left = (100 * group[0].time / duration) + '%';
      button.setAttribute('aria-label', group.length === 1
        ? 'Mudanças no quadro ' + (group[0].index + 1)
        : 'Mudanças em ' + group.length + ' falas próximas');
      button.setAttribute('aria-description', group.map(summaryFor).join('. '));
      button.setAttribute('aria-expanded', 'false');
      button.setAttribute('aria-controls', summary.id);
      button.addEventListener('pointerenter', event => {
        if (event.pointerType === 'mouse' && !pinned) show(button, group);
      });
      button.addEventListener('focus', () => {
        if (button.matches(':focus-visible')) show(button, group);
      });
      button.addEventListener('click', () => {
        if (active === button && pinned) close();
        else {
          show(button, group);
          pinned = true;
        }
      });
      return button;
    }), summary);
  }

  rail.addEventListener('pointerleave', () => {
    if (!pinned && !active?.matches(':focus-visible')) close();
  });
  rail.addEventListener('focusout', event => {
    if (!rail.contains(event.relatedTarget)) close();
  });
  document.addEventListener('pointerdown', event => {
    if (!rail.contains(event.target)) close();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && active) close();
  });
  new ResizeObserver(render).observe(rail);
  clusterNearby.addEventListener('change', render);
  render();
}
