/* Published player views share the journey cursor and reducer state. */
function showStudioView(view) {
  const scene = document.querySelector('.middle');
  if ($('drawer').open) $('drawer').close();
  if (view !== 'scene' && clock.playing) clock.pause();
  $('playbackControls').open = false;
  $('journey').hidden = scene.hidden = view !== 'scene';
  document.querySelector('.board-panel').hidden = view !== 'flow';
  document.querySelector('.metrics-panel').hidden = view !== 'metrics';
  const trace = $('artifactTraceView');
  if (trace) trace.hidden = view !== 'artifacts';
  for (const [name, id] of Object.entries({scene:'home', flow:'openFlow', metrics:'openMetrics', ...(trace ? {artifacts:'openArtifacts'} : {})})) {
    const button = $(id);
    button.classList.toggle('active', view === name);
    if (view === name) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  if (view === 'flow') setWorkView(workView);
  if (view === 'scene') {
    fitStudioScene();
    if (!inIntro) layoutSpeech(currentBeat);
  }
  window.scrollTo({top:0, behavior:'instant'});
}

function showSimulationMetrics(html) {
  $('simulationMetricsDetails').innerHTML = html;
  showStudioView('metrics');
}

function chooseWorkView(view) {
  savePreference('sg.initialView', view);
  setWorkView(view);
}

function fitStudioScene() {
  const stage = $('stage');
  if (!stage.getClientRects().length) return;
  const transport = document.querySelector('.transport');
  const sceneTop = stage.getBoundingClientRect().top + window.scrollY;
  const available = window.innerHeight - sceneTop - transport.offsetHeight - 28;
  stage.style.setProperty('--scene-budget', Math.max(256, Math.floor(available)) + 'px');
}

function mountStudioViews(tourSteps) {
  $('home').after($('openFlow'), $('openMetrics'));
  $('home').onclick = () => showStudioView('scene');
  $('openFlow').onclick = () => showStudioView('flow');
  $('home').setAttribute('aria-current', 'page');
  for (const step of tourSteps) {
    if (step[0] === '.board-panel') step[0] = '#openFlow';
    if (step[0] === '.metrics-panel') step[0] = '#openMetrics';
  }

  const controls = $('playbackControls');
  $('settingsSpeed').value = String(clock.rate);
  $('settingsSpeed').onchange = event => setSpeed(+event.target.value);
  const soundToggle = $('soundEnabled');
  soundToggle.checked = audioWanted;
  soundToggle.onchange = () => {
    audioWanted = soundToggle.checked;
    savePreference('sg.audio.enabled', audioWanted);
    if (audioWanted) unlockSound();
    else sound.disable();
  };
  matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', event => {
    $('reduced').checked = event.matches;
    $('reduced').dispatchEvent(new Event('change'));
  });
  document.addEventListener('pointerdown', event => {
    if (!controls.contains(event.target)) controls.open = false;
  });
  controls.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !controls.open) return;
    controls.open = false;
    controls.querySelector('summary').focus();
    event.stopPropagation();
  });
  const resize = new ResizeObserver(fitStudioScene);
  for (const selector of ['.rail', '.top', '#journey', '.transport']) resize.observe(document.querySelector(selector));
  window.addEventListener('resize', fitStudioScene);
  fitStudioScene();
}
