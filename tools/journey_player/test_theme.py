"""Smoke test global theme across the unified entry and all players."""
from pathlib import Path
import json
import sys
import threading
from functools import partial
from urllib.parse import urlsplit
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
source = Path(__file__).resolve().parents[2] / "journeys"
scenarios = {}
for path in [*source.glob("*.journey.json"), *source.glob("*/journey.json")]:
    scenario = json.loads(path.read_text(encoding="utf-8"))["scenario"]
    scenarios[scenario["id"]] = scenario


def verify_header(page, scenario):
    help_button = page.locator("#help")
    assert help_button.count() == 1
    assert page.locator(".studio-global-actions > .studio-help + #soundSettings").count() == 1
    assert page.locator(".rail #help").count() == 0
    assert help_button.is_visible()
    assert page.locator(".studio-global-bar").evaluate("(e) => e.scrollWidth <= e.clientWidth")
    heading = page.locator(".top h1")
    assert heading.count() == 1
    assert heading.inner_text() == scenario["title"]
    assert page.title() == "Living Studio · " + scenario["title"]
    assert page.locator(".top .eyebrow, .top .version").count() == 0
    description = (scenario.get("description") or "").strip()
    subtitle = page.locator("#journeyDescription")
    if description:
        assert subtitle.is_visible()
        assert subtitle.inner_text() == description
        assert subtitle.evaluate("(el) => el.getBoundingClientRect().right <= innerWidth")
    else:
        assert subtitle.count() == 0
    assert heading.evaluate("(el) => el.getBoundingClientRect().right <= innerWidth")

