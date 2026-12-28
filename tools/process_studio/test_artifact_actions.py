"""Regression coverage for operation badges and the published process catalog."""
from pathlib import Path
import copy
import re
import unittest

from tools.process_studio.adapter import read_process
from tools.process_studio.artifact_types import KINDS, artifact_icon
from tools.process_studio.preview import artifact_actions, ordered_activity_artifacts, ordered_macro_artifacts
from tools.process_studio.process_projections import (
    activity_block_order, activity_parts, contextual_role_descriptions,
    result_responsibilities,
)
from tools.process_studio.reader import ProcessReader
from tools.process_studio.playbook import phase_detail

SOURCE = Path(__file__).resolve().parents[2] / "process-content/0.12/process.json"


class ArtifactActionsTests(unittest.TestCase):
    def test_activity_projection_partitions_blocks_and_only_reorders_when_flow_exists(self):
        blocks = {
            "flow": {"modo": "fluxo_subatividade"},
            "assisted": {"texto": "Orientação"},
            "applicability": {"texto": "Aplicabilidade: opcional"},
            "narrative": {"texto": "Descrição da atividade"},
        }
        source = ["flow", "assisted", "applicability", "narrative"]
        self.assertEqual(activity_parts(source, blocks, {"assisted": {}}),
                         (["narrative"], ["applicability"], ["assisted"], ["flow"]))
        self.assertEqual(activity_block_order(source, blocks, {"assisted": {}}),
                         ["narrative", "applicability", "assisted", "flow"])
        self.assertEqual(activity_block_order(source[1:], blocks, {"assisted": {}}), source[1:])

    def test_contextual_role_projection_preserves_explicit_catalog_precedence(self):
        blocks = {
            "heading-role": {"texto": "Perfil ou papel de referência"},
            "heading-contribution": {"texto": "Contribuição esperada"},
            "role": {"texto": "Atendente"},
            "contribution": {"texto": "Orientar a pessoa."},
            "table": {"tipo": "tabela", "linhas": [
                {"celulas": [{"bloco_ids": ["heading-role"]}, {"bloco_ids": ["heading-contribution"]}]},
                {"celulas": [{"bloco_ids": ["role"]}, {"bloco_ids": ["contribution"]}]},
            ]},
        }
        macro_index = {"M": {"responsabilidades_contextuais_bloco_ids": ["table"]}}
        roles = {"AT": {"nome": "Atendente"}}
        projected = contextual_role_descriptions({}, macro_index, blocks, roles)
        self.assertEqual(projected, {"M": {"AT": "Orientar a pessoa."}})
        catalog = {"responsabilidades_contextuais_macro": {"M": {"AT": "Catálogo"}}}
        self.assertEqual(contextual_role_descriptions(catalog, macro_index, blocks, roles),
                         {"M": {"AT": "Catálogo"}})

    def test_artifact_responsibility_projection_filters_inputs_and_results(self):
        operations = {"C": {"nome": "Criar"}, "U": {"nome": "Utilizar"},
                      "V": {"nome": "Validar"}, "P": {"nome": "Publicar"}}
        role_badges = {"AT": {"A.1": {"PEDIDO": {
            "executa": [
                {"operation": "Criar"},
                {"operation": "Utilizar"},
                {"operation": "Validar"},
            ],
            "revisa_avalia": [{"operation": "Validar"}],
            "informa": [{"operation": "Publicar"}],
        }}}}
        self.assertEqual(result_responsibilities(role_badges, operations, "AT", "A.1", "PEDIDO"), {
            "executa": [{"operation": "Criar"}, {"operation": "Validar"}],
            "revisa_avalia": [{"operation": "Validar"}],
        })
        self.assertEqual(result_responsibilities(
            role_badges, operations, "AT", "A.1", "PEDIDO", input_only=True,
        ), {
            "executa": [{"operation": "Utilizar"}, {"operation": "Validar"}],
            "revisa_avalia": [{"operation": "Validar"}],
        })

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
                narrative, applicability, assisted, flows = reader.activity_parts(activity["conteudo_bloco_ids"])
                self.assertEqual(ids, narrative + applicability + assisted + flows)
                self.assertEqual([k for k in ordered if k in ids], ids)
                self.assertEqual(ids[-1], flow)
                self.assertTrue(narrative and applicability and assisted)
                for link in reader.activities[key].get("fluxo_artefatos", []):
                    artifact = reader.artifacts[link["artefato_id"]]
                    actions = artifact_actions(artifact, key, reader.operations)
                    self.assertTrue(actions)
                    self.assertNotIn("unspecified", [tone for _, tone in actions], (key, artifact["nome"]))
                    count += 1
        self.assertEqual(count, report["vinculos_atividade_artefato"])

    def test_document_view_shares_the_activity_layout(self):
        model, _ = read_process(SOURCE)
        reader = ProcessReader(model)
        row = reader.sections[reader.macro_index["D"]["secao_id"]]
        html = reader.document_body(reader.section_pages[row["id"]], row)
        subactivity = reader.macro_index["D"]["subatividades"][0]
        for identifier in subactivity["conteudo_bloco_ids"]:
            self.assertEqual(html.count(f'id="{identifier}"'), 1)
        part = html.split('id="' + subactivity["conteudo_bloco_ids"][0] + '"', 1)[1]
        self.assertLess(part.index('class="activity-description"'), part.index(">Aplicabilidade<"))
        self.assertLess(part.index(">IA-assisted<"), part.index('class="activity-artifacts"'))

    def test_discovery_render_uses_source_operations_and_preserves_links(self):
        model, _ = read_process(SOURCE)
        reader = ProcessReader(model)
        html = phase_detail(reader, "D", 1, 7)
        part = html.split('data-search-activity="D.1"', 1)[1].split("</details></li>", 1)[0]
        self.assertLess(part.index(">Aplicabilidade<"), part.index(">IA-assisted<"))
        self.assertLess(part.index('class="artifact-heading"'), part.index(">IA-assisted<"))
        self.assertNotIn("Intermediário", part)
        self.assertNotIn("class=\"structured\"", part)
        self.assertNotIn("Ações previstas, conforme aplicabilidade.", part)
        self.assertIn('class="activity-artifacts"', part)
        description = part.split('<ul class="activity-description">', 1)[1].split("</ul>", 1)[0]
        self.assertEqual(description.count("<li>"), 3)
        self.assertLess(part.index("Contextualizar a necessidade"), part.index('<ul class="activity-description">'))
        self.assertLess(part.index(">Aplicabilidade<"), part.index('<ul class="activity-description">'))
        for text in ("Identificar usuários", "Analisar evidências", "Definir resultados esperados"):
            self.assertIn(text, description)
        for key, labels in {
            "ART-001": ["Consultado"],
            "ART-002": ["Criado"],
            "ART-004": ["Criado"],
            "ART-011": ["Criado"],
        }.items():
            item = part.split(f"artefatos/{key}.html", 1)[1].split("</li>", 1)[0]
            for name in labels:
                self.assertIn(f">{name}</span>", item)
            self.assertEqual(item.count('class="artifact-action '), len(labels))


    def test_classification_and_visual_markers(self):
        model, report = read_process(SOURCE)
        reader = ProcessReader(model)
        self.assertEqual(len(reader.artifacts), 48)
        self.assertTrue(all(a.get("tipo_visual") in KINDS and a["tipo_visual"] != "outro"
                            for a in reader.artifacts.values()))
        self.assertIn("sha256_tipos_visuais", report)
        for key, kind in {"ART-001": "ticket", "ART-002": "ticket",
                          "ART-004": "documento", "ART-011": "diagrama"}.items():
            self.assertEqual(reader.artifacts[key]["tipo_visual"], kind)
        html = reader.flow_html(reader.index, reader.activities["D.1"])
        self.assertEqual(html.count('class="artifact-kind-icon kind-'), 4)
        self.assertEqual(html.count('class="artifact-row-content"'), 4)
        self.assertIn('aria-label="Ticket"', html)
        self.assertIn('kind-documento', html)
        self.assertIn('kind-diagrama', html)
        self.assertIn('kind-outro', artifact_icon({}))
        self.assertIn('kind-outro', artifact_icon({"tipo_visual": "unknown"}))
        self.assertEqual(reader.catalog_body().count('class="artifact-kind-icon kind-'), 48)

    def test_artifact_lifecycle_and_external_boundary(self):
        model, _ = read_process(SOURCE)
        reader = ProcessReader(model)
        def labels(artifact_id, activity):
            return [label for label, _ in artifact_actions(
                reader.artifacts[artifact_id], activity, reader.operations)]
        for artifact_id, activity, expected in [
            ("ART-001", "D.1", ["Consultado"]),
            ("ART-002", "D.1", ["Criado"]),
            ("ART-002", "D.2", ["Consultado"]),
            ("ART-002", "D.4", ["Atualizado"]),
            ("ART-003", "D.2", ["Criado"]),
            ("ART-005", "D.2", ["Criado"]),
            ("ART-007", "D.4", ["Criado"]),
            ("ART-008", "A.2", ["Criado"]),
            ("ART-010", "A.5", ["Criado"]),
            ("ART-028", "I.1", ["Criado"]),
            ("ART-042", "R.1", ["Criado"]),
            ("ART-048", "R.4", ["Criado"]),
            ("ART-048", "R.5", ["Atualizado"]),
            ("ART-040", "V.3", ["Criado", "Atualizado", "Validado"]),
        ]:
            self.assertEqual(labels(artifact_id, activity), expected,
                             (artifact_id, activity))
        initiative = reader.artifacts["ART-002"]
        self.assertEqual({i["atividade_id"] for i in initiative["interacoes"]},
                         {"D.1", "D.2", "D.4"})
        flow = next(f for f in reader.activities["D.1"]["fluxo_artefatos"]
                    if f["artefato_id"] == "ART-002")
        self.assertEqual(flow["papeis_fluxo"], ["saida"])
        self.assertEqual({i["atividade_id"] for i in reader.artifacts["ART-001"]["interacoes"]},
                         {"D.1", "F.1"})
        for artifact in reader.artifacts.values():
            for interaction in artifact.get("interacoes", []):
                for occurrence in interaction.get("ocorrencias", []):
                    self.assertCountEqual(occurrence["operacoes"],
                                          [op["operacao"] for op in occurrence["por_operacao"]],
                                          (artifact["id"], interaction["atividade_id"]))



    def test_playbook_macro_structure_and_consolidated_lifecycle(self):
        model, _ = read_process(SOURCE)
        reader = ProcessReader(model)
        self.assertEqual(len(reader.macro_index), 7)
        for position, (key, macro) in enumerate(reader.macro_index.items(), 1):
            with self.subTest(macro=key):
                html = phase_detail(reader, key, position, 7)
                overview = html.index('class="phase-objective"')
                tasks = html.index('class="phase-tasks"')
                completion = html.index('class="phase-completion phase-section"')
                guidance = html.index('class="phase-guidance"')
                artifacts = html.index('class="phase-artifacts"')
                self.assertLess(overview, tasks)
                self.assertIn("Aplicabilidade", html[overview:tasks])
                self.assertNotIn(">Entradas e saídas</summary>", html)
                self.assertLess(tasks, artifacts)
                self.assertLess(overview, completion)
                self.assertLess(completion, tasks)
                self.assertNotIn("data-phase-shortcut", html)
                self.assertNotIn("Fluxo informacional:", html[artifacts:guidance])
                self.assertNotIn("phase-flow-label", html[artifacts:guidance])
                self.assertLess(completion, guidance)
                self.assertIn("Critérios de conclusão", html[completion:guidance])
                self.assertNotIn("Recursos da macroatividade", html)
                self.assertIn('<div class="phase-resources">', html[tasks:guidance])
                self.assertIn('class="phase-flow-anchor"', html)
                expected = {artifact_id for artifact_id, row in reader.artifacts.items()
                            if key in row.get("macro_ids", [])}
                self.assertEqual(html.count('data-phase-artifact='), len(expected))
                for artifact_id in expected:
                    self.assertEqual(html.count(f'data-phase-artifact="{artifact_id}"'), 1)
                for activity in macro["subatividades"]:
                    activity_id = activity["atividade_id"]
                    part = html.split(f'data-search-activity="{activity_id}"', 1)[1].split("</details></li>", 1)[0]
                    roles = [role for role in reader.roles if activity_id in reader.role_operations[role]]
                    if roles:
                        self.assertIn('class="phase-activity-roles"', part)
                        self.assertLess(part.index('class="phase-activity-roles"'), part.index('class="activity-artifacts"'))
                        self.assertEqual(part.count(f'data-role-activity="{activity_id}"'), len(roles))
                if key in ("A", "P"):
                    context = html[overview:completion]
                    self.assertIn('class="phase-collaboration"', context)
                    self.assertNotRegex(context, r'<summary>[^<]*(?:<[^>]+>)*[^<]*[Cc]olaborativ')
                    self.assertIn(f'data-map-jump="{ "P" if key == "A" else "A" }"', context)
                    self.assertLess(context.index('class="phase-collaboration"'), context.index("Aplicabilidade"))
                    self.assertIn("Decomposição e refinamento colaborativos", html[artifacts:guidance])
        setup_artifact = reader.artifacts["ART-023"]
        self.assertTrue(any(interaction.get("papeis_fluxo") for interaction in setup_artifact["interacoes"]))
        discovery = phase_detail(reader, "D", 1, 7)
        self.assertIn('class="phase-subsection phase-record-notes"', discovery)
        self.assertNotIn('<details class="phase-section"><summary>Orientações de responsabilidade</summary>', discovery)
        prd = discovery.split('data-phase-artifact="ART-004"', 1)[1].split("</details>", 1)[0]
        for activity in ("Compreender o problema", "Explorar alternativas de solução",
                         "Avaliar hipóteses e viabilidade", "Definir e consolidar a solução"):
            self.assertIn(activity, prd)
        self.assertIn("Criado", prd)
        self.assertIn("Atualizado", prd)
        self.assertIn("Validado", prd)
        self.assertIn("Abrir ficha do artefato", prd)
        self.assertIn('class="phase-artifact-body"', prd)
        self.assertIn('class="phase-lifecycle-link"', prd)
        self.assertIn('class="artifact-actions"', prd)
        self.assertNotIn('↗', prd)
        analysis = phase_detail(reader, "A", 2, 7)
        self.assertIn('data-phase-artifact="ART-012"', analysis)
        self.assertIn('data-phase-artifact="ART-019"', analysis)
        self.assertIn('data-phase-artifact="ART-034"', analysis)



    def test_stable_order_multi_action_legacy_and_collaborative_links(self):
        def artifact(identifier, codes, activity="M.1", macro_ids=()):
            return {"id": identifier, "macro_ids": list(macro_ids), "interacoes": [
                {"atividade_id": activity, "ocorrencias": [{"operacoes": codes}]},
            ]}
        artifacts = {
            "unknown": artifact("unknown", ["X"]),
            "inventory": artifact("inventory", [], "elsewhere", ("M",)),
            "publish": artifact("publish", ["P"]),
            "complete": artifact("complete", ["F"]),
            "validate": artifact("validate", ["V"]),
            "first-create": artifact("first-create", ["C"]),
            "multi": artifact("multi", ["A", "U", "C"]),
            "second-create": artifact("second-create", ["C", "V"]),
            "update": artifact("update", ["A"]),
            "collab": artifact("collab", ["U"], "M.X"),
            "other-context": artifact("other-context", ["U"], "N.X"),
            "next": artifact("next", ["U"], "M.2"),
        }
        def activity(identifier, ids, macro_ids=()):
            return {"id": identifier, "macro_ids": list(macro_ids),
                    "fluxo_artefatos": [{"artefato_id": item} for item in ids]}
        first = activity("M.1", ["unknown", "publish", "complete", "validate",
                                  "first-create", "multi", "second-create", "update"])
        second = activity("M.2", ["multi", "next"])
        contexts = [activity("M.X", ["collab", "multi"], ("M",)),
                    activity("N.X", ["other-context"], ("N",))]
        macro = {"id": "M", "subatividades": [first, second]}
        original = copy.deepcopy((macro, artifacts, contexts))
        expected = ["multi", "first-create", "second-create", "update", "validate", "publish", "complete", "unknown"]
        ordered = ordered_activity_artifacts(first, artifacts)
        self.assertEqual([row["artefato_id"] for row in ordered], expected)
        self.assertEqual([tone for _, tone in artifact_actions(artifacts["multi"], "M.1")],
                         ["consulted", "created", "updated"])
        ordered_macro = ordered_macro_artifacts(macro, artifacts, contexts)
        self.assertEqual([identifier for identifier, _ in ordered_macro],
                         expected + ["next", "collab", "inventory"])
        self.assertEqual((macro, artifacts, contexts), original)

    def test_didactic_order_in_every_published_activity_and_macro(self):
        model, _ = read_process(SOURCE)
        reader = ProcessReader(model)
        precedence = {"consulted": 0, "created": 1, "updated": 2, "validated": 3,
                      "published": 4, "completed": 4, "unspecified": 5}
        for position, (key, macro) in enumerate(reader.macros.items(), 1):
            with self.subTest(macro=key):
                expected_macro = []
                contexts = [item for item in reader.catalog.get("contextos_adicionais", [])
                            if key in item.get("macro_ids", [])]
                for activity in macro["subatividades"] + contexts:
                    source_ids = [flow["artefato_id"] for flow in activity.get("fluxo_artefatos", [])]
                    expected = sorted(source_ids, key=lambda identifier: min(
                        precedence.get(tone, 5) for _, tone in artifact_actions(
                            reader.artifacts[identifier], activity["id"], reader.operations)))
                    html = reader.flow_html(reader.index, activity)
                    rendered = re.findall(r'artefatos/([^"/]+)\.html', html)
                    self.assertEqual(rendered, expected, activity["id"])
                    self.assertCountEqual(rendered, source_ids)
                    expected_macro.extend(identifier for identifier in expected if identifier not in expected_macro)
                expected_macro.extend(identifier for identifier, item in reader.artifacts.items()
                                      if key in item.get("macro_ids", []) and identifier not in expected_macro)
                phase = phase_detail(reader, key, position, 7)
                self.assertEqual(re.findall(r'data-phase-artifact="([^"]+)"', phase), expected_macro)
                classic = reader.reference_html(reader.index, {"modo": "artefatos_macro",
                                                  "referencia_catalogo": {"macroatividade_id": key}})
                self.assertEqual(re.findall(r'artefatos/([^"/]+)\.html', classic), expected_macro)
        discovery = phase_detail(reader, "D", 1, 7)
        self.assertEqual(re.findall(r'data-phase-artifact="([^"]+)"', discovery),
                         ["ART-001", "ART-002", "ART-004", "ART-011", "ART-003",
                          "ART-005", "ART-012", "ART-015", "ART-006", "ART-007"])


if __name__ == "__main__":
    unittest.main()
