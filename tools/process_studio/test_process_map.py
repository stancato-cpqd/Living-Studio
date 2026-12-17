"""Validate that the presentation profile, rather than the reader, defines the map."""

import base64
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.process_studio.adapter import ProcessInputError
from tools.process_studio.reader import build_reader
from tools.process_studio.test_adapter import document


ILLUSTRATION = base64.b64decode("UklGRh4AAABXRUJQVlA4TBEAAAAvAAAAAAfQqOZ1uf+BiOh/AAA=")


class ProcessMapTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "process.json"
        self.profile_path = self.root / "map.json"
        (self.root / "render.webp").write_bytes(ILLUSTRATION)

        data = document()
        data["estrutura"]["navegacao"][0]["titulo"] = "Operação"
        data["estrutura"]["secoes"][0]["titulo"] = "Reservas"
        data["estrutura"]["secoes"].append({"id": "entrega", "titulo": "Devolução", "bloco_ids": []})
        data["catalogo"]["macroatividades"][0]["nome"] = "Reservar a publicação"
        data["catalogo"]["macroatividades"][0]["subatividades"][0]["nome"] = "Registrar reserva"
        data["catalogo"]["macroatividades"].append({"id": "ENTREGA", "nome": "Receber a publicação", "subatividades": []})
        data["catalogo"]["artefatos"][0]["nome"] = "Pedido de empréstimo"
        data["indices_semanticos"]["macroatividades"] = [
            {"macroatividade_id": "FILA", "secao_id": "reservas", "objetivo_bloco_ids": ["regra"],
             "subatividades": [{"atividade_id": "ENTRAR", "heading_bloco_id": "regra"}]},
            {"macroatividade_id": "ENTREGA", "secao_id": "entrega", "objetivo_bloco_ids": [], "subatividades": []},
        ]
        self.source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        stations = [
            {"macroatividade_id": key, "label": name, "x": x, "y": y, "width": 20,
             "illustration": "render.webp", "sha256": sha256(ILLUSTRATION).hexdigest()}
            for key, name, x, y in (("FILA", "Fila", 75, 60), ("ENTREGA", "Devolução", 25, 95))
        ]
        self.profile = {
            "schema_version": 1, "processo": {"id": "emprestimos", "versao": "2.0"},
            "proveniencia": {"origem": "Diagrama de teste", "nota": "Conexão ilustrativa."},
            "world": {"width": 100, "height": 100}, "rig_artboard": [1, 1], "effects_artboard": [1, 1],
            "stations": stations,
            "edges": [{"from": "FILA", "to": "ENTREGA", "path": "M75 60L25 75", "bidirectional": True}],
        }

    def build(self, directory):
        self.profile_path.write_text(json.dumps(self.profile), encoding="utf-8")
        return build_reader(self.source, self.root / directory, self.profile_path)

    def test_uses_profile_geometry_and_links_to_the_source_sections(self):
        index = self.build("with-map")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertIn('data-from="FILA" data-to="ENTREGA"', page)
        self.assertIn('d="M75 60L25 75" marker-end="url(#map-arrow)" marker-start="url(#map-arrow)"', page)
        self.assertIn("--x:75.000000%;--y:60.000000%;--w:20.000000%", page)
        self.assertIn('href="secoes/reservas.html"', page)
        self.assertIn('aria-label="FILA · Reservar a publicação"', page)
        self.assertIn('href="secoes/entrega.html"', page)
        self.assertEqual((index.parent / "mapa-assets/FILA.webp").read_bytes(), ILLUSTRATION)
        self.assertIn('href="mapa.html"', index.read_text(encoding="utf-8"))

    def test_map_is_optional_in_the_normal_reader(self):
        index = build_reader(self.source, self.root / "without-map")
        self.assertFalse((index.parent / "mapa.html").exists())
        self.assertNotIn('href="mapa.html"', index.read_text(encoding="utf-8"))

    def test_rejects_edges_without_a_station(self):
        self.profile["edges"][0]["to"] = "INEXISTENTE"
        with self.assertRaisesRegex(ProcessInputError, "/edges/0.*INEXISTENTE"):
            self.build("broken")
        self.assertFalse((self.root / "broken").exists())

    def test_rejects_profile_for_another_process_revision(self):
        self.profile["processo"]["versao"] = "3.0"
        with self.assertRaisesRegex(ProcessInputError, "outro processo ou versão"):
            self.build("broken")

    def test_rejects_artwork_outside_the_profile_directory(self):
        self.profile["stations"][0]["illustration"] = "../outside.webp"
        with self.assertRaisesRegex(ProcessInputError, "WebP relativo"):
            self.build("broken")

    def test_rejects_path_markup_in_a_connection(self):
        self.profile["edges"][0]["path"] = 'M10 10"/>'
        with self.assertRaisesRegex(ProcessInputError, "trajetória SVG inválida"):
            self.build("broken")


if __name__ == "__main__":
    unittest.main()
