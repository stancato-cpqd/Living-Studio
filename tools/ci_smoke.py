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


def functional_smoke(browser, site, full=True):
    registry = json.loads(Path("process-content/releases.json").read_text(encoding="utf-8"))
    family = f"processes/{registry['processId'].lower()}"
    current = registry["currentVersion"]
    # HTTP (not file://): search, navigation, storage and institutional entry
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
        page.goto(base + "/?skipTour=1")
        expect(page.locator("#journeyEntry")).to_be_visible()
        expect(page.locator("[data-entry-process]")).to_have_count(1)
        expect(page.locator("#entry-resume")).to_be_hidden()
        # Create is intentionally absent from the portal; exercise its direct URL.
        expect(page.locator('a[href="create/"]')).to_have_count(0)
        page.goto(base + "/create/")
        page.wait_for_url(base + "/create/")
        process_menu = page.locator(".editor-header .command-menu").first.locator("summary")
        process_menu.click()
        expect(page.get_by_role("button", name="Carregar processo oficial")).to_be_enabled(timeout=20000)
        expect(page.locator(".context .tag")).to_contain_text(current)
        with page.expect_popup() as popup:
            page.get_by_role("link", name="Explorar versão publicada").click()
        explore = popup.value
        explore.wait_for_url(index)
        expect(explore.locator(".playbook-home")).to_be_visible()
        explore.close()
        page.go_back()
        expect(page.locator("#journeyEntry")).to_be_visible()
        search = page.locator("#entry-search")
        search.fill("Desenvolver Software")
        expect(page.locator("#entry-results-list .entry-result").first).to_be_visible()
        has_journeys = bool(list((site / "journeys").glob("*.html")))
        if not has_journeys:
            expect(page.locator("#entry-catalog [data-entry-journey]")).to_have_count(0)
        search.fill("zz-impossivel-182")
        expect(page.locator("#entry-status")).to_have_text("Nenhum processo ou jornada encontrado.")
        search.press("Escape")
        expect(page.locator("#entry-catalog")).to_be_visible()
        page.locator("[data-entry-map]").click()
        page.wait_for_url(index)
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
        page.get_by_role("link", name="Início do Living Studio").click()
        expect(page.locator("#journeyEntry")).to_be_visible()
        page.locator("[data-entry-map]").click()
        page.wait_for_url(index)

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
        if sum(r["publicationStatus"] == "published" for r in registry["versions"]) > 1:
            picker.locator("summary").click()
            alternate = picker.locator("a[data-release-switch]:not([aria-current])").first
            historical = alternate.evaluate("a => a.href")
            alternate.click()
            page.wait_for_url(historical)
            picker.locator("summary").click()
            picker.locator(f'a[href$="/{current}/index.html"]').click()
            page.wait_for_url(index)
        theme = "light"
        if full:
            page.locator("#theme").click()
            page.locator(".sg-theme-dialog").get_by_text("Escuro", exact=True).click()
            theme = "dark"
            expect(page.locator("html")).to_have_attribute("data-sg-theme", theme, timeout=5000)
            page.locator(".sg-theme-dialog button").click()

        page.get_by_role("link", name="Jornadas", exact=True).click()
        expect(page.locator("#journeyEntry")).to_be_visible()
        expect(page.locator("html")).to_have_attribute("data-sg-theme", theme)
        if has_journeys:
            page.locator("#entry-catalog [data-entry-journey]").first.click()
            page.wait_for_url("**/journeys/*.html*")
            expect(page.locator("#stage")).to_be_visible(timeout=5000)
            expect(page.locator("html")).to_have_attribute("data-sg-theme", theme, timeout=5000)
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
            page.get_by_role("link", name="Início do Living Studio").click()
            expect(page.locator("#entry-resume-link")).to_be_visible()
            page.locator("#entry-resume-link").click()
            page.wait_for_url("**/journeys/*.html*")
            dismiss_journey_tour(page)
            page.get_by_role("link", name="Processos", exact=True).click()
            page.wait_for_url("**/processes/**/index.html*")
            expect(page.locator(".playbook-panel-header .release-nav")).to_be_visible(timeout=5000)
        else:
            expect(page.get_by_text("Nenhuma jornada publicada.")).to_be_visible()
            expect(page.locator("#entry-resume")).to_be_hidden()
        assert not errors, errors
        print("Smoke funcional: atividade, papel, artefato, busca, documentação, versão, tema, replay e módulos OK",
              flush=True)
    finally:
        context.close()
        server.shutdown()
        server.server_close()


