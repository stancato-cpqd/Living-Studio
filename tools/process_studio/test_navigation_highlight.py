"""Browser regression for the transient process navigation cue."""
from tools.process_studio.historical_fixture import historical_root
from pathlib import Path
import json
import os
import unittest
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlparse

from tools.process_studio.reader import build_reader

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent
SOURCE = historical_root() / "process-content/0.12/process.json"
HIGHLIGHT = "[data-navigation-highlight]"
MARK = "process:navigation-highlight"


class NavigationHighlightTests(unittest.TestCase):
    def test_classic_index_and_disclosures_all_activities(self):
        """Read every current activity via the persistent, responsive index."""
        content = historical_root() / "process-content"
        version = json.loads((content / "releases.json").read_text())["currentVersion"]
        formal = json.loads((content / version / "process.json").read_text(encoding="utf-8"))
        expected = sum(len(macro["subatividades"]) for macro in formal["catalogo"]["macroatividades"])
        with TemporaryDirectory() as temp, sync_playwright() as playwright:
            entry = build_reader(content / version / "process.json", Path(temp) / "site")
            classic = entry.with_name("indice.html").resolve().as_uri()
            executable = os.getenv("SMOKE_CHROMIUM_PATH")
            browser = playwright.chromium.launch(**({"executable_path": executable} if executable else {}))
            try:
                for theme in ("light", "dark"):
                    for width in (1440, 390):
                        with self.subTest(theme=theme, width=width):
                            mobile = width == 390
                            context = browser.new_context(viewport={"width": width, "height": 844},
                                                          color_scheme=theme, has_touch=mobile,
                                                          is_mobile=mobile, reduced_motion="reduce")
                            page = context.new_page()
                            page.set_default_timeout(5000)
                            errors = []
                            page.on("pageerror", lambda exc: errors.append(str(exc)))
                            page.goto(classic)
                            index = page.locator(".classic-index")
                            links = index.locator("[data-classic-target]").evaluate_all(
                                "links => links.map(a => [a.dataset.classicTarget, a.href])")
                            self.assertEqual(len(links), expected)
                            self.assertEqual(len({anchor for anchor, _ in links}), expected)
                            for anchor, url in links:
                                if mobile:
                                    index.locator("summary").tap()
                                    index.locator(f'[data-classic-target="{anchor}"]').tap()
                                else:
                                    link = index.locator(f'[data-classic-target="{anchor}"]')
                                    link.focus()
                                    link.press("Enter")
                                page.wait_for_url(url)
                                heading = page.locator(f'[id="{anchor}"]')
                                expect(heading).to_be_in_viewport()
                                expect(index.locator(f'[data-classic-target="{anchor}"]')).to_have_attribute(
                                    "aria-current", "location")
                                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
                                self.assertEqual(page.locator("html").get_attribute("data-sg-theme"), theme)
                                if mobile:
                                    expect(index.locator("nav")).to_be_hidden()
                                else:
                                    expect(index).to_be_in_viewport()
                                activity = heading.locator("xpath=ancestor::section[@data-classic-activity]")
                                if activity.count():
                                    details = activity.locator("details.classic-detail").first
                                    if details.count():
                                        summary = details.locator("summary").first
                                        if mobile:
                                            summary.tap()
                                        else:
                                            summary.focus()
                                            summary.press("Enter")
                                        expect(details).to_have_attribute("open", "")
                                        # Direct links into a closed detail must reveal it.
                                        nested = details.locator("[id]").first
                                        if nested.count():
                                            nested_id = nested.get_attribute("id")
                                            summary.click()
                                            expect(details).not_to_have_attribute("open", "")
                                            page.goto(url.split("#")[0] + "#" + nested_id)
                                            expect(nested).to_be_visible()
                                            expect(details).to_have_attribute("open", "")
                                        if details.get_attribute("open") is not None:
                                            summary.click()
                            self.assertFalse(errors, errors)
                            context.close()
            finally:
                browser.close()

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


    def test_pointer_focus_cannot_restore_old_outline_after_glow(self):
        """Exercise mouse and keyboard transitions in both engines."""
        for engine in ("chromium", "webkit"):
            with self.subTest(engine=engine), sync_playwright() as playwright:
                browser = getattr(playwright, engine).launch()
                page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
                page.route("https://test.invalid/**", lambda route: route.fulfill(
                    content_type="text/html", body="""
                    <!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
                    <main data-process-root="./"><div class="playbook-home">
                      <button id="open">Abrir atividade</button>
                      <h2 id="phase" tabindex="-1">Validar Item de Desenvolvimento</h2>
                      <details><summary id="summary">Atividade</summary></details>
                      <input id="search" aria-label="Buscar">
                    </div></main>"""))
                page.goto("https://test.invalid/index.html")
                for css in ("preview.css", "reader.css", "playbook.css"):
                    page.add_style_tag(path=str(ROOT / css))
                # Reproduce the browser's strongest focus behavior even when an
                # engine would not normally match :focus-visible after a tap.
                page.add_style_tag(content=''' 
                    .playbook-home { display: flex; flex-direction: column; gap: 24px; padding: 24px; }
                    [id="phase"]:focus { outline: 2px solid teal; }
                    #open, #search { min-height: 44px; }
                ''')
                page.add_script_tag(path=str(ROOT / "process-reading.js"))
                page.evaluate("""() => document.querySelector('#open').addEventListener('click', () => {
                    const heading = document.querySelector('#phase');
                    heading.focus();
                    heading.dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
                })""")
                for theme in ("light", "dark"):
                    page.evaluate("(theme) => document.documentElement.dataset.sgTheme = theme", theme)
                    page.locator("#open").click()
                    heading = page.locator("#phase")
                    self.assertTrue(heading.evaluate("(node) => document.activeElement === node"))
                    self.assertEqual(heading.get_attribute("data-process-pointer-focus"), "")
                    self.assertEqual(heading.evaluate("(node) => getComputedStyle(node).outlineStyle"), "none")
                    page.locator(HIGHLIGHT).wait_for(state="detached", timeout=4000)
                    self.assertEqual(heading.evaluate("(node) => getComputedStyle(node).outlineStyle"), "none")
                    page.keyboard.press("Tab")
                    self.assertIsNone(heading.get_attribute("data-process-pointer-focus"))
                    page.locator("#open").focus()
                    page.keyboard.press("Enter")
                    self.assertTrue(heading.evaluate("(node) => document.activeElement === node"))
                    self.assertIsNone(heading.get_attribute("data-process-pointer-focus"))
                    self.assertEqual(heading.evaluate("(node) => getComputedStyle(node).outlineStyle"), "solid")
                    page.locator("#search").click()
                    self.assertIsNone(page.locator("#search").get_attribute("data-process-pointer-focus"))
                browser.close()

    def test_contextual_glossary_requires_intentional_interaction(self):
        """A navigation focus must not turn into a glossary consultation, including Safari."""
        with sync_playwright() as playwright:
            for engine in ("chromium", "webkit"):
                with self.subTest(engine=engine):
                    browser = getattr(playwright, engine).launch()
                    page = browser.new_page(viewport={"width": 390, "height": 844},
                                            has_touch=True, is_mobile=True)
                    page.route("https://test.invalid/**", lambda route: route.fulfill(
                        content_type="text/html", body="""
                      <!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
                      <main class="playbook-home">
                        <button id="origin">Abrir papel</button>
                        <div class="map-role-content">
                          <details open><summary tabindex="0" id="heading">Implementar Item de Desenvolvimento</summary>
                            <p id="description">Item de Desenvolvimento</p></details>
                        </div>
                        <details hidden data-map-term id="map-term-item"><summary>Item de Desenvolvimento</summary>
                          <p>Definição contextual.</p></details>
                      </main>"""))
                    page.goto("https://test.invalid/glossary-focus.html")
                    page.add_style_tag(content="""
                      body { padding: 16px; font-size: 16px; }
                      .playbook-home { display: flex; flex-direction: column; gap: 24px; }
                      #origin { align-self: flex-start; min-height: 44px; }
                      #heading { min-height: 44px; }
                      #description { margin-top: 80px; }
                      #description [data-map-definition] { cursor: pointer; }
                      #map-definition-tooltip { position: fixed; inset: auto; margin: 0; max-width: 250px; }
                    """)
                    page.add_script_tag(path=str(ROOT / "playbook-terms.js"))
                    page.evaluate("""() => document.querySelector('#origin').addEventListener('click', () => {
                      const heading = document.querySelector('#heading');
                      heading.focus();
                      heading.dispatchEvent(new Event('process:navigation-highlight', {bubbles: true}));
                    })""")
                    tooltip = page.locator('#map-definition-tooltip')
                    origin = page.locator('#origin')
                    heading = page.locator('#heading')
                    term = page.locator('#description [data-map-definition]')
                    # Headings and summaries must not receive inline glossary annotations.
                    self.assertEqual(heading.locator('[data-map-definition]').count(), 0)
                    # Keyboard activation also establishes focus-visible, but isn't a Tab traversal.
                    origin.focus()
                    origin.press('Enter')
                    self.assertTrue(heading.evaluate('node => node === document.activeElement'))
                    self.assertEqual(tooltip.count(), 0)
                    origin.tap()
                    expect(heading).to_be_focused()
                    self.assertEqual(tooltip.count(), 0)
                    # Direct focus and stationary-pointer boundary events don't open glossary.
                    origin.focus()
                    heading.focus()
                    self.assertEqual(tooltip.count(), 0)
                    # Explicit Tab onto the summary does not open a glossary tooltip.
                    origin.focus()
                    page.keyboard.press('Tab')
                    self.assertTrue(heading.evaluate('node => node === document.activeElement'))
                    self.assertEqual(tooltip.count(), 0)
                    # Tab directly onto the annotated body term opens immediately.
                    page.keyboard.press('Tab')
                    self.assertTrue(term.evaluate('node => node === document.activeElement'))
                    self.assertTrue(tooltip.is_visible())
                    page.keyboard.press('Escape')
                    self.assertEqual(tooltip.count(), 0)
                    # Brief hover (< 450 ms) is cancelled before opening.
                    origin.hover()
                    term.hover()
                    self.assertEqual(tooltip.count(), 0)
                    page.wait_for_timeout(120)
                    origin.hover()
                    page.wait_for_timeout(500)
                    self.assertEqual(tooltip.count(), 0)
                    # Sustained hover (>= 450 ms) opens the tooltip.
                    term.hover()
                    self.assertEqual(tooltip.count(), 0)
                    page.wait_for_timeout(550)
                    self.assertTrue(tooltip.is_visible())
                    page.keyboard.press('Escape')
                    self.assertEqual(tooltip.count(), 0)
                    # Explicit touch opens immediately.
                    term.tap()
                    expect(tooltip).to_be_visible()
                    origin.focus()
                    heading.focus()
                    self.assertEqual(tooltip.count(), 0)
                    browser.close()

    def test_glossary_annotation_excludes_ui_and_keeps_repeated_body_terms(self):
        """Skip headings, summaries, headers, badges, controls, code, and self-references."""
        with sync_playwright() as playwright:
            for engine in ("chromium", "webkit"):
                with self.subTest(engine=engine):
                    browser = getattr(playwright, engine).launch()
                    page = browser.new_page(viewport={"width": 1280, "height": 800})
                    page.route("https://test.invalid/**", lambda route: route.fulfill(
                        content_type="text/html", body="""
                      <!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
                      <main class="playbook-home">
                        <div class="map-role-content">
                          <h2>Controle</h2>
                          <h3>Controle</h3>
                          <h4>Controle</h4>
                          <details open>
                            <summary>Controle</summary>
                            <p id="body">Primeiro Controle e segundo Controle.</p>
                            <table>
                              <thead><tr><th>Controle</th></tr></thead>
                              <tbody><tr><td id="cell">Controle inicial e outro Controle.</td></tr></tbody>
                            </table>
                            <span class="artifact-action">Controle</span>
                            <span class="role-responsibility-badge">Controle</span>
                            <button type="button">Controle</button>
                            <a href="#x">Controle</a>
                            <code>Controle</code>
                          </details>
                        </div>
                        <details hidden data-map-term id="map-term-controle">
                          <summary>Controle</summary>
                          <p>Um Controle verifica o Risco.</p>
                        </details>
                        <details hidden data-map-term id="map-term-risco">
                          <summary>Risco</summary>
                          <p>Exposição relevante.</p>
                        </details>
                      </main>"""))
                    page.goto("https://test.invalid/glossary-rules.html")
                    page.add_script_tag(path=str(ROOT / "playbook-terms.js"))
                    excluded = page.locator(
                        "h2, h3, h4, summary, thead, th, .artifact-action, "
                        ".role-responsibility-badge, button, a, code"
                    ).locator("[data-map-definition]")
                    self.assertEqual(excluded.count(), 0)
                    self.assertEqual(page.locator("#body [data-map-definition]").count(), 2)
                    self.assertEqual(page.locator("#cell [data-map-definition]").count(), 2)
                    self.assertEqual(
                        page.locator("#map-term-controle p [data-map-definition]").all_text_contents(),
                        ["Risco"],
                    )
                    browser.close()

    def test_enabler_mascots_open_shared_drawer_and_respect_motion(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "site"
            entry = build_reader(SOURCE, output)
            url = "https://test.invalid/" + entry.relative_to(output).as_posix()

            def serve(route):
                path = output / unquote(urlparse(route.request.url).path.lstrip("/"))
                route.fulfill(path=str(path)) if path.is_file() else route.fulfill(status=404, body="Not found")

            with sync_playwright() as playwright:
                for engine, width, touch in (("chromium", 1440, False), ("webkit", 390, True)):
                    with self.subTest(engine=engine):
                        browser = getattr(playwright, engine).launch()
                        page = browser.new_page(viewport={"width": width, "height": 844}, has_touch=touch,
                                                is_mobile=touch, reduced_motion="reduce")
                        page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1', 'seen')")
                        page.route("https://test.invalid/**", serve)
                        for theme in ("light", "dark"):
                            page.emulate_media(reduced_motion="no-preference")
                            page.goto(url)
                            page.evaluate("(theme) => { localStorage.setItem('living-studio.appearance', theme); document.documentElement.dataset.sgTheme = theme; }", theme)
                            layer = page.locator("[data-map-mascots]")
                            bee = layer.locator('[data-map-mascot="jatai"]')
                            ai = layer.locator('[data-map-mascot="ai-assisted"]')
                            toggle = page.locator("[data-mascots-toggle]")
                            pause = page.locator("[data-mascots-pause]")
                            # Opening or reloading the map starts with the characters off,
                            # even when the browser permits animation.
                            expect(layer).to_be_hidden()
                            expect(bee).to_be_hidden()
                            expect(ai).to_be_hidden()
                            expect(toggle).to_have_attribute("aria-pressed", "false")
                            expect(pause).to_be_disabled()
                            expect(page.locator(".mascot-visit-jatai, .mascot-visit-ai-assisted")).to_have_count(0)
                            page.emulate_media(reduced_motion="reduce")
                            toggle.click()
                            expect(toggle).to_have_attribute("aria-pressed", "true")
                            expect(bee).to_be_visible()
                            expect(ai).to_be_visible()
                            # A smaller robot image keeps the same accessible 44px+ hit target.
                            bee_image_width = bee.locator("img").bounding_box()["width"]
                            ai_image_width = ai.locator("img").bounding_box()["width"]
                            self.assertAlmostEqual(ai_image_width / bee_image_width, .84, delta=.02)
                            self.assertAlmostEqual(ai.bounding_box()["width"], bee.bounding_box()["width"], delta=1)
                            self.assertGreaterEqual(ai.bounding_box()["width"], 44)
                            expect(pause).to_be_disabled()
                            initial = bee.get_attribute("style")
                            world = page.locator(".map-world")
                            panel = page.locator(".map-panel")
                            original_width = world.evaluate("(node) => node.offsetWidth")
                            page.wait_for_timeout(150)
                            self.assertEqual(initial, bee.get_attribute("style"))
                            toggle.click()
                            expect(layer).to_be_hidden()
                            toggle.click()
                            expect(layer).to_be_visible()
                            bee.focus()
                            page.keyboard.press("Enter")
                            drawer = page.locator("[data-entity-dialog]")
                            expect(drawer).to_be_visible()
                            expect(drawer.locator('[data-enabler-detail="jatai"]')).to_be_visible()
                            self.assertAlmostEqual(
                                drawer.evaluate("node => node.getBoundingClientRect().left + node.getBoundingClientRect().width / 2"),
                                page.evaluate("window.innerWidth / 2"),
                                delta=2,
                            )
                            expect(bee).to_have_attribute("data-mascot-selected", "")
                            expect(panel).to_have_attribute("data-mascot-focus", "jatai")
                            self.assertGreater(world.evaluate("(node) => node.offsetWidth"), original_width)
                            expect(bee.locator("img")).to_have_attribute("src", bee.get_attribute("data-mascot-attention"))
                            expect(page.locator(".map-station.mascot-related")).to_have_count(7)
                            drawer.locator("[data-entity-close]").click()
                            expect(drawer).not_to_be_visible()
                            expect(page.locator(".map-station.mascot-related")).to_have_count(0)
                            expect(panel).not_to_have_attribute("data-mascot-focus", "jatai")
                            self.assertEqual(world.evaluate("(node) => node.offsetWidth"), original_width)
                            ai.focus()
                            page.keyboard.press("Enter")
                            expect(drawer.locator('[data-enabler-detail="ai-assisted"]')).to_be_visible()
                            expect(ai).to_have_attribute("data-mascot-selected", "")
                            self.assertAlmostEqual(ai.locator("img").bounding_box()["width"] /
                                                   ai.bounding_box()["width"], .84, delta=.02)
                            page.keyboard.press("Escape")
                            expect(drawer).not_to_be_visible()
                            expect(panel).not_to_have_attribute("data-mascot-focus", "ai-assisted")
                            toggle.click()
                            expect(layer).to_be_hidden()
                            page.locator('.playbook-support-links .playbook-enablers').click()
                            gallery = page.locator('[data-map-library="playbook-enablers"]')
                            expect(gallery).to_be_visible()
                            expect(layer).to_be_visible()
                            expect(panel).to_have_attribute("data-mascot-focus", "group")
                            # Selecting one entry reuses the same character camera and drawer.
                            gallery.locator('a[data-enabler-link="jatai"]').first.click()
                            expect(drawer.locator('[data-enabler-detail="jatai"]')).to_be_visible()
                            expect(panel).to_have_attribute("data-mascot-focus", "jatai")
                            drawer.locator("[data-entity-close]").click()
                            expect(gallery).to_be_visible()
                            expect(panel).to_have_attribute("data-mascot-focus", "group")
                            gallery.locator("[data-library-close]").click()
                            expect(gallery).not_to_be_visible()
                            expect(panel).not_to_have_attribute("data-mascot-focus", "group")
                            self.assertEqual(world.evaluate("(node) => node.offsetWidth"), original_width)
                            page.emulate_media(reduced_motion="no-preference")
                            toggle.focus()
                            expect(pause).to_be_enabled()
                            old = bee.get_attribute("style")
                            page.wait_for_function("(old) => document.querySelector('[data-map-mascot=jatai]').getAttribute('style') !== old", arg=old, timeout=10000)
                            pause.click()
                            frozen = bee.get_attribute("style")
                            page.wait_for_timeout(200)
                            self.assertEqual(frozen, bee.get_attribute("style"))
                            toggle.click()
                            expect(layer).to_be_hidden()
                            expect(toggle).to_have_attribute("aria-pressed", "false")
                            expect(pause).to_be_disabled()
                            expect(page.locator(".mascot-visit-jatai, .mascot-visit-ai-assisted")).to_have_count(0)
                            page.emulate_media(reduced_motion="reduce")
                        browser.close()

    def test_real_playbook_navigation_from_role_to_validation_and_shortcuts(self):
        """Reproduce the reported mobile screenshot using the published source."""
        with TemporaryDirectory() as directory:
            output = Path(directory) / "site"
            entry = build_reader(SOURCE, output)
            url = "https://test.invalid/" + entry.relative_to(output).as_posix()

            def serve(route):
                path = output / unquote(urlparse(route.request.url).path.lstrip("/"))
                if path.is_file():
                    route.fulfill(path=str(path))
                else:
                    route.fulfill(status=404, body="Not found")

            for engine in ("chromium", "webkit"):
                with self.subTest(engine=engine), sync_playwright() as playwright:
                    browser = getattr(playwright, engine).launch()
                    page = browser.new_page(viewport={"width": 390, "height": 844},
                                            has_touch=True, is_mobile=True, reduced_motion="reduce")
                    page.add_init_script("try { localStorage.setItem('living-studio.onboarding.process.v1', 'seen'); } catch {}")
                    page.route("https://test.invalid/**", serve)
                    for theme in ("light", "dark"):
                        page.goto(url)
                        page.evaluate("(theme) => { localStorage.setItem('living-studio.appearance', theme); document.documentElement.dataset.sgTheme = theme; }", theme)
                        cards = page.locator(".playbook-perspectives .playbook-card")
                        self.assertEqual(cards.count(), 2)
                        enabler_link = page.locator(".playbook-support-links .playbook-enablers")
                        self.assertEqual(enabler_link.count(), 1)
                        cards.first.scroll_into_view_if_needed()
                        page.wait_for_function("""() => {
                            const images = [...document.querySelectorAll('.playbook-perspectives img')];
                            return images.length === 2 && images.every(img => img.complete && img.naturalWidth > 0);
                        }""")
                        first, second = cards.nth(0).bounding_box(), cards.nth(1).bounding_box()
                        self.assertAlmostEqual(first["width"], second["width"], delta=1)
                        self.assertAlmostEqual(first["height"], second["height"], delta=1)
                        self.assertAlmostEqual(first["y"], second["y"], delta=1)
                        cards.nth(1).tap()
                        artifacts = page.locator('[data-map-library="playbook-artifacts"]')
                        expect(artifacts).to_be_visible()
                        self.assertAlmostEqual(artifacts.bounding_box()["width"], 362, delta=2)
                        entity_dialog = page.locator('[data-entity-dialog]')
                        artifact = artifacts.locator('a[href*="artefatos/"]').first
                        artifact.tap()
                        expect(entity_dialog.locator('[data-entity-title]')).to_be_visible()
                        expect(artifacts).not_to_be_visible()
                        entity_dialog.locator('[data-entity-close]').tap()
                        expect(artifacts).to_be_visible()
                        artifacts.locator('[data-library-close]').tap()
                        expect(artifacts).not_to_be_visible()
                        # Enabler gallery and reverse activity link, including filtered map.
                        enabler_link.tap()
                        enablers = page.locator('[data-map-library="playbook-enablers"]')
                        expect(enablers).to_be_visible()
                        # Gallery and both profiles must have breathing room from the dialog border.
                        def assert_insets(content):
                            geometry = content.evaluate("""el => {
                                const dialog = el.closest('dialog').getBoundingClientRect();
                                const section = el.getBoundingClientRect();
                                const body = el.closest('.map-library-body, .entity-body');
                                const css = getComputedStyle(body);
                                return {left: section.left - dialog.left, right: dialog.right - section.right,
                                        top: parseFloat(css.paddingTop), bottom: parseFloat(css.paddingBottom),
                                        overflow: body.scrollWidth > body.clientWidth + 1};
                            }""")
                            self.assertGreaterEqual(geometry["left"], 22, geometry)
                            self.assertGreaterEqual(geometry["right"], 22, geometry)
                            self.assertGreaterEqual(geometry["top"], 18, geometry)
                            self.assertGreaterEqual(geometry["bottom"], 24, geometry)
                            self.assertFalse(geometry["overflow"], geometry)
                        assert_insets(enablers.locator('[data-enabler-gallery]'))
                        enablers.locator('[data-enabler-gallery] [data-enabler-link="ai-assisted"]').tap()
                        ai_detail = entity_dialog.locator('[data-enabler-detail="ai-assisted"]')
                        expect(ai_detail).to_be_visible()
                        assert_insets(ai_detail)
                        entity_dialog.locator('[data-entity-close]').tap()
                        expect(enablers).to_be_visible()
                        enablers.locator('[data-enabler-gallery] [data-enabler-link="jatai"]').tap()
                        detail = entity_dialog.locator('[data-enabler-detail="jatai"]')
                        expect(detail).to_be_visible()
                        assert_insets(detail)
                        self.assertEqual(detail.locator('[data-map-activity]').count(), 28)
                        detail.locator('[data-enabler-highlight]').tap()
                        expect(enablers).not_to_be_visible()
                        expect(page.locator('.map-station.enabler-related')).to_have_count(7)
                        expect(page.locator('.enabler-activity-unrelated')).to_have_count(4)
                        page.locator('[data-enabler-clear]').tap()
                        expect(page.locator('.map-station.enabler-related')).to_have_count(0)
                        enabler_link.tap()
                        enablers.locator('[data-enabler-gallery] [data-enabler-link="jatai"]').tap()
                        detail.locator('[data-map-activity="D.2"]').tap()
                        task = page.locator('[data-station-detail="D"] [data-search-activity="D.2"]')
                        task.wait_for()
                        self.assertTrue(task.locator('details').first.evaluate("node => node.open"))
                        if task.locator(".phase-focused-results").count():
                            expect(task.locator(".enabler-context-details")).to_have_count(0)
                            badge = task.locator('.enabler-badge[data-enabler-link="jatai"]')
                            badge.tap()
                            expect(page.locator("#responsibility-tooltip")).to_be_visible()
                            badge.tap()
                        else:
                            habilitadores = task.locator(".enabler-group details")
                            self.assertFalse(habilitadores.evaluate("node => node.open"))
                            habilitadores.locator("summary").tap()
                            expect(habilitadores).to_have_js_property("open", True)
                            habilitadores.locator('[data-enabler-link="jatai"]').tap()
                        expect(detail).to_be_visible()
                        entity_dialog.locator('[data-entity-close]').tap()
                        expect(entity_dialog).not_to_be_visible()
                        page.get_by_role("button", name="Voltar ao índice").tap()
                        references = page.locator(".playbook-context-links a")
                        expect(references).to_have_count(2)
                        expect(references.first).to_be_visible()
                        references.filter(has_text="Glossário").tap()
                        glossary = page.locator('[data-map-library="playbook-book"]')
                        expect(glossary).to_be_visible()
                        glossary.locator("[data-library-close]").tap()
                        expect(glossary).not_to_be_visible()
                        self.assertEqual(page.locator(".playbook-flow").count(), 0)
                        references.filter(has_text="Documentação do processo").tap()
                        page.wait_for_url("**/indice.html")
                        self.assertEqual(page.locator("html").get_attribute("data-sg-theme"), theme)
                        self.assertTrue(page.locator(".studio-global-bar").is_visible())
                        self.assertTrue(page.get_by_role("heading", name="Documentação do processo").is_visible())
                        page.get_by_role("link", name="Consultar fluxo operacional completo").first.tap()
                        page.wait_for_url("**/visao-geral.html")
                        self.assertIn("Regras e relações do processo", page.locator("body").text_content())
                        self.assertIn("BPMN de macroatividades", page.locator("body").text_content())
                        page.go_back()
                        page.wait_for_url("**/indice.html")
                        self.assertFalse(page.locator(".playbook-home").count())
                        page.get_by_role("link", name="Voltar ao mapa", exact=True).first.tap()
                        page.wait_for_url("**/index.html")
                        self.assertEqual(page.locator("html").get_attribute("data-sg-theme"), theme)
                        role_dialog = page.locator('[data-map-library="playbook-team"]')
                        phase_link = '[data-map-jump="V"]:not([data-map-activity])'
                        role = page.evaluate("""selector => {
                            for (const template of document.querySelectorAll('template[data-entity-route]')) {
                                const profile = template.content.querySelector('[data-map-role-detail]');
                                if (profile?.querySelector(selector)) return profile.dataset.mapRoleDetail;
                            }
                        }""", phase_link)
                        page.locator('[data-map-library-open="playbook-team"]').tap()
                        role_dialog.locator(f'[data-role-gallery] [data-map-role="{role}"]').tap()
                        entity_dialog.locator(f'[data-map-role-detail="{role}"] {phase_link}').first.tap()
                        heading = page.locator('[data-station-detail="V"] .phase-heading h2')
                        heading.wait_for()
                        self.assertEqual(heading.get_attribute("data-navigation-highlight"), "")
                        self.assertEqual(heading.evaluate("(node) => getComputedStyle(node).outlineStyle"), "none")
                        # The panel now prioritizes reading; retain existing navigation above.
                        phase = page.locator('[data-station-detail="V"]')
                        self.assertEqual(phase.locator('[data-phase-shortcut]').count(), 0)
                        self.assertTrue(phase.locator('.phase-heading').is_visible())
                        page.locator('[data-map-search]').tap()
                        finder = page.locator('[data-map-finder]')
                        finder.get_by_role('button', name='Artefato', exact=True).tap()
                        finder.locator('input[name="q"]').fill('PRD')
                        finder.locator('.map-search-result').first.tap()
                        source = page.locator('[data-find-preview]').get_by_role('link', name='Abrir conteúdo')
                        expect(source).to_be_visible()
                        source.tap()
                        expect(entity_dialog.get_by_role('heading', name='PRD', exact=True)).to_be_visible()
                        page.keyboard.press('Escape')
                        source.wait_for()
                        self.assertTrue(source.evaluate('node => node === document.activeElement'))
                        self.assertTrue(phase.locator('.phase-heading').is_visible())
                    browser.close()

