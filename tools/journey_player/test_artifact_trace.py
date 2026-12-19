"""Browser QA of formal artifact history at the real committed cursor."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def seek(page, beat, phase="after"):
    page.evaluate("""([id,phase]) => {
      const frame=SGSceneQA.frames.find(f=>f.kind==='dialogue'&&DATA.beatIds[f.i]===id);
      SGSceneQA.seek(frame.start + (phase==='after' ? frame.plan.commit : Math.max(0,frame.plan.commit-1)));
    }""", [beat, phase])


def main(site):
    if not (site / "processes").exists():
        print("Artifact trace QA requires integrated build; skipped.")
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width,height,theme in ((1440,900,"light"), (390,844,"dark"), (320,740,"light")):
            page = browser.new_page(viewport={"width":width,"height":height}, is_mobile=width<500, has_touch=width<500,
                                    reduced_motion="reduce", color_scheme=theme)
            errors=[]
            page.on("pageerror", lambda e:errors.append(str(e)))
            page.goto((site/"journeys/jatai-autosservico-cap01-piloto.html").resolve().as_uri()+"?skipTour=1&cena=B-007")
            view=page.locator("#artifactTraceView")
            row=lambda id:view.locator(f"[data-trace-instance='{id}']")
            history=page.locator("#artifactTraceDialog")
            page.locator("#openArtifacts").click()
            assert view.is_visible() and page.locator(".middle").is_hidden()
            assert not page.evaluate("SGSceneQA.playing")
            assert page.locator("#openArtifacts").get_attribute("aria-current")=="page"
            assert row("INI-001").get_attribute("data-trace-state")=="A percorrer"
            assert row("DOC-01").get_attribute("data-trace-state")=="A percorrer"
            row("INI-001").click()
            assert history.is_visible()
            assert history.locator("[data-trace-event=EV-001]").is_visible()
            assert history.locator("[data-trace-event=EV-002]").count()==0
            assert history.locator(".trace-open-record").count()==0
            seek(page,"B-007")
            assert history.locator("[data-trace-event=EV-002]").is_visible()
            assert "Solicitado por:" in history.inner_text()
            assert row("INI-001").get_attribute("data-trace-state")=="Criado"
            seek(page,"B-007","before")
            assert history.locator("[data-trace-event=EV-002]").count()==0
            assert row("INI-001").get_attribute("data-trace-state")=="A percorrer"
            seek(page,"B-031")
            assert history.locator("[data-trace-event=EV-023]").is_visible()
            assert history.locator(".trace-warning").count()==2
            assert row("INI-001").get_attribute("data-trace-state")=="Atualizado"
            assert history.locator(".trace-related").count()==6
            assert history.locator(".trace-expected-activity").filter(has_text="D.4").count()>0
            history.locator("[data-trace-event=EV-002] .trace-jump").click()
            assert history.is_hidden() and view.is_hidden() and page.locator(".middle").is_visible()
            assert page.evaluate("DATA.beatIds[SGSceneQA.committedBeat]")== "B-007"
            page.locator("#sceneProcessTrigger").click()
            page.locator("[data-formal-tab=artifacts]").click()
            contextual=page.locator("[data-trace-context='D.1']")
            assert contextual.is_visible()
            contextual.locator("[data-trace-instance='INI-001']").click()
            assert history.is_visible()
            page.keyboard.press("Escape")
            assert history.is_hidden() and page.locator("#sceneProcessLinks").is_visible()
            page.locator("#sceneProcessLinks .journey-dialog-close").click()
            seek(page,"B-030")
            page.locator("#openArtifacts").click()
            row("DOC-04").click()
            assert "Artefato contextual" in history.inner_text()
            assert "Documento revisado" in history.inner_text()
            assert "Aprovado" in history.inner_text()
            assert history.locator(".trace-event-kind").count()==2
            history.locator(".trace-open-record").click()
            assert page.locator("#drawer").is_visible()
            page.keyboard.press("Escape")
            page.locator("#traceSearch").fill("SOL-002")
            assert view.locator("[data-trace-instance]").count()==1
            assert row("SOL-002").is_visible()
            page.locator("#traceSearch").fill("")
            assert view.locator("[data-trace-instance]").count()==7
            assert "PRD" in view.locator("#traceExpected").inner_text()
            page.evaluate("SGSceneQA.seek(SGSceneQA.duration)")
            assert row("INI-001").get_attribute("data-trace-state")=="Atualizado"
            assert row("DOC-04").get_attribute("data-trace-state")=="Documento revisado"
            page.evaluate("SGSceneQA.seek(0)")
            assert row("INI-001").get_attribute("data-trace-state")=="A percorrer"
            assert row("DOC-04").get_attribute("data-trace-state")=="A percorrer"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            assert not errors,errors
            print("Artifact trace passed",width,height,theme,flush=True)
            page.close()
        for name in ("antifraude-ownership-demo", "planejamento-pessoas-importado", "piloto-narrador", "piloto-visual-arquitetura"):
            page = browser.new_page()
            page.goto((site/"journeys"/(name+".html")).resolve().as_uri()+"?skipTour=1")
            assert page.locator("#artifactTraceView").count()==0
            page.locator("#openArtifacts").click()
            assert page.locator("#drawer").is_visible()
            page.close()
        browser.close()


if __name__=="__main__":
    main(Path(sys.argv[1]))
