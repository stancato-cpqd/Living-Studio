"""Comprehensive semantic changelog tests (synthetic fixtures + real published versions)."""
from tools.process_studio.historical_fixture import historical_root
from copy import deepcopy
from pathlib import Path
from pathlib import PurePosixPath
import unittest

from tools.process_studio.changes import (
    build_snapshot, compare_snapshots, comparison_model, normalize,
    render_comparison_html, snapshot_script,
)
from tools.process_studio.releases import Registry, load

ROOT = Path(__file__).resolve().parents[2]


def _snap(version, records, *, process_id="ACME-PROC", process_name="Processo Genérico"):
    return {
        "schemaVersion": 1,
        "processId": process_id,
        "processName": process_name,
        "version": version,
        "records": deepcopy(records),
    }


def _rec(category_id, category, ident, name, fields, url, *, context="", related_ids=()):
    return {
        "categoryId": category_id,
        "category": category,
        "id": ident,
        "name": name,
        "context": context,
        "url": url,
        "relatedIds": sorted({ident, *related_ids}),
        "fields": fields,
    }


class SemanticChangelogTests(unittest.TestCase):
    def test_added_removed_renamed_moved_and_text_diff(self):
        old_records = {
            "atividades::A.1": _rec(
                "atividades", "Atividades", "A.1", "Analisar demanda",
                {
                    "Nome": "Analisar demanda",
                    "Macroatividade": "A · Análise",
                    "Descrição": "Avaliar o pedido inicial.",
                    "Aplicabilidade": "Aplicável a todas as demandas.",
                },
                "1.0/secoes/a.html#a1", context="A · Análise", related_ids=("A",),
            ),
            "papeis::P1": _rec(
                "papeis", "Papéis", "P1", "Revisor legado",
                {"Nome": "Revisor legado"},
                "1.0/papeis/p1.html",
            ),
        }
        new_records = {
            "atividades::A.1": _rec(
                "atividades", "Atividades", "A.1", "Analisar demanda técnica",
                {
                    "Nome": "Analisar demanda técnica",
                    "Macroatividade": "B · Projeto",
                    "Descrição": "Avaliar o pedido inicial com foco técnico.",
                    "Aplicabilidade": "Aplicável conforme complexidade.",
                },
                "2.0/secoes/b.html#a1", context="B · Projeto", related_ids=("B",),
            ),
            "artefatos::ART-9": _rec(
                "artefatos", "Artefatos", "ART-9", "Estratégia de Testes",
                {"Nome": "Estratégia de Testes", "Finalidade": "Definir abordagem de validação."},
                "2.0/artefatos/art-9.html",
            ),
        }

        model = compare_snapshots(_snap("1.0", old_records), _snap("2.0", new_records))
        self.assertEqual(model["counts"], {"added": 1, "changed": 1, "removed": 1, "total": 3})

        by_id = {item["id"]: item for item in model["items"]}
        # Added
        self.assertEqual(by_id["ART-9"]["status"], "added")
        self.assertEqual(by_id["ART-9"]["links"], {"after": "../2.0/artefatos/art-9.html"})
        # Removed
        self.assertEqual(by_id["P1"]["status"], "removed")
        self.assertEqual(by_id["P1"]["links"], {"before": "../1.0/papeis/p1.html"})
        # Renamed + moved + text diff (not removed + added!)
        act = by_id["A.1"]
        self.assertEqual(act["status"], "changed")
        self.assertTrue(act["renamed"])
        self.assertEqual(act["oldName"], "Analisar demanda")
        self.assertTrue(act["moved"])
        self.assertEqual(act["oldContext"], "A · Análise")
        self.assertEqual(act["links"]["before"], "../1.0/secoes/a.html#a1")
        self.assertEqual(act["links"]["after"], "../2.0/secoes/b.html#a1")
        desc_field = next(f for f in act["fields"] if f["label"] == "Descrição")
        self.assertTrue(any(op == "ins" for op, _ in desc_field["afterSegments"]))

        html = render_comparison_html(model)
        self.assertIn("Renomeado", html)
        self.assertIn("Movido", html)
        self.assertIn("Abrir na v1.0", html)
        self.assertIn("Abrir na v2.0", html)
        self.assertIn("Ver dados técnicos", html)

    def test_raci_operations_relevance_conditionality_and_no_false_artifact_creation(self):
        base_artifact = _rec(
            "artefatos", "Artefatos", "ART-1", "PRD",
            {"Nome": "PRD", "Tipo": "Documento"},
            "1.0/artefatos/art-1.html",
        )
        old_records = {
            "artefatos::ART-1": base_artifact,
            "operacoes-artefatos::ART-1@D.1": _rec(
                "operacoes-artefatos", "Operações de artefatos", "ART-1@D.1", "PRD em Descobrir",
                {
                    "Artefato": "PRD",
                    "Atividade": "D.1 · Descobrir",
                    "Operações": ["Consultado"],
                    "Condicionalidade": ["Se existir documento prévio"],
                    "Relevância": "Secundário",
                },
                "1.0/secoes/d.html#d1", context="D · Discovery › D.1 · Descobrir", related_ids=("ART-1", "D.1"),
            ),
            "responsabilidades::AR@D.1": _rec(
                "responsabilidades", "Responsabilidades", "AR@D.1", "Arquiteto em Descobrir",
                {
                    "Papel": "Arquiteto",
                    "Atividade": "D.1 · Descobrir",
                    "Atuação (RACI)": ["PRD · Consultado: Consultado (C)"],
                    "Relevância": "Secundário",
                },
                "1.0/secoes/d.html#d1", context="D · Discovery › D.1 · Descobrir", related_ids=("AR", "D.1"),
            ),
        }
        new_records = {
            "artefatos::ART-1": {**base_artifact, "url": "2.0/artefatos/art-1.html"},
            "operacoes-artefatos::ART-1@D.1": _rec(
                "operacoes-artefatos", "Operações de artefatos", "ART-1@D.1", "PRD em Descobrir",
                {
                    "Artefato": "PRD",
                    "Atividade": "D.1 · Descobrir",
                    "Operações": ["Criado", "Atualizado"],
                    "Condicionalidade": ["Criado: quando demanda for nova"],
                    "Relevância": "Principal",
                },
                "2.0/secoes/d.html#d1", context="D · Discovery › D.1 · Descobrir", related_ids=("ART-1", "D.1"),
            ),
            "operacoes-artefatos::ART-1@A.1": _rec(
                "operacoes-artefatos", "Operações de artefatos", "ART-1@A.1", "PRD em Analisar",
                {
                    "Artefato": "PRD",
                    "Atividade": "A.1 · Analisar",
                    "Operações": ["Consultado"],
                    "Relevância": "Principal",
                },
                "2.0/secoes/a.html#a1", context="A · Análise › A.1 · Analisar", related_ids=("ART-1", "A.1"),
            ),
            "responsabilidades::AR@D.1": _rec(
                "responsabilidades", "Responsabilidades", "AR@D.1", "Arquiteto em Descobrir",
                {
                    "Papel": "Arquiteto",
                    "Atividade": "D.1 · Descobrir",
                    "Atuação (RACI)": ["PRD · Criado: Responsável (R)"],
                    "Relevância": "Principal",
                },
                "2.0/secoes/d.html#d1", context="D · Discovery › D.1 · Descobrir", related_ids=("AR", "D.1"),
            ),
        }

        model = compare_snapshots(_snap("1.0", old_records), _snap("2.0", new_records))
        # ART-1 catalog definition did NOT change -> must NOT appear under "artefatos"!
        self.assertNotIn("artefatos", {c["id"] for c in model["categories"]})
        self.assertEqual(model["counts"], {"added": 1, "changed": 2, "removed": 0, "total": 3})

        op_item = next(i for i in model["items"] if i["id"] == "ART-1@D.1")
        field_labels = {f["label"] for f in op_item["fields"]}
        self.assertEqual(field_labels, {"Operações", "Condicionalidade", "Relevância"})

        raci_item = next(i for i in model["items"] if i["id"] == "AR@D.1")
        raci_field = next(f for f in raci_item["fields"] if f["label"] == "Atuação (RACI)")
        self.assertEqual(raci_field["before"], ["PRD · Consultado: Consultado (C)"])
        self.assertEqual(raci_field["after"], ["PRD · Criado: Responsável (R)"])

    def test_normalization_reverted_changes_same_version_and_no_changes(self):
        self.assertEqual(
            normalize({"texto": "Linha  1\n\tLinha   2", "pagina": 3, "estilo": "Normal"}),
            {"texto": "Linha 1 Linha 2"},
        )
        r1 = {"glossario::G1": _rec("glossario", "Glossário", "G1", "Termo", {"Termo": "Termo", "Definição": "Original"}, "1/g.html#G1")}
        r2 = {"glossario::G1": _rec("glossario", "Glossário", "G1", "Termo", {"Termo": "Termo", "Definição": "Alterado"}, "2/g.html#G1")}
        r3 = {"glossario::G1": _rec("glossario", "Glossário", "G1", "Termo", {"Termo": "Termo", "Definição": "Original"}, "3/g.html#G1")}

        # Same version
        same = compare_snapshots(_snap("1.0", r1), _snap("1.0", r1))
        self.assertTrue(same["sameVersion"])
        self.assertEqual(same["counts"]["total"], 0)
        self.assertIn("versões selecionadas são iguais", render_comparison_html(same))

        # Reverted change v1 -> v2 -> v3 has ZERO net diff between v1 and v3
        net = compare_snapshots(_snap("1.0", r1), _snap("3.0", r3))
        self.assertFalse(net["sameVersion"])
        self.assertEqual(net["counts"]["total"], 0)
        self.assertIn("Nenhuma alteração semântica", render_comparison_html(net))

        # Intermediate change v1 -> v2 is detected
        mid = compare_snapshots(_snap("1.0", r1), _snap("2.0", r2))
        self.assertEqual(mid["counts"]["changed"], 1)

    def test_journey_impacts_preserve_historical_validity(self):
        r1 = {"atividades::X.1": _rec("atividades", "Atividades", "X.1", "Etapa X", {"Nome": "Etapa X", "Descrição": "Antes"}, "1/x.html")}
        r2 = {"atividades::X.1": _rec("atividades", "Atividades", "X.1", "Etapa X", {"Nome": "Etapa X", "Descrição": "Depois"}, "2/x.html")}
        refs = {
            "j1": (
                {"processVersion": "1.0", "actorRoles": {}, "instances": {}, "scenes": [{"activityId": "X.1"}], "scope": []},
                {"id": "j1", "title": "Jornada Piloto"},
                PurePosixPath("journeys/j1.html"),
            )
        }
        model = compare_snapshots(_snap("1.0", r1), _snap("2.0", r2), references=refs, page=PurePosixPath("processes/acme/2.0/historico.html"))
        self.assertEqual(len(model["journeyImpacts"]), 1)
        impact = model["journeyImpacts"][0]
        self.assertEqual(impact["state"], "review_migration")
        self.assertIn("Permanece válida na versão original v1.0", impact["historicalNote"])
        self.assertEqual(impact["matchedIds"], ["X.1"])

    def test_real_published_versions_and_non_consecutive_comparison(self):
        reg = Registry(historical_root() / "process-content/releases.json")
        # Consecutive 26.12.13 -> 26.12.14 should surface guides without false catalog noise
        m14 = comparison_model(reg, "26.12.13", "26.12.14")
        self.assertGreater(m14["counts"]["added"], 0)
        self.assertEqual(m14["counts"]["total"], sum(c["counts"]["total"] for c in m14["categories"]))
        self.assertIn("guias", {c["id"] for c in m14["categories"]})

        # Non-consecutive 0.12 -> 26.12.15 directly from snapshots
        m_full = comparison_model(reg, "0.12", "26.12.15")
        self.assertEqual(m_full["counts"]["total"], len(m_full["items"]))
        self.assertEqual(m_full["counts"]["total"], sum(c["counts"]["total"] for c in m_full["categories"]))

        # Snapshot JS serialization is self-contained and safe
        js = snapshot_script(build_snapshot(reg.readers["26.12.15"]))
        self.assertTrue(js.startswith("window.__livingStudioSnapshot"))
        self.assertNotIn("</script>", js)

    def test_changelog_schema_accepts_optional_title_and_highlights(self):
        from jsonschema import Draft202012Validator
        schema = load(ROOT / "contracts/process-changelog.schema.json")
        validator = Draft202012Validator(schema)
        # Backward compatible (existing format)
        self.assertEqual(list(validator.iter_errors({
            "summary": "Resumo", "motivation": "Motivação", "impacts": [], "transition": [],
        })), [])
        # New optional editorial fields
        self.assertEqual(list(validator.iter_errors({
            "title": "Título curto",
            "summary": "Resumo",
            "motivation": "Motivação",
            "highlights": ["Destaque 1"],
            "impacts": ["Impacto 1"],
            "transition": ["Transição 1"],
        })), [])


if __name__ == "__main__":
    unittest.main()
