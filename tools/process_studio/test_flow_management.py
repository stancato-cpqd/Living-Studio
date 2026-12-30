"""Cheap, observable contract tests: no compiler, browser, Git or full site."""
import copy
import json
from pathlib import Path, PurePosixPath
from tools.process_studio.historical_fixture import historical_root
from types import SimpleNamespace
import unittest

from jsonschema import Draft202012Validator, ValidationError
from tools.process_studio.flow_management import FlowManagement, context_html, schema_validate
from tools.process_studio.playbook import phase_flow_context


def fixture():
    reader = SimpleNamespace(
        process={"id": "PROCESS", "versao_proposta": "1.2"},
        index=PurePosixPath("processes/process/1.2/index.html"),
        macros={"M": {"nome": "Macro", "subatividades": [{"id": "M.1"}, {"id": "M.2"}]}},
        activities={"M.1": {"nome": "Atividade"}, "M.2": {"nome": "Outra"}},
        activity_index={"M.1": ("SEC", "activity"), "M.2": ("SEC", "another")},
        macro_index={"M": {"secao_id": "SEC"}},
        sections={"SEC": {"titulo": "Definição formal"}},
        section_pages={"SEC": PurePosixPath("processes/process/1.2/secoes/SEC.html")},
        guides={"guide": {"title": "Guia"}},
        guide_pages={"guide": PurePosixPath("processes/process/1.2/guias/guide/index.html")},
        artifacts={}, artifact_pages={}, roles={}, role_pages={}, enablers={}, enabler_pages={},
        activity_link=lambda page, activity: f'<a href="../secoes/SEC.html#activity">{activity}</a>',
    )
    def item(id, kind, **kwargs):
        return {"id": id, "kind": kind, "title": id, "description": "Descrição", "sourcePages": [1], **kwargs}
    items = [
        item("p", "profile"), item("l", "level"), item("item", "item"),
        item("w", "workflow", itemIds=["item"], states=[{"id": "a", "title": "Novo"}], transitions=[]),
        item("c", "column", statusMappings=[{"workflowId": "w", "stateIds": ["a"]}], markers=[]),
        item("b", "board", profileId="p", levelId="l", itemIds=["item"], columnIds=["c"]),
        item("policy", "policy"), item("cadence", "cadence"), item("metric", "metric"),
    ]
    catalog = {
        "schemaVersion": 1, "catalogId": "test", "title": "Gestão", "description": "Descrição",
        "source": {"title": "Fonte", "sha256": "0"*64, "pages": "1"},
        "referenceStatus": "Referência", "formalTitle": "Definição formal",
        "formalSections": ["SEC"], "guides": ["guide"],
        "groups": [{"id": k, "title": k, "itemLabel": k} for k in dict.fromkeys(i["kind"] for i in items)],
        "entities": items, "relations": [{"sourceId": "c", "targetId": "policy", "label": "Aplica"}],
        "contexts": [{"activityId": "M.1", "entityId": "c", "description": "Consultar"}],
        "references": [{"entityId": "policy", "targetKind": "section", "targetId": "SEC"}],
        "reconciliation": ["Pendente"],
    }
    binding = {"schemaVersion": 1, "processId": "PROCESS", "processVersion": "1.2", "catalogId": "test"}
    return reader, binding, catalog


