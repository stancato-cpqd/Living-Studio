"""Exercise the static preview with another process and a different activity structure."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.process_studio.adapter import ProcessInputError
from tools.process_studio.preview import build_preview
from tools.process_studio.test_adapter import document


class PreviewTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source.json"
        self.output = self.root / "preview"

        data = document()
        blocks = data["estrutura"]["blocos"]
        data["estrutura"]["secoes"][0]["bloco_ids"].append("desfecho")
        blocks["desfecho"] = {
            "id": "desfecho", "secao_id": "reservas", "tipo": "paragrafo",
            "texto": 'Registrar <script>alert("texto")</script> como exemplo.',
        }
        macro = data["catalogo"]["macroatividades"][0]
        macro["nome"] = "Organizar empréstimos"
        macro["subatividades"][0]["nome"] = "Entrar na fila"
        macro["subatividades"].append({"id": "DEVOLVER", "nome": "Receber a devolução"})
        artifact = data["catalogo"]["artefatos"][0]
        artifact.update(nome="Pedido de empréstimo", conteudo_minimo=["Identificador do pedido"])
        data["indices_semanticos"]["macroatividades"] = [{
            "macroatividade_id": "FILA",
            "secao_id": "reservas",
            "objetivo_bloco_ids": ["regra"],
            "subatividades": [
                {"atividade_id": "ENTRAR", "conteudo_bloco_ids": ["desfecho", "fluxo"]},
                {"atividade_id": "DEVOLVER", "conteudo_bloco_ids": ["desfecho"]},
            ],
        }]
        self.source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_generates_only_the_selected_slice_with_relative_links(self):
        index = build_preview(self.source, self.output, "FILA", "ENTRAR")
        self.assertEqual(index.relative_to(self.output).as_posix(), "processes/emprestimos/2.0/index.html")
        macro = (index.parent / "macroatividades/FILA.html").read_text(encoding="utf-8")
        activity = (index.parent / "atividades/ENTRAR.html").read_text(encoding="utf-8")
        artifact = (index.parent / "artefatos/PEDIDO.html").read_text(encoding="utf-8")
        self.assertIn('href="macroatividades/FILA.html"', index.read_text(encoding="utf-8"))
        self.assertIn('href="../atividades/ENTRAR.html"', macro)
        self.assertNotIn("DEVOLVER", macro)
        self.assertIn('href="../artefatos/PEDIDO.html" id="PEDIDO"', activity)
        self.assertIn("&lt;script&gt;", activity)
        self.assertNotIn('<script>alert("texto")</script>', activity)
        self.assertNotIn("Regra histórica", activity)
        self.assertIn('href="../atividades/ENTRAR.html#PEDIDO"', artifact)
        self.assertIn("Identificador do pedido", artifact)
        self.assertTrue((self.output / "processes/static/theme.js").is_file())
        self.assertEqual(list(self.output.rglob("*.json")), [])

    def test_activity_without_artifacts_is_navigable(self):
        index = build_preview(self.source, self.output, "FILA", "DEVOLVER")
        activity = (index.parent / "atividades/DEVOLVER.html").read_text(encoding="utf-8")
        self.assertIn("Nenhum artefato vinculado", activity)
        self.assertFalse((index.parent / "artefatos").exists())

    def test_invalid_selection_leaves_output_absent(self):
        with self.assertRaisesRegex(ProcessInputError, "atividade INEXISTENTE"):
            build_preview(self.source, self.output, "FILA", "INEXISTENTE")
        self.assertFalse(self.output.exists())

    def test_existing_output_is_preserved(self):
        self.output.mkdir()
        existing = self.output / "sentinel"
        existing.write_text("preservado", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            build_preview(self.source, self.output, "FILA", "ENTRAR")
        self.assertEqual(list(self.output.iterdir()), [existing])


if __name__ == "__main__":
    unittest.main()
