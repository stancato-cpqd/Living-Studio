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
                                    reduced_motion="reduce", color_scheme="dark" if width < 500 else "light")
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(url + "?skipTour=1&cena=B-007")
            page.wait_for_selector(".formal-process:visible")
            assert page.locator(".formal-macro").count() == 7
            assert page.locator("#journey > .station:visible").count() == 0
            assert page.locator("[data-formal-macro=D]").get_attribute("aria-current") == "step"
            assert page.locator("#formalCurrentActivity").inner_text().startswith("D.1")
            assert page.locator("[data-formal-enabler=ai-assisted]").is_visible()
            # A visible enabler must never steal height from the cinematic scene.
            group = page.locator("[data-formal-enabler-chips]")
            assert group.evaluate("el => el.parentElement.classList.contains('formal-context-row')")
            assert page.locator("[data-formal-enabler=ai-assisted]").get_attribute("aria-label")
            geometry = group.evaluate("""el => {
                const stage = document.getElementById('stage');
                const bar = document.getElementById('journey');
                const before = [stage.clientHeight, bar.clientHeight];
                el.hidden = true;
                const without = [stage.clientHeight, bar.clientHeight];
                el.hidden = false;
                return {before, without};
            }""")
            assert geometry["before"] == geometry["without"], geometry
            assert page.locator("[data-formal-macro=A]").is_disabled()
            assert page.locator(".formal-parallel [data-formal-macro]").count() == 2
            assert page.locator(".formal-support [data-formal-macro=S]").count() == 1
            assert page.locator(".formal-map-link").get_attribute("href").endswith("mapa.html")
            page.locator("#sceneProcessTrigger").click()
            assert page.locator("#sceneProcessLinks").is_visible()
            ctx = page.locator("[data-formal-activity-context='D.1']")
            assert ctx.is_visible()
            assert "Contextualizar a necessidade" in ctx.inner_text()
            assert ctx.locator("[data-context-part=applicability]").is_visible()
            assert ctx.locator("[data-context-part=assisted]").is_visible()
            assert not page.locator("[data-scene-process-beat=B-007]").is_visible()
            page.locator("[data-formal-tab=activity]").focus()
            page.keyboard.press("ArrowRight")
            assert page.locator("[data-formal-tab=roles]").get_attribute("aria-selected") == "true"
            assert ctx.locator("[data-formal-role]").count() > 0
            ctx.locator("[data-formal-role] summary").first.click()
            assert ctx.locator("[data-formal-role][open]").count() == 1
            page.locator("[data-formal-tab=artifacts]").click()
            assert page.locator("[data-scene-process-beat=B-007]").is_visible()
            assert page.locator("[data-scene-process-beat=B-007] [data-trace-pending]").is_visible()
            page.evaluate("""() => {const f=SGSceneQA.frames.find(f=>f.kind==='dialogue'&&DATA.beatIds[f.i]==='B-007'); SGSceneQA.seek(f.start+f.plan.commit);}""")
            assert "INI-001 · Criado" in page.locator("[data-scene-process-beat=B-007]").inner_text()
            assert "Iniciativa" in ctx.inner_text() and "Criado" in ctx.inner_text()
            page.locator("#sceneProcessLinks .journey-dialog-close").click()
            assert page.locator("#sceneProcessTrigger").evaluate("el => el === document.activeElement")
            page.locator(".formal-map-link").click()
            map_dialog = page.locator("#journeyProcessMap")
            assert map_dialog.is_visible()
            assert map_dialog.locator("[data-flow-station]").count() == 7
            page.wait_for_function("document.querySelector('[data-flow-station=D] img').naturalWidth > 0")
            assert map_dialog.locator("[data-map-activity='D.1']").get_attribute("aria-current") == "step"
            assert map_dialog.locator("[data-map-activity='D.4']").is_disabled()
            assert "Planejada" in map_dialog.locator("[data-map-activity='D.4']").inner_text()
            for beat, activity in (("B-029", "D.3"), ("B-031", "D.2"), ("B-015", "D.1"), ("B-002", "D.1")):
                page.evaluate("""id => {const f=SGSceneQA.frames.find(f=>f.kind==='dialogue'&&DATA.beatIds[f.i]===id); SGSceneQA.seek(f.start+f.ms*.8);}""", beat)
                assert page.locator("#formalCurrentActivity").inner_text().startswith(activity)
                assert map_dialog.locator(f"[data-map-activity='{activity}']").get_attribute("aria-current") == "step"
                if beat == "B-031":
                    assert "Percorrido" in map_dialog.locator("[data-map-activity='D.3']").inner_text()
                    assert "D.3 → D.2" in map_dialog.locator("#journeyMapTrail").inner_text()
                assert page.locator("[data-formal-enabler=ai-assisted]").is_visible() == (beat in ("B-015", "B-031"))
                assert ("Revisar aderência" in page.locator("#formalCurrentActivity").inner_text()) == (beat in ("B-015", "B-031"))
            assert "D.3" not in map_dialog.locator("#journeyMapTrail").inner_text()
            map_dialog.locator("[data-map-activity='D.3']").click()
            assert not map_dialog.is_visible()
            assert page.locator("#formalCurrentActivity").inner_text().startswith("D.3")
            page.locator("#sceneProcessTrigger").click()
            page.locator("[data-formal-tab=activity]").click()
            assert "execução e resultados ainda não apresentados" in page.locator("[data-formal-activity-context='D.3']").inner_text()
            page.keyboard.press("Escape")
            assert not page.locator("#sceneProcessLinks").is_visible()
            page.locator("[data-formal-macro=D]").click()
            assert page.locator("#formalCurrentActivity").inner_text().startswith("D.1")
            assert page.locator(".formal-process").evaluate("el => el.getBoundingClientRect().right <= innerWidth+1")
            assert not errors, errors
            page.close()
            print("Formal process bar passed", width, height, flush=True)
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
