"""Validate a visual folder against a fresh canonical preview and package its files."""
import argparse
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets/site"))
from engine.prerendered import apply_visual_package, MARKER, read_limited, require

def package(folder, preview, output):
    require(folder.is_dir() and not folder.is_symlink(), "Expected real visual package directory")
    require(not output.exists() and output.suffix == ".zip", "Choose a new ZIP output")
    journey = folder / "journey.json"
    require(not journey.is_symlink(), "Journey symlink forbidden")
    data = json.loads(read_limited(journey, 2*1024*1024))
    scenario = data["scenario"]
    require(data["format"] == "soft-glass.journey/1" and scenario["contractVersion"] in {"1.0", "1.1", "1.2"}
            and scenario["schemaVersion"] == 1, "Unsupported journey contract")
    page = preview.read_bytes()
    compiled, _ = json.JSONDecoder().raw_decode(page.split(MARKER, 1)[1].decode("utf-8"))
    ident = scenario["id"]
    require(folder.name == ident and compiled["scenario"]["id"] == ident, "Journey ID mismatch")
    require(compiled["beatIds"] == [b["id"] for b in scenario["beats"]], "Preview beat IDs mismatch")
    require([b[2] for b in compiled["beats"]] == [b.get("speaker") for b in scenario["beats"]], "Preview speakers mismatch")
    require(compiled.get("beatKinds", ["dialogue"] * len(compiled["beats"])) == [b.get("kind", "dialogue") for b in scenario["beats"]], "Preview beat kinds mismatch")
    require([b[3] for b in compiled["beats"]] == [b["text"] for b in scenario["beats"]], "Preview dialogue mismatch")
    require(compiled["scenario"]["events"] == scenario["events"], "Preview events mismatch")
    require(compiled["scenario"].get("speechBubble") == scenario.get("speechBubble"), "Preview speech mode mismatch")
    apply_visual_package(page, folder, ident)
    manifest = json.loads((folder / "visual-manifest.json").read_text(encoding="utf-8"))
    paths = [journey, folder / "visual-manifest.json"]
    paths += [folder / "scenes" / (f"{i['id']}-r{i['revision']}.webp") for i in manifest["images"]]
    expected = {journey, folder / "visual-manifest.json", folder / "scenes"}
    sidecar = folder / "journey.process-links.json"
    if sidecar.exists() or sidecar.is_symlink():
        require(not sidecar.is_symlink(), "Process links symlink forbidden")
        links = json.loads(read_limited(sidecar, 256 * 1024))
        require(links.get("format") == "soft-glass.process-links/2" and links.get("journeyId") == ident,
                "Invalid formal process links identity")
        require([row["beatId"] for row in links["scenes"]] == compiled["beatIds"], "Formal process links beat mismatch")
        expected.add(sidecar)
    require(set(folder.iterdir()) == expected, "Unexpected package files")
    require(set((folder / "scenes").iterdir()) == set(paths[2:]), "Unexpected scene files")
    image_count = len(paths) - 2
    if sidecar in expected:
        paths.append(sidecar)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", ZIP_DEFLATED) as z:
        for path in sorted(paths):
            z.write(path, ident + "/" + path.relative_to(folder).as_posix())
    print(json.dumps({"status":"visual-package-validated", "journeyId":ident, "images":image_count,
                      "zip":str(output), "siteBuild":"not-run", "visualAcceptance":"external"}, ensure_ascii=False))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--preview",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a = p.parse_args()
    package(a.folder.resolve(), a.preview.resolve(), a.output.resolve())
