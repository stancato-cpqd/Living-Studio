"""Check every published journey and release in both themes."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright


def assert_execution_labels(page):
    # Test actual browser text geometry, not just presence of the DOM elements.
    page.evaluate("document.fonts.ready")
    layout = page.locator(".map-world--execution .station-label strong").evaluate_all("""names => names.map(name => {
      const range = document.createRange(); range.selectNodeContents(name);
      const rect = range.getBoundingClientRect(), style = getComputedStyle(name);
      return {name: name.textContent, width: name.clientWidth, textWidth: rect.width,
              height: rect.height, lineHeight: parseFloat(style.lineHeight),
              font: parseFloat(style.fontSize), overflow: style.textOverflow};
    })""")
    assert layout
    for entry in layout:
        assert entry["overflow"] != "ellipsis", entry
        assert entry["font"] >= 10, entry
        assert entry["textWidth"] <= entry["width"] + 1, entry
        assert entry["height"] <= entry["lineHeight"] * 1.18, entry


def verify(site):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        journeys = sorted((site/"journeys").glob("*.html"))
        versions = sorted((site/"processes").glob("*/*/historico.html"))
        assert journeys and versions
        for theme in ("light","dark"):
            for width in (320,768,1440):
                context = browser.new_context(viewport={"width":width,"height":880},
                                              color_scheme=theme,reduced_motion="reduce")
                page = context.new_page()
                errors = []
                page.on("pageerror",lambda exc: errors.append(str(exc)))
                for file in journeys:
                    page.goto(file.resolve().as_uri()+"?skipTour=1")
                    page.wait_for_selector("#journey")
                    assert page.locator("html").get_attribute("data-sg-theme")==theme
                    assert page.locator(".journey-card").count()==len(journeys)
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (file,width)
                for file in versions:
                    page.goto(file.with_name("index.html").resolve().as_uri()+"?skipTour=1")
                    nav = page.locator(".playbook-directory .release-nav")
                    assert nav.is_visible()
                    assert page.locator("html").get_attribute("data-sg-theme")==theme
                    if len(versions)>1:
                        nav.locator("summary").click()
                        assert nav.locator("details a").count()==len(versions)
                        nav.locator("summary").click()
                    if page.locator(".execution-group").count():
                        assert_execution_labels(page)
                        # Typed graph: the overview keeps only aggregated enablement;
                        # station focus exposes the individual semantic relationships.
                        assert page.locator('.map-edge[data-from="S"][data-to="execucao"]').count() == 1
                        assert page.locator('.map-edge[data-from="execucao"][data-to="versao"]').count() == 1
                        station_ids = page.locator(".map-station").evaluate_all(
                            "(nodes) => nodes.map(n => n.dataset.station)")
                        for station in station_ids:
                            page.locator(f'.playbook-phases [data-map-select="{station}"]').click()
                            panel = page.locator(f'[data-station-detail="{station}"]')
                            assert panel.is_visible(), (station, width, theme)
                            assert panel.locator(".execution-relations").count() == 1
                            assert page.locator(f'.map-station[data-station="{station}"]').get_attribute("aria-current") == "true"
                            page.locator("[data-map-clear]").click()
                        assert not page.locator(".map-station[aria-current]").count()
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (file,width)
                    nav.get_by_text("Histórico de versões").click()
                    page.wait_for_url("**/historico.html#*")
                    assert page.locator(".release-card").count()==len(versions)
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                assert not errors, errors
                context.close()
                print(theme,width,len(journeys),len(versions),flush=True)
        browser.close()
        # Safari uses WebKit: verify the reported regression specifically there.
        browser = pw.webkit.launch()
        for theme in ("light", "dark"):
            for width in (320, 390, 1440):
                page = browser.new_page(viewport={"width":width, "height":880},
                                        color_scheme=theme, reduced_motion="reduce")
                for file in versions:
                    page.goto(file.with_name("index.html").resolve().as_uri()+"?skipTour=1")
                    if page.locator(".map-world--execution").count():
                        assert_execution_labels(page)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                page.close()
        browser.close()


if __name__=="__main__":
    verify(Path(sys.argv[1]))
