"""Use a real hosted pilot with existing map markup and lazy resources."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from tools.build_journey_site import build
from tools.process_studio.catalog import ProcessCatalog

ROOT = Path(__file__).resolve().parents[2]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class RuntimeFragmentsBrowserTests(unittest.TestCase):
    def test_generic_relationship_map_discovers_data_only_family(self):
        from hashlib import sha256
        import json
        import shutil
        from playwright.sync_api import sync_playwright, expect
        from tools.process_studio.runtime_data import write_runtime_data
        from tools.process_studio.test_catalog import family

        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "journeys"
            source.mkdir()
            family(root / "first", "EMPRESTIMOS", "Empréstimos")
            site = root / "site"
            build(source, site, registry=root / "first/releases.json", runtime_details=True)
            shell = site / "explore-3d.html"
            def frontend():
                return {p.relative_to(site): sha256(p.read_bytes()).hexdigest()
                        for p in site.rglob("*") if p.is_file()
                        and p.suffix in (".html", ".js", ".mjs", ".css")}
            original = frontend()
            family(root / "second", "eventos", "Eventos")
            data = write_runtime_data(root / "candidate", ProcessCatalog(root / "second/releases.json"),
                                      relationship_maps=True, illustrated_maps=True, classic_pages=True)
            # Only publish the new immutable files and replace the catalog.
            candidate = root / "candidate/process-data"
            for item in candidate.rglob("*"):
                if item.is_file() and item.name != "catalog.json":
                    target = site / "process-data" / item.relative_to(candidate)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(item, target)
            manifest = site / "process-data/catalog.json"
            catalog = json.loads(manifest.read_text())
            catalog["processes"].extend(data["processes"])
            manifest.write_text(json.dumps(catalog))
            from tools.process_studio.runtime_create import add_candidate
            candidate = add_candidate(ROOT / "tools/process_studio/fixtures/runtime-create/candidate.zip", site)
            candidate_id = candidate["processId"]
            self.assertEqual(frontend(), original)
            self.assertFalse((site / "processes/eventos").exists())
            self.assertNotIn('id="graph-data"', shell.read_text())
            server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/site/explore-3d.html"
                with sync_playwright() as pw:
                    for engine in os.environ.get("RELATIONSHIP_MAP_BROWSERS", "chromium,webkit").split(","):
                        executable = os.getenv("SMOKE_CHROMIUM_PATH") if engine == "chromium" else None
                        browser = getattr(pw, engine).launch(**({"executable_path": executable} if executable else {}))
                        try:
                            for width in (390, 1440):
                                page = browser.new_page(viewport={"width": width, "height": 900},
                                                        reduced_motion="reduce")
                                page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1', 'seen')")
                                errors = []
                                page.on("pageerror", lambda error: errors.append(str(error)))
                                page.goto(url + "?process=EMPRESTIMOS")
                                expect(page.locator("#counts")).to_contain_text("nós")
                                expect(page.locator("#map-back")).to_have_text("Voltar ao mapa ilustrado")
                                page.locator("#process").select_option("eventos")
                                expect(page.locator("html")).to_have_attribute("data-runtime-process", "eventos")
                                expect(page.locator("html")).to_have_attribute("data-runtime-version", "26.12.1")
                                expect(page.locator(".process-name")).to_have_text("Eventos")
                                expect(page.locator("#counts")).to_contain_text("nós")
                                expect(page.locator("#quick-legend button", has_text="Habilitadores")).to_have_count(0)
                                if width < 1000:
                                    page.locator(".filters > summary").click()
                                page.locator("#search").fill("FILA")
                                page.locator("#matches button").first.click()
                                expect(page.locator("#detail")).to_contain_text("Orientação própria: Eventos 26.12.1")
                                expect(page.get_by_role("link", name="Abrir documentação")).to_have_count(1)
                                page.get_by_role("link", name="Abrir documentação").click()
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                expect(page.locator("main h1")).to_have_text("Eventos")
                                page.go_back()
                                expect(page.locator("html")).to_have_attribute("data-runtime-version", "26.12.1")
                                expect(page.locator("#counts")).to_contain_text("nós")
                                page.locator("#revision").select_option(label="26.12.0 · Histórica")
                                expect(page).to_have_url(re.compile(r"[?&]version=26\.12\.0(?:&|$)"))
                                expect(page.locator("html")).to_have_attribute("data-runtime-version", "26.12.0")
                                expect(page.locator("html")).to_have_attribute("data-runtime-relationship-ready", "true")
                                page.reload()
                                expect(page.locator("html")).to_have_attribute("data-runtime-version", "26.12.0")
                                expect(page.locator("#counts")).to_contain_text("nós")
                                if width < 1000:
                                    page.locator(".filters > summary").click()
                                page.locator("#search").fill("FILA")
                                page.locator("#matches button").first.click()
                                expect(page.locator("#detail")).to_contain_text("Orientação própria: Eventos 26.12.0")
                                page.route("**/relationships/**/*.json", lambda route: route.abort())
                                page.reload()
                                expect(page.locator("#runtime-status")).to_contain_text("Mapa indisponível")
                                page.unroute("**/relationships/**/*.json")
                                page.get_by_role("button", name="Tentar novamente").click()
                                expect(page.locator("#counts")).to_contain_text("nós")
                                page.goto(url + "?process=eventos&version=26.12.2")
                                expect(page.locator("#runtime-status")).to_contain_text("Revisão não publicada")
                                # The same newly published family is usable in 2D, without new HTML.
                                page.goto(url + "?process=eventos")
                                expect(page.locator("#map-back")).to_have_attribute("href", re.compile("explore-2d.html"))
                                page.locator("#map-back").click()
                                expect(page.locator("html")).to_have_attribute("data-runtime-map-ready", "true")
                                expect(page.locator(".playbook-meta")).to_have_text("Eventos")
                                expect(page.locator("[data-mascot-body]")).to_have_count(0)
                                page.locator("[data-map-search]").click()
                                page.locator('[data-map-finder] input[type="search"]').fill("Registrar pedido")
                                page.locator(".map-search-result").filter(has_text="Registrar pedido").first.click()
                                expect(page.locator('[data-search-activity="ENTRAR"]')).to_be_visible()
                                expect(page.locator('[data-station-detail="FILA"]')).to_contain_text("Orientação própria: Eventos 26.12.1")
                                page.goto(url.replace("explore-3d", "explore-2d") + "?process=eventos&version=26.12.0")
                                expect(page.locator("html")).to_have_attribute("data-runtime-map-ready", "true")
                                page.locator(".playbook-phases [data-map-select=FILA]").click()
                                expect(page.locator('[data-station-detail="FILA"]')).to_contain_text("Orientação própria: Eventos 26.12.0")
                                page.goto(url.replace("explore-3d", "explore-classic") + "?process=eventos&version=26.12.0&page=busca.html&q=Registrar")
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                expect(page.locator("#search-results li").first).to_be_visible()
                                page.locator("#search-results a").first.click()
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                expect(page.get_by_role("link", name="Voltar à busca")).to_be_visible()
                                page.reload()
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                page.goto(url.replace("explore-3d", "explore-classic") + "?process=eventos&page=historico.html")
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                page.locator("[data-cl-compare-form] button[type=submit]").click()
                                expect(page.locator("[data-cl-custom-result]")).to_contain_text("Comparação direta")
                                page.goto(url.replace("explore-3d", "explore-classic") + "?process=eventos&page=documentacao.html")
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                with page.expect_download() as download:
                                    page.get_by_role("link", name="Baixar Markdown e imagens (ZIP)").click()
                                self.assertTrue(download.value.suggested_filename.endswith(".zip"))
                                page.route("**/classic-pages/**/*.json", lambda route: route.abort())
                                page.reload()
                                expect(page.locator("#runtime-status")).to_contain_text("Documento indisponível")
                                page.unroute("**/classic-pages/**/*.json")
                                page.get_by_role("button", name="Tentar novamente").click()
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                # Actual Create export, not a synthetic registry: all three
                                # views use identical shells and the newly published data.
                                page.goto(url + "?process=" + candidate_id)
                                expect(page.locator("#counts")).to_contain_text("nós")
                                expect(page.locator(".process-name")).to_have_text(candidate["name"])
                                page.goto(url.replace("explore-3d", "explore-2d") + "?process=" + candidate_id)
                                expect(page.locator("html")).to_have_attribute("data-runtime-map-ready", "true")
                                expect(page.locator(".playbook-meta")).to_have_text(candidate["name"])
                                page.locator(".playbook-phases [data-map-select]").first.click()
                                expect(page.locator("[data-station-detail]:visible")).to_contain_text("Registrar solicitação")
                                page.goto(url.replace("explore-3d", "explore-classic") + "?process=" + candidate_id)
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                expect(page.locator("main h1")).to_have_text("Documentação do processo")
                                self.assertEqual(page.evaluate("window.livingStudioClassicRuntime.identity"), candidate_id)
                                self.assertEqual(page.evaluate("window.livingStudioClassicRuntime.version"), candidate["currentVersion"])
                                page.goto(url.replace("explore-3d", "explore-classic") + "?process=" + candidate_id + "&page=busca.html&q=Registrar")
                                expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                                expect(page.locator("#search-results li").filter(has_text="Registrar solicitação").first).to_be_visible()
                                self.assertFalse(errors, errors)
                                page.close()
                        finally:
                            browser.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join()

    def test_click_search_entity_retry_and_revision(self):
        from playwright.sync_api import sync_playwright, expect
        registry = ROOT / "process-content/releases.json"
        reader = ProcessCatalog(registry).current_readers[0]
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "journeys"
            source.mkdir()
            site = root / "site"
            build(source, site, registry=registry, runtime_details=True)
            server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(site)))
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/{reader.index}"
                with sync_playwright() as pw:
                    engines = os.environ.get("RELATIONSHIP_MAP_BROWSERS", "chromium,webkit").split(",")
                    for engine in engines:
                        executable = os.getenv("SMOKE_CHROMIUM_PATH") if engine == "chromium" else None
                        browser = getattr(pw, engine).launch(**({"executable_path": executable} if executable else {}))
                        try:
                            for viewport in ({"width": 1440, "height": 950}, {"width": 390, "height": 844}):
                                page = browser.new_page(viewport=viewport, reduced_motion="reduce")
                                page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1', 'seen')")
                                errors, requests = [], []
                                page.on("pageerror", lambda error: errors.append(str(error)))
                                page.on("request", lambda request: requests.append(request.url) if "/fragments/" in request.url else None)
                                page.goto(url)
                                expect(page.locator('.playbook-home')).to_be_visible()
                                self.assertEqual(requests, [])
                                phase = page.locator('[data-station-detail="D"]')
                                page.locator('.playbook-phases [data-map-select="D"]').click()
                                expect(phase.locator('[data-search-activity]').first).to_be_visible()
                                self.assertEqual(len(requests), 1)
                                phase.locator('[data-search-activity]').first.locator('summary').first.click()
                                expect(phase.locator('[data-search-activity] > details').first).to_have_attribute("open", "")
                                # Search/jump into an unloaded station must wait for its content.
                                page.evaluate("""document.querySelector('.playbook-home').dispatchEvent(
                                    new CustomEvent('playbook:activate', {detail:{estacao:'P', atividade:'P.1'}}))""")
                                p = page.locator('[data-station-detail="P"]')
                                expect(p.locator('[data-search-activity="P.1"] > details')).to_have_attribute("open", "")
                                self.assertEqual(len(requests), 2)
                                p.locator("[data-map-clear]").click()
                                # Open an entity from the gallery; its markup is fetched independently.
                                page.locator('[data-map-library-open="playbook-team"]').first.click()
                                gallery = page.locator('[data-map-library="playbook-team"]')
                                expect(gallery).to_be_visible()
                                gallery.locator('[data-map-role]').first.click()
                                entity = page.locator('[data-entity-dialog]')
                                expect(entity.locator('[data-entity-title]')).to_be_visible()
                                self.assertEqual(len(requests), 3)
                                entity.locator('[data-entity-close]').click()
                                expect(gallery).to_be_visible()
                                gallery.locator('[data-library-close]').click()
                                # Simulate offline fragment; retry must work without losing the station.
                                page.route('**/fragments/*.json', lambda route: route.abort())
                                page.evaluate("""document.querySelector('.playbook-home').dispatchEvent(
                                    new CustomEvent('playbook:activate', {detail:{estacao:'A'}}))""")
                                a = page.locator('[data-station-detail="A"]')
                                expect(a.locator('[data-fragment-retry]')).to_be_visible()
                                page.unroute('**/fragments/*.json')
                                a.locator('[data-fragment-retry]').click()
                                expect(a.locator('[data-search-activity]').first).to_be_visible()
                                self.assertEqual(errors, [])
                                page.goto(f"http://127.0.0.1:{server.server_port}/explore-2d.html?process={reader.process['id']}")
                                expect(page.locator("html")).to_have_attribute("data-runtime-map-ready", "true")
                                expect(page.locator(".playbook-home")).to_be_visible()
                                page.locator('.playbook-phases [data-map-select="D"]').click()
                                expect(page.locator('[data-station-detail="D"] [data-search-activity]').first).to_be_visible()
                                page.locator('[data-station-detail="D"] [data-map-clear]').click()
                                page.locator('[data-map-library-open="playbook-team"]').first.click()
                                expect(gallery).to_be_visible()
                                gallery.locator('[data-map-role]').first.click()
                                expect(entity.locator('[data-entity-title]')).to_be_visible()
                                self.assertEqual(errors, [])
                                page.close()
                        finally:
                            browser.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join()
