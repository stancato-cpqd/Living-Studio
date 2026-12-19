(() => {
  const template = document.getElementById('formalProcessTemplate');
  let formal = null;
  let rows = [];
  if (template) {
    const bar = document.getElementById('journey');
    bar.append(template.content.cloneNode(true));
    bar.classList.add('has-formal-process');
    bar.setAttribute('aria-label', 'Processo vinculado à jornada');
    formal = bar.querySelector('.formal-process');
    rows = JSON.parse(formal.dataset.context);
    for (const btn of formal.querySelectorAll('[data-formal-macro]')) {
      btn.addEventListener('click', () => {
        document.dispatchEvent(new CustomEvent('living-studio:process-seek', {detail: btn.dataset.target}));
      });
    }
  }
  const trigger = document.getElementById('sceneProcessTrigger');
  const dialog = document.getElementById('sceneProcessLinks');
  if (!trigger || !dialog) return;
  const empty = dialog.querySelector('[data-scene-process-empty]');
  const scenes = new Map([...dialog.querySelectorAll('[data-scene-process-beat]')]
    .map(element => [element.dataset.sceneProcessBeat, element]));
  let current = null;
  document.addEventListener('living-studio:process-beat', event => {
    if (current) current.hidden = true;
    current = scenes.get(event.detail) || null;
    if (current) current.hidden = false;
    if (!formal) empty.hidden = Boolean(current);
  });
  trigger.addEventListener('click', () => dialog.showModal());
  dialog.addEventListener('close', () => trigger.focus());

  if (formal) {
    const buttons = [...formal.querySelectorAll('[data-formal-macro]')];
    const label = formal.querySelector('#formalCurrentActivity');
    const enablerChips = [...formal.querySelectorAll('[data-formal-enabler]')];
    const chipGroup = formal.querySelector('[data-formal-enabler-chips]');
    const enablerNote = dialog.querySelector('[data-formal-enabler-note]');
    const content = dialog.querySelector('[data-formal-context-content]');
    const role = dialog.querySelector('[data-formal-context-role]');
    const observed = dialog.querySelector('[data-formal-observed]');
    const tabs = [...dialog.querySelectorAll('[data-formal-tab]')];
    const contexts = new Map([...dialog.querySelectorAll('[data-formal-activity-context]')]
      .map(element => [element.dataset.formalActivityContext, element]));
    let activeContext = null;
    let selectedTab = 'activity';
    let active = null;

    function selectTab(tab, focus = false) {
      selectedTab = tab;
      for (const item of tabs) {
        const selected = item.dataset.formalTab === tab;
        item.setAttribute('aria-selected', String(selected));
        item.tabIndex = selected ? 0 : -1;
        const panel = activeContext?.querySelector('[data-formal-tab-panel="' + item.dataset.formalTab + '"]');
        if (panel) {
          item.setAttribute('aria-controls', panel.id);
          panel.hidden = !selected;
        } else item.removeAttribute('aria-controls');
        if (selected && focus) item.focus();
      }
      observed.hidden = tab !== 'artifacts';
    }
    for (const [i, item] of tabs.entries()) {
      item.addEventListener('click', () => selectTab(item.dataset.formalTab));
      item.addEventListener('keydown', event => {
        const target = ({ArrowLeft: (i + tabs.length - 1) % tabs.length,
                         ArrowRight: (i + 1) % tabs.length, Home: 0, End: tabs.length - 1})[event.key];
        if (target === undefined) return;
        event.preventDefault();
        selectTab(tabs[target].dataset.formalTab, true);
      });
    }
    function syncContext() {
      if (activeContext) activeContext.hidden = true;
      activeContext = contexts.get(active?.activityId) || null;
      empty.hidden = Boolean(activeContext);
      content.hidden = !activeContext;
      if (!activeContext) {
        empty.textContent = active?.reason || 'Este momento não tem atividade formal vinculada.';
        return;
      }
      activeContext.hidden = false;
      role.hidden = !active.roleName;
      role.textContent = active.roleName ? 'Papel associado a este momento: ' + active.roleName : '';
      for (const item of activeContext.querySelectorAll('[data-formal-role]')) {
        item.classList.toggle('is-scene-role', item.dataset.formalRole === active.roleId);
      }
      selectTab(selectedTab);
    }

    const map = document.getElementById('journeyProcessMap');
    const mapLink = formal.querySelector('.formal-map-link');
    const stations = map ? [...map.querySelectorAll('[data-flow-station]')] : [];
    const activities = map ? [...map.querySelectorAll('[data-map-activity]')] : [];
    const trail = map?.querySelector('#journeyMapTrail');

    function selectMacro(key) {
      for (const station of stations) {
        const show = station.dataset.flowStation === key;
        const button = station.querySelector('[data-map-macro]');
        button.setAttribute('aria-expanded', String(show));
        station.querySelector('.journey-map-activities').hidden = !show;
      }
    }
    for (const station of stations) {
      const btn = station.querySelector('[data-map-macro]');
      btn.addEventListener('click', () => {
        selectMacro(btn.getAttribute('aria-expanded') === 'true' ? null : btn.dataset.mapMacro);
      });
    }
    for (const item of activities) {
      item.addEventListener('click', () => {
        if (!item.dataset.target) return;
        map.close();
        document.dispatchEvent(new CustomEvent('living-studio:process-seek', {detail: item.dataset.target}));
      });
    }
    if (map && mapLink) {
      mapLink.setAttribute('aria-haspopup', 'dialog');
      mapLink.setAttribute('aria-controls', map.id);
      mapLink.addEventListener('click', event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        document.dispatchEvent(new Event('living-studio:process-pause'));
        selectMacro(active?.macro || null);
        map.showModal();
        map.querySelector('.journey-process-body').scrollTop = 0;
        map.querySelector('[aria-label="Fechar mapa"]').focus();
      });
      map.addEventListener('close', () => mapLink.focus());
    }

    function stateFor(current, seen, represented, fallback) {
      if (current) return 'Atual';
      if (seen) return 'Percorrido';
      return represented ? 'A percorrer' : fallback;
    }
    function updateState(el, current, seen) {
      el.classList.toggle('active', current);
      el.classList.toggle('visited', !current && seen);
      if (current) el.setAttribute('aria-current', 'step');
      else el.removeAttribute('aria-current');
    }
    document.addEventListener('living-studio:process-frame', ({detail: {index, kind}}) => {
      active = kind === 'dialogue' ? rows[index] : null;
      const utilized = new Set(active?.enablerIds || []);
      for (const chip of enablerChips) chip.hidden = !utilized.has(chip.dataset.formalEnabler);
      if (chipGroup) chipGroup.hidden = !utilized.size;
      if (enablerNote) {
        enablerNote.hidden = !utilized.size;
        enablerNote.textContent = utilized.size
          ? 'Uso demonstrado nesta cena: ' + enablerChips.filter(chip => !chip.hidden).map(chip => chip.textContent.trim()).join(', ') : '';
      }
      const limit = kind === 'summary' ? rows.length : index + (kind === 'dialogue' ? 1 : 0);
      const traversed = rows.slice(0, Math.max(0, limit));
      const visited = new Set(traversed.map(row => row.macro));
      const visitedActivities = new Set(traversed.map(row => row.activityId));
      for (const btn of buttons) {
        updateState(btn, Boolean(active && active.macro === btn.dataset.formalMacro), visited.has(btn.dataset.formalMacro));
      }
      label.textContent = active ? active.activity + (active.review ? ' · Revisar aderência' : '') :
        kind === 'summary' ? 'Resumo da jornada' : 'Contexto do processo';
      formal.classList.toggle('needs-review', Boolean(active?.review));
      syncContext();
      for (const station of stations) {
        const key = station.dataset.flowStation;
        const on = Boolean(active && active.macro === key);
        const seen = visited.has(key);
        updateState(station, on, seen);
        const btn = station.querySelector('[data-map-macro]');
        updateState(btn, on, seen);
        btn.querySelector('[data-map-state]').textContent =
          stateFor(on, seen, station.dataset.represented === 'true', 'Fora do recorte');
      }
      for (const item of activities) {
        const key = item.dataset.mapActivity;
        const on = Boolean(active && active.activityId === key);
        const seen = visitedActivities.has(key);
        updateState(item, on, seen);
        const fallback = ({planned:'Planejada', omitted:'Omitida', unselected:'Fora do recorte'})[item.dataset.scope];
        item.querySelector('[data-map-state]').textContent = stateFor(on, seen, Boolean(item.dataset.target), fallback);
      }
      if (trail) {
        const path = traversed.map(row => row.activityId || 'Fora do processo')
          .filter((id, i, all) => i === 0 || id !== all[i - 1]);
        trail.textContent = path.length ? path.join(' → ') : 'Ainda não iniciado';
      }
    });
  }
  document.dispatchEvent(new Event('living-studio:process-ready'));
})();