def mobile_entry_smoke(browser, site):
    """A narrow touch viewport, under a prefix, including storage and no-JS fallback."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site.parent)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/{site.name}"
    try:
        context = browser.new_context(viewport={"width": 320, "height": 844}, has_touch=True, color_scheme="dark")
        page = context.new_page()
        page.set_default_timeout(5000)
        page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1', 'seen');")
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(base + "/?skipTour=1")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        expect(page.locator("#entry-resume")).to_be_hidden()
        has_journeys = bool(list((site / "journeys").glob("*.html")))
        if has_journeys and (site / "journeys/reserva-salas-flsa.html").is_file():
            page.locator("#entry-search").fill("confirmando salas por mensagens")
            expect(page.locator("#entry-results-list .entry-result")).to_have_count(1)
            page.locator("#entry-search").press("Enter")
            expect(page.locator("#entry-results-list .entry-result")).to_be_focused()
            page.locator("#entry-results-list .entry-result").press("Enter")
            page.wait_for_url("**/journeys/*.html?skipTour=1")
            dismiss_journey_tour(page)
            page.get_by_role("link", name="Início do Living Studio").click()
            expect(page.locator("#entry-resume-link")).to_be_visible()
        else:
            page.locator("#entry-search").fill("Desenvolver Software")
            expect(page.locator("#entry-results-list .entry-result").first).to_be_visible()
            page.locator("#entry-search").press("Escape")
        page.evaluate("localStorage.setItem('living-studio.last-journey', 'archived-id')")
        page.reload()
        expect(page.locator("#entry-resume")).to_be_hidden()
        page.locator("[data-entry-map]").click()
        expect(page.locator(".playbook-home")).to_be_visible()
        # The help button mounts asynchronously. Verify the *complete* header
        # at the narrowest supported viewport, not just its initial layout.
        expect(page.locator("[data-process-tour]")).to_be_visible()
        for control in (".studio-home-link", "[data-map-search]", "[data-process-tour]", "#theme"):
            expect(page.locator(control)).to_be_visible()
            assert page.locator(control).evaluate("el => {const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1}")
        assert page.locator(".studio-global-bar").evaluate("el => el.scrollWidth <= el.clientWidth")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.get_by_role("link", name="Início do Living Studio").click()
        expect(page.locator("#entry-catalog")).to_be_visible()
        assert not errors, errors
        context.close()
        context = browser.new_context(java_script_enabled=False)
        page = context.new_page()
        page.goto(base + "/")
        expect(page.locator("[data-entry-map]")).to_be_visible()
        expect(page.locator('a[href="create/"]')).to_have_count(0)
        if has_journeys:
            expect(page.locator("#entry-catalog [data-entry-journey]").first).to_be_visible()
        else:
            expect(page.locator("#entry-catalog [data-entry-journey]")).to_have_count(0)
            expect(page.get_by_text("Nenhuma jornada publicada.")).to_be_visible()
        context.close()
        print("Entrada mobile: busca, teclado, retorno, retomada, ID arquivado e links sem JS OK", flush=True)
    finally:
        server.shutdown()
        server.server_close()


def verify(site, engine, functional=False, desktop_only=False):
    journeys = sorted((site / "journeys").glob("*.html"))
    releases = sorted((site / "processes").glob("*/*/historico.html"))
    assert releases
    with sync_playwright() as pw:
        executable = os.getenv("SMOKE_CHROMIUM_PATH") if engine == "chromium" else None
        browser = getattr(pw, engine).launch(**({"executable_path": executable} if executable else {}))
        try:
            # Cover both layouts and colors in the gate; retain the full
            # Cartesian matrix in the complementary smoke jobs.
            pairs = (("light", 1440),) if desktop_only else (
                (("light", 1440), ("dark", 390)) if functional else
                (("light", 390), ("light", 1440), ("dark", 390), ("dark", 1440)))
            for theme, width in pairs:
                context = browser.new_context(viewport={"width": width, "height": 900},
                                              color_scheme=theme, reduced_motion="reduce")
                page = context.new_page()
                page.set_default_timeout(5000)
                page.set_default_navigation_timeout(15000)
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.goto((site / "index.html").resolve().as_uri())
                expect(page.locator("#journeyEntry")).to_be_visible()
                expect(page.locator("#entry-search")).to_be_visible()
                expect(page.locator("html")).to_have_attribute("data-sg-theme", theme)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                assert not errors, errors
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
                functional_smoke(browser, site, full=not desktop_only)
                if not desktop_only:
                    mobile_entry_smoke(browser, site)
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("engine", choices=("chromium", "webkit"))
    parser.add_argument("--functional", action="store_true")
    parser.add_argument("--desktop-only", action="store_true")
    args = parser.parse_args()
    verify(args.site.resolve(), args.engine, args.functional, args.desktop_only)

