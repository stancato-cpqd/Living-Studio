(() => {
  if (!["http:", "https:"].includes(location.protocol)) return;

  const script = document.currentScript;
  const version = script.dataset.siteVersion;
  const marker = new URL("site-version.json", script.src);
  const interval = 60_000;
  let checking = false;
  let available = "";
  let dismissed = "";

  const status = document.createElement("div");
  status.className = "site-update-status";
  status.setAttribute("role", "status");
  const notice = document.createElement("aside");
  notice.className = "site-update";
  notice.setAttribute("aria-labelledby", "site-update-title");
  notice.hidden = true;
  notice.innerHTML = `
    <strong id="site-update-title">Nova versão do site disponível</strong>
    <div class="site-update-actions">
      <button type="button" data-site-update-later>Depois</button>
      <button type="button" data-site-update-reload>Atualizar agora</button>
    </div>`;
  document.body.append(status, notice);

  let previousFocus = null;
  notice.addEventListener("focusin", event => {
    if (!notice.contains(event.relatedTarget)) previousFocus = event.relatedTarget;
  });

  function hideNotice() {
    const hadFocus = notice.contains(document.activeElement);
    notice.hidden = true;
    status.textContent = "";
    if (hadFocus && previousFocus instanceof HTMLElement && previousFocus.isConnected) {
      previousFocus.focus({ preventScroll: true });
    }
  }

  notice.querySelector("[data-site-update-later]").addEventListener("click", () => {
    dismissed = available;
    hideNotice();
  });
  notice.querySelector("[data-site-update-reload]").addEventListener("click", () => location.reload());

  async function check() {
    if (checking || document.hidden) return;
    checking = true;
    try {
      // A shared minute key bypasses long-lived CDN entries without a unique URL per visitor.
      marker.searchParams.set("check", String(Math.floor(Date.now() / interval)));
      const response = await fetch(marker, { cache: "no-store", signal: AbortSignal.timeout(10_000) });
      if (!response.ok) return;
      const latest = (await response.json())?.version;
      if (typeof latest !== "string" || !/^[a-f0-9]{32}$/.test(latest) || latest === available) return;
      available = latest;
      if (latest === version || latest === dismissed) {
        hideNotice();
      } else {
        notice.hidden = false;
        status.textContent = "Nova versão do site disponível. Você pode atualizar agora ou escolher Depois.";
      }
    } catch {
      // Keep the page usable offline and retry on the next check.
    } finally {
      checking = false;
    }
  }

  document.addEventListener("visibilitychange", check);
  window.addEventListener("pageshow", event => {
    if (event.persisted) check();
  });
  window.setInterval(check, interval);
  check();
})();
