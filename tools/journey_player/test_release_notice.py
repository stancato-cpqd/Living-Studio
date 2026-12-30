"""Browser coverage of direct historical URLs, using the real HTTP referrer."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.process_studio.historical_fixture import historical_root


def verify(site):
    catalogue = json.loads((historical_root() / "process-content/releases.json").read_text())
    current = catalogue["currentVersion"]
    other_versions = [row["version"] for row in catalogue["versions"]
                    if row["publicationStatus"] == "published" and row["version"] != current]
    process = f"processes/{catalogue['processId'].lower()}"
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/{process}/"
    try:
        with sync_playwright() as pw:
            for name in ("chromium", "webkit"):
                if os.getenv("RELEASE_NOTICE_CHROMIUM_ONLY") and name != "chromium":
                    continue
                path = os.getenv("CHROMIUM_PATH") if name == "chromium" else None
                browser = getattr(pw, name).launch(**({"executable_path": path} if path else {}))
                for theme in ("light", "dark"):
                    for width in (320, 1440):
                        page = browser.new_page(viewport={"width": width, "height": 880},
                                                color_scheme=theme, reduced_motion="reduce")
                        errors = []
                        page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1', 'seen')")
                        page.on("pageerror", lambda exc: errors.append(str(exc)))
                        banner = page.locator("[data-release-notice]")
                        action = banner.locator(".release-notice-action")
                        dismiss = banner.get_by_role("button", name="Dispensar aviso de versão anterior")
                        for version in other_versions:
                            old = base + version + "/"
                            live = base + current + "/"
                            page.goto(old + "index.html?skipTour=1")
                            published = page.locator("summary [data-release-state='Publicada']")
                            if published.is_visible():
                                assert not banner.count()
                                page.goto(base)
                                page.wait_for_url(live + "index.html")
                                picker = page.locator(".release-picker").first
                                picker.locator("summary").click()
                                picker.get_by_role("link", name=f"v{version} Publicada", exact=False).click()
                                page.wait_for_url(old + "index.html")
                                assert published.is_visible() and not banner.count()
                                continue
                            page.locator("[data-release-ready]").wait_for(state="attached")
                            assert banner.is_visible(), (name, theme, width, version)
                            assert page.locator("html").get_attribute("data-sg-theme") == theme
                            assert page.locator("summary [data-release-state='Histórica']").is_visible()
                            assert banner.evaluate("e => e.scrollWidth <= e.clientWidth && e.getBoundingClientRect().bottom <= innerHeight")
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
                            # No timeout; inspect the state after normal map navigation.
                            station = page.locator(".playbook-phases [data-map-select]").first
                            station.click()
                            source_fragment = urlsplit(page.url).fragment
                            assert source_fragment and banner.is_visible()
                            action.click()
                            assert page.url.startswith(live) and urlsplit(page.url).fragment == source_fragment
                            assert not banner.count()
                            # Version picker is an intentional entry, not a new direct access.
                            picker = page.locator(".release-picker").first
                            picker.locator("summary").click()
                            picker.locator(f"a[href$='/{version}/index.html']").click()
                            page.wait_for_url(old + "index.html")
                            banner.wait_for(state="hidden")
                            # A new URL visit must warn even after choosing the edition.
                            artifact = next(file.relative_to(site / process / version).as_posix()
                                            for file in sorted((site / process / version / "artefatos").glob("ART-*.html"))
                                            if (site / process / current / "artefatos" / file.name).exists())
                            page.goto(old + artifact)
                            page.locator("[data-release-ready]").wait_for(state="attached")
                            assert banner.is_visible()
                            dismiss.click()
                            assert banner.is_hidden()
                            assert page.locator("summary [data-release-state='Histórica']").is_visible()
                            page.get_by_role("link", name="Voltar ao mapa").click()
                            page.wait_for_url(old + "index.html")
                            banner.wait_for(state="hidden")
                            page.goto(old + artifact)
                            page.locator("[data-release-ready]").wait_for(state="attached")
                            assert banner.is_visible()
                            action.click()
                            assert page.url == live + artifact
                            # Nonexistent anchor cannot create a dead link or select the wrong activity.
                            page.goto(old + "index.html?skipTour=1#removed-context")
                            assert banner.is_visible()
                            action.click()
                            assert page.url == live + "index.html"
                        assert not errors, errors
                        page.close()
                        print(name, theme, width, len(other_versions), flush=True)
                browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
