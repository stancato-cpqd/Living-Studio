"""Exercise the process input boundary with synthetic content."""

from hashlib import sha256
import unittest

from tools.process_studio.adapter import ProcessInputError, adapt, apply_artifact_types, unique_keys


def document():
    return {
        "schema_version": "1.0.0",
        "processo": {
            "id": "emprestimos", "nome": "Empréstimos",
            "versao_proposta": "2.0", "estado": "minuta",
        },
        "estrutura": {
            "navegacao": [{"id": "nav", "secao_ids": ["reservas"]}],
            "abertura": {"id": "inicio", "bloco_ids": []},
            "secoes": [{"id": "reservas", "macroatividade_id": "FILA", "bloco_ids": ["quadro", "fluxo"]}],
            "blocos": {
                "quadro": {
                    "id": "quadro", "secao_id": "reservas", "tipo": "tabela",
                    "linhas": [{"numero": 1, "celulas": [{"id": "celula", "bloco_ids": ["regra"]}]}],
                },
                "regra": {
                    "id": "regra", "secao_id": "reservas", "tipo": "paragrafo", "texto": "Fila de empréstimos.",
                    "trechos": [{"texto": "Fluxo", "link": {
                        "url": "https://example.org/guia",
                        "bloco_destino_id": "fluxo", "secao_destino_id": "reservas",
                    }}],
                },
                "fluxo": {
                    "id": "fluxo", "secao_id": "reservas", "tipo": "referencia_estruturada",
                    "modo": "fluxo_subatividade", "referencia_catalogo": {"atividade_id": "ENTRAR"},
                    "blocos_base_substituidos": ["regra-antiga"],
                },
                "regra-antiga": {
                    "id": "regra-antiga", "secao_id": "reservas", "tipo": "paragrafo",
                    "texto": "Regra histórica.", "trechos": [{"imagem_id": "imagem-antiga"}],
                },
            },
        },
        "catalogo": {
            "macroatividades": [{
                "id": "FILA", "subatividades": [{
                    "id": "ENTRAR", "fluxo_artefatos": [{"artefato_id": "PEDIDO", "papeis_fluxo": ["entrada"]}],
                }],
            }],
            "artefatos": [{"id": "PEDIDO", "interacoes": [{"atividade_id": "ENTRAR", "papeis_fluxo": ["entrada"]}]}],
        },
        "indices_semanticos": {"criterios": [{"id": "CR-1", "tabela_id": "quadro", "linha": 1}]},
        "historico_migracao": {"ordem_original_blocos_raiz": ["quadro", "regra-antiga"]},
        "recursos": {"imagens": [{
            "id": "imagem-antiga", "conteudo_base64": "ZXhhbXBsZQ==",
            "bytes": 7, "sha256": sha256(b"example").hexdigest(),
        }]},
    }


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.source = document()
        self.blocks = self.source["estrutura"]["blocos"]

    def test_visual_profile_is_version_bound_and_complete(self):
        profile = {"processo_id": "emprestimos", "versao": "2.0", "tipos": {"PEDIDO": "ticket"}}
        apply_artifact_types(self.source, profile)
        model, _ = adapt(self.source)
        self.assertEqual(model["catalogo"]["artefatos"][0]["tipo_visual"], "ticket")
        for altered in ({"versao": "1.0"}, {"tipos": {}}, {"tipos": {"PEDIDO": "invalid"}}):
            with self.assertRaises(ProcessInputError):
                apply_artifact_types(self.source, dict(profile, **altered))

    def test_keeps_order_and_projects_table_children_without_archived_content(self):
        model, report = adapt(self.source)
        blocks = model["estrutura"]["blocos"]
        self.assertEqual(list(blocks), ["quadro", "regra", "fluxo"])
        self.assertEqual(model["estrutura"]["secoes"][0]["bloco_ids"], ["quadro", "fluxo"])
        self.assertEqual(blocks["quadro"]["linhas"][0]["celulas"][0]["bloco_ids"], ["regra"])
        self.assertNotIn("blocos_base_substituidos", blocks["fluxo"])
        self.assertIn("blocos_base_substituidos", self.blocks["fluxo"])
        self.assertEqual(model["recursos"]["imagens"], [])
        self.assertEqual(report["versao_processo"], "2.0")
        self.assertEqual(report["schema_version"], "1.0.0")
        self.assertEqual(report["blocos_ativos"], 3)
        self.assertEqual(report["blocos_historicos"], 1)
        self.assertEqual(report["imagens_verificadas"], 1)
        self.assertEqual(report["links_internos_ativos"], 1)
        self.assertEqual(report["vinculos_atividade_artefato"], 1)

    def test_rejects_link_from_active_content_into_history(self):
        self.blocks["regra"]["trechos"][0]["link"]["bloco_destino_id"] = "regra-antiga"
        with self.assertRaisesRegex(ProcessInputError, "bloco_destino_id.*regra-antiga"):
            adapt(self.source)

    def test_rejects_missing_table_children_and_table_cycles(self):
        for child, error in [("ausente", "referência sem destino"), ("quadro", "ciclo de blocos")]:
            with self.subTest(child=child):
                self.blocks["quadro"]["linhas"][0]["celulas"][0]["bloco_ids"] = [child]
                with self.assertRaisesRegex(ProcessInputError, error):
                    adapt(self.source)

    def test_rejects_indexed_row_outside_table(self):
        self.source["indices_semanticos"]["criterios"][0]["linha"] = 2
        with self.assertRaisesRegex(ProcessInputError, "linha sem destino"):
            adapt(self.source)

    def test_rejects_unhandled_structured_reference(self):
        self.blocks["fluxo"]["modo"] = "modo-desconhecido"
        with self.assertRaisesRegex(ProcessInputError, "/fluxo/modo"):
            adapt(self.source)

    def test_rejects_divergent_artifact_flow(self):
        self.source["catalogo"]["artefatos"][0]["interacoes"][0]["papeis_fluxo"] = ["saida"]
        with self.assertRaisesRegex(ProcessInputError, "fluxo divergente.*ENTRAR.*PEDIDO"):
            adapt(self.source)

    def test_checks_integrity_even_for_an_archived_image(self):
        self.source["recursos"]["imagens"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ProcessInputError, "/imagem-antiga/sha256"):
            adapt(self.source)

    def test_rejects_unsupported_source_schema(self):
        self.source["schema_version"] = "2.0.0"
        with self.assertRaisesRegex(ProcessInputError, "/schema_version"):
            adapt(self.source)

    def test_rejects_duplicate_json_keys(self):
        with self.assertRaisesRegex(ProcessInputError, "chave JSON duplicada"):
            unique_keys([("id", "first"), ("id", "second")])


if __name__ == "__main__":
    unittest.main()
