"""Exercise the compiled FLSA journey, not just its source validator."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def main(site):
    url = (site / "journeys/reserva-salas-flsa.html").resolve().as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width, height in ((1440, 900), (390, 844)):
            page = browser.new_page(viewport={"width": width, "height": height},
                                    reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url + "?skipTour=1")
            def seek(beat):
                page.evaluate("""id => {
                    const f=SGSceneQA.frames.find(f=>f.kind==='dialogue'&&DATA.beatIds[f.i]===id);
                    SGSceneQA.seek(f.start+f.plan.commit+1);
                }""", beat)
            seek("B-036")
            assert page.locator("#formalCurrentActivity").inner_text().startswith("R.5")
            assert page.evaluate("""() => {
                const {issues}=SGSceneQA.state;
                return ['INI-001','EPI-001','HIS-001'].every(id=>issues[id].status==='Fechado')
                    && issues['INI-001'].committed===8
                    && issues['EPI-001'].parent==='INI-001'
                    && issues['HIS-001'].parent==='EPI-001'
                    && issues['EPI-001'].history.every(row=>row.status!=='Em produção');
            }""")
            seek("B-004")
            assert page.locator("#formalCurrentActivity").inner_text().startswith("D.1")
            assert page.evaluate("Object.keys(SGSceneQA.state.issues).join(',') === 'INI-001'")
            seek("B-036")
            assert page.evaluate("SGSceneQA.state.issues['EPI-001'].status === 'Fechado'")
            assert not errors, errors
            page.close()
            print(f"FLSA replay e retorno às cenas: {width}x{height} OK")
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
