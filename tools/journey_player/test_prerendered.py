"""Verify real pinned player with synthetic visual-package fixtures; no publication."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from engine.prerendered import apply_visual_package, MARKER
from tools.build_journey_site import build

JOURNEY = "antifraude-ownership-demo"


def data_from(page):
    return json.JSONDecoder().raw_decode(page.split(MARKER,1)[1].decode("utf-8"))[0]


def main(site):
    legacy = (site / "journeys" / (JOURNEY + ".html")).read_bytes()
    base = data_from(legacy)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        folder = root / "source" / "pilot"
        (folder / "scenes").mkdir(parents=True)
        shutil.copyfile(ROOT / "journeys/desenvolver-software.journey.json", folder / "journey.json")
        images = []
        beats = {}
        for i, beat in enumerate(("B-008", "B-009"), 1):
            image_id = "fixture-" + str(i)
            path = folder / "scenes" / (image_id + "-r1.webp")
            with Image.open(ROOT / "assets/v1/assets/scenes/architecture.webp") as original:
                img = original.convert("RGB").resize((1280,720))
                img.putpixel((1,1),(i*70,0,0))
                img.save(path, "WEBP", lossless=True)
            # Real pilot geometry, on synthetic raster bytes; no visual acceptance.
            anchors = {
                "architect": ([.356459,.385106,.179426,.093617,.22488,.406383] if i==1
                              else [.364833,.421277,.180622,.1,.233254,.402128]),
                "ai-agent": [.833732,.43617,.766746,.238298,.173445,.32766],
            }
            images.append({"id":image_id,"revision":1,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                           "width":1280,"height":720,"anchors":anchors})
            beats[beat] = {"imageId":image_id,"revision":1}
        manifest = {"format":"soft-glass.visual-package/1","journeyId":JOURNEY,"images":images,"beats":beats}
        target = folder / "visual-manifest.json"
        def save(m):
            target.write_text(json.dumps(m),encoding="utf-8")
        save(manifest)
        for change in (
            lambda m: m["images"][0].update(sha256="0"*64),
            lambda m: m["beats"]["B-008"].update(revision=9),
            lambda m: m["beats"].update({"unknown":{"imageId":"fixture-1","revision":1}}),
            lambda m: m["images"][0].update(id="../bad"),
            lambda m: m["images"][0].update(anchors={}),
            lambda m: m.update(format="unknown"),
        ):
            invalid = copy.deepcopy(manifest)
            change(invalid)
            save(invalid)
            try:
                apply_visual_package(legacy, folder, JOURNEY)
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid manifest accepted")
        save(manifest)
        out = root / "out"
        build(root / "source", out)
        pagefile = out / "journeys" / (JOURNEY + ".html")
        result = data_from(pagefile.read_bytes())
        for key in ("beats","beatIds","beatDimensions","scenario","cast","actorAvatars"):
            assert base[key] == result[key], key
        assert len(result["siteVisualByBeat"]) == 2
        for key in base["scenes"]:
            assert result["scenes"][key] == base["scenes"][key]
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            for width,height in ((1440,900),(390,844),(320,740)):
                page = browser.new_page(viewport={"width":width,"height":height})
                errors = []
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.goto(pagefile.as_uri()+"?skipTour=1")
                report = page.evaluate("""async () => {
                    const results = [];
                    const q=SGSceneQA;
                    const image=document.getElementById('sceneNow');
                    for (const id of ['B-008','B-009','B-008','B-010']) {
                        const i=DATA.beatIds.indexOf(id);
                        const f=q.frames.find(f=>f.kind==='dialogue'&&f.i===i);
                        q.seek(f.start+f.ms*.6);
                        await image.decode();
                        await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                        const key=DATA.siteVisualByBeat[id]||DATA.beatDimensions[i].scene;
                        const b=document.getElementById('bubble'), stage=document.getElementById('stage');
                        const a=b.getBoundingClientRect(), s=stage.getBoundingClientRect();
                        const label=document.getElementById('sceneLabel').getBoundingClientRect();
                        const labelOverlap=Math.max(0,Math.min(a.right,label.right)-Math.max(a.left,label.left))*Math.max(0,Math.min(a.bottom,label.bottom)-Math.max(a.top,label.top));
                        const tail=Number(document.getElementById('speechTail').dataset.length);
                        results.push({id,labelOverlap,tail,expanded:stage.classList.contains('site-visual-dialogue'),match:image.src===DATA.scenes[key],speaker:b.dataset.speaker===DATA.beats[i][2],inside:a.left>=s.left-1&&a.right<=s.right+1&&a.top>=s.top-1&&a.bottom<=s.bottom+1});
                    }
                    return results;
                }""")
                assert all(x["match"] and x["speaker"] and x["inside"] for x in report),report
                assert all(x["labelOverlap"]<=1 and x["tail"]>=5 for x in report if x["id"]=="B-009"), report
                assert all(x["expanded"] == (x["id"] in ("B-008","B-009")) for x in report), report
                assert not errors,errors
                print(width,report,flush=True)
                page.close()
            browser.close()
    print("Visual package fixture tests passed")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
