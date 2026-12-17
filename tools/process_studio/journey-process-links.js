(() => {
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
