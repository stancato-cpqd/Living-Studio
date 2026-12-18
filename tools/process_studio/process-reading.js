(() => {
  const main = document.querySelector('[data-process-root]');
  const root = new URL(main.dataset.processRoot, location.href);
  const key = 'living-studio.process-progress:' + root.pathname;
  const checks = [...document.querySelectorAll('[data-process-task]')];
  const progress = [...document.querySelectorAll('[data-process-progress]')];
  const groups = [...document.querySelectorAll('[data-phase-tasks]')].map(group => ({
    output: group.querySelector('[data-phase-progress]'),
    ids: [...group.querySelectorAll('[data-process-task]')].map(box => box.dataset.processTask),
  }));
  if (progress.length) {
    fetch(new URL('atividades-simulacao.json', root)).then(response => {
      if (!response.ok) throw Error();
      return response.json();
    }).then(ids => {
      let done = new Set();
      try {
        const stored = JSON.parse(localStorage.getItem(key) || '[]');
        if (Array.isArray(stored)) done = new Set(stored.filter(id => ids.includes(id)));
      } catch {}
      const refresh = () => {
        checks.forEach(box => { box.checked = done.has(box.dataset.processTask); });
        progress.forEach(output => {
          const suffix = output.closest('.phase-progress') ? '' : ' atividades concluídas';
          output.textContent = 'Simulação · ' + done.size + '/' + ids.length + suffix;
        });
        groups.forEach(({output, ids}) => {
          output.textContent = ids.filter(id => done.has(id)).length + '/' + ids.length;
          output.hidden = false;
        });
        document.querySelectorAll('[data-progress-meter]').forEach(meter => {
          meter.max = ids.length || 1;
          meter.value = done.size;
        });
      };
      const save = () => {
        try { localStorage.setItem(key, JSON.stringify([...done])); } catch {}
        refresh();
      };
      checks.forEach(box => {
        box.closest('label').hidden = false;
        box.addEventListener('change', () => {
          if (box.checked) done.add(box.dataset.processTask);
          else done.delete(box.dataset.processTask);
          save();
        });
      });
      document.querySelectorAll('[data-reset-process]').forEach(button => {
        button.addEventListener('click', () => {
          if (done.size && confirm('Limpar as marcações desta simulação?')) {
            done.clear();
            save();
          }
        });
      });
      document.querySelectorAll('[data-progress-controls]').forEach(controls => { controls.hidden = false; });
      refresh();
    }).catch(() => {});
  }

  const dialog = document.createElement('dialog');
  dialog.className = 'process-definition';
  dialog.setAttribute('aria-labelledby', 'process-definition-title');
  dialog.innerHTML = '<h2 id="process-definition-title"></h2><p></p><a>Ver no glossário</a>' +
    '<form method="dialog"><button class="theme-button">Fechar</button></form>';
  document.body.append(dialog);
  let trigger;
  dialog.addEventListener('close', () => trigger?.focus());
  main.addEventListener('click', event => {
    const link = event.target.closest('[data-definition]');
    if (!link || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    trigger = link;
    dialog.querySelector('h2').textContent = link.textContent;
    dialog.querySelector('p').textContent = link.dataset.definition;
    dialog.querySelector('a').href = link.href;
    dialog.showModal();
  });
  const searchURL = new URL('busca.html', root);
  if (location.pathname !== searchURL.pathname) {
    try {
      const state = JSON.parse(sessionStorage.getItem('living-studio.process-results:' + searchURL.pathname) || 'null');
      const at = state?.urls.indexOf(location.href) ?? -1;
      if (at >= 0) {
        const nav = document.createElement('nav');
        nav.className = 'process-result-nav';
        nav.setAttribute('aria-label', 'Resultados da busca');
        const directory = new URL('.', root).href;
        for (const [name, value] of [
          ['Resultado anterior', state.urls[at - 1]], ['Voltar à busca', state.search], ['Próximo resultado', state.urls[at + 1]],
        ]) {
          if (!value?.startsWith(directory)) continue;
          const link = document.createElement('a');
          link.href = value;
          link.textContent = name;
          nav.append(link);
        }
        main.querySelector('.page-heading').after(nav);
      }
    } catch {}
  }
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented) return;
    if ((event.ctrlKey || event.metaKey) && !event.altKey && event.key.toLowerCase() === 'k') {
      const search = document.querySelector('a[href$="busca.html"]');
      if (!search) return;
      event.preventDefault();
      location.assign(search.href);
    }
  });
})();
