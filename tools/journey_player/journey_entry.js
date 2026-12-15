// Keep legacy root and index.html URLs working without a separate catalog step.
(() => {
  const cards = [...document.querySelectorAll('#journeyEntry [data-journey-id]')];
  if (!cards.length) return;
  let last;
  try { last = localStorage.getItem('living-studio.last-journey'); } catch {}
  const target = cards.find(card => card.dataset.journeyId === last)
    || cards.find(card => card.dataset.journeyId === 'antifraude-ownership-demo')
    || cards[0];
  const url = new URL(target.href);
  url.search = location.search;
  url.hash = location.hash;
  location.replace(url.href);
})();
