"""Fast cross-browser loading checks for every published journey and release."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def verify(site, engine):
    journeys = sorted((site / "journeys").glob("*.html"))
    releases = sorted((site / "processes").glob("*/*/historico.html"))
    assert journeys and releases
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        try:
            for theme in ("light", "dark"):
                for width in (390, 1440):
                    context = browser.new_context(viewport={"width": width, "height": 900},
                                                  color_scheme=theme, reduced_motion="reduce")
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda exc: errors.append(str(exc)))
                    for path in journeys + [p.with_name("index.html") for p in releases]:
                        page.goto(path.resolve().as_uri() + "?skipTour=1")
                        is_journey = path in journeys
                        page.locator("#journey" if is_journey else ".playbook-panel-header .release-nav").first.wait_for(state="visible")
                        assert page.locator("html").get_attribute("data-sg-theme") == theme, (path, theme)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (path, width)
                        assert not errors, (path, errors)
                    context.close()
                    print(engine, theme, width, len(journeys), len(releases), flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2])
