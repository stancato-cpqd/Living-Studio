"""Verify semantic revision and actual condition controls in both browser engines."""
from copy import deepcopy
from pathlib import Path
import json
import os
import unittest

from tools.process_studio.preview import artifact_actions, artifact_action_badges, artifact_action_details
from tools.process_studio.releases import Registry, load
from tools.process_studio.relevance import validate_relevance
from tools.process_studio.operation_flows import apply_operation_flows
from tools.process_studio.playbook import phase_detail, phase_role_links

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "process-content/releases.json"
ASSETS = ROOT / "tools/process_studio"


class ArtifactConditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry(REGISTRY)
        cls.reader = cls.registry.readers["26.12.15"]

    def test_distinguish_mixed_and_legacy(self):
        artifact = {"nome": "Teste <seguro>", "interacoes": [{"atividade_id": "D.1", "ocorrencias": [
            {"operacoes": ["C", "A"], "condicional": True, "contexto": "Contexto",
             "por_operacao": [
                 {"operacao": "C", "condicional": True, "condicao": "Se inexistente", "fluxo_operacao": "alternativo"},
                 {"operacao": "A", "condicional": False, "condicao": "Quando realizada"},
             ]},
            {"operacoes": ["C"], "por_operacao": [{"operacao": "C", "condicional": False, "condicao": "Outra ocorrência"}]},
            {"operacoes": ["U"]},
        ]}]}
        rows = artifact_action_details(artifact, "D.1")
        self.assertEqual([r["label"] for r in rows], ["Consultado", "Criado", "Atualizado"])
        self.assertEqual([p["conditional"] for p in rows[1]["conditions"]], [True, False])
        self.assertFalse(rows[0]["conditions"][0]["conditional"])
        markup = artifact_action_badges(artifact, "D.1")
        self.assertEqual(markup.count("data-operation-conditions="), 3)
        self.assertEqual(markup.count("artifact-action-alternative"), 1)
        self.assertIn("fluxo alternativo", markup)
        self.assertIn("&lt;seguro&gt;", markup)
        self.assertNotIn("<seguro>", markup)

    def test_result_text_keeps_conditions_without_consultation(self):
        r = self.registry.readers["26.12.16"]
        artifact = r.artifacts["ART-004"]
        import re
        legacy = artifact_action_badges(artifact, "D.1", r.operations)
        focused = artifact_action_badges(artifact, "D.1", r.operations, result_text=True)
        self.assertIn("PRD · Criar", focused)
        self.assertNotIn("action-consulted", focused)
        self.assertEqual(re.findall(r'data-operation-conditions="([^"]+)"', focused),
                         re.findall(r'data-operation-conditions="([^"]+)"', legacy))
        self.assertIn("Quando for necessário iniciar o PRD preliminar", focused)

    def test_reviewed_operation_changes_and_primary_creation(self):
        r = self.reader
        def labels(n, activity):
            return [tone for _, tone in artifact_actions(r.artifacts[f"ART-{n:03d}"], activity, r.operations)]
        for n, activity, tone in [(8,"A.1","consulted"), (8,"A.2","updated"), (14,"A.4","updated"),
                                  (38,"A.5","updated"), (11,"D.2","created"), (16,"P.3","created"),
                                  (33,"P.4","consulted"), (21,"S.1","consulted"), (25,"S.5","consulted")]:
            self.assertIn(tone, labels(n, activity))
        self.assertEqual(labels(2, "D.1"), ["created"])
        self.assertEqual(labels(40, "D.1"), ["consulted", "updated"])
        self.assertEqual(r.activities["V.2"]["aplicabilidade_execucao"], "condicional")
        profile = load(REGISTRY.parent/"relevance/26.12.15.json")
        self.assertEqual(profile["schemaVersion"], 2)
        self.assertEqual(r.relevance, validate_relevance(r, profile))
        # Reject a future profile that hides a created artifact in either scope.
        for context in ("D.1", "D"):
            bad = deepcopy(profile)
            group = bad["contexts"][context]["artifacts"]
            group["primary"].remove("ART-004")
            group["secondary"].append("ART-004")
            with self.assertRaisesRegex(ValueError, "criado deve ser principal"):
                validate_relevance(r, bad)
        for ctx in ("D.1", "D"):
            self.assertIn("ART-011", r.relevance[ctx]["artifacts"]["primary"])
        for n, activity in [(40,"D.1"), (8,"D.1")]:
            for row in artifact_action_details(r.artifacts[f"ART-{n:03d}"], activity):
                self.assertTrue(all(c["conditional"] for c in row["conditions"]))
        for a in r.artifacts.values():
            for i in a["interacoes"]:
                for o in i["ocorrencias"]:
                    self.assertCountEqual(o["operacoes"], [p["operacao"] for p in o["por_operacao"]])

    def test_explicit_flow_profiles_cover_all_versions(self):
        for version, reader in self.registry.readers.items():
            profile = reader.operation_flows
            self.assertTrue(profile["operations"])
            self.assertEqual(apply_operation_flows(reader, profile), profile)
            bad = deepcopy(profile)
            bad["operations"].pop(next(iter(bad["operations"])))
            with self.assertRaisesRegex(ValueError, "sem classificação"):
                apply_operation_flows(reader, bad)
        r = self.reader
        # Conditional normal is not a branch; all four alternate discovery operations are.
        for aid in ("ART-001", "ART-002", "ART-004", "ART-011"):
            details = artifact_action_details(r.artifacts[aid], "D.1")
            self.assertTrue(all(c["flow"] == "normal" for item in details for c in item["conditions"]))
            self.assertNotIn("artifact-action-alternative", artifact_action_badges(r.artifacts[aid], "D.1"))
        for aid in ("ART-008", "ART-040"):
            self.assertEqual(artifact_action_badges(r.artifacts[aid], "D.1").count("artifact-action-alternative"), 2)

    def test_all_views_preserve_conditions(self):
        r = self.reader
        a = r.artifacts["ART-004"]
        html = r.flow_html(r.index, r.activities["D.1"])
        self.assertIn("data-operation-conditions=", html)
        self.assertIn("Quando for necessário iniciar o PRD preliminar", html)
        self.assertIn("artifact-condition-legend", html)
        lifecycle = phase_detail(r,"D",1,7)
        self.assertIn("Quando for necessário iniciar o PRD preliminar", lifecycle)
        files, _ = self.registry.render()
        artifact = files[r.artifact_pages[a["id"]]]
        self.assertIn("artifact-profile-activity", artifact)
        self.assertIn("Quando for necessário iniciar o PRD preliminar", artifact)
        self.assertIn("artifact-conditions.js", artifact)

    def test_new_version_preserves_alternatives_outside_regular_flows(self):
        from collections import Counter
        previous = Counter((key.split("/")[0], key.split("/")[1], code)
                           for key, values in self.reader.operation_flows["operations"].items()
                           for code, flow in values.items() if flow == "alternativo")
        revised = self.registry.readers["26.12.16"]
        expected = previous + Counter({("ART-040", "R.4", "U"): 1})
        self.assertEqual(Counter((row["artefato_id"], row["atividade_id"], row["operacao"])
                                 for row in revised.catalog["excecoes_operacionais"]), expected)
        self.assertNotIn("ART-040", revised.relevance["D.1"]["artifacts"]["secondary"])
        self.assertNotIn("ART-040", revised.relevance["D.1"]["artifacts"]["primary"])
        self.assertIn("Defeito", revised.exception_details(revised.index, "D.1"))
        self.assertNotIn("GF", revised.macro_roles("P"))
        self.assertIn("A.X", revised.role_operations["GF"])
        self.assertNotIn("data-responsibility", self.reader.role_activity_detail(self.reader.index, "AN", "D.1"))

    def test_macro_role_badge_shows_expected_contribution_in_tooltip(self):
        from html import escape
        import re
        revised = self.registry.readers["26.12.16"]
        self.assertNotIn('class="phase-records"', phase_detail(revised, "D", 1, 7))
        for reader in (self.reader,):
            html = phase_detail(reader, "D", 1, 7)
            expected = reader.context_roles["D"]["RS"]
            self.assertIn("Orientações de responsabilidade", html)
            self.assertIn(f'data-role-contribution="{escape(expected, quote=True)}"', html)
            for tag in re.findall(r'<a [^>]*data-role-activity="[^"]*"[^>]*>', html):
                self.assertNotIn("data-role-contribution=", tag)
        if os.getenv("ARTIFACT_SKIP_BROWSER") == "1":
            self.skipTest("explicit local browser unavailable")
        from playwright.sync_api import sync_playwright
        html = phase_detail(self.reader, "D", 1, 7)
        expected = self.reader.context_roles["D"]["RS"]
        with sync_playwright() as pw:
            for engine in ("chromium", "webkit"):
                browser = getattr(pw, engine).launch()
                for theme in ("light", "dark"):
                    for width in (390, 1440):
                        with self.subTest(engine=engine, theme=theme, width=width):
                            page = browser.new_page(viewport={"width": width, "height": 820},
                                                    color_scheme=theme, has_touch=width == 390)
                            errors = []
                            page.on("pageerror", lambda error: errors.append(str(error)))
                            page.set_content('<main style="padding:16px"><button id="before" type="button">Antes</button>'
                                             + html + "</main>")
                            page.evaluate("(theme)=>document.documentElement.dataset.sgTheme=theme", theme)
                            for css in (ROOT / "design-system/tokens.css", ROOT / "design-system/themes.css",
                                        ASSETS / "reader.css", ASSETS / "playbook.css",
                                        ASSETS / "artifact-conditions.css"):
                                page.add_style_tag(path=str(css))
                            page.add_script_tag(path=str(ASSETS / "artifact-conditions.js"))
                            roles_section = page.locator(".phase-records details.phase-section").filter(
                                has=page.locator("summary", has_text="Papéis e responsabilidades")
                            )
                            roles_section.locator(":scope > summary").click()
                            badge = roles_section.locator('[data-role-macro="D"][data-map-role="RS"]:not([data-role-activity])')
                            self.assertEqual(badge.inner_text().strip(), "Responsável pela solução")
                            if width == 1440:
                                badge.hover()
                                tip = page.get_by_role("tooltip")
                                self.assertTrue(tip.is_visible())
                                self.assertEqual(tip.inner_text().strip(), expected)
                                self.assertTrue(tip.evaluate(
                                    "e=>{const r=e.getBoundingClientRect();"
                                    "return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight}"))
                                page.keyboard.press("Escape")
                                self.assertFalse(tip.is_visible())
                                page.mouse.move(4, 4)
                                badge.hover()
                                self.assertTrue(tip.is_visible())
                                page.mouse.move(4, 4)
                                tip.wait_for(state="hidden")
                                badge.focus()
                                self.assertFalse(tip.is_visible())
                                if engine == "chromium":
                                    # Playwright WebKit follows macOS default keyboard nav, skipping plain links on Tab.
                                    page.locator("#before").focus()
                                    for _ in range(40):
                                        page.keyboard.press("Tab")
                                        if badge.evaluate("e => e === document.activeElement"):
                                            break
                                    self.assertTrue(badge.evaluate("e => e === document.activeElement"))
                                    self.assertTrue(tip.is_visible())
                                    self.assertEqual(tip.inner_text().strip(), expected)
                                    page.keyboard.press("Escape")
                                    self.assertFalse(tip.is_visible())
                            self.assertFalse(errors, errors)
                            page.close()
                browser.close()

    def test_subactivity_role_has_context_without_responsibility_badges(self):
        from html import escape
        revised = self.registry.readers["26.12.16"]
        for activity_id in revised.activities:
            roles = [role for role in revised.roles if activity_id in revised.role_operations[role]]
            markup = phase_role_links(revised, roles, activity_id)
            self.assertNotIn("role-responsibility-badge", markup)
            for role in roles:
                details = revised.activity_role_details(activity_id, role)
                self.assertTrue(details, (activity_id, role))
                self.assertTrue(all(row["responsibility"] and row["operation"] for row in details))
                payload = escape(json.dumps(details, ensure_ascii=False), quote=True)
                self.assertIn(f'data-role-responsibility="{payload}"', markup)
        self.assertIn("role-responsibility-badge", revised.role_activity_detail(revised.index, "AN", "D.1"))

    @unittest.skipIf(os.getenv("ARTIFACT_SKIP_BROWSER") == "1", "explicit local browser unavailable")
    def test_subactivity_role_tooltip_hover_keyboard_touch_and_navigation(self):
        from playwright.sync_api import sync_playwright
        reader = self.registry.readers["26.12.16"]
        html = phase_role_links(reader, ["AN"], "D.1")
        with sync_playwright() as pw:
            for engine in ("chromium", "webkit"):
                browser = getattr(pw, engine).launch()
                for theme in ("light", "dark"):
                    for width in (390, 1440):
                        with self.subTest(engine=engine, theme=theme, width=width):
                            page = browser.new_page(viewport={"width": width, "height": 820},
                                                    color_scheme=theme, has_touch=width == 390)
                            page.set_content('<main><button id="before">Antes</button>' + html + '</main>')
                            page.evaluate("(theme)=>document.documentElement.dataset.sgTheme=theme", theme)
                            page.add_style_tag(path=str(ASSETS / "artifact-conditions.css"))
                            page.add_script_tag(path=str(ASSETS / "artifact-conditions.js"))
                            page.evaluate("""() => {
                                window.roleNavigations = 0;
                                document.addEventListener('click', event => {
                                    if (event.target.closest('[data-map-role]')) {
                                        event.preventDefault();
                                        window.roleNavigations++;
                                    }
                                });
                            }""")
                            link = page.locator('[data-map-role="AN"]')
                            if not link.is_visible():
                                page.locator('details.phase-relevance > summary').click()
                            tip = page.get_by_role("tooltip")
                            self.assertEqual(page.locator(".role-responsibility-badge").count(), 0)
                            self.assertEqual(link.inner_text().strip(), reader.roles["AN"]["nome"])
                            if width == 390:
                                link.tap()
                                self.assertEqual(page.evaluate("window.roleNavigations"), 0)
                            else:
                                link.hover()
                            self.assertTrue(tip.is_visible())
                            self.assertIn("Colabora", tip.inner_text())
                            self.assertIn("Ajuda a descrever o problema", tip.inner_text())
                            self.assertEqual(link.get_attribute("aria-describedby"), "responsibility-tooltip")
                            self.assertTrue(tip.evaluate(
                                "e=>{const r=e.getBoundingClientRect();"
                                "return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight}"))
                            if width == 390:
                                link.tap()
                                self.assertEqual(page.evaluate("window.roleNavigations"), 1)
                            else:
                                page.keyboard.press("Escape")
                                self.assertFalse(tip.is_visible())
                                if engine == "chromium":
                                    page.mouse.move(4, 4)
                                    page.locator("#before").focus()
                                    for _ in range(10):
                                        page.keyboard.press("Tab")
                                        if link.evaluate("e=>e===document.activeElement"):
                                            break
                                    self.assertTrue(tip.is_visible())
                                    page.keyboard.press("Escape")
                                    self.assertFalse(tip.is_visible())
                                    page.keyboard.press("Enter")
                                    self.assertEqual(page.evaluate("window.roleNavigations"), 1)
                                else:
                                    link.click()
                                    self.assertEqual(page.evaluate("window.roleNavigations"), 1)
                            self.assertFalse(tip.is_visible())
                            page.close()
                browser.close()

    @unittest.skipIf(os.getenv("ARTIFACT_SKIP_BROWSER") == "1", "explicit local browser unavailable")
    def test_responsibility_badge_details_only_in_tooltip(self):
        from playwright.sync_api import sync_playwright
        reader = self.registry.readers["26.12.16"]
        html = reader.role_activity_detail(reader.index, "AN", "D.1")
        with sync_playwright() as pw:
            for engine in ("chromium", "webkit"):
                browser = getattr(pw, engine).launch()
                for theme in ("light", "dark"):
                    for width in (390, 1440):
                        with self.subTest(engine=engine, theme=theme, width=width):
                            page = browser.new_page(viewport={"width": width, "height": 820},
                                                    color_scheme=theme, has_touch=width == 390)
                            page.set_content("<main>" + html + "</main>")
                            page.evaluate("(theme)=>document.documentElement.dataset.sgTheme=theme", theme)
                            page.add_style_tag(path=str(ASSETS / "artifact-conditions.css"))
                            page.add_script_tag(path=str(ASSETS / "artifact-conditions.js"))
                            badge = page.get_by_role("button", name="Colabora · Iniciativa", exact=True)
                            self.assertEqual(badge.inner_text(), "Colabora")
                            self.assertNotIn("Ajuda a descrever", page.locator("main").inner_text())
                            if width == 390:
                                badge.tap()
                            else:
                                badge.focus()
                                page.keyboard.press("Enter")
                            tip = page.get_by_role("tooltip")
                            self.assertTrue(tip.is_visible())
                            self.assertIn("Ajuda a descrever o problema", tip.inner_text())
                            self.assertNotIn("Criar a Iniciativa", tip.inner_text())
                            self.assertTrue(tip.evaluate(
                                "e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth}"))
                            page.keyboard.press("Escape")
                            self.assertFalse(tip.is_visible())
                            page.close()
                browser.close()

    @unittest.skipIf(os.getenv("ARTIFACT_SKIP_BROWSER") == "1", "explicit local browser unavailable")
    def test_condition_controls_themes_keyboard_and_touch(self):
        from playwright.sync_api import sync_playwright
        r = self.reader
        html = r.flow_html(r.index, r.activities["D.1"])
        with sync_playwright() as pw:
            for engine in ("chromium", "webkit"):
                browser = getattr(pw, engine).launch()
                for theme in ("light", "dark"):
                    for width in (390, 1440):
                        with self.subTest(engine=engine, theme=theme, width=width):
                            page = browser.new_page(viewport={"width":width,"height":820}, color_scheme=theme,
                                                    has_touch=width==390)
                            errors = []
                            page.on("pageerror", lambda error: errors.append(str(error)))
                            page.set_content('<main style="padding:16px">'+html+'</main>')
                            page.evaluate("(theme)=>document.documentElement.dataset.sgTheme=theme", theme)
                            for css in (ROOT/"design-system/tokens.css", ROOT/"design-system/themes.css", ASSETS/"reader.css", ASSETS/"artifact-conditions.css"):
                                page.add_style_tag(path=str(css))
                            page.add_script_tag(path=str(ASSETS/"artifact-conditions.js"))
                            button = page.locator('button[data-operation-title="PRD · Criado"]')
                            self.assertEqual(button.count(),1)
                            self.assertEqual(button.locator("svg").count(),0)
                            self.assertEqual(button.evaluate("e=>getComputedStyle(e).borderStyle"),"solid")
                            alternative = page.locator('button[data-operation-title="Item de Desenvolvimento · Consultado"]')
                            # Secondary artifacts are initially collapsed.
                            other = page.locator("details").filter(has=alternative)
                            if other.count() and not alternative.is_visible(): other.first.evaluate("e=>e.open=true")
                            self.assertTrue(alternative.locator("svg").is_visible())
                            self.assertEqual(alternative.evaluate("e=>getComputedStyle(e).borderStyle"),"dashed")
                            if width==390: button.tap()
                            else:
                                button.focus()
                                page.keyboard.press("Enter")
                            panel = page.locator("dialog.artifact-condition-dialog")
                            self.assertTrue(panel.is_visible())
                            self.assertIn("PRD preliminar",panel.inner_text())
                            self.assertTrue(panel.evaluate("e=>{const r=e.getBoundingClientRect(); return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight}"))
                            if width==390: panel.get_by_role("button",name="Fechar").tap()
                            else: page.keyboard.press("Escape")
                            panel.wait_for(state="hidden")
                            self.assertTrue(button.evaluate("e=>document.activeElement===e"))
                            alternative.click()
                            self.assertTrue(panel.is_visible())
                            self.assertIn("Fluxo alternativo", panel.inner_text())
                            panel.get_by_role("button",name="Fechar").click()
                            panel.wait_for(state="hidden")
                            self.assertFalse(errors,errors)
                            page.close()
                browser.close()
