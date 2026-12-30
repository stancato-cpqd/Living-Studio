"""End-to-end QA of the independent, explicitly non-publishable authoring demo."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

FAMILY = "oficina-bicicletas"
REVISIONS = ("26.12.0", "26.12.1")
CURRENT = REVISIONS[-1]
JOURNEY = "oficina-bicicletas-recorte"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def static_checks(output):
    report = json.loads((output / "authoring-validation.json").read_text())
    assert report["status"] == "technical-preview-valid" and report["publicationAuthorized"] is False
    assert report["normativeAcceptance"] != "approved"
    site = output / "site"
    family = site / "processes" / FAMILY
    entry = (site / "index.html").read_text()
    assert 'data-entry-process="oficina-bicicletas"' in entry
    assert 'data-entry-process="CPQD-DESENVOLVER-SOFTWARE"' in entry
    assert f"url={CURRENT}/index.html" in (family / "index.html").read_text()
    for version in REVISIONS:
        root = family / version
        for route in ("index.html", "mapa.html", "indice.html", "secoes/sec-rec.html",
                      "artefatos/PED.html", "papeis/ATD.html", "raci.html", "glossario.html",
                      "guias/registro-conferencia/index.html", "busca.html", "historico.html",
                      "documentacao.md", "documentacao.zip", "processo.bpmn", "processo-bpmn.svg"):
            assert (root / route).stat().st_size, (version, route)
        html = (root / "index.html").read_text()
        assert "data-map-mascot=" not in html
        assert "Jataí" not in html and "IA-assisted" not in html and "FLSA" not in html
        assert ("gestao-fluxo/index.html" in html) == (version == CURRENT)
        search = (root / "indice-busca.json").read_text()
        assert "Pedido de conserto" in search and "Jataí" not in search
        bpmn = ET.parse(root / "processo.bpmn")
        assert len([e for e in bpmn.iter() if e.tag.endswith("}exclusiveGateway")]) >= 2
        with ZipFile(root / "documentacao.zip") as archive:
            assert archive.testzip() is None
        assert (root / "gestao-fluxo/index.html").exists() == (version == CURRENT)
    journey = (site / "journeys" / f"{JOURNEY}.html").read_text()
    assert f"processes/{FAMILY}/{REVISIONS[0]}/" in journey
    reports = json.loads((site / "journeys/flsa-validation.json").read_text())
    assert reports[JOURNEY]["status"] == "not-applicable"
    assert reports[JOURNEY]["reason"] == "revision-without-catalog"
    published_journeys = {p.stem for p in (site / "journeys").glob("*.html")}
    assert set(reports) == published_journeys
    # The active catalog may be empty; the fictional historical binding above
    # must still be present and must not be advertised as FLSA-validated.
    for journey_id, flow_report in reports.items():
        if flow_report["status"] == "validated":
            assert "studio-process-link" in (site / "journeys" / f"{journey_id}.html").read_text()
    print("Prévia independente: rotas, exportações, isolamento e vinculação exata OK", flush=True)


def browser_checks(output):
    from playwright.sync_api import sync_playwright, expect
    site = output / "site"
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site.parent)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/site"
    family = f"{base}/processes/{FAMILY}"
    with sync_playwright() as pw:
        try:
            for engine in ("chromium", "webkit"):
                browser = getattr(pw, engine).launch()
                try:
                    for theme in ("light", "dark"):
                        for width in (390, 1440):
                            context = browser.new_context(viewport={"width": width, "height": 900},
                                                          color_scheme=theme, reduced_motion="reduce")
                            try:
                                page = context.new_page()
                                page.set_default_timeout(6000)
                                page.set_default_navigation_timeout(15000)
                                errors = []
                                page.on("pageerror", lambda exc: errors.append(str(exc)))
                                page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1','seen')")
                                page.goto(base + "/?skipTour=1")
                                expect(page.locator("[data-entry-process]")).to_have_count(2)
                                card = page.locator(f'[data-entry-process="{FAMILY}"]')
                                expect(card).to_be_visible()
                                card.locator("[data-entry-map]").click()
                                page.wait_for_url(f"{family}/{CURRENT}/index.html")
                                expect(page.locator("html")).to_have_attribute("data-sg-theme", theme)
                                page.locator('.playbook-phases [data-map-select="REC"]').click()
                                activity = page.locator('[data-station-detail="REC"] [data-search-activity="REC.1"]')
                                activity.locator("details > summary").first.click()
                                dialog = page.locator("[data-entity-dialog]")
                                for link in ('[data-map-role="ATD"]', 'a[href="artefatos/PED.html"]'):
                                    origin = activity.locator(link).first
                                    origin.click()
                                    expect(dialog.locator("[data-entity-title]")).to_be_visible()
                                    dialog.locator("[data-entity-close]").click()
                                    expect(dialog).not_to_be_visible()
                                    # The native dialog close event runs asynchronously. Wait for
                                    # the app to finish cleanup and restore the origin's focus,
                                    # otherwise it can steal focus from the next keyboard action.
                                    expect(dialog.locator("[data-entity-title]")).to_have_count(0)
                                    expect(origin).to_be_focused()
                                    expect(activity).to_be_visible()
                                # Keyboard access to actual map search; not just a DOM existence check.
                                search = page.locator("[data-map-search]").first
                                search.focus()
                                expect(search).to_be_focused()
                                search.press("Enter")
                                finder = page.locator("[data-map-finder]")
                                expect(finder).to_be_visible()
                                expect(finder.locator("input[name=q]")).to_be_focused()
                                finder.locator("input[name=q]").fill("Pedido de conserto")
                                expect(finder.locator("[data-result]").first).to_be_visible()
                                finder.locator("[data-search-close]").click()
                                for route in ("indice.html", "secoes/sec-rec.html", "artefatos/PED.html",
                                              "papeis/ATD.html", "glossario.html", "raci.html",
                                              "guias/registro-conferencia/index.html", "gestao-fluxo/index.html",
                                              "historico.html"):
                                    page.goto(f"{family}/{CURRENT}/{route}?skipTour=1")
                                    expect(page.locator("html")).to_have_attribute("data-sg-theme", theme)
                                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (route, width)
                                page.goto(f"{family}/{CURRENT}/indice.html")
                                page.get_by_role("link", name="Voltar ao mapa").click()
                                page.wait_for_url(f"{family}/{CURRENT}/index.html")
                                page.goto(f"{family}/{REVISIONS[0]}/index.html?skipTour=1")
                                expect(page.locator("[data-release-notice]")).to_be_visible()
                                page.locator(".release-notice-action").click()
                                page.wait_for_url(f"{family}/{CURRENT}/index.html")
                                page.goto(f"{base}/journeys/{JOURNEY}.html?skipTour=1")
                                expect(page.locator("#journey")).to_be_visible()
                                expect(page.locator("html")).to_have_attribute("data-sg-theme", theme)
                                assert not errors, (engine, theme, width, errors)
                                print(engine, theme, width, "autoria formal OK", flush=True)
                            finally:
                                context.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    output = Path(sys.argv[1]).resolve()
    static_checks(output)
    if "--static-only" not in sys.argv[2:]:
        browser_checks(output)