class FlowManagementTests(unittest.TestCase):
    def test_reference_catalog_without_a_didactic_guide(self):
        reader, binding, catalog = fixture()
        catalog["guides"] = []
        reader.guides = {}
        reader.guide_pages = {}
        flow = FlowManagement(reader, binding, catalog)
        self.assertEqual(flow.data["guides"], [])
        self.assertIn("Fonte", flow.overview(flow.index))
        self.assertNotIn("guias/guide", flow.overview(flow.index))

    def test_json_only_changes_propagate(self):
        reader, binding, data = fixture()
        initial = FlowManagement(reader, binding, data)
        self.assertIn("Novo", initial.board_html(initial.index, "b"))
        self.assertEqual(context_html(reader, reader.index, "M.1"), "")
        amended = copy.deepcopy(data)
        entities = {row["id"]: row for row in amended["entities"]}
        entities["c"]["title"] = "Etapa renomeada <segura>"
        entities["w"]["states"][0]["title"] = "Estado alterado"
        entities["policy"]["title"] = "Política alterada"
        entities["cadence"]["title"] = "Cadência alterada"
        entities["metric"]["title"] = "Indicador alterado"
        added = dict(entities["c"], id="c2", title="Nova etapa")
        amended["entities"].append(added)
        entities["b"]["columnIds"] = ["c2", "c"]
        for key in ("policy", "cadence", "metric"):
            amended["contexts"].append({"activityId": "M.1", "entityId": key, "description": "Consultar"})
        flow = FlowManagement(reader, binding, amended)
        reader.flow_management = flow
        html = flow.board_html(flow.index, "b")
        self.assertLess(html.index("Nova etapa"), html.index("Etapa renomeada"))
        self.assertIn("Estado alterado", html)
        self.assertNotIn("<segura>", html)
        self.assertIn("&lt;segura&gt;", html)
        context = flow.context_html(flow.index, "M.1")
        for title in ("Etapa renomeada", "Política alterada", "Cadência alterada", "Indicador alterado"):
            self.assertIn(title, context)
        self.assertIn("M.1", flow.detail(flow.pages["c"], "c"))
        self.assertEqual(flow.context_html(flow.index, "M.2"), "")
        self.assertIn("Vínculos das subatividades", flow.context_html(flow.index, "M"))
        search = {row["id"]: row for row in flow.search_rows()}
        self.assertIn("Estado alterado", search["flow-c"]["texto"])
        self.assertIn("Nova etapa", search["flow-c2"]["titulo"])
        self.assertIn("policy.html", flow.backlinks(flow.index, "section", "SEC"))
        self.assertIn("c2", {n["id"] for n in flow.relationship_graph()["nodes"]})

    def test_playbook_context_uses_collapsed_native_section(self):
        reader, binding, data = fixture()
        reader.flow_management = FlowManagement(reader, binding, data)
        for context_id, css in (("M.1", "phase-subsection"), ("M", "phase-section")):
            with self.subTest(context_id=context_id):
                html = phase_flow_context(reader, reader.index, context_id)
                self.assertTrue(html.startswith(f'<details class="{css} flow-disclosure"><summary>'))
                self.assertIn('<svg ', html)
                self.assertIn('<span>Gestão</span>', html)
                self.assertIn('class="phase-subsection-body"', html)
                self.assertIn('href="gestao-fluxo/c.html"', html)
        self.assertEqual(phase_flow_context(reader, reader.index, "M.2"), "")
        self.assertIn('<details class="flow-context">', context_html(reader, reader.index, "M"))

    def test_ticket_classification_context_and_reverse_reference(self):
        reader, binding, data = fixture()
        next(row for row in data["entities"] if row["id"] == "item")["itemType"] = "ticket"
        data["entities"].append({"id": "check", "kind": "item", "itemType": "checklist",
                                 "title": "Checklist", "description": "Descrição", "sourcePages": [1]})
        data["contexts"].extend([
            {"activityId": "M.1", "entityId": "item", "description": "Criar se necessário"},
            {"activityId": "M.2", "entityId": "item", "description": "Consultar existente"},
        ])
        reader.artifacts["ART"] = {"nome": "Artefato"}
        reader.artifact_pages["ART"] = reader.index.parent / "artefatos" / "ART.html"
        data["references"].append({"entityId": "item", "targetKind": "artifact", "targetId": "ART"})
        flow = FlowManagement(reader, binding, data)
        macro = flow.context_html(reader.index, "M")
        self.assertEqual(macro.count('class="flow-ticket-badge"'), 1)
        self.assertEqual(macro.count('class="flow-ticket-list"'), 1)
        self.assertIn("Criar se necessário", macro)
        self.assertIn("Consultar existente", macro)
        self.assertIn('data-badge-context=', flow.context_html(reader.index, "M.1"))
        reader.flow_management = flow
        compact = phase_flow_context(reader, reader.index, "M")
        self.assertNotIn("Tickets relacionados", compact)
        self.assertNotIn(data["referenceStatus"], compact)
        self.assertNotIn("<title>Ticket</title>", compact)
        self.assertIn('aria-hidden="true" focusable="false"', compact)
        self.assertIn('class="flow-ticket-level" href="gestao-fluxo/l.html"', compact)
        self.assertIn("Criar se necessário", compact)
        self.assertIn("Consultar existente", compact)
        self.assertNotIn("flow-ticket-badge", flow.entity_link(reader.index, "check"))
        self.assertIn("flow-ticket-badge", flow.board_html(flow.index, "b"))
        self.assertIn("flow-ticket-badge", flow.backlinks(reader.index, "artifact", "ART"))
        self.assertIn("ART.html", flow.detail(flow.pages["item"], "item"))
        rows = {row["id"]: row for row in flow.search_rows()}
        self.assertEqual(rows["flow-item"]["tipo"], "Ticket")
        self.assertNotEqual(rows["flow-check"]["tipo"], "Ticket")

    def test_compact_context_prioritizes_grouped_tickets_over_references(self):
        reader, binding, data = fixture()
        entities = {row["id"]: row for row in data["entities"]}
        entities["item"]["itemType"] = "ticket"
        entities["l"]["title"] = "FL2 — Tático"
        data["contexts"].extend([
            {"activityId": "M", "entityId": "l", "description": "Orientação macro"},
            {"activityId": "M.1", "entityId": "item", "description": "Contexto do ticket"},
            {"activityId": "M.2", "entityId": "policy", "description": "Consultar"},
        ])
        reader.flow_management = flow = FlowManagement(reader, binding, data)
        for key in ("M", "M.1"):
            html = phase_flow_context(reader, reader.index, key)
            self.assertIn('class="flow-context-compact"', html)
            self.assertIn('class="flow-ticket-with-level"><a class="flow-ticket-badge"', html)
            self.assertIn('class="flow-ticket-level" href="gestao-fluxo/l.html"', html)
            self.assertIn("Contexto do ticket", html)
            self.assertLess(html.index('class="flow-ticket-list"'), html.index('class="flow-context-guidance"'))
        macro = phase_flow_context(reader, reader.index, "M")
        self.assertIn("Orientação macro", macro)
        self.assertIn('class="flow-context-links"', macro)
        self.assertIn('href="gestao-fluxo/policy.html"', macro)
        self.assertNotIn("flow-context-compact", flow.context_html(reader.index, "M"))

    def test_related_tickets_are_distinct_from_visible_cards(self):
        reader, binding, data = fixture()
        items = {row["id"]: row for row in data["entities"]}
        items["item"]["itemType"] = "ticket"
        data["entities"].extend([
            dict(items["item"], id="related", title="Relacionado"),
            dict(items["item"], id="check", title="Checklist", itemType="checklist"),
        ])
        items["b"]["relatedItemIds"] = ["related"]
        flow = FlowManagement(reader, binding, data)
        board_html = flow.board_html(flow.index, "b")
        visible, non_card = board_html.split("Tickets relacionados, não exibidos")
        self.assertIn('item.html', visible)
        self.assertNotIn('related.html', visible)
        self.assertIn('related.html', non_card)
        self.assertIn('related.html', flow.detail(flow.pages["l"], "l"))
        self.assertIn({"sourceId": "b", "targetId": "related", "kind": "related-item"}, flow.relationship_graph()["edges"])
        self.assertIn('Quadros relacionados (sem cartão independente)', flow.detail(flow.pages["related"], "related"))
        self.assertEqual(flow.ticket_level_ids("related", "M.1"), ["l"])
        overview = flow.overview(flow.index)
        self.assertIn("Tipos de ticket", overview)
        self.assertIn("Outras formas de detalhamento", overview)
        self.assertEqual(next(row for row in flow.search_rows() if row["id"] == "flow-item")["grupoFluxo"], "Gestão")
        for invalid in ("item", "check", "missing"):
            bad = copy.deepcopy(data)
            next(row for row in bad["entities"] if row["id"] == "b")["relatedItemIds"] = [invalid]
            with self.assertRaises(ValueError):
                FlowManagement(reader, binding, bad)

    def test_ticket_levels_use_context_only_to_disambiguate_shared_type(self):
        reader, binding, data = fixture()
        entities = {row["id"]: row for row in data["entities"]}
        entities["item"]["itemType"] = "ticket"
        data["entities"].extend([
            dict(entities["l"], id="strategic", title="FL3 — Discovery"),
            dict(entities["item"], id="common", title="Subtarefa"),
            dict(entities["item"], id="unplaced", title="Sem quadro"),
            dict(entities["b"], id="b2", levelId="strategic", itemIds=[],
                 relatedItemIds=["common"], columnIds=[]),
        ])
        # Board schema requires an independent item and a column.
        data["entities"].extend([
            dict(entities["item"], id="solution", title="Solução"),
            dict(entities["w"], id="w2", itemIds=["solution"]),
            dict(entities["c"], id="c2", statusMappings=[{"workflowId": "w2", "stateIds": ["a"]}]),
        ])
        board2 = next(row for row in data["entities"] if row["id"] == "b2")
        board2.update(itemIds=["solution"], columnIds=["c2"])
        entities["b"]["relatedItemIds"] = ["common"]
        data["contexts"].extend([
            {"activityId": "M", "entityId": "strategic", "description": "Estratégico"},
            {"activityId": "M.1", "entityId": "common", "description": "Experimento"},
            {"activityId": "M.1", "entityId": "item", "description": "Item operacional"},
            {"activityId": "M.1", "entityId": "unplaced", "description": "Sem quadro"},
        ])
        reader.flow_management = flow = FlowManagement(reader, binding, data)
        self.assertEqual(flow.ticket_level_ids("common", "M.1"), ["strategic"])
        self.assertEqual(flow.ticket_level_ids("item", "M.1"), ["l"])
        self.assertEqual(flow.ticket_level_ids("unplaced", "M.1"), [])
        self.assertEqual(flow.ticket_level_ids("common", "unknown"), ["l", "strategic"])
        compact = phase_flow_context(reader, reader.index, "M.1")
        self.assertIn('href="gestao-fluxo/strategic.html"', compact)
        self.assertIn('>FL3</a>', compact)
        self.assertIn('aria-label="FL3 — Discovery"', compact)
        self.assertIn('>Subtarefa</span>', compact)
        self.assertEqual(compact.count('class="flow-ticket-level"'), 2)

    def test_integrity_and_revision(self):
        reader, binding, data = fixture()
        with self.assertRaises(ValueError):
            FlowManagement(reader, dict(binding, processVersion="9"), data)
        for mutation in ("missing-column", "wrong-state", "bad-context", "duplicate", "bad-ref", "bad-transition"):
            with self.subTest(mutation=mutation):
                bad = copy.deepcopy(data)
                es = {row["id"]: row for row in bad["entities"]}
                if mutation == "missing-column":
                    es["b"]["columnIds"].append("absent")
                elif mutation == "wrong-state":
                    es["c"]["statusMappings"][0]["stateIds"].append("absent")
                elif mutation == "bad-context":
                    bad["contexts"][0]["activityId"] = "unknown"
                elif mutation == "duplicate":
                    bad["entities"].append(es["item"])
                elif mutation == "bad-ref":
                    bad["references"][0]["targetId"] = "unknown"
                else:
                    es["w"]["transitions"].append({"from":"a", "to":"unknown"})
                with self.assertRaises((ValueError, ValidationError)):
                    FlowManagement(reader, binding, bad)

    def test_reference_data_and_mappings_are_schema_valid(self):
        root = Path(__file__).resolve().parents[2] / "process-content/flow-management"
        for path in [*root.glob("*.json"), *(root / "catalogs").glob("*.json")]:
            schema_validate(json.loads(path.read_text(encoding="utf8")))
        schema = json.loads((root.parents[1] / "contracts/process-flow-replay.schema.json").read_text())
        for path in (root / "replay").glob("*.json"):
            Draft202012Validator(schema).validate(json.loads(path.read_text(encoding="utf8")))
        # All source-specific references are checked by the normal Registry build.

    def test_artifact_presentation_and_representation_modes(self):
        reader, binding, data = fixture()
        main = next(row for row in data["entities"] if row["id"] == "item")
        main["itemType"] = "ticket"
        data["entities"].append(dict(main, id="child", title="Subtarefa", legacyIds=["old-child"]))
        data["relations"].append({"sourceId": "item", "targetId": "child", "label": "Subtarefa"})
        for key in ("ART", "HYP", "EXP"):
            reader.artifacts[key] = {"nome": key, "tipo_visual": "ticket" if key == "ART" else "registro"}
            reader.artifact_pages[key] = reader.index.parent / "artefatos" / (key + ".html")
        original = reader.artifacts["ART"]
        data["artifactPresentation"] = {"ART": {"expectedName": "ART", "name": "Oportunidade",
                                               "description": "Problema ou oportunidade"}}
        data["references"].extend([
            {"entityId": "item", "targetKind": "artifact", "targetId": "ART", "representation": "direct"},
            {"entityId": "item", "targetKind": "artifact", "targetId": "HYP", "representation": "description"},
            {"entityId": "child", "targetKind": "artifact", "targetId": "EXP",
             "representation": "subtask", "parentId": "item"},
        ])
        flow = FlowManagement(reader, binding, data)
        self.assertEqual(original["nome"], "ART")
        self.assertEqual(original["tipo_visual"], "ticket")
        self.assertEqual(reader.artifacts["ART"]["nome"], "Oportunidade")
        self.assertEqual(reader.artifacts["ART"]["tipo_visual"], "registro")
        self.assertIn("flow-ticket-badge", flow.artifact_mapping_html(flow.index, "ART"))
        self.assertIn("sem ticket próprio", flow.artifact_mapping_html(flow.index, "HYP"))
        self.assertIn("subtarefa de", flow.artifact_mapping_html(flow.index, "EXP"))
        self.assertIn("item.html", flow.artifact_mapping_html(flow.index, "EXP"))
        self.assertNotIn("flow-ticket-badge", flow.backlinks(flow.index, "artifact", "ART"))
        self.assertIn("HYP.html", flow.detail(flow.pages["item"], "item"))
        self.assertIn("EXP.html", flow.detail(flow.pages["child"], "child"))
        self.assertIn("Oportunidade", next(row["texto"] for row in flow.search_rows() if row["id"] == "flow-item"))
        self.assertEqual(flow.legacy_pages, {"old-child": "child"})
        self.assertEqual(len(flow.relationship_graph()["artifactRepresentations"]), 3)
        for wrong_parent in ("child", "missing", "p"):
            bad = copy.deepcopy(data)
            bad["artifactPresentation"] = {}
            bad["references"][-1]["parentId"] = wrong_parent
            with self.assertRaises(ValueError):
                FlowManagement(reader, binding, bad)

    def test_live_demo_exact_revision_and_board_mapping(self):
        from tools.process_studio.catalog import ProcessCatalog
        from tools.process_studio.flow_live import compile_demo, demo_boards, overview_dialog
        root = Path(__file__).resolve().parents[2] / "process-content"
        reader = ProcessCatalog(root / "releases.json").current_readers[0]
        flow = reader.flow_management
        demo_file = root / "flow-management/demos/26.12.22.json"
        if reader.process["versao_proposta"] != "26.12.22" or not demo_file.is_file():
            self.skipTest("O roteiro piloto pertence exclusivamente à revisão 26.12.22")
        demo = json.loads(demo_file.read_text())
        frames = compile_demo(flow, demo)
        self.assertEqual(frames, flow.demo)
        last = {t["id"]: t for t in frames[-1]["tickets"]}
        self.assertEqual(last["SIM-01"]["column"], "products-fl3-closed")
        self.assertEqual(last["SIM-04"]["column"], "products-fl2-closed")
        self.assertEqual(last["SIM-05"]["column"], "products-fl1-closed")
        self.assertIsNone(last["SIM-02"]["board"])
        self.assertIsNone(last["SIM-03"]["board"])
        self.assertEqual(last["SIM-04"]["parents"], ["SIM-01", "SIM-02"])
        self.assertEqual(set(last), {"SIM-01", "SIM-02", "SIM-03", "SIM-04", "SIM-05"})
        self.assertEqual({t["item"] for frame in frames for t in frame["tickets"] if t["level"] == "fl1"}, {"story"})
        states = [t["state"] for frame in frames for t in frame["tickets"] if t["id"] == "SIM-04"]
        self.assertEqual(list(dict.fromkeys(states)), ["s0", "s1", "s2", "s3", "s4", "s9"])
        # Map anchors express the handoff between FLs, not every status change.
        for ident, expected in {
            "SIM-01": ["D"], "SIM-02": ["D"], "SIM-03": ["D"],
            "SIM-04": ["D", "A", "P"], "SIM-05": ["A", "P", "I", "V"],
        }.items():
            locations = [t["mapActivity"].split(".")[0]
                         for frame in frames for t in frame["tickets"] if t["id"] == ident]
            self.assertEqual(list(dict.fromkeys(locations)), expected)
        self.assertEqual(last["SIM-04"]["activity"], "R.5")
        self.assertEqual(last["SIM-04"]["mapActivity"], "P.3")
        self.assertEqual(next(t for t in frames[-2]["tickets"] if t["id"] == "SIM-04")["mapActivity"], "P.3")
        hidden = demo["hiddenBoardColumns"]["products-fl2"]
        self.assertEqual(set(hidden), {"products-fl2-to-hml", "products-fl2-hml", "products-fl2-to-prod", "products-fl2-prod"})
        official = flow.entities["products-fl2"]["columnIds"]
        self.assertTrue(set(hidden) < set(official))
        boards = {b["id"]: b for b in demo_boards(flow)}
        self.assertEqual([c["id"] for c in boards["products-fl2"]["columns"]], [c for c in official if c not in hidden])
        # The official popup continues to describe the complete board.

        html = overview_dialog(reader, frames)
        self.assertIn('data-map-library="playbook-flow"', html)
        self.assertIn("Abrir documentação clássica", html)
        self.assertIn("Para Homologação", html)
        for change in ("wrong_revision", "unknown_state", "illegal_transition", "wrong_relationship", "wrong_context", "invalid_anchor", "unrelated_anchor", "hidden_used", "hidden_unknown", "hidden_duplicate"):
            bad = copy.deepcopy(demo)
            if change == "wrong_revision":
                bad["processVersion"] = "invalid"
            elif change == "unknown_state":
                bad["steps"][1]["events"][0]["state"] = "absent"
            elif change == "illegal_transition":
                bad["steps"][1]["events"][0]["state"] = "s5"
            elif change == "wrong_relationship":
                bad["steps"][2]["events"][1]["parents"] = ["absent"]
            elif change == "invalid_anchor":
                bad["steps"][-1]["events"][0]["mapActivity"] = "absent"
            elif change == "unrelated_anchor":
                bad["steps"][-1]["events"][0]["mapActivity"] = "D.1"
            elif change == "hidden_used":
                bad["hiddenBoardColumns"]["products-fl2"].append("products-fl2-dev")
            elif change == "hidden_unknown":
                bad["hiddenBoardColumns"]["products-fl2"].append("absent")
            elif change == "hidden_duplicate":
                bad["hiddenBoardColumns"]["products-fl2"].append("products-fl2-hml")
            else:
                bad["steps"][0]["events"][0]["activity"] = "A.1"
            with self.subTest(change=change), self.assertRaises(ValueError):
                compile_demo(flow, bad)

    def test_real_catalog_jira_representation(self):
        root = historical_root() / "process-content/flow-management/catalogs"
        data = json.loads((root / "flsa-2026.json").read_text(encoding="utf8"))
        entities = {row["id"]: row for row in data["entities"]}
        self.assertNotIn("experiment", entities)
        self.assertEqual(entities["idea"]["itemType"], "ticket")
        self.assertEqual(entities["wf-experiment"]["itemIds"], ["subtask"])
        self.assertEqual(entities["products-fl3"]["itemIds"], ["initiative"])
        self.assertEqual(set(entities["products-fl3"]["relatedItemIds"]), {"solution", "subtask"})
        mappings = {(row["targetId"], row["entityId"], row.get("representation"), row.get("parentId"))
                    for row in data["references"] if row["targetKind"] == "artifact"}
        self.assertIn(("ART-005", "solution", "description", None), mappings)
        self.assertIn(("ART-006", "subtask", "subtask", "solution"), mappings)
        self.assertIn(("ART-040", "defect", "subtask", "story"), mappings)
        self.assertIn(("ART-001", "idea", "direct", None), mappings)
        self.assertIn(("ART-002", "initiative", "direct", None), mappings)
        self.assertIn(("ART-003", "solution", "direct", None), mappings)
        self.assertEqual(data["artifactPresentation"]["ART-002"]["name"], "Oportunidade")
