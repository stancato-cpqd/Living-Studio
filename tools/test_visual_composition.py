"""Structural contract and baseline extraction tests (synthetic, no visual approval)."""
import base64
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from jsonschema import Draft202012Validator
from visual_baseline_audit import decode_page, extract

ROOT = Path(__file__).resolve().parents[1]
SHA = "a" * 64
REF = {"journeyId": "fixture", "sceneId": "architecture", "sha256": SHA}
ASSET = {"id": "background", "sha256": SHA, "mimeType": "image/webp", "width": 100, "height": 100}
RECT = {"x": 0.1, "y": 0.2, "w": 0.4, "h": 0.6}
SLOT = {"id": "left", "rect": RECT, "depth": 1, "postures": ["standing"], "orientations": ["front"]}
VARIANT = {"id": "standing-neutral", "assetId": "character", "posture": "standing", "pose": "neutral", "expression": "neutral", "orientation": "front", "framings": ["full-body"], "speechAnchor": {"x": 0.5, "y": 0.1}}
FIXTURE = {"compositionVersion": "0.1-draft", "catalog": {"version": "fixture-1", "assets": [ASSET, dict(ASSET, id="character")], "characters": [{"id": "architect", "references": [REF], "variants": [VARIANT]}], "scenes": [{"id": "architecture", "references": [REF], "views": [{"framing": "full-body", "backgroundAssetId": "background", "minParticipants": 0, "maxParticipants": 1, "slots": [SLOT], "foreground": []}]}]}, "beats": [{"beatId": "B-001", "sceneId": "architecture", "framing": "full-body", "cast": [{"characterId": "architect", "slotId": "left", "variantId": "standing-neutral"}]}]}


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = json.loads((ROOT / "contracts/visual-composition/composition.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(schema)

    def test_valid(self):
        self.validator.validate(FIXTURE)
        sample = copy.deepcopy(FIXTURE)
        sample["beats"][0]["cast"] = []
        self.validator.validate(sample)

    def test_invalid(self):
        cases = []
        for field, value in (("posture", "invalid"), ("id", "../bad"), ("orientation", "invalid"), ("assetId", "https://example.org/a.png")):
            sample = copy.deepcopy(FIXTURE)
            sample["catalog"]["characters"][0]["variants"][0][field] = value
            cases.append(sample)
        sample = copy.deepcopy(FIXTURE)
        sample["beats"][0]["cast"][0]["pose"] = "arbitrary"
        cases.append(sample)
        sample = copy.deepcopy(FIXTURE)
        sample["compositionVersion"] = "1.0"
        cases.append(sample)
        for sample in cases:
            with self.subTest(sample=sample):
                self.assertFalse(self.validator.is_valid(sample))


class AuditTests(unittest.TestCase):
    def fixture(self):
        raw = b"synthetic bytes for extraction only"
        uri = "data:image/webp;base64," + base64.b64encode(raw).decode()
        data = {"scenes": {"architecture": uri}, "cast": [{"id": "architect", "body": uri, "avatar": uri}], "beatIds": ["B-001"], "beatDimensions": [{"scene": "architecture"}], "presentation": {"anchors": {"architecture": {"architect": [0, 0, 0, 0, 1, 1]}}}}
        return raw, data

    def test_extract(self):
        raw, data = self.fixture()
        page = b"<html><script>const DATA=" + json.dumps(data).encode() + b";</script></html>"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "output"
            result = extract(decode_page(page), root)
            self.assertEqual(result["images"]["scenes/architecture"], hashlib.sha256(raw).hexdigest())
            self.assertEqual((root / "scenes/architecture.webp").read_bytes(), raw)
            self.assertEqual(result["beats"], [{"id": "B-001", "scene": "architecture"}])
            self.assertEqual(len(result["images"]), 3)

    def test_unknown_scene(self):
        _, data = self.fixture()
        data["beatDimensions"][0]["scene"] = "unknown"
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            extract(data, Path(tmp) / "output")

    def test_unsafe_id(self):
        _, data = self.fixture()
        data["cast"][0]["id"] = "../escape"
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            extract(data, Path(tmp) / "output")

    def test_bad_html(self):
        with self.assertRaises(ValueError):
            decode_page(b"<html></html>")


if __name__ == "__main__":
    unittest.main(verbosity=2)
