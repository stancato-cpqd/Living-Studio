"""Synthetic sidecar with real journey beats; not visual candidate."""
import copy
import json
from pathlib import Path
import sys
import unittest
from jsonschema.exceptions import ValidationError
from validate_composition import validate

ROOT = Path(__file__).resolve().parents[1]
JOURNEY = Path(sys.argv.pop(1))

class IntegrationTests(unittest.TestCase):
    def test_sidecar(self):
        package = json.loads(JOURNEY.read_text())
        plan = json.loads((ROOT / "examples/composition.synthetic-test.json").read_text())
        self.assertEqual(validate(package, plan)["beats"], 3)
        sample = copy.deepcopy(plan)
        sample["beats"][0]["objects"] = []
        with self.assertRaises(ValidationError):
            validate(package, sample)
        for change in (
            lambda x: x["beats"][0].update(beatId="missing"),
            lambda x: x["beats"][0]["cast"].pop(0),
            lambda x: x["beats"][0]["cast"][1].update(slotId="left"),
            lambda x: x["beats"][0]["cast"][0].update(variantId="missing"),
            lambda x: x["catalog"]["scenes"][0]["views"][0]["slots"][0].update(postures=["seated"]),
            lambda x: x["catalog"]["scenes"][0]["views"][0].update(backgroundAssetId="missing"),
        ):
            sample = copy.deepcopy(plan)
            change(sample)
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                validate(package, sample)

if __name__ == "__main__":
    unittest.main(verbosity=2)
