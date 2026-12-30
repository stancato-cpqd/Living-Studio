"""Exercise the published route and entry link in real browsers."""
from tools.process_studio.historical_fixture import historical_root
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from tools.build_journey_site import build
from tools.process_studio.catalog import ProcessCatalog

ROOT = Path(__file__).resolve().parents[2]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class RelationshipMapBrowserTests(unittest.TestCase):
    def test_controls_and_exact_revision_links(self):
        from playwright.sync_api import sync_playwright, expect

        registry = historical_root() / "process-content/releases.json"
        family, = ProcessCatalog(registry).registries.values()
        current = family.readers[family.current]
        journey = json.loads((historical_root() / "journeys/reserva-salas-flsa.process-links.json").read_text())
        linked_version = journey["processVersion"]
        self.assertIn(linked_version, family.readers)
        historical = (linked_version if linked_version != family.current else
                      next(v for v in family.readers if v != family.current))

        def check_journey_search(page, version):
            page.locator("#search").fill(journey["journeyId"])
            matches = page.locator("#matches button")
            if version == linked_version:
                expect(matches).to_have_count(1)
                matches.first.click()
                expect(page.locator('#detail details[data-group="journey-reference"]')).to_be_visible()
            else:
                expect(matches).to_have_count(0)
                expect(page.locator("#match-count")).to_have_text("0 resultado(s)")
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = historical_root() / "journeys"
            site = root / "preview"
            build(source, site, registry=registry)
            server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(root)))
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(thread.join)
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            url = f"http://127.0.0.1:{server.server_port}/preview/{current.index.with_name('mapa-3d.html')}"
            # Local diagnostics may choose one installed browser. CI runs both.
            engines = os.environ.get("RELATIONSHIP_MAP_BROWSERS", "chromium,webkit").split(",")
            with sync_playwright() as pw:
                for engine in engines:
                    executable = os.getenv("SMOKE_CHROMIUM_PATH") if engine == "chromium" else None
                    browser = getattr(pw, engine).launch(**({"executable_path": executable} if executable else {}))
                    try:
                        for theme in ("light", "dark"):
                            for width in (390, 1440):
                                with self.subTest(engine=engine, theme=theme, width=width):
                                    context = browser.new_context(viewport={"width": width, "height": 900},
                                                                  color_scheme=theme, reduced_motion="reduce")
                                    try:
                                        page = context.new_page()
                                        page.set_default_timeout(8000)
                                        errors = []
                                        page.on("pageerror", lambda exc: errors.append(str(exc)))
                                        # Match the smoke suite: the navigation test runs after onboarding.
                                        page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1', 'seen');")
                                        page.goto(url.removesuffix("mapa-3d.html") + "index.html")
                                        entry = page.get_by_role("link", name="Abrir mapa 3D")
                                        expect(entry).to_have_attribute("href", "mapa-3d.html")
                                        expect(entry).to_be_visible()
                                        entry.click()
                                        page.wait_for_url(url)
                                        expect(page.locator("#counts")).to_contain_text("nós")
                                        expect(page.locator("html")).to_have_attribute("data-sg-theme", theme)
                                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
                                        expect(page.locator("canvas")).to_be_visible()
                                        if width < 1000:
                                            page.locator(".filters > summary").click()
                                        expect(page.locator("#quick-legend")).to_be_visible()
                                        page.locator("#view-theme").select_option("roles")
                                        expect(page.locator("#view-theme")).to_have_value("roles")
                                        expect(page.locator("#quick-legend button", has_text="Papéis")).to_have_attribute("aria-pressed", "true")
                                        page.locator("#quick-legend button", has_text="Papéis").click()
                                        expect(page.locator("#quick-legend button", has_text="Papéis")).to_have_attribute("aria-pressed", "false")
                                        page.locator("#all-nodes").click()
                                        expect(page.locator("#all-nodes")).to_have_attribute("aria-pressed", "true")
                                        page.locator("#groups").uncheck()
                                        expect(page.locator("#group-count")).to_be_hidden()
                                        page.locator("#reset").click()
                                        page.locator("#search").fill("jatai")
                                        page.locator("#matches button").first.press("Enter")
                                        expect(page.locator("#detail h2")).to_contain_text("Jataí")
                                        expect(page.locator("#detail .entity-portrait")).to_be_visible()
                                        page.wait_for_function("document.querySelector('#detail .entity-portrait').naturalWidth > 0")
                                        expect(page.locator('#detail details[data-group="enabler-gain"]')).to_be_visible()
                                        expect(page.locator('#detail details[data-group="enabler-process-guidance"]')).to_be_visible()
                                        page.locator('#detail details[data-group="enabler-gain"] summary').click()
                                        page.locator('#detail details[data-group="enabler-gain"] button').first.click()
                                        expect(page.locator("#detail h2")).to_have_text("Ganhos de habilitadores")
                                        expect(page.locator("#detail")).to_contain_text("ganhos[")
                                        page.locator('[data-mode="2d"]').click()
                                        expect(page.locator('[data-mode="2d"]')).to_have_attribute("aria-pressed", "true")
                                        page.locator("#isolate").click()
                                        expect(page.locator("#isolate")).to_have_attribute("aria-pressed", "true")
                                        page.locator('[data-camera="in"]').click()
                                        page.locator('[data-camera="frame"]').click()
                                        page.locator("#reset").click()
                                        expect(page.locator('[data-mode="3d"]')).to_have_attribute("aria-pressed", "true")
                                        page.locator("#search").fill("D.1")
                                        page.locator("#matches button").first.click()
                                        expect(page.locator("#detail h2")).to_contain_text("D.1")
                                        expect(page.locator('#detail details[data-group="accountability"]')).to_be_visible()
                                        page.locator("#layer-only").select_option("ticket")
                                        # Count tickets from the exact revision, not a historical catalogue.
                                        flow = current.flow_management
                                        ticket_count = sum(flow.is_ticket(key) for key in flow.entities)
                                        expect(page.locator("#counts")).to_have_text(re.compile(rf"^{ticket_count}/\d+ nós · \d+/\d+ conexões visíveis$"))
                                        page.locator("#search").fill("initiative")
                                        page.locator("#matches button").first.click()
                                        expect(page.locator('#detail details[data-group="jira-representation"]')).to_be_visible()
                                        check_journey_search(page, family.current)
                                        page.locator("#revision").select_option(label=f"{historical} · Histórica")
                                        page.wait_for_url(f"**/{historical}/mapa-3d.html")
                                        expect(page.locator("#counts")).to_contain_text("nós")
                                        if width < 1000:
                                            page.locator(".filters > summary").click()
                                        check_journey_search(page, historical)
                                        expect(page.get_by_role("link", name="Voltar ao mapa ilustrado")).to_have_attribute("href", "index.html")
                                        page.get_by_role("link", name="Voltar ao mapa ilustrado").click()
                                        page.wait_for_url(f"**/{historical}/index.html")
                                        page.get_by_role("link", name="Abrir mapa 3D").click()
                                        page.wait_for_url(f"**/{historical}/mapa-3d.html")
                                        self.assertFalse(errors, errors)
                                    finally:
                                        context.close()
                    finally:
                        browser.close()


if __name__ == "__main__":
    unittest.main()
