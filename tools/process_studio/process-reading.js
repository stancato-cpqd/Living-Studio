(() => {
  const main = document.querySelector('[data-process-root]');
  const root = new URL(main.dataset.processRoot, location.href);
  const key = 'living-studio.process-progress:' + root.pathname;
  if (main.querySelector('[data-process-progress]')) {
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
        main.querySelectorAll('[data-process-task]').forEach(box => {
          box.closest('label').hidden = false;
          box.checked = done.has(box.dataset.processTask);
        });
        main.querySelectorAll('[data-process-progress]').forEach(output => {
          const suffix = output.closest('.phase-progress') ? '' : ' atividades concluídas';
          output.textContent = 'Simulação · ' + done.size + '/' + ids.length + suffix;
        });
        main.querySelectorAll('[data-phase-tasks]').forEach(group => {
          const output = group.querySelector('[data-phase-progress]');
          const tasks = [...group.querySelectorAll('[data-process-task]')];
          output.textContent = tasks.filter(box => box.checked).length + '/' + tasks.length;
          output.hidden = false;
        });
        main.querySelectorAll('[data-progress-meter]').forEach(meter => {
          meter.max = ids.length || 1;
          meter.value = done.size;
        });
        main.querySelectorAll('[data-progress-controls]').forEach(controls => { controls.hidden = false; });
      };
      const save = () => {
        try { localStorage.setItem(key, JSON.stringify([...done])); } catch {}
        refresh();
      };
      main.addEventListener('change', event => {
        const box = event.target.closest('[data-process-task]');
        if (!box) return;
        if (box.checked) done.add(box.dataset.processTask);
        else done.delete(box.dataset.processTask);
        save();
      });
      main.addEventListener('click', event => {
        if (event.target.closest('[data-reset-process]') && done.size && confirm('Limpar as marcações desta simulação?')) {
          done.clear();
          save();
        }
      });
      main.querySelector('.playbook-home')?.addEventListener('playbook:content', ({detail}) => {
        if (detail.matches('[data-reader-body]')) refresh();
      });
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
    if (!link || event.defaultPrevented || link.closest('.playbook-home') ||
        event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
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
