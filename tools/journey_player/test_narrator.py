"""Contract 1.2 regression: narrator is a beat, never a character."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from engine.compiler import COMPILER_REVISIONS, prepare_compiler


def schemas():
    with TemporaryDirectory() as work:
        compiler = prepare_compiler(COMPILER_REVISIONS[("soft-glass.journey/1", 1, "1.2")], Path(work))
        schema = json.loads((compiler.parent.parent / "contracts/scenario.schema.json").read_text())
        scenario = json.loads((ROOT / "journeys/piloto-narrador.journey.json").read_text())["scenario"]
        validator = Draft202012Validator(schema)
        validator.validate(scenario)
        for kind, speaker in [("narration", "product-lead"), ("dialogue", None), ("invalid", None)]:
            beat = scenario["beats"][0]
            beat["kind"] = kind
            if speaker is None:
                beat.pop("speaker", None)
            else:
                beat["speaker"] = speaker
            assert not validator.is_valid(scenario), (kind, speaker)


def browser_check(site):
    url = (site / "journeys/piloto-narrador.html").resolve().as_uri() + "?skipTour=1"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width, height in [(1440, 900), (390, 844), (320, 720)]:
            for color in ("light", "dark"):
                page = browser.new_page(viewport={"width": width, "height": height}, color_scheme=color,
                                        reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(url)
                page.wait_for_function("window.SGSceneQA")
                results = page.evaluate("""() => {
                    const q=SGSceneQA, items=q.frames.filter(f=>f.kind==='dialogue');
                    const r=document.querySelector('#bubble'), tail=document.querySelector('#speechTail');
                    const narrations=[];
                    for(const f of items){
                      q.seek(f.start+f.plan.exitStart);
                      const narration=DATA.beatKinds[f.i]==='narration';
                      if(narration){
                        const b=r.getBoundingClientRect(), stage=document.querySelector('#stage').getBoundingClientRect();
                        const valid=DATA.beats[f.i][2]===null && !r.hidden && r.classList.contains('narration')
                          && document.querySelector('#speakerAvatar').hidden && tail.hasAttribute('hidden')
                          && document.querySelector('#speakerName').textContent==='Narrador'
                          && document.querySelector('#messages .message:last-child').classList.contains('narration')
                          && b.left>=stage.left-1 && b.right<=stage.right+1 && b.bottom<=stage.bottom+1
                          && b.top>=stage.top-1 && q.state.index===DATA.beats[f.i][0];
                        narrations.push({i:f.i,valid});
                      }else if(r.classList.contains('narration') || document.querySelector('#speakerAvatar').hidden)
                        throw Error('Narration leaked into dialogue');
                    }
                    const first=items.find(f=>DATA.beatKinds[f.i]==='narration');
                    q.seek(first.start+first.plan.exitStart);
                    return {narrations, events:DATA.scenario.events.length, noNarrator:!DATA.cast.some(c=>c.id==='narrator')};
                }""")
                assert results["noNarrator"] and len(results["narrations"]) >= 3, results
                assert all(n["valid"] for n in results["narrations"]), results
                page.locator("#chatToggle").click()
                assert page.locator("#squadConversation").is_visible()
                assert page.evaluate("""() => { const a=document.querySelector('#bubble').getBoundingClientRect(),b=document.querySelector('#squadConversation').getBoundingClientRect();return a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1;}""")
                page.locator("#chatToggle").click()
                page.locator("#revealSpeech").click()
                page.wait_for_function("DATA.beatKinds[SGSceneQA.beat] === 'dialogue'")
                assert not errors, errors
                page.close()
        browser.close()


if __name__ == "__main__":
    schemas()
    browser_check(Path(sys.argv[1]))
    print("Narrator schema, seek, history, state and layout OK.")
