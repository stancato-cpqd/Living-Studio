"""Responsive regression for expanded macroactivity artifact inventory."""
import os
from pathlib import Path
import unittest

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
FIXTURE = """
<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
<div class="playbook-home"><div class="map-layout">
<div class="map-panel"></div>
<aside class="map-sidebar"><div class="panel" data-map-selection>
<section class="phase-records">
<ul class="phase-artifacts">
<li><details class="phase-artifact-detail"><summary><i>○</i><span>Estrutura Inicial e Dependências</span></summary></details></li>
<li><details class="phase-artifact-detail" data-phase-artifact="example" open>
<summary><i>○</i><span>Configuração de CI/CD</span></summary>
<div class="phase-artifact-body">
<ul class="phase-lifecycle">
<li><div class="phase-lifecycle-title"><a class="phase-lifecycle-link" href="#activity"><span>Configurar esteira de CI/CD</span><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 12h14"/></svg></a></div>
<div class="artifact-actions"><span class="artifact-action action-created">Criado</span><span class="artifact-action action-updated">Atualizado</span><span class="artifact-action action-validated">Validado</span></div>
<small class="phase-flow-label">Fluxo informacional: Saída</small></li>
<li><div class="phase-lifecycle-title"><a class="phase-lifecycle-link" href="#quality"><span>Configurar ferramentas de qualidade e segurança</span><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 12h14"/></svg></a></div>
<div class="artifact-actions"><span class="artifact-action action-consulted">Consultado</span><span class="artifact-action action-updated">Atualizado</span></div>
<small class="phase-flow-label">Fluxo informacional: Entrada, Saída</small></li>
</ul>
<a class="phase-artifact-file" href="#artifact"><span>Abrir ficha do artefato</span><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 12h14"/></svg></a>
</div></details></li></ul>
<details class="phase-relevance"><summary><span class="relevance-closed">Outros artefatos (5)</span><span class="relevance-open">Recolher</span></summary><p>Conteúdo adicional</p></details>
</section></div></aside></div></div>
"""


class ArtifactLayoutTests(unittest.TestCase):
    def test_expanded_inventory_geometry_and_disclosures(self):
        with sync_playwright() as playwright:
            engines = os.environ.get("ARTIFACT_TEST_ENGINES", "chromium,webkit").split(",")
            for engine in engines:
                executable = os.environ.get("CHROMIUM_PATH") if engine == "chromium" else None
                browser = getattr(playwright, engine).launch(**(
                    {"executable_path": executable} if executable else {}))
                for width in (320, 390, 1440):
                    with self.subTest(engine=engine, width=width):
                        page = browser.new_page(viewport={"width": width, "height": 900})
                        page.set_content(FIXTURE)
                        page.add_style_tag(path=str(ROOT.parents[1] / "design-system/tokens.css"))
                        for css in ("preview.css", "reader.css", "process-map.css", "playbook.css"):
                            page.add_style_tag(path=str(ROOT / css))
                        for theme in ("light", "dark"):
                            page.evaluate("(theme) => document.documentElement.dataset.sgTheme = theme", theme)
                            geometry = page.evaluate("""() => {
                                const sidebar = document.querySelector('.map-sidebar');
                                const list = document.querySelector('.phase-artifacts');
                                const record = list.children[1].querySelector('details');
                                const first = list.children[0].getBoundingClientRect();
                                const second = record.getBoundingClientRect();
                                const box = sidebar.getBoundingClientRect();
                                const chips = [...document.querySelectorAll('.artifact-actions')];
                                return {
                                    overflow: sidebar.scrollWidth > sidebar.clientWidth + 1,
                                    left: second.left - box.left,
                                    right: box.right - second.right,
                                    gap: second.top - first.bottom,
                                    compact: chips.every(group => [...group.children].every(chip =>
                                        chip.getBoundingClientRect().width < group.getBoundingClientRect().width - 12)),
                                    inline: chips.some(group => group.children[0].offsetTop === group.children[1].offsetTop),
                                    ctaHeight: document.querySelector('.phase-artifact-file').getBoundingClientRect().height
                                };
                            }""")
                            self.assertFalse(geometry["overflow"], geometry)
                            self.assertGreaterEqual(geometry["left"], 14, geometry)
                            self.assertGreaterEqual(geometry["right"], 14, geometry)
                            self.assertAlmostEqual(geometry["left"], geometry["right"], delta=3)
                            self.assertAlmostEqual(geometry["gap"], 8, delta=1)
                            self.assertTrue(geometry["compact"], geometry)
                            self.assertTrue(geometry["inline"], geometry)
                            self.assertGreaterEqual(geometry["ctaHeight"], 44)
                            page.locator('.phase-relevance summary').click()
                            self.assertTrue(page.locator('.phase-relevance').evaluate("(node) => node.open"))
                            page.locator('.phase-relevance summary').click()
                            page.locator('[data-phase-artifact] > summary').click()
                            self.assertFalse(page.locator('[data-phase-artifact]').evaluate("(node) => node.open"))
                            page.locator('[data-phase-artifact] > summary').click()
                            self.assertTrue(page.locator('.phase-artifact-file').is_visible())
                        page.close()
                browser.close()


if __name__ == "__main__":
    unittest.main()
