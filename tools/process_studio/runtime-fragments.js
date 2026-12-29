// Opt-in map projections. The classic routes remain the authoritative fallback.
(() => {
  const home = document.querySelector('.playbook-home');
  if (!home) return;
  const pending = new WeakMap();
  async function fetchFragment(node) {
    const {fragmentUrl, fragmentProcess, fragmentVersion, fragmentKind, fragmentId} = node.dataset;
    if (!/^fragments\/[a-f0-9]{64}\.json$/.test(fragmentUrl)) throw new Error('Caminho inválido');
    const runtime = window.livingStudioMapRuntime;
    const response = await fetch(runtime ? runtime.fragmentURL(fragmentUrl) : new URL(fragmentUrl, location.href), {redirect: 'error'});
    if (!response.ok) throw new Error('Conteúdo indisponível');
    const bytes = await response.arrayBuffer();
    const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)),
      value => value.toString(16).padStart(2, '0')).join('');
    if (fragmentUrl !== 'fragments/' + hash + '.json') throw new Error('Integridade divergente');
    const data = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(bytes));
    if (data.schemaVersion !== 1 || data.processId !== fragmentProcess ||
        data.processVersion !== fragmentVersion || data.kind !== fragmentKind ||
        data.id !== fragmentId || typeof data.html !== 'string') throw new Error('Revisão divergente');
    if (runtime) return runtime.prepare(data.html);
    const template = document.createElement('template');
    template.innerHTML = data.html;
    return template.content;
  }
  function ensure(node) {
    if (!node?.hasAttribute('data-runtime-fragment')) return Promise.resolve(true);
    if (pending.has(node)) return pending.get(node);
    const status = node.querySelector('[data-fragment-status]');
    const retry = node.querySelector('[data-fragment-retry]');
    if (status) status.textContent = 'Carregando…';
    if (retry) retry.hidden = true;
    node.setAttribute('aria-busy', 'true');
    const request = fetchFragment(node).then(content => {
      if (node.matches('template')) {
        node.content.replaceChildren(content);
        node.removeAttribute('data-runtime-fragment');
      } else {
        const parent = node.parentElement;
        if (!parent) return false;
        node.replaceWith(content);
        home.dispatchEvent(new CustomEvent('playbook:content', {detail: parent}));
      }
      return true;
    }).catch(() => {
      if (status) status.textContent = 'Conteúdo indisponível. Tente novamente ou abra a documentação.';
      if (retry) retry.hidden = false;
      return false;
    }).finally(() => {
      node.removeAttribute('aria-busy');
      pending.delete(node);
    });
    pending.set(node, request);
    return request;
  }
  window.livingStudioFragments = {
    ensure,
    station(card) { return ensure(card?.querySelector('[data-runtime-fragment]')); },
  };
  home.addEventListener('click', event => {
    const retry = event.target.closest('[data-fragment-retry]');
    if (retry) {
      const station = retry.closest('[data-station-detail]');
      // Re-enter the selected station to update the map's relationships too.
      home.dispatchEvent(new CustomEvent('playbook:activate', {detail: {estacao: station.dataset.stationDetail}}));
    }
  });
})();
