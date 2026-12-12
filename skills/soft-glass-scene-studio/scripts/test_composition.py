"""Synthetic structural tests; no visual acceptance."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from check_composition import check, digest, references


class SceneTests(unittest.TestCase):
    def test_references(self):
        self.assertEqual(len(references()[1]), 6)

    def test_package(self):
        manifest, refs = references()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "images").mkdir()
            bg = root / "images/background.png"
            fg = root / "images/table.png"
            Image.new("RGB", (16, 9), "blue").save(bg)
            im = Image.new("RGBA", (8, 8))
            im.putpixel((3, 3), (255, 255, 255, 255))
            im.save(fg)
            for name in ("identity.md", "qa.md"):
                (root / name).write_text("synthetic")
            def asset(ident, path, w, h):
                return {"id": ident, "sha256": digest(path), "mimeType": "image/png", "width": w, "height": h}
            rect = {"x": 0.1, "y": 0.2, "w": 0.3, "h": 0.5}
            data = {"format": "soft-glass.scene-composition-draft/1", "compositionVersion": "0.1-draft", "revision": 1, "scene": {"id": "architecture", "references": [{"journeyId": manifest["journeys"][0], "sceneId": "architecture", "sha256": refs["architecture"]}], "views": [{"framing": "medium-open", "backgroundAssetId": "bg", "minParticipants": 0, "maxParticipants": 1, "slots": [{"id": "left", "rect": rect, "depth": 1, "postures": ["seated"], "orientations": ["front"]}], "foreground": [{"assetId": "table", "rect": rect, "depth": 2}]}]}, "assets": [asset("bg", bg, 16, 9), asset("table", fg, 8, 8)], "files": {"bg": "images/background.png", "table": "images/table.png"}}
            def run(sample):
                (root / "scene-composition.json").write_text(json.dumps(sample))
                return check(root)
            self.assertTrue(run(data)["valid"])
            for change in (
                lambda x: x["scene"]["views"][0].update(maxParticipants=2),
                lambda x: x["scene"]["views"][0]["foreground"].append(copy.deepcopy(x["scene"]["views"][0]["foreground"][0])),
                lambda x: x["scene"]["views"][0]["foreground"][0].update(depth=1),
                lambda x: x["scene"]["views"][0]["slots"][0]["rect"].update(x=0.9),
                lambda x: x["scene"]["views"][0].update(backgroundAssetId="missing"),
                lambda x: x["scene"]["references"][0].update(sha256="0"*64),
                lambda x: x["files"].update(bg="../unsafe.png"),
                lambda x: x.update(status="approved"),
            ):
                sample = copy.deepcopy(data)
                change(sample)
                with self.subTest(sample=sample), self.assertRaises(Exception):
                    run(sample)


if __name__ == "__main__":
    unittest.main(verbosity=2)
