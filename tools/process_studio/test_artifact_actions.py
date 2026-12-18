"""Regression coverage for operation badges and the published process catalog."""
from pathlib import Path
import unittest

from tools.process_studio.adapter import read_process
from tools.process_studio.preview import artifact_actions
from tools.process_studio.reader import ProcessReader
from tools.process_studio.playbook import phase_detail

SOURCE = Path(__file__).resolve().parents[2] / "process-content/0.12/process.json"


class ArtifactActionsTests(unittest.TestCase):
    def test_legacy_and_explicit_operations(self):
        artifact = {"interacoes": [
            {"atividade_id": "A.1", "papeis_fluxo": ["intermediario"]},
            {"atividade_id": "A.2", "ocorrencias": [
                {"operacoes": ["P", "C", "C"], "por_operacao": [{"operacao": "A"}]},
                {"operacoes": ["U", "V", "F"]},
            ]},
        ]}
        self.assertEqual(artifact_actions(artifact, "A.1"), [("Ação não especificada", "unspecified")])
        self.assertEqual([name for name, _ in artifact_actions(artifact, "A.2")],
                         ["Consultado", "Criado", "Atualizado", "Validado", "Concluído", "Publicado"])
        artifact["interacoes"][1]["ocorrencias"] = [{"operacoes": ["P"]}]
        self.assertEqual(artifact_actions(artifact, "A.2"), [("Publicado", "published")])

    def test_all_current_artifact_links_have_declared_actions_and_context_precedes_artifacts(self):
        model, report = read_process(SOURCE)
        reader = ProcessReader(model)
        count = 0
        for macro in reader.macro_index.values():
            row = reader.sections[macro["secao_id"]]
            ordered = reader.section_block_order(row)
            self.assertCountEqual(ordered, row["bloco_ids"])
            for activity in macro["subatividades"]:
                key = activity["atividade_id"]
                ids = reader.activity_block_order(activity["conteudo_bloco_ids"])
                self.assertCountEqual(ids, activity["conteudo_bloco_ids"])
                flow = next(k for k in ids if reader.blocks[k].get("modo") == "fluxo_subatividade")
                for prefix in ("Aplicabilidade:", "Apoio AI-Assisted:"):
                    context = next(k for k in ids if reader.blocks[k].get("texto", "").startswith(prefix))
                    self.assertLess(ids.index(context), ids.index(flow))
                    self.assertLess(ordered.index(context), ordered.index(flow))
                for link in reader.activities[key].get("fluxo_artefatos", []):
                    artifact = reader.artifacts[link["artefato_id"]]
                    actions = artifact_actions(artifact, key, reader.operations)
                    self.assertTrue(actions)
                    self.assertNotIn("unspecified", [tone for _, tone in actions], (key, artifact["nome"]))
                    count += 1
        self.assertEqual(count, report["vinculos_atividade_artefato"])

    def test_discovery_render_uses_source_operations_and_preserves_links(self):
        model, _ = read_process(SOURCE)
        reader = ProcessReader(model)
        html = phase_detail(reader, "D", 1, 7)
        part = html.split('data-search-activity="D.1"', 1)[1].split("</details></li>", 1)[0]
        self.assertLess(part.index(">Aplicabilidade<"), part.index(">AI-Assisted<"))
        self.assertLess(part.index(">AI-Assisted<"), part.index('class="artifact-heading"'))
        self.assertNotIn("Intermediário", part)
        for key, labels in {
            "ART-001": ["Consultado"],
            "ART-002": ["Consultado", "Atualizado", "Validado"],
            "ART-004": ["Criado", "Atualizado"],
            "ART-011": ["Criado"],
        }.items():
            item = part.split(f"artefatos/{key}.html", 1)[1].split("</li>", 1)[0]
            for name in labels:
                self.assertIn(f">{name}</span>", item)
            self.assertEqual(item.count('class="artifact-action '), len(labels))


if __name__ == "__main__":
    unittest.main()
