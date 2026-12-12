"""Synthetic tests; generated geometry is not a candidate visual."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from check_composition import check, digest, references


class CompositionTests(unittest.TestCase):
    def test_reference_hashes(self):
        _, refs = references()
        self.assertEqual(len(refs), 28)

    def test_candidate_and_rejections(self):
        manifest, refs = references()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "images").mkdir()
            path = root / "images/standing.png"
            im = Image.new("RGBA", (8, 8))
            im.putpixel((3, 3), (255, 255, 255, 255))
            im.save(path)
            for name in ("identity.md", "qa.md"):
                (root / name).write_text("synthetic test")
            data = {"format": "soft-glass.character-composition-draft/1", "compositionVersion": "0.1-draft", "revision": 1, "role": "architect", "character": {"id": "architect", "references": [{"journeyId": manifest["journeys"][0], "sceneId": "architecture", "sha256": refs["scenes/architecture"]}], "variants": [{"id": "standing", "assetId": "sprite", "posture": "standing", "pose": "neutral", "expression": "neutral", "orientation": "front", "framings": ["full-body"], "speechAnchor": {"x": 0.5, "y": 0.2}}]}, "assets": [{"id": "sprite", "sha256": digest(path), "mimeType": "image/png", "width": 8, "height": 8}], "files": {"sprite": "images/standing.png"}}
            def run(sample):
                (root / "character-composition.json").write_text(json.dumps(sample))
                return check(root)
            self.assertTrue(run(data)["valid"])
            for mutate in (
                lambda x: x["character"]["variants"][0].update(assetId="missing"),
                lambda x: x["character"]["references"][0].update(sha256="0"*64),
                lambda x: x["assets"][0].update(width=9),
                lambda x: x["files"].update(sprite="../outside.png"),
                lambda x: x["character"].update(id="ai-agent"),
                lambda x: x.update(status="approved"),
            ):
                sample = copy.deepcopy(data)
                mutate(sample)
                with self.subTest(sample=sample), self.assertRaises(Exception):
                    run(sample)


if __name__ == "__main__":
    unittest.main(verbosity=2)
