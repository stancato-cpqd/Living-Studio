"""Integrated tours: independent completion, real navigation and keyboard/theme regression."""
import json
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

KEY = "living-studio.onboarding.process.v1"
site = Path(sys.argv[1]).resolve()
process = site / "processes/cpqd-desenvolver-software/index.html"
if not process.exists():
    print("Onboarding integrado requer build com processo.")
    sys.exit(0)
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(site)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
registry = Path(__file__).resolve().parents[2] / "process-content" / "releases.json"
current = json.loads(registry.read_text(encoding="utf-8"))["currentVersion"]
versioned = process.parent / current / "index.html"
assert versioned.is_file(), f"Versão vigente ausente no build: {current}"
url = base + "/" + versioned.relative_to(site).as_posix()
journey = base + "/journeys/antifraude-ownership-demo.html"


def verify(page, scheme):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    layer = page.locator("#guidedTour")
    layer.wait_for(state="visible")
    assert page.locator("#tourTitle").inner_text() == "Bem-vindo ao Process Studio"
    assert page.locator(".studio-global-bar").evaluate("el => el.inert")
    assert page.locator(".tour-card").evaluate(
        "el => getComputedStyle(el).backgroundColor === getComputedStyle(document.documentElement).getPropertyValue('--sg-surface').trim() || getComputedStyle(el).color === (document.documentElement.dataset.sgTheme === 'dark' ? 'rgb(242, 237, 249)' : 'rgb(48, 45, 72)')"
    )
    assert page.locator("html").get_attribute("data-sg-theme") == scheme
    before = page.url
    history = page.evaluate("history.length")
    titles = []
    while layer.is_visible():
        title = page.locator("#tourTitle").inner_text()
        titles.append(title)
        assert page.locator(".tour-card").evaluate("""el => {
          const r = el.getBoundingClientRect();
          return r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1;
        }"""), title
        if title == "Explore as atividades":
            assert page.locator("[data-station-detail]:not([hidden]) .phase-heading").is_visible()
            page.locator("#tourPrev").click()
            assert page.locator("[data-map-selection]").is_hidden()
            page.locator("#tourNext").click()
            assert page.locator("[data-map-selection]").is_visible()
        page.locator("#tourNext").click()
    assert "Descubra os habilitadores" in titles and "Veja o processo na prática" in titles
    assert page.url == before and page.evaluate("history.length") == history
    assert page.locator("[data-map-selection]").is_hidden()
    assert page.evaluate(f"localStorage.getItem('{KEY}')") == "seen"
    assert not page.locator(".studio-global-bar").evaluate("el => el.inert")
    page.reload()
    layer.wait_for(state="hidden")
    help_button = page.locator("[data-process-tour]")
    assert help_button.count() == 1
    assert page.locator(".studio-global-actions > .studio-help[data-process-tour] + .studio-settings").count() == 1
    assert page.locator(".studio-global-bar").evaluate("el => el.scrollWidth <= el.clientWidth")
    help_button.click()
    assert layer.is_visible()
    page.keyboard.press("Shift+Tab")
    assert page.locator("#tourNext").evaluate("el => el === document.activeElement")
    page.keyboard.press("Tab")
    assert page.locator("#tourClose").evaluate("el => el === document.activeElement")
    page.keyboard.press("Escape")
    assert layer.is_hidden() and help_button.evaluate("el => el === document.activeElement")
    # Explicit station navigation is preserved after demonstration.
    page.locator(".playbook-phases [data-map-select]").first.click()
    selected = page.url
    help_button.click()
    page.locator("#tourNext").click()
    page.locator("#tourSkip").click()
    assert page.url == selected and page.locator("[data-map-selection]").is_visible()
    assert not errors, errors


try:
    with sync_playwright() as pw:
        for engine in (pw.chromium, pw.webkit):
            options = {"executable_path": os.environ["CHROMIUM_PATH"]} if engine.name == "chromium" and "CHROMIUM_PATH" in os.environ else {}
            browser = engine.launch(**options)
            for width, height in ((1440, 900), (390, 844), (320, 720)):
                for scheme in ("light", "dark"):
                    page = browser.new_page(viewport={"width": width, "height": height},
                                            color_scheme=scheme, reduced_motion="reduce",
                                            has_touch=width < 500, is_mobile=width < 500)
                    verify(page, scheme)
                    process_icon = page.locator("[data-process-tour] svg").evaluate("el => el.outerHTML")
                    page.goto(journey + "?skipTour=1")
                    help_button = page.locator("#help")
                    assert help_button.count() == 1
                    assert page.locator(".studio-global-actions > .studio-help + #soundSettings").count() == 1
                    assert page.locator(".rail #help").count() == 0
                    assert page.locator(".studio-global-bar").evaluate("el => el.scrollWidth <= el.clientWidth")
                    assert help_button.locator("svg").evaluate("el => el.outerHTML") == process_icon
                    help_button.click()
                    assert page.locator("#guidedTour").is_visible()
                    page.keyboard.press("Escape")
                    assert page.locator("#guidedTour").is_hidden()
                    assert help_button.evaluate("el => el === document.activeElement")
                    page.close()
            page = browser.new_page()
            page.goto(url + "?skipTour=1")
            page.locator("#guidedTour").wait_for(state="attached")
            assert page.locator("#guidedTour").is_hidden()
            assert page.evaluate(f"localStorage.getItem('{KEY}')") is None
            page.goto(journey)
            # Completing the process tour must not mark the existing journey key.
            if page.locator("#guidedTour").is_hidden():
                page.locator("#help").click()
            assert page.locator("#guidedTour").is_visible()
            page.locator("#tourSkip").click()
            page.goto(url)
            assert page.locator("#guidedTour").is_visible()
            page.locator("#tourSkip").click()
            page.close()
            browser.close()
    print("Onboarding integrado validado em Chromium e WebKit.")
finally:
    server.shutdown()
