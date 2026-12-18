(() => {
  const home = document.querySelector('.playbook-home');
  const dialogs = new Map([...home.querySelectorAll('[data-map-library]')].map(dialog => [dialog.dataset.mapLibrary, dialog]));
  const roleDialog = dialogs.get('playbook-team');
  const glossary = dialogs.get('playbook-book');
  const gallery = roleDialog.querySelector('[data-role-gallery]');
  const galleryTitle = roleDialog.querySelector('[data-library-title]');
  const back = roleDialog.querySelector('[data-role-back]');
  const profiles = new Map([...roleDialog.querySelectorAll('[data-map-role-detail]')]
    .map(profile => [profile.dataset.mapRoleDetail, profile]));
  const filter = glossary.querySelector('[data-glossary-filter]');
  const entries = [...glossary.querySelectorAll('[data-map-term]')];
  const count = glossary.querySelector('[data-glossary-count]');
  const fold = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR');
  const entryTexts = entries.map(entry => fold(
    entry.querySelector('summary').textContent + ' ' + entry.querySelector('p').textContent
  ));
  let currentRole;

  function showGallery(restoreFocus = false) {
    for (const profile of profiles.values()) profile.hidden = true;
    gallery.hidden = galleryTitle.hidden = false;
    back.hidden = true;
    if (restoreFocus) currentRole?.focus();
    else roleDialog.querySelector('.map-library-body').scrollTop = 0;
  }

  function showRole(link, profile) {
    currentRole = link;
    gallery.hidden = galleryTitle.hidden = true;
    for (const other of profiles.values()) other.hidden = other !== profile;
    back.hidden = false;
    roleDialog.querySelector('.map-library-body').scrollTop = 0;
    back.focus();
  }

  function filterGlossary() {
    const query = fold(filter.value.trim());
    let found = 0;
    entries.forEach((entry, i) => {
      entry.hidden = !!query && !entryTexts[i].includes(query);
      if (!entry.hidden) found++;
    });
    count.textContent = found === 1 ? '1 verbete' : found ? found + ' verbetes' : 'Nenhum verbete encontrado';
  }

  function normalClick(event) {
    return !event.button && !event.ctrlKey && !event.metaKey && !event.altKey && !event.shiftKey;
  }

  home.addEventListener('click', event => {
    if (!normalClick(event)) return;
    const trigger = event.target.closest('[data-map-library-open]');
    const dialog = trigger && dialogs.get(trigger.dataset.mapLibraryOpen);
    if (dialog?.showModal) {
      event.preventDefault();
      if (dialog === roleDialog) showGallery();
      dialog.showModal();
      if (dialog === glossary) {
        filterGlossary();
        filter.focus();
      }
      return;
    }
    const role = event.target.closest('[data-map-role]');
    const profile = role && profiles.get(role.dataset.mapRole);
    if (profile) {
      event.preventDefault();
      showRole(role, profile);
      return;
    }
    const result = event.target.closest('[data-map-jump]');
    if (result) {
      event.preventDefault();
      result.closest('dialog').close();
      home.dispatchEvent(new CustomEvent('playbook:activate', {detail: {
        estacao: result.dataset.mapJump,
        atividade: result.dataset.mapActivity,
        bloco: result.dataset.mapBlock,
      }}));
    }
  });

  back.addEventListener('click', () => showGallery(true));
  filter.addEventListener('input', filterGlossary);
  for (const dialog of dialogs.values()) {
    dialog.querySelector('[data-library-close]').addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  }
})();
