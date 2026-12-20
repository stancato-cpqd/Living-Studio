"""Exercise every local disclosure in both process versions and responsive themes."""
from pathlib import Path
import os
import unicodedata
import sys
from playwright.sync_api import sync_playwright


def verify(site):
    versions = sorted(site.glob("processes/*/*/index.html"))
    assert versions
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for theme in ("light", "dark"):
            for width in (390, 1440):
                page = browser.new_page(viewport={"width": width, "height": 900},
                                        color_scheme=theme, reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                for version in versions:
                    page.goto(version.resolve().as_uri() + "?skipTour=1")
                    assert page.locator("html").get_attribute("data-sg-theme") == theme
                    station_ids = page.locator(".map-station").evaluate_all(
                        "(nodes) => nodes.map(n => n.dataset.station)")
                    for station in station_ids:
                        page.locator(f'.playbook-phases [data-map-select="{station}"]').click()
                        panel = page.locator(f'[data-station-detail="{station}"]')
                        assert panel.is_visible()
                        panel.locator(".phase-activity > details").evaluate_all(
                            "(nodes) => nodes.forEach(n => n.open = true)")
                        groups = panel.locator("details.phase-relevance")
                        assert groups.count() > 0
                        for group in groups.all():
                            summary = group.locator(":scope > summary")
                            content = group.locator(":scope > :not(summary)")
                            assert not content.is_visible()
                            assert summary.inner_text().startswith("Outros ")
                            summary.focus()
                            summary.press("Enter")
                            assert content.is_visible()
                            assert summary.inner_text() == "Recolher"
                            assert group.evaluate("(e) => e.scrollWidth <= e.clientWidth + 1")
                            summary.press("Space")
                            assert not content.is_visible()
                        # Deep contextual activation must reveal a secondary match.
                        group = panel.locator('.phase-activity details.phase-relevance[data-relevance=roles]').first
                        if group.count():
                            role = group.locator("a").first.inner_text()
                            aid = group.evaluate("(e) => e.closest('[data-search-activity]').dataset.searchActivity")
                            page.locator(".playbook-home").evaluate(
                                """(home, d) => home.dispatchEvent(new CustomEvent('playbook:activate',
                                {detail:{estacao:d.station, atividade:d.aid, termos:[d.term]}}))""",
                                {"station": station, "aid": aid, "term": unicodedata.normalize("NFD", role.lower()).encode("ascii", "ignore").decode()})
                            assert group.evaluate("(e) => e.open"), (station, aid, role)
                        page.locator("[data-map-clear]").click()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
                assert not errors, errors
                print(theme, width, len(versions), "versões", flush=True)
                page.close()
        browser.close()


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
