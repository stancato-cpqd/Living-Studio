"""Smoke test global theme across the published catalog and all players."""
from pathlib import Path
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(color_scheme="light")
        page.goto(base)
        page.click("#catalogSettings")
        page.locator("[data-sg-appearance]").select_option("dark")
        assert page.locator("html").get_attribute("data-sg-theme") == "dark"
        for path in sorted((root / "journeys").glob("*.html")):
            page.goto(base + "/journeys/" + path.name)
            assert page.locator("html").get_attribute("data-sg-theme") == "dark"
            # Check actual computed colors, not just the theme flag.
            assert page.locator(".plan-scroll").count() == 1
            assert page.locator(".plan-scroll").evaluate("(e) => getComputedStyle(e).backgroundColor") == "rgb(39, 34, 56)"
            page.evaluate("document.getElementById('soundSettings').click()")
            assert page.locator("#dialogBody [data-sg-appearance]").input_value() == "dark"
            page.locator("#dialogBody [data-sg-appearance]").select_option("light")
            assert page.locator("html").get_attribute("data-sg-theme") == "light"
            page.reload()
            assert page.locator("html").get_attribute("data-sg-theme") == "light"
            page.evaluate("document.getElementById('soundSettings').click()")
            page.locator("#dialogBody [data-sg-appearance]").select_option("dark")
        page.goto(base)
        assert page.locator("html").get_attribute("data-sg-theme") == "dark"
        page.click("#catalogSettings")
        page.locator("[data-sg-appearance]").select_option("system")
        page.emulate_media(color_scheme="dark")
        page.wait_for_function("document.documentElement.dataset.sgTheme === 'dark'")
        page.emulate_media(color_scheme="light")
        page.wait_for_function("document.documentElement.dataset.sgTheme === 'light'")
        browser.close()
finally:
    server.shutdown()
