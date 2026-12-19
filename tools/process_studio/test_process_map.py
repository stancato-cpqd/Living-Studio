"""Exercise catalog-driven layout and optional local artwork."""

import base64
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.process_studio.adapter import ProcessInputError
from tools.process_studio.process_map import build_map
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

    def test_uses_catalog_geometry_and_links_to_the_source_sections(self):
        index = self.build("with-map")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertIn('data-from="FILA" data-to="ENTREGA"', page)
        self.assertIn('d="M176 254 C176 282 244 282 244 310"', page)
        self.assertNotIn("M75 60L25 75", page)
        self.assertNotIn("marker-start", page)
        self.assertIn("--x:41.904762%", page)
        self.assertIn("Reservar a publicação", page)
        self.assertIn('href="secoes/reservas.html"', page)
        self.assertIn('aria-label="FILA · Reservar a publicação"', page)
        self.assertIn('href="secoes/entrega.html"', page)
        self.assertEqual((index.parent / "mapa-assets/FILA.webp").read_bytes(), ILLUSTRATION)
        self.assertIn('href="indice.html"', index.read_text(encoding="utf-8"))

    def test_playbook_groups_perspectives_and_references(self):
        index = self.build("directory")
        page = index.read_text(encoding="utf-8")
        perspectives = page.split('<div class="playbook-perspectives">', 1)[1].split(
            '<h2 id="playbook-references-title">', 1)[0]
        self.assertEqual(perspectives.count('class="playbook-card '), 2)
        self.assertIn("Papéis e responsabilidades", perspectives)
        self.assertIn("Artefatos", perspectives)
        self.assertNotIn("Glossário", perspectives)
        self.assertIn("artifact-gallery.webp", perspectives)
        references = page.split('<nav class="playbook-context-links"', 1)[1].split("</nav>", 1)[0]
        for label in ("Glossário", "Documentação do processo"):
            self.assertIn(label, references)
        self.assertEqual(references.count('class="playbook-reference-label"'), 2)
        self.assertNotIn("Visão geral", references)
        self.assertNotIn("Fluxo e regras", references)
        self.assertIn('data-map-library-open="playbook-book"', references)
        self.assertIn('href="glossario.html"', references)
        self.assertIn('href="indice.html"', references)
        self.assertIn("data-document-navigation", references)
        classic = (index.parent / "indice.html").read_text(encoding="utf-8")
        self.assertIn('class="studio-tab studio-map-return" href="index.html"', classic)
        self.assertIn("Consultar fluxo operacional completo", classic)
        self.assertNotIn("playbook-home", classic)
        self.assertTrue(any(index.parent.rglob("artifact-gallery.webp")) or
                        any(self.root.rglob("artifact-gallery.webp")))

    def test_map_is_generated_without_an_artwork_profile(self):
        index = build_reader(self.source, self.root / "without-artwork")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertIn('href="indice.html"', index.read_text(encoding="utf-8"))
        self.assertIn('data-from="FILA" data-to="ENTREGA"', page)
        self.assertEqual(page.count('class="scene scene-placeholder"'), 2)

    def test_catalog_changes_only_require_editing_the_process_json(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        data["processo"]["versao_proposta"] = "2.1"
        data["catalogo"]["macroatividades"].insert(1, {"id": "NOVA", "nome": "Nova etapa", "subatividades": []})
        data["catalogo"]["macroatividades"].pop()
        data["indices_semanticos"]["macroatividades"].pop()
        self.source.write_text(json.dumps(data), encoding="utf-8")
        index = self.build("changed")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertIn('data-from="FILA" data-to="NOVA"', page)
        self.assertIn('href="#estacao-NOVA"', page)
        self.assertIn("Nova etapa", page)
        self.assertNotIn('data-station="ENTREGA"', page)
        self.assertEqual(page.count('class="scene scene-placeholder"'), 1)
        self.assertTrue((index.parent / "mapa-assets/FILA.webp").exists())
        self.assertFalse((index.parent / "mapa-assets/ENTREGA.webp").exists())

    def test_explicit_transitions_render_branches_returns_and_loops_only(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        data["catalogo"]["macroatividades"].append({"id": "TRIAGEM", "nome": "Triagem", "subatividades": []})
        data["catalogo"]["transicoes_macroatividades"] = [
            ["FILA", "ENTREGA"], ["FILA", "TRIAGEM"], ["TRIAGEM", "FILA"], ["ENTREGA", "ENTREGA"],
        ]
        self.source.write_text(json.dumps(data), encoding="utf-8")
        index = self.build("transitions")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertIn('class="map-edge" data-from="FILA" data-to="ENTREGA"', page)
        self.assertIn('class="map-edge" data-from="FILA" data-to="TRIAGEM"', page)
        self.assertIn('class="map-edge map-edge--return" data-from="TRIAGEM" data-to="FILA"', page)
        self.assertIn('class="map-edge map-edge--return" data-from="ENTREGA" data-to="ENTREGA"', page)
        self.assertNotIn('data-from="ENTREGA" data-to="TRIAGEM"', page)
        self.assertIn("As setas seguem as transições declaradas no JSON.", page)
        self.assertTrue((index.parent / "mapa-assets/FILA.webp").exists())

    def test_empty_transition_list_leaves_stations_disconnected(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        data["catalogo"]["transicoes_macroatividades"] = []
        self.source.write_text(json.dumps(data), encoding="utf-8")
        index = self.build("disconnected")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertNotIn('data-from=', page)
        self.assertIn('data-station="FILA"', page)
        self.assertIn('data-station="ENTREGA"', page)

    def test_invalid_explicit_transitions_fail_with_the_json_path(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        cases = [
            ([["FILA", "OUTRA"]], "referência sem destino"),
            ([["FILA", "ENTREGA"], ["FILA", "ENTREGA"]], "transição duplicada"),
            ([["FILA"]], "esperado um par"),
            (None, "esperada uma lista"),
        ]
        for transitions, message in cases:
            with self.subTest(transitions=transitions):
                data["catalogo"]["transicoes_macroatividades"] = transitions
                self.source.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaisesRegex(ProcessInputError, "/catalogo/transicoes_macroatividades.*" + message):
                    self.build("invalid")

    def test_parallel_rows_join_neighboring_rows_without_linking_members(self):
        keys = ["D", "A", "P", "S", "I", "V", "R"]
        macros = {key: {"nome": key} for key in keys}
        layout, _ = build_map(macros, "sample", parallel_groups=[["P", "A"], ["I", "V"]])
        stations = {station["macroatividade_id"]: station for station in layout["stations"]}
        self.assertEqual([group["members"] for group in layout["parallel_rows"]], [("A", "P"), ("I", "V")])
        for left, right in [("A", "P"), ("I", "V")]:
            self.assertEqual(stations[left]["y"], stations[right]["y"])
            self.assertGreater(stations[right]["x"] - stations[left]["x"], stations[left]["width"])
        self.assertEqual([(edge["from"], edge["to"]) for edge in layout["edges"]], [
            ("D", "A"), ("D", "P"), ("A", "S"), ("P", "S"),
            ("S", "I"), ("S", "V"), ("I", "R"), ("V", "R"),
        ])

    def test_parallel_group_keeps_explicit_transitions_and_renders_its_members(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        data["catalogo"]["grupos_paralelos_macroatividades"] = [["FILA", "ENTREGA"]]
        data["catalogo"]["transicoes_macroatividades"] = [["ENTREGA", "FILA"]]
        self.source.write_text(json.dumps(data), encoding="utf-8")
        index = self.build("parallel-explicit")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertIn('class="map-parallel-band"', page)
        self.assertIn('Receber a publicação</li>', page)
        self.assertIn('data-from="ENTREGA" data-to="FILA"', page)
        self.assertNotIn('data-from="FILA"', page)
        self.assertTrue((index.parent / "mapa-assets/FILA.webp").exists())

    def test_invalid_parallel_groups_report_the_catalog_path(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        for groups, error in [
            ([["FILA"]], "pelo menos duas"),
            ([["FILA", "INEXISTENTE"]], "referência sem destino"),
            ([["FILA", "ENTREGA"], ["ENTREGA", "FILA"]], "macroatividade repetida"),
        ]:
            with self.subTest(groups=groups):
                data["catalogo"]["grupos_paralelos_macroatividades"] = groups
                self.source.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaisesRegex(ProcessInputError, "/catalogo/grupos_paralelos_macroatividades.*" + error):
                    self.build("invalid-parallel")

    def test_operational_rules_link_to_sources_and_style_a_same_row_return(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        catalog = data["catalogo"]
        catalog["grupos_paralelos_macroatividades"] = [["FILA", "ENTREGA"]]
        catalog["transicoes_macroatividades"] = [["ENTREGA", "FILA"], ["FILA", "ENTREGA"]]
        catalog["regras_mapa_macroatividades"] = [
            {"macroatividade_id": "FILA", "tipo": "condicional", "titulo": "Quando necessário",
             "descricao": "Reutilizar recursos.", "bloco_id": "regra"},
            {"macroatividade_id": "ENTREGA", "tipo": "retorno", "titulo": "Retestar",
             "descricao": "Corrigir e verificar.", "bloco_id": "regra", "macro_ids": ["FILA"]},
        ]
        self.source.write_text(json.dumps(data), encoding="utf-8")
        index = self.build("rules")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        home = index.read_text(encoding="utf-8").split('id="documentacao"', 1)[0]
        self.assertNotIn('data-rule-badge=', home)
        self.assertNotIn('map-edge--return', home)
        self.assertIn('data-rule-badge="condicional"', page)
        self.assertIn('class="map-edge map-edge--return map-edge--conditional" data-from="ENTREGA"', page)
        self.assertIn('href="secoes/reservas.html#regra">Ver referência no processo', page)
        self.assertIn('data-station-open href="secoes/reservas.html"', page)

    def test_operational_rules_need_active_sources_and_declared_returns(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        catalog = data["catalogo"]
        rule = {"macroatividade_id": "ENTREGA", "tipo": "retorno", "titulo": "Retestar",
                "descricao": "Corrigir e verificar.", "bloco_id": "regra", "macro_ids": ["FILA"]}
        catalog["regras_mapa_macroatividades"] = [rule]
        self.source.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ProcessInputError, "retorno sem transição declarada"):
            self.build("missing-return")
        catalog["transicoes_macroatividades"] = [["ENTREGA", "FILA"]]
        rule["bloco_id"] = "inexistente"
        self.source.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ProcessInputError, "bloco_id.*referência sem destino"):
            self.build("missing-rule-source")

    def test_main_flow_renders_only_its_declared_sequence_and_moves_support_aside(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        data["indices_semanticos"]["flight_levels"] = [{"id": "FL1", "secao_id": "reservas"}]
        data["catalogo"]["fluxo_principal_mapa"] = {
            "etapas": [{"tipo": "subprocesso", "flight_level_id": "FL1", "titulo": "Operação",
                        "etapas": [{"macroatividade_id": "FILA"}]}],
            "apoio": ["ENTREGA"],
        }
        self.source.write_text(json.dumps(data), encoding="utf-8")
        index = self.build("main-flow")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertIn('data-flight-level="FL1"', page)
        self.assertIn('href="secoes/reservas.html">FL1', page)
        self.assertIn('data-flow-station="FILA"', page)
        self.assertIn('data-flow-station="ENTREGA"', page.split('<aside class="map-sidebar"')[1])
        self.assertNotIn('class="map-edge"', page)
        self.assertEqual(page.count('src="mapa-assets/'), 2)

    def test_main_flow_rejects_repeated_missing_and_unknown_flight_levels(self):
        data = json.loads(self.source.read_text(encoding="utf-8"))
        first = {"macroatividade_id": "FILA"}
        for flow, message in [
            ({"etapas": [first], "apoio": ["FILA"]}, "apoio repetida"),
            ({"etapas": [first]}, "todas as macroatividades"),
            ({"etapas": [{"tipo": "grupo", "titulo": "Operação", "flight_level_id": "FL9", "etapas": [first]}],
              "apoio": ["ENTREGA"]}, "flight_level_id.*FL9"),
        ]:
            with self.subTest(flow=flow):
                data["catalogo"]["fluxo_principal_mapa"] = flow
                self.source.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaisesRegex(ProcessInputError, message):
                    self.build("invalid-flow")

    def test_missing_artwork_does_not_block_the_map(self):
        self.profile["stations"][1]["illustration"] = "missing.webp"
        index = self.build("partial")
        page = (index.parent / "mapa.html").read_text(encoding="utf-8")
        self.assertEqual(page.count('class="scene scene-placeholder"'), 1)
        self.assertIn('src="mapa-assets/FILA.webp"', page)
        self.assertIn('data-from="FILA" data-to="ENTREGA"', page)

    def test_rejects_artwork_profile_for_another_process(self):
        self.profile["processo"]["id"] = "outro"
        with self.assertRaisesRegex(ProcessInputError, "outro processo"):
            self.build("broken")

    def test_rejects_artwork_outside_the_profile_directory(self):
        self.profile["stations"][0]["illustration"] = "../outside.webp"
        with self.assertRaisesRegex(ProcessInputError, "WebP relativo"):
            self.build("broken")

    def test_rejects_changed_artwork(self):
        self.profile["stations"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ProcessInputError, "hash diferente"):
            self.build("broken")


if __name__ == "__main__":
    unittest.main()
