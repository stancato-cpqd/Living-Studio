"""Opening checks for every published item, plus one real user walkthrough."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright, expect


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def dismiss_journey_tour(page):
    tour = page.locator("#guidedTour")
    if tour.is_visible():
        page.locator("#tourSkip").click()
    expect(tour).to_be_hidden(timeout=5000)


def functional_smoke(browser, site):
    registry = json.loads(Path("process-content/releases.json").read_text(encoding="utf-8"))
    family = f"processes/{registry['processId'].lower()}"
    current = registry["currentVersion"]
    # HTTP (not file://): search, navigation, storage and the root redirect
    # must work under a Pages-style path prefix.
    server = ThreadingHTTPServer(("127.0.0.1", 0),
                                 partial(QuietHandler, directory=str(site.parent)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/{site.name}"
    context = browser.new_context(viewport={"width": 1440, "height": 900},
                                  color_scheme="light", reduced_motion="reduce")
    try:
        page = context.new_page()
        page.set_default_timeout(5000)
        page.set_default_navigation_timeout(10000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.add_init_script("""
            localStorage.setItem('living-studio.onboarding.process.v1', 'seen');
        """)
        index = f"{base}/{family}/{current}/index.html"
        page.goto(index + "?skipTour=1")
        # Select an activity with both role and artifact links using the
        # generated DOM; no specific role, phase or CalVer is required.
        selection = page.locator("[data-station-detail]").evaluate_all("""panels => {
            for (const panel of panels) {
                const activity = [...panel.querySelectorAll('[data-search-activity]')]
                    .find(a => a.querySelector('[data-map-role]') &&
                               a.querySelector('a[href*="artefatos/"]'));
                if (activity) return [panel.dataset.stationDetail, activity.dataset.searchActivity];
            }
            return null;
        }""")
        assert selection, "Nenhuma atividade navegável com papel e artefato"
        station, activity_id = selection
        page.locator(f'.playbook-phases [data-map-select="{station}"]').click()
        activity = page.locator(f'[data-station-detail="{station}"] [data-search-activity="{activity_id}"]')
        activity.locator("details > summary").first.click()
        dialog = page.locator("[data-entity-dialog]")
        for selector in ('[data-map-role]:visible', 'a[href*="artefatos/"]:visible'):
            link = activity.locator(selector).first
            link.click()
            expect(dialog.locator("[data-entity-title]")).to_be_visible(timeout=5000)
            dialog.locator("[data-entity-close]").click()
            expect(activity).to_be_visible(timeout=5000)
        # Search is a real interaction over the generated HTTP index.
        page.locator("[data-map-search]").click()
        finder = page.locator("[data-map-finder]")
        finder.locator("input[name=q]").fill(activity_id)
        expect(finder.locator("[data-result]").first).to_be_visible(timeout=5000)
        finder.locator("[data-search-close]").click()
        page.get_by_role("button", name="Voltar ao índice").click()
        page.locator(".playbook-context-links").get_by_text("Documentação do processo", exact=True).click()
        page.wait_for_url("**/indice.html")
        page.locator(".studio-map-return").click()
        page.wait_for_url("**/index.html")

        # Search tickets both in their own category and in the encompassing
        # flow catalog, including the independent classic search page.
        binding_path = Path("process-content/flow-management") / f"{current}.json"
        if binding_path.is_file():
            from urllib.parse import urlencode
            binding = json.loads(binding_path.read_text(encoding="utf-8"))
            catalog = json.loads((binding_path.parent / "catalogs" / (binding["catalogId"] + ".json")).read_text(encoding="utf-8"))
            ticket = next((e for e in catalog["entities"] if e.get("itemType") == "ticket"), None)
            if ticket:
                href_suffix = f"gestao-fluxo/{ticket['id']}.html"
                for category in ("Ticket", catalog["title"]):
                    params = urlencode({"q": ticket["title"], "tipo": category})
                    page.goto(index.replace("index.html", "busca.html") + "?" + params)
                    expect(page.locator(f'#search-results a[href$="{href_suffix}"]').first).to_be_visible()
                page.goto(index + "?skipTour=1")
                page.locator("[data-map-search]").click()
                finder = page.locator("[data-map-finder]")
                finder.locator("input[name=q]").fill(ticket["title"])
                for category in ("Ticket", catalog["title"]):
                    finder.locator(".map-search-filters").get_by_role("button", name=category, exact=True).click()
                    expect(finder.locator(f'[data-result$="{href_suffix}"]').first).to_be_visible()
                finder.locator("[data-search-close]").click()

        picker = page.locator(".playbook-panel-header .release-picker")
        picker.locator("summary").click()
        alternate = picker.locator("a[data-release-switch]:not([aria-current])").first
        historical = alternate.evaluate("a => a.href")
        alternate.click()
        page.wait_for_url(historical)
        picker.locator("summary").click()
        picker.locator(f'a[href$="/{current}/index.html"]').click()
        page.wait_for_url(index)
        page.locator("#theme").click()
        page.locator(".sg-theme-dialog").get_by_text("Escuro", exact=True).click()
        expect(page.locator("html")).to_have_attribute("data-sg-theme", "dark", timeout=5000)
        page.locator(".sg-theme-dialog button").click()

        page.get_by_role("link", name="Jornadas", exact=True).click()
        page.wait_for_url("**/journeys/*.html*")
        expect(page.locator("#stage")).to_be_visible(timeout=5000)
        expect(page.locator("html")).to_have_attribute("data-sg-theme", "dark", timeout=5000)
        dismiss_journey_tour(page)
        # User playback, not a forced internal seek.
        previous = page.evaluate("SGSceneQA.time")
        page.locator("#play").click()
        page.wait_for_function("previous => SGSceneQA.time > previous", arg=previous, timeout=5000)
        page.locator("#journeySwitch").click()
        selector = page.locator("#journeySelector")
        expect(selector).to_be_visible(timeout=5000)
        others = selector.locator(".journey-card:not([aria-current])")
        if others.count():
            other = others.first
            other_id = other.get_attribute("data-journey-id")
            assert other_id, "Seletor sem ID de jornada alternativa"
            other.click()
            page.wait_for_url(f"**/journeys/{other_id}.html*")
            expect(page.locator("#stage")).to_be_visible(timeout=5000)
            dismiss_journey_tour(page)
        else:
            expect(selector.locator(".journey-card")).to_have_count(1)
            expect(selector.locator(".journey-card[aria-current]")).to_have_count(1)
            selector.get_by_role("button", name="Fechar seletor").click()
            expect(selector).to_be_hidden()
        page.get_by_role("link", name="Processos", exact=True).click()
        page.wait_for_url("**/processes/**/index.html*")
        expect(page.locator(".playbook-panel-header .release-nav")).to_be_visible(timeout=5000)
        assert not errors, errors
        print("Smoke funcional: atividade, papel, artefato, busca, documentação, versão, tema, replay e módulos OK",
              flush=True)
    finally:
        context.close()
        server.shutdown()
        server.server_close()


def verify(site, engine, functional=False):
    journeys = sorted((site / "journeys").glob("*.html"))
    releases = sorted((site / "processes").glob("*/*/historico.html"))
    assert journeys and releases
    with sync_playwright() as pw:
        executable = os.getenv("SMOKE_CHROMIUM_PATH") if engine == "chromium" else None
        browser = getattr(pw, engine).launch(**({"executable_path": executable} if executable else {}))
        try:
            # Cover both layouts and colors in the gate; retain the full
            # Cartesian matrix in the complementary smoke jobs.
            pairs = (("light", 1440), ("dark", 390)) if functional else (
                ("light", 390), ("light", 1440), ("dark", 390), ("dark", 1440))
            for theme, width in pairs:
                context = browser.new_context(viewport={"width": width, "height": 900},
                                              color_scheme=theme, reduced_motion="reduce")
                page = context.new_page()
                page.set_default_timeout(5000)
                page.set_default_navigation_timeout(15000)
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                for path in journeys + [p.with_name("index.html") for p in releases]:
                    page.goto(path.resolve().as_uri() + "?skipTour=1")
                    is_journey = path in journeys
                    page.locator("#journey" if is_journey else ".playbook-panel-header .release-nav").first.wait_for(state="visible")
                    assert page.locator("html").get_attribute("data-sg-theme") == theme, (path, theme)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (path, width)
                    assert not errors, (path, errors)
                context.close()
                print(engine, theme, width, len(journeys), len(releases), flush=True)
            if functional:
                functional_smoke(browser, site)
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("engine", choices=("chromium", "webkit"))
    parser.add_argument("--functional", action="store_true")
    args = parser.parse_args()
    verify(args.site.resolve(), args.engine, args.functional)
