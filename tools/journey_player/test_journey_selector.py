"""Test the integrated catalog, direct URLs and accessible journey switching."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import sys
import threading
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
default = "antifraude-ownership-demo"
other = "planejamento-pessoas-importado"


def verify(page, width, height, theme):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base + "/?skipTour=1")
    assert page.locator("#journeyEntry").is_visible()
    assert not page.locator("#entry-resume").is_visible()
    page.locator(f"#entry-catalog [data-entry-journey='{default}']").click()
    page.wait_for_url(f"**/journeys/{default}.html?skipTour=1")
    # Opening the selector interrupts playback; closing it does not reset the scene.
    page.locator("#play").click()
    page.locator("#journeySwitch").click()
    assert not page.evaluate("SGSceneQA.playing")
    selector = page.locator("#journeySelector")
    search = page.locator("#journeySearch")
    cards = selector.locator(".journey-card")
    assert selector.is_visible()
    assert page.locator("#journeySwitch").get_attribute("aria-expanded") == "true"
    assert page.locator("#journeySwitch").evaluate("(el) => el.getBoundingClientRect().right <= innerWidth")
    assert selector.evaluate("(el) => { const r=el.getBoundingClientRect(); return r.left>=0 && r.right<=innerWidth+1 && r.top>=0 && r.bottom<=innerHeight+1; }")
    assert page.locator("html").get_attribute("data-sg-theme") == theme
    assert cards.count() == len(list((root / "journeys").glob("*.html")))
    assert cards.locator("img").first.evaluate("(el) => el.decode().then(()=>el.naturalWidth>0)")
    active = selector.locator("[aria-current='page']")
    assert active.count() == 1 and active.get_attribute("data-journey-id") == default
    if selector.locator("[data-journey-id='piloto-visual-arquitetura']").count():
        assert selector.locator("[data-journey-id='piloto-visual-arquitetura'] .journey-experimental").inner_text() == "Experimental"
    search.fill("falsos positivos")
    assert selector.locator(".journey-card:visible").count() == 1 and active.is_visible()
    search.fill("alocacao")
    assert selector.locator(".journey-card:visible").count() == 1
    assert selector.locator(f"[data-journey-id='{other}']").is_visible()
    search.fill("nenhuma-jornada-xyz")
    assert selector.locator(".journey-card:visible").count() == 0
    assert selector.locator("#journeySearchEmpty").is_visible()
    page.keyboard.press("Escape")
    selector.wait_for(state="hidden")
    page.wait_for_function("document.activeElement === document.getElementById('journeySwitch')")
    time = page.evaluate("SGSceneQA.time")
    page.locator("#journeySwitch").click()
    assert search.input_value() == ""
    active.click()
    selector.wait_for(state="hidden")
    assert page.evaluate("SGSceneQA.time") == time

    page.locator("#journeySwitch").click()
    search.fill("planejamento de pessoas")
    search.press("Enter")
    page.wait_for_url(f"**/journeys/{other}.html")
    assert page.locator("#scenarioTitle").is_visible()
    assert page.locator("#scenarioTitle").inner_text() == "Planejamento de Pessoas"
    page.wait_for_function("localStorage.getItem('living-studio.last-journey') === 'planejamento-pessoas-importado'")
    page.goto(base + "/index.html?skipTour=1#test-fragment")
    assert page.locator("#journeyEntry").is_visible()
    assert page.locator("#entry-resume-link strong").inner_text() == "Planejamento de Pessoas"
    page.locator("#entry-resume-link").click()
    page.wait_for_url(f"**/journeys/{other}.html?skipTour=1#test-fragment")
    page.goto(base + f"/journeys/{default}.html?skipTour=1")
    assert page.evaluate("localStorage.getItem('living-studio.last-journey')") == default
    # An archived/missing journey ID must never cause a broken navigation.
    page.evaluate("localStorage.setItem('living-studio.last-journey', 'not-published')")
    page.goto(base + "/?skipTour=1")
    assert page.locator("#journeyEntry").is_visible()
    assert not page.locator("#entry-resume").is_visible()
    search = page.locator("#entry-search")
    search.fill("alocacao")
    assert page.locator("#entry-results-list .entry-result").filter(has_text="Planejamento de Pessoas").is_visible()
    search.fill("zzzz-nao-existe")
    assert page.locator("#entry-status").inner_text() == "Nenhum processo ou jornada encontrado."
    assert not errors, errors
    print(f"Selector: {width}x{height}, {theme}, OK", flush=True)


try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width, height in [(1440, 900), (390, 844), (320, 720)]:
            for theme in ["light", "dark"]:
                page = browser.new_page(viewport={"width": width, "height": height}, color_scheme=theme, has_touch=width<700)
                verify(page, width, height, theme)
                page.close()
        browser.close()
finally:
    server.shutdown()
