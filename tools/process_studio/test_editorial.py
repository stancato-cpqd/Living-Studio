"""Regression coverage for reader-only corrections and published process sources."""
from copy import deepcopy
from pathlib import Path
import json
import unittest

from tools.process_studio.adapter import ProcessInputError, read_process
from tools.process_studio.editorial import apply_editorial

ROOT = Path(__file__).resolve().parents[2] / "process-content"


class EditorialTests(unittest.TestCase):
    def test_exact_replacements_and_atomic_validation(self):
        model = {
            "processo": {"id": "P", "versao_proposta": "27.1.0"},
            "estrutura": {"blocos": {
                "ref": {"tipo": "referencia_estruturada", "descricao": "Nota de autoria"},
                "p": {"tipo": "paragrafo", "texto": "Regra. Nota.", "trechos": [{"texto": "Regra. Nota."}]},
            }},
            "catalogo": {"templates": {"lista": [{"id": "T", "referencia": "Referência antiga"}]}},
        }
        profile = {
            "processId": "P", "processVersion": "27.1.0", "description": "Teste",
            "descriptions": [{"id": "ref", "expected": "Nota de autoria", "replacement": None}],
            "paragraphs": [{"id": "p", "expected": "Regra. Nota.", "replacement": "Regra."}],
            "templateReferences": [{"id": "T", "expected": "Referência antiga", "replacement": "Referência"}],
        }
        for invalid in (
            dict(profile, processVersion="27.2.0"),
            dict(profile, descriptions=profile["descriptions"] * 2),
            dict(profile, paragraphs=[dict(profile["paragraphs"][0], expected="Outro texto")]),
            dict(profile, paragraphs=[dict(profile["paragraphs"][0], replacement=None)]),
            dict(profile, templateReferences=[dict(profile["templateReferences"][0], id="missing")]),
        ):
            original = deepcopy(model)
            with self.assertRaises(ProcessInputError):
                apply_editorial(model, invalid)
            self.assertEqual(model, original)
        self.assertEqual(apply_editorial(model, profile), 3)
        self.assertNotIn("descricao", model["estrutura"]["blocos"]["ref"])
        self.assertEqual(model["estrutura"]["blocos"]["p"]["trechos"], [{"texto": "Regra."}])
        self.assertEqual(model["catalogo"]["templates"]["lista"][0]["referencia"], "Referência")

    def test_all_existing_profiles_are_applied_to_immutable_sources(self):
        for path in sorted((ROOT / "editorial").glob("*.json")):
            with self.subTest(version=path.stem):
                raw = (ROOT / path.stem / "process.json").read_bytes()
                source = json.loads(raw)
                profile = json.loads(path.read_text())
                model, report = read_process(ROOT / path.stem / "process.json")
                blocks = model["estrutura"]["blocos"]
                for group, field in (("descriptions", "descricao"), ("paragraphs", "texto")):
                    for entry in profile[group]:
                        key = entry["id"]
                        self.assertEqual(source["estrutura"]["blocos"][key][field], entry["expected"])
                        self.assertEqual(blocks[key].get(field), entry["replacement"])
                for entry in profile["templateReferences"]:
                    actual = next(row for row in model["catalogo"]["templates"]["lista"] if row["id"] == entry["id"])
                    self.assertEqual(actual["referencia"], entry["replacement"])
                self.assertEqual(report["correcoes_editoriais"], sum(len(profile[k]) for k in (
                    "descriptions", "paragraphs", "templateReferences")))
                self.assertEqual(model["catalogo"]["macroatividades"], source["catalogo"]["macroatividades"])
                self.assertEqual(model["catalogo"]["papeis"], source["catalogo"]["papeis"])
                for actual, before in zip(model["catalogo"]["artefatos"], source["catalogo"]["artefatos"], strict=True):
                    self.assertEqual(actual["interacoes"], before["interacoes"])
                self.assertEqual((ROOT / path.stem / "process.json").read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
