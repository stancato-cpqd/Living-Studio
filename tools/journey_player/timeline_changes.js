/* Reuse the history's event projection and the player's virtual clock. */
function mountTimelineChanges(seekWrap) {
  const markers = [];
  frames.forEach(frame => {
    if (frame.kind !== 'dialogue') return;
    const changes = beatActions[frame.i].flatMap(action => {
      const event = sc.events[action.j];
      if (!['issue', 'solution', 'defect', 'artifact'].includes(action.kind) ||
          ['issue.request', 'evidence.record', 'experiment.record'].includes(event.type)) return [];
      const kind = action.kind === 'artifact' ? 'document' : 'jira';
      const subject = (kind === 'document' ? 'Documento ' : 'Jira ') + action.id;
      const primary = ['issue.move', 'issue.create', 'issue.update', 'artifact.create'].includes(event.type);
      let label = subject + ' · ' + action.label;
      if (event.type === 'issue.move') {
        label = subject + ' movido para ' + states[action.j + 1].issues[action.id].status;
      } else if (event.type === 'issue.update') {
        const change = projectSceneJira(event, states[action.j], states[action.j + 1]);
        if (!change) return [];
        label = subject + ' atualizado · ' + change.detail;
      } else if (event.type === 'issue.create') {
        label = subject + ' criado';
      } else if (event.type === 'artifact.review') {
        label = subject + ' revisado · ' + action.label;
      } else if (kind === 'document') {
        label = subject + ' ' + action.label.replace(/^Documento /, '').toLocaleLowerCase('pt-BR');
      }
      return [{kind, label, primary}];
    });
    if (changes.length) {
      changes.sort((a, b) => Number(b.primary) - Number(a.primary));
      markers.push({time:frame.start + frame.plan.commit, changes});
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

  const summaryFor = marker => [...new Set(marker.changes.map(change => change.label))].join(' / ');

  function jump(marker) {
    resumeAfterNotice = false;
    clock.pause();
    clock.seek(marker.time);
  }

  function show(button, group) {
    if (active === button) return;
    close();
    active = button;
    button.setAttribute('aria-expanded', 'true');
    summary.replaceChildren(...group.map(marker => {
      const line = document.createElement(group.length > 1 ? 'button' : 'div');
      line.textContent = summaryFor(marker);
      if (group.length > 1) {
        line.type = 'button';
        line.addEventListener('click', () => jump(marker));
      }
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
      const kinds = new Set(group.flatMap(marker => marker.changes.map(change => change.kind)));
      button.dataset.kind = kinds.size > 1 ? 'mixed' : kinds.values().next().value;
      button.style.left = (100 * group[0].time / duration) + '%';
      button.setAttribute('aria-label', group.length === 1
        ? summaryFor(group[0])
        : 'Mudanças em ' + group.length + ' falas próximas');
      if (group.length > 1) button.setAttribute('aria-description', group.map(summaryFor).join('. '));
      button.setAttribute('aria-expanded', 'false');
      button.setAttribute('aria-controls', summary.id);
      button.addEventListener('pointerenter', event => {
        if (event.pointerType === 'mouse' && !pinned) show(button, group);
      });
      button.addEventListener('focus', () => {
        if (button.matches(':focus-visible')) show(button, group);
      });
      button.addEventListener('click', event => {
        jump(group[0]);
        if (active === button && pinned) close();
        else {
          show(button, group);
          pinned = true;
          if (event.detail === 0) summary.querySelector('button')?.focus({preventScroll: true});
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
    if (event.key === 'Escape' && active) {
      if (summary.contains(document.activeElement)) active.focus({preventScroll: true});
      close();
    }
  });
  new ResizeObserver(render).observe(rail);
  clusterNearby.addEventListener('change', render);
  render();
}
