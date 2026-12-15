(() => {
  const key = 'living-studio.appearance';
  const media = matchMedia('(prefers-color-scheme: dark)');
  const choices = [['system', 'Sistema'], ['light', 'Claro'], ['dark', 'Escuro']];
  const valid = value => choices.some(([id]) => id === value) ? value : 'system';
  let preference = 'system';
  let dialog;

  function apply() {
    document.documentElement.dataset.sgTheme = preference === 'system' ? (media.matches ? 'dark' : 'light') : preference;
    dialog?.querySelectorAll('input').forEach(input => { input.checked = input.value === preference; });
  }

  function load() {
    try { preference = valid(localStorage.getItem(key)); } catch {}
    apply();
  }

  function open() {
    if (!dialog) {
      dialog = document.createElement('dialog');
      dialog.className = 'sg-theme-dialog';
      dialog.setAttribute('aria-labelledby', 'sgThemeTitle');
      dialog.innerHTML = `<header><h2 id="sgThemeTitle">Tema</h2><form method="dialog"><button aria-label="Fechar">×</button></form></header>
        <fieldset aria-label="Tema do Living Studio">${choices.map(([id, label]) => `
          <label><input type="radio" name="studio-theme" value="${id}"><span class="sg-theme-choice">
          <span class="sg-theme-preview" data-preview="${id}" aria-hidden="true"><i></i></span><span>${label}</span></span></label>`).join('')}</fieldset>`;
      dialog.addEventListener('change', event => {
        preference = valid(event.target.value);
        try { localStorage.setItem(key, preference); } catch {}
        apply();
      });
      document.body.append(dialog);
    }
    apply();
    dialog.showModal();
  }

  media.addEventListener('change', apply);
  addEventListener('storage', event => { if (event.key === key || event.key === null) load(); });
  addEventListener('pageshow', load);
  window.SGTheme = {open};
  load();
})();
