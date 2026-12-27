"""Exercise the packaging path with the archived regression pilot and a minimal compiler-data fixture."""
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from package_visual import package

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "archive/journey-regression/piloto-visual-arquitetura"

def main():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        folder = root / SOURCE.name
        shutil.copytree(SOURCE, folder)
        s = json.loads((folder / "journey.json").read_text())["scenario"]
        data = {"scenario":{"id":s["id"],"events":s["events"]}, "beatIds":[b["id"] for b in s["beats"]],
                "beats":[[None,None,b["speaker"],b["text"]] for b in s["beats"]],
                "scenes":{}, "presentation":{"anchors":{}}}
        preview = root / "fixture.html"
        preview.write_text("<head></head><script>const DATA="+json.dumps(data)+";const visualFor=i=>dim(i).scene;function layoutSpeech(i){for(const xx of xs)for(const yy of ys){const score=titleOverlap*4+0;}if(changed){if(inIntro){}}}</script>",encoding="utf-8")
        out = root / "pilot.zip"
        package(folder, preview, out)
        with ZipFile(out) as z:
            assert len(z.namelist()) == 4 and z.testzip() is None
            for name in z.namelist():
                assert z.read(name) == (root / name).read_bytes()
        manifest = folder / "visual-manifest.json"
        m = json.loads(manifest.read_text())
        m["images"][0]["sha256"] = "0"*64
        manifest.write_text(json.dumps(m))
        try:
            package(folder, preview, root / "bad.zip")
        except ValueError:
            pass
        else:
            raise AssertionError("Corrupted manifest accepted")
        assert not (root / "bad.zip").exists()
if __name__ == "__main__":
    main()
