"""Browser regression for the transient process navigation cue."""
from pathlib import Path
import unittest

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
HIGHLIGHT = "[data-navigation-highlight]"
MARK = "process:navigation-highlight"


class NavigationHighlightTests(unittest.TestCase):
    def test_shared_cue_respects_theme_and_motion_preferences(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.route("https://test.invalid/**", lambda route: route.fulfill(
                content_type="text/html", body="""
                <main data-process-root="./"><div class="playbook-home">
                  <button id="keyboard">Next</button>
                  <article id="artifact">Artefato</article>
                  <div class="map-role-profile">
                    <p id="role" tabindex="-1" data-role-activity-detail>Responsabilidade</p>
                  </div>
                  <details id="term"><summary>Glossário</summary></details>
                </div></main>
                """))
            page.goto("https://test.invalid/index.html")
            for css in ("reader.css", "playbook.css"):
                page.add_style_tag(path=str(ROOT / css))
            page.add_style_tag(content=":root { --radius-sm: 8px; }")
            page.add_script_tag(path=str(ROOT / "process-reading.js"))
            cue = lambda identifier: page.locator(identifier).evaluate(
                "(node, name) => node.dispatchEvent(new Event(name, {bubbles: true}))", MARK)
            shadow = lambda selector: page.locator(selector).evaluate(
                "(node) => getComputedStyle(node).boxShadow")
            for theme in ("dark", "light"):
                page.evaluate("(theme) => document.documentElement.dataset.sgTheme = theme", theme)
                cue("#artifact")
                self.assertEqual(page.locator(HIGHLIGHT).count(), 1)
                self.assertEqual(page.locator("#artifact").evaluate(
                    "(node) => getComputedStyle(node).outlineStyle"), "none")
                # Chromium may serialize color-mix as color(srgb ...) instead of rgba.
                self.assertNotEqual(shadow("#artifact"), "none")
                self.assertEqual(page.locator("#artifact").evaluate(
                    "(node) => getComputedStyle(node).getPropertyValue('--sg-primary').trim()"),
                    "#50ffd6" if theme == "dark" else "#346e65")
                cue("#role")
                self.assertEqual(page.locator(HIGHLIGHT).get_attribute("id"), "role")
                page.wait_for_timeout(100)
                cue("#role")
                self.assertEqual(page.locator(HIGHLIGHT).count(), 1)
                cue("#term")
                self.assertEqual(page.locator(HIGHLIGHT).get_attribute("id"), "term")
            page.emulate_media(reduced_motion="reduce")
            cue("#artifact")
            self.assertEqual(page.locator("#artifact").evaluate(
                "(node) => getComputedStyle(node).animationName"), "none")
            self.assertNotEqual(shadow("#artifact"), "none")
            page.locator(HIGHLIGHT).wait_for(state="detached", timeout=4000)
            self.assertEqual(shadow("#artifact"), "none")
            page.locator("#keyboard").focus()
            page.keyboard.press("Tab")
            page.locator("#role").focus()
            self.assertTrue(page.locator("#role").evaluate(
                "(node) => node.matches(':focus-visible')"))
            self.assertEqual(page.locator("#role").evaluate(
                "(node) => getComputedStyle(node).outlineStyle"), "solid")
            browser.close()

    def test_direct_document_fragment_uses_same_cue(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.route("https://test.invalid/**", lambda route: route.fulfill(
                content_type="text/html", body="""
                <main data-process-root="./"><div class="document">
                  <h2 id="one">Atividade</h2><p id="two">Artefato</p>
                </div></main>"""))
            page.goto("https://test.invalid/section.html#one")
            page.add_script_tag(path=str(ROOT / "process-reading.js"))
            self.assertEqual(page.locator(HIGHLIGHT).get_attribute("id"), "one")
            page.evaluate("location.hash = '#two'")
            page.locator("#two" + HIGHLIGHT).wait_for()
            self.assertEqual(page.locator(HIGHLIGHT).count(), 1)
            browser.close()
