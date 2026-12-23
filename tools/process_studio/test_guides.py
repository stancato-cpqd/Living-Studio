"""Structural + browser regressions for the versioned guide catalog."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile
from io import BytesIO
import json
import re
import unittest
import os

from tools.process_studio.releases import Registry
from tools.process_studio.adapter import read_process
from tools.process_studio.guides import load_guides
from tools.process_studio.playbook import phase_detail
from tools.process_studio.preview import write_preview

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "process-content/releases.json"


class GuidesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry(REGISTRY)
        cls.reader = cls.registry.readers["26.12.14"]
        cls.files, cls.assets = cls.registry.render()

    def test_catalog_and_bidirectional_links(self):
        r = self.reader
        self.assertEqual(len(r.guides), 19)
        self.assertIn("bdd", r.guide_links["A.5"])
        self.assertIn("V.1", r.guide_inverse["bdd"])
        self.assertIn("Guia", self.files[r.search])
        rows = json.loads(self.files[r.search.with_name("indice-busca.json")])
        self.assertEqual(len([row for row in rows if row["tipo"] == "Guia"]), len(r.guides))
        self.assertIn("Gherkin", self.files[r.guide_pages["bdd"]])
        self.assertNotIn('class="playbook-flow"', self.files[r.index])
        self.assertIn('class="playbook-support-links"', self.files[r.index])
        self.assertIn("Condicional e reutilizável", self.files[r.guide_pages["flsa"]])
        self.assertIn("Retorno e reteste", self.files[r.guide_pages["flsa"]])
        self.assertIn("Relações semânticas", self.files[r.guide_pages["flsa"]])
        self.assertIn("Visão de coordenação", self.files[r.guide_pages["flsa"]])
        self.assertIn("processo-bpmn.svg", self.files[r.guide_pages["flsa"]])
        for key, guide in r.guides.items():
            self.assertIn(guide["title"], self.files[r.guide_pages[key]])
            self.assertIn(r.guide_pages[key].with_name("index.md"), self.files)
        for v in ("0.12", "26.12.13"):
            old = self.registry.readers[v]
            self.assertFalse(old.guides)
            self.assertNotIn("playbook-guides", self.files[old.index])
        with ZipFile(BytesIO(self.files[r.exports.archive])) as z:
            self.assertIn("guias/bdd/index.md", z.namelist())

    def test_phase_guides_include_subactivities_and_keep_documentation_searchable(self):
        r = self.reader
        for key, macro in r.macros.items():
            with self.subTest(macro=key):
                panel = phase_detail(r, key, 1, len(r.macros))
                self.assertNotIn("Documentação relacionada", panel)
                local = [r.guide_links[activity["id"]] for activity in macro["subatividades"]]
                summary = list(dict.fromkeys(r.guide_links[key] + [guide for ids in local for guide in ids]))
                actual = [re.findall(r'href="guias/([^/]+)/index\.html"', group)
                          for group in re.findall(r'<section class="guide-links">(.*?)</section>', panel)]
                self.assertEqual(actual, [ids for ids in [*local, summary] if ids])

        rows = json.loads(self.files[r.search.with_name("indice-busca.json")])
        reference = next(row for row in rows if row["mapa"].get("titulo") == "Documentação relacionada"
                         and row["texto"] == "Guia de Docs as Code")
        self.assertNotIn("estacao", reference["mapa"])
        self.assertIn(f'id="{reference["id"]}"', self.files[r.block_target(reference["id"])])

        historical = self.registry.readers["26.12.13"]
        self.assertIn("Documentação relacionada", phase_detail(historical, "D", 1, len(historical.macros)))

    def test_focused_macro_keeps_coordination_and_only_local_resources(self):
        r = self.registry.readers["26.12.16"]
        for key, macro in r.macros.items():
            with self.subTest(macro=key):
                panel = phase_detail(r, key, 1, len(r.macros))
                resources = panel.split('<div class="phase-resources">', 1)[1]
                self.assertNotIn('class="guide-links"', resources)
                self.assertNotIn('class="enabler-group"', resources)
                for heading in ("Aplicabilidade", "Critérios de conclusão", "Riscos e controles",
                                "Diretrizes transversais de engenharia", "Documentação da macroatividade"):
                    self.assertIn(heading, panel)
                actual = [re.findall(r'href="guias/([^/]+)/index\.html"', group)
                          for group in re.findall(r'<section class="guide-links">(.*?)</section>', panel)]
                expected = [r.guide_links[a["id"]] for a in macro["subatividades"] if r.guide_links.get(a["id"])]
                self.assertEqual(actual, expected)
                self.assertIn('class="enabler-group"', panel)
                document = self.files[r.section_pages[r.macro_index[key]["secao_id"]]]
                # Generated macro guidance disappears, but all local context is retained.
                for aid in (a["id"] for a in macro["subatividades"]):
                    for gid in r.guide_links.get(aid, ()):
                        self.assertIn(f'href="../guias/{gid}/index.html"', document)
                    for row in r.enabler_guidance.get(aid, {}).values():
                        self.assertIn(row["texto"], document)
                for method in r.enabler_methods.values():
                    if key in method["orientacoes"]:
                        self.assertNotIn(method["orientacoes"][key], resources)
                        self.assertNotIn(method["orientacoes"][key], document)
                        self.assertIn(method["orientacoes"][key], self.files[r.enabler_pages[method["habilitador"]]])

    def test_invalid_guide_catalog_and_unsafe_markdown(self):
        src = REGISTRY.parent / "26.12.14/process.json"
        model, _ = read_process(src)
        profile = json.loads(src.with_name("guides.json").read_text())
        for field, value in (("processVersion", "0.12"), ("processId", "WRONG")):
            bad = copy.deepcopy(profile)
            bad[field] = value
            with self.assertRaises(ValueError):
                load_guides(model, src, bad)
        for field, value in (("category", "missing"), ("roleIds", ["BAD"]), ("artifactIds", ["BAD"])):
            bad = copy.deepcopy(profile)
            bad["guides"][0][field] = value
            with self.assertRaises(ValueError):
                load_guides(model, src, bad)
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fake_src = tmp / "process.json"
            g = copy.deepcopy(profile)
            g["guides"] = [next(row for row in g["guides"] if row["id"] == "flsa")]
            m = copy.deepcopy(model)
            for macro in m["catalogo"]["macroatividades"]:
                for row in [macro, *macro["subatividades"]]:
                    row["guias"] = [x for x in row.get("guias", []) if x == "flsa"]
            file = tmp / g["guides"][0]["content"]
            file.parent.mkdir(parents=True)
            file.write_text("## Teste\n\n<script>alert(1)</script>\n")
            safe = load_guides(m, fake_src, copy.deepcopy(g))
            self.assertNotIn("<script>", safe["guides"]["flsa"]["html"])
            for content in ["[inválido](http://example.org)", "![imagem](../secret.png)", "# Título duplicado"]:
                file.write_text(content)
                with self.assertRaises(ValueError):
                    load_guides(m, fake_src, copy.deepcopy(g))

    @unittest.skipIf(os.getenv("GUIDES_SKIP_BROWSER") == "1", "explicit local browser unavailable")
    def test_themes_and_responsive_guide_pages(self):
        from playwright.sync_api import sync_playwright
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp) / "site"
            write_preview(tmp, self.files, self.assets)

            def serve(route):
                path = tmp / unquote(urlsplit(route.request.url).path.lstrip("/"))
                if path.is_file():
                    route.fulfill(path=str(path))
                else:
                    route.fulfill(status=404)

            with sync_playwright() as pw:
                for engine in ("chromium", "webkit"):
                    browser = getattr(pw, engine).launch()
                    for theme in ("light", "dark"):
                        for width in (320, 390, 1440):
                            context = browser.new_context(viewport={"width":width,"height":900}, color_scheme=theme,
                                                          reduced_motion="reduce")
                            page = context.new_page()
                            errors = []
                            page.on("pageerror", lambda err: errors.append(str(err)))
                            for path in [self.reader.guide_index, *self.reader.guide_pages.values()]:
                                page.goto((tmp / path).resolve().as_uri())
                                self.assertEqual(page.locator("html").get_attribute("data-sg-theme"), theme)
                                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (engine,theme,width,path))
                            page.goto((tmp / self.reader.index).resolve().as_uri()+"?skipTour=1")
                            support = page.locator(".playbook-support-links")
                            self.assertEqual(page.locator(".playbook-perspectives .playbook-card").count(), 2)
                            self.assertEqual(page.locator(".playbook-flow").count(), 0)
                            self.assertEqual(support.locator("a").count(), 2)
                            support.scroll_into_view_if_needed()
                            page.mouse.move(0, 0)
                            self.assertTrue(support.evaluate("""el => {
                                const rows = [...el.querySelectorAll('a')];
                                const [a,b] = rows.map(row => row.getBoundingClientRect());
                                const css = getComputedStyle(el);
                                const refs = getComputedStyle(document.querySelector('.playbook-context-links'));
                                return Math.abs(a.bottom - b.top) < 1 &&
                                    Math.abs(a.width-b.width) < 1 && Math.abs(a.left-b.left) < 1 &&
                                    css.backgroundColor === refs.backgroundColor &&
                                    css.borderRadius === refs.borderRadius &&
                                    rows.every(row => getComputedStyle(row).backgroundImage === 'none' &&
                                        getComputedStyle(row).backgroundColor === 'rgba(0, 0, 0, 0)' &&
                                        getComputedStyle(row.firstElementChild).backgroundImage === 'none' &&
                                        row.scrollWidth <= row.clientWidth + 1);
                            }"""), (engine, theme, width))
                            support.locator(".playbook-enablers").click()
                            self.assertTrue(page.locator('[data-map-library="playbook-enablers"]').is_visible())
                            page.locator('[data-map-library="playbook-enablers"] [data-library-close]').click()
                            support.locator(".playbook-guides").click()
                            page.wait_for_url("**/guias/index.html")
                            self.assertEqual(page.locator(".guide-card").count(), 19)
                            page.get_by_text("BDD e Gherkin",exact=True).first.click()
                            page.wait_for_url("**/guias/bdd/index.html")

                            page.route("https://test.invalid/**", serve)
                            map_url = f"https://test.invalid/{self.reader.index}?skipTour=1"
                            page.goto(map_url + "#estacao-D")
                            phase = page.locator('[data-station-detail="D"]')
                            task = phase.locator('[data-search-activity="D.1"]')
                            task.locator("summary").first.press("Enter")
                            complementary = task.locator(".phase-complementary > summary")
                            if complementary.count():
                                complementary.press("Enter")
                            task.locator(".guide-links summary").press("Enter")
                            local_guide = task.locator(".guide-links a").first
                            local_guide.wait_for()
                            target = local_guide.get_attribute("href")
                            phase.locator(".phase-resources > .guide-links summary").press("Enter")
                            phase.locator(f'.phase-resources > .guide-links a[href="{target}"]').press("Enter")
                            page.wait_for_url(f"**/{target}")

                            page.goto(map_url)
                            page.locator("[data-map-search]").press("Enter")
                            finder = page.locator("[data-map-finder]")
                            finder.get_by_role("button", name="Trecho", exact=True).click()
                            finder.locator('input[name="q"]').fill("documentação relacionada")
                            finder.locator(".map-search-result").first.press("Enter")
                            source = page.get_by_role("link", name="Abrir conteúdo")
                            anchor = source.get_attribute("href").split("#")[-1]
                            source.press("Enter")
                            page.locator(f'[data-reader-body] [id="{anchor}"]').wait_for()
                            self.assertFalse(errors, errors)
                            context.close()
                            print("Guias",engine,theme,width,flush=True)
                    browser.close()
