(() => {
  const template = document.getElementById('formalProcessTemplate');
  let formal = null;
  if (template) {
    const bar = document.getElementById('journey');
    bar.append(template.content.cloneNode(true));
    bar.classList.add('has-formal-process');
    bar.setAttribute('aria-label', 'Processo vinculado à jornada');
    formal = bar.querySelector('.formal-process');
    const rows = JSON.parse(formal.dataset.context);
    const buttons = [...formal.querySelectorAll('[data-formal-macro]')];
    const label = formal.querySelector('#formalCurrentActivity');
    for (const btn of buttons) btn.addEventListener('click', () => {
      document.dispatchEvent(new CustomEvent('living-studio:process-seek', {detail: btn.dataset.target}));
    });
    document.addEventListener('living-studio:process-frame', ({detail: {index, kind}}) => {
      const active = kind === 'dialogue' ? rows[index] : null;
      const limit = kind === 'summary' ? rows.length : index + (kind === 'dialogue' ? 1 : 0);
      const visited = new Set(rows.slice(0, Math.max(0, limit)).map(row => row.macro));
      for (const btn of buttons) {
        const on = active?.macro === btn.dataset.formalMacro;
        const seen = visited.has(btn.dataset.formalMacro);
        btn.classList.toggle('active', on);
        btn.classList.toggle('visited', !on && seen);
        if (on) btn.setAttribute('aria-current', 'step');
        else btn.removeAttribute('aria-current');
      }
      label.textContent = active ? active.activity + (active.review ? ' · Revisar aderência' : '') :
        kind === 'summary' ? 'Resumo da jornada' : 'Contexto do processo';
      formal.classList.toggle('needs-review', Boolean(active?.review));
    });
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
    empty.hidden = Boolean(current);
  });
  trigger.addEventListener('click', () => dialog.showModal());
  dialog.addEventListener('close', () => trigger.focus());
  document.dispatchEvent(new Event('living-studio:process-ready'));
})();