try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(color_scheme="light")
        page.add_init_script("try { localStorage.setItem('living-studio.onboarding.process.v1', 'seen'); } catch {}")
        page.goto(base + "/?skipTour=1")
        page.locator("#journeyEntry").wait_for()
        page.click("#theme")
        page.locator(".sg-theme-dialog").get_by_text("Escuro", exact=True).click()
        assert page.locator("html").get_attribute("data-sg-theme") == "dark"
        for path in sorted((root / "journeys").glob("*.html")):
            page.goto(base + "/journeys/" + path.name + "?skipTour=1")
            scenario = scenarios[path.stem]
            verify_header(page, scenario)
            page.set_viewport_size({"width": 390, "height": 844})
            verify_header(page, scenario)
            page.set_viewport_size({"width": 1280, "height": 720})
            assert page.locator("html").get_attribute("data-sg-theme") == "dark"
            # Check actual computed colors, not just the theme flag.
            assert page.locator(".plan-scroll").count() == 1
            assert page.locator(".plan-scroll").evaluate("(e) => getComputedStyle(e).backgroundColor") == "rgb(39, 34, 56)"
            page.evaluate("document.getElementById('soundSettings').click()")
            theme = page.locator(".sg-theme-dialog")
            assert theme.get_by_role("radio", name="Escuro").is_checked()
            theme.get_by_text("Claro", exact=True).click()
            assert page.locator("html").get_attribute("data-sg-theme") == "light"
            page.reload()
            verify_header(page, scenario)
            assert page.locator("html").get_attribute("data-sg-theme") == "light"
            page.evaluate("document.getElementById('soundSettings').click()")
            theme.get_by_text("Escuro", exact=True).click()
        page.goto(base + "/?skipTour=1")
        page.locator("#journeyEntry").wait_for()
        assert page.locator("html").get_attribute("data-sg-theme") == "dark"
        page.click("#theme")
        page.locator(".sg-theme-dialog").get_by_text("Sistema", exact=True).click()
        page.emulate_media(color_scheme="dark")
        page.wait_for_function("document.documentElement.dataset.sgTheme === 'dark'")
        page.emulate_media(color_scheme="light")
        page.wait_for_function("document.documentElement.dataset.sgTheme === 'light'")
        # Integrated publication: both modules use the same global bar and theme.
        process_tab = page.locator("[data-entry-map]")
        if process_tab.count():
            page.locator('.sg-theme-dialog button').click()
            process_tab.click()
            page.wait_for_selector('.playbook-home')
            assert page.locator('.studio-global-nav [aria-current="page"]').inner_text() == "Processos"
            assert page.locator('.playbook-home').evaluate("(e) => getComputedStyle(e).colorScheme") == "light"
            light = page.locator('.map-sidebar').evaluate("(e) => getComputedStyle(e).backgroundImage")
            page.locator('#theme').click()
            page.locator('.sg-theme-dialog').get_by_text("Escuro", exact=True).click()
            assert page.locator('.playbook-home').evaluate("(e) => getComputedStyle(e).colorScheme") == "dark"
            assert light != page.locator('.map-sidebar').evaluate("(e) => getComputedStyle(e).backgroundImage")
            page.locator('.sg-theme-dialog button').click()
            for name in ("Glossário", "Documentação do processo"):
                assert page.locator('.playbook-context-links').get_by_text(name, exact=True).count() == 1
            assert page.locator('.playbook-context-links a').count() == 2
            assert page.locator('.playbook-flow').count() == 0
            # Verify resource availability, not a frozen total: new versioned
            # resources can be added without breaking the global theme smoke.
            resources = page.locator('.playbook-support-links')
            for name in ("Habilitadores", "Guias e técnicas"):
                assert resources.get_by_text(name, exact=True).count() == 1
            version = Path(urlsplit(page.url).path).parent.name
            flow_root = source.parent / "process-content" / "flow-management"
            binding = flow_root / f"{version}.json"
            flow_link = resources.locator("a.playbook-flow-management")
            if binding.is_file():
                catalog_id = json.loads(binding.read_text(encoding="utf-8"))["catalogId"]
                catalog = json.loads((flow_root / "catalogs" / f"{catalog_id}.json").read_text(encoding="utf-8"))
                assert flow_link.count() == 1
                assert flow_link.get_by_text(catalog["title"], exact=True).count() == 1
                map_url = page.url
                flow_link.click()
                flow_dialog = page.locator('[data-map-library="playbook-flow"]')
                flow_dialog.wait_for(state="visible")
                assert page.url == map_url
                assert flow_dialog.locator(".flow-live-level").count() == len([e for e in catalog["entities"] if e["kind"] == "level"])
                flow_dialog.get_by_role("link", name="Abrir documentação clássica").click()
                page.wait_for_url("**/gestao-fluxo/index.html")
                assert page.locator("h1").inner_text() == catalog["title"]
                assert page.locator("html").get_attribute("data-sg-theme") == "dark"
                page.locator('.studio-map-return').click()
                page.wait_for_url(map_url)
                assert page.locator(".playbook-home").count() == 1
            else:
                assert flow_link.count() == 0
            assert page.locator('.map-controls [data-map-action="pause"]').count() == 0
            assert page.locator('.map-controls [data-map-action="zoom-in"]').is_visible()
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.locator('.studio-global-bar').evaluate("(e) => e.scrollWidth <= e.clientWidth")
            # Exercise the new standalone reader in both modes and return to the map.
            page.locator('.playbook-context-links').get_by_text("Documentação do processo", exact=True).click()
            page.wait_for_url("**/indice.html")
            assert page.locator("html").get_attribute("data-sg-theme") == "dark"
            assert page.locator(".playbook-home").count() == 0
            assert page.locator('.studio-global-bar').evaluate("(e) => e.scrollWidth <= e.clientWidth")
            assert page.locator('.studio-map-return').is_visible()
            page.locator("#theme").click()
            page.locator(".sg-theme-dialog").get_by_text("Claro", exact=True).click()
            assert page.locator("html").get_attribute("data-sg-theme") == "light"
            page.locator(".sg-theme-dialog button").click()
            page.locator(".studio-map-return").click()
            page.wait_for_url("**/index.html")
            assert page.locator("html").get_attribute("data-sg-theme") == "light"
            page.locator("#theme").click()
            page.locator(".sg-theme-dialog").get_by_text("Escuro", exact=True).click()
            page.locator(".sg-theme-dialog button").click()
            page.locator('.studio-global-nav').get_by_text("Jornadas", exact=True).click()
            page.locator("#journeyEntry").wait_for()
            journey_links = page.locator("#entry-catalog [data-entry-journey]")
            if scenarios:
                assert journey_links.count() > 0
                journey_links.first.click()
                page.wait_for_url("**/journeys/*.html")
                assert page.locator('.studio-global-nav [aria-current="page"]').inner_text() == "Jornadas"
            else:
                assert journey_links.count() == 0
                assert page.get_by_text("Nenhuma jornada publicada.", exact=True).is_visible()
                assert not page.locator("#entry-resume").is_visible()
                assert page.locator(".studio-global-bar").get_attribute("data-studio") == "Início"
            assert page.locator('html').get_attribute('data-sg-theme') == "dark"
            assert page.locator('.studio-global-bar').evaluate("(e) => e.scrollWidth <= e.clientWidth")
        browser.close()
finally:
    server.shutdown()

