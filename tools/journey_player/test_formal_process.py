"""Check the formal process bar in the integrated published pilot."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def main(site):
    url = (site / "journeys/jatai-autosservico-cap01-piloto.html").resolve().as_uri()
    if not (site / "processes").exists():
        print("Formal process browser QA requires integrated build; skipped.")
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width, height in ((1440, 900), (390, 844), (320, 740)):
            page = browser.new_page(viewport={"width": width, "height": height},
                                    is_mobile=width < 500, has_touch=width < 500,
                                    reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(url + "?skipTour=1&cena=B-007")
            page.wait_for_selector(".formal-process:visible")
            assert page.locator(".formal-macro").count() == 7
            assert page.locator("#journey > .station:visible").count() == 0
            assert page.locator("[data-formal-macro=D]").get_attribute("aria-current") == "step"
            assert page.locator("#formalCurrentActivity").inner_text().startswith("D.1")
            assert page.locator("[data-formal-macro=A]").is_disabled()
            assert page.locator(".formal-parallel [data-formal-macro]").count() == 2
            assert page.locator(".formal-support [data-formal-macro=S]").count() == 1
            assert page.locator(".formal-map-link").get_attribute("href").endswith("mapa.html")
            page.locator("#sceneProcessTrigger").click()
            assert page.locator("#sceneProcessLinks").is_visible()
            assert page.locator("[data-scene-process-beat=B-007]").is_visible()
            assert "INI-001 · Criado" in page.locator("[data-scene-process-beat=B-007]").inner_text()
            page.locator("#sceneProcessLinks button").click()
            for beat, activity in (("B-029", "D.3"), ("B-031", "D.2"), ("B-015", "D.1"), ("B-002", "D.1")):
                page.evaluate("""id => {const f=SGSceneQA.frames.find(f=>f.kind==='dialogue'&&DATA.beatIds[f.i]===id); SGSceneQA.seek(f.start+f.ms*.8);}""", beat)
                assert page.locator("#formalCurrentActivity").inner_text().startswith(activity)
                assert ("Revisar aderência" in page.locator("#formalCurrentActivity").inner_text()) == (beat in ("B-015", "B-031"))
            page.locator("[data-formal-macro=D]").click()
            assert page.locator("#formalCurrentActivity").inner_text().startswith("D.1")
            assert page.locator(".formal-process").evaluate("el => el.getBoundingClientRect().right <= innerWidth+1")
            assert not errors, errors
            page.close()
            print("Formal process bar passed", width, height, flush=True)
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
