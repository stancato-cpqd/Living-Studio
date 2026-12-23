"""Verify document and link coverage with a synthetic process."""

from html.parser import HTMLParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from tools.process_studio.reader import build_reader
from tools.process_studio.test_adapter import document


class Links(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = []
        self.references = []
        self.feed(source.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.append(attributes["id"])
        for attribute in ("href", "src", "action"):
            if attribute in attributes:
                self.references.append(attributes[attribute])


class ReaderTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        data = document()
        structure = data["estrutura"]
        structure["navegacao"][0]["titulo"] = "Operação"
        structure["secoes"][0]["titulo"] = "Reservas"
        structure["secoes"].append({"id": "regras", "titulo": "Regras", "bloco_ids": ["termo"]})
        structure["blocos"]["termo"] = {
            "id": "termo", "secao_id": "regras", "tipo": "paragrafo",
            "texto": "Reserva — Bloqueio temporário de um item.", "trechos": [],
        }
        structure["blocos"]["fluxo"]["descricao"] = "Fluxo informacional e condições aprovados para ENTRAR."
        macro = data["catalogo"]["macroatividades"][0]
        macro["nome"] = "Organizar empréstimos"
        macro["subatividades"][0]["nome"] = "Registrar solicitação"
        artifact = data["catalogo"]["artefatos"][0]
        artifact.update(nome="Pedido de empréstimo", conteudo_minimo=["Data do pedido"])
        artifact["papeis"] = [{"papel_id": "AT", "contribuicao": "Conferir pedido"}]
        data["catalogo"]["papeis"] = [{"id": "AT", "nome": "Atendente"}]
        data["catalogo"]["operacoes"] = [{"id": "C", "nome": "Criar"}]
        artifact["interacoes"][0]["ocorrencias"] = [{
            "contexto": "Registrar o pedido recebido.",
            "por_operacao": [{"operacao": "C", "responsabilidades": [{"papel_id": "AT", "tipo": "executa"}]}],
        }]
        rows = (("Perfil ou papel de referência", "Contribuição esperada"),
                ("Atendente", "Orientar a pessoa e conferir a solicitação."))
        table = {"id": "responsabilidades", "secao_id": "reservas", "tipo": "tabela", "linhas": []}
        for i, row in enumerate(rows, 1):
            cells = []
            for j, value in enumerate(row, 1):
                key = f"papel-{i}-{j}"
                structure["blocos"][key] = {
                    "id": key, "secao_id": "reservas", "tipo": "paragrafo", "texto": value, "trechos": [],
                }
                cells.append({"id": f"celula-{i}-{j}", "bloco_ids": [key]})
            table["linhas"].append({"numero": i, "celulas": cells})
        structure["blocos"]["responsabilidades"] = table
        structure["secoes"][0]["bloco_ids"].append("responsabilidades")
        data["indices_semanticos"].update(
            glossario=[{"id": "G-1", "termo": "Reserva", "secao_id": "regras", "bloco_id": "termo"}],
            macroatividades=[{
                "macroatividade_id": "FILA", "secao_id": "reservas",
                "responsabilidades_contextuais_bloco_ids": ["responsabilidades"],
                "subatividades": [{"atividade_id": "ENTRAR", "heading_bloco_id": "regra", "conteudo_bloco_ids": ["fluxo"]}],
            }],
        )
        src = self.root / "source.json"
        src.write_text(json.dumps(data), encoding="utf-8")
        self.output = self.root / "output"
        self.index = build_reader(src, self.output)
        self.pages = self.index.parent

    def test_index_lists_all_sections_and_offers_direct_entity_links(self):
        index = self.index.read_text(encoding="utf-8")
        self.assertIn('data-map-finder', index)
        self.assertIn('data-find-bar hidden', index)
        self.assertIn('data-find-preview hidden', index)
        self.assertIn('data-sidebar-reader hidden', index)
        self.assertIn('data-map-role-detail="AT"', index)
        self.assertIn('data-map-library="playbook-book"', index)
        self.assertIn('data-map-library-open="playbook-artifacts" href="artefatos/index.html"', index)
        self.assertIn('<template data-entity-route="artefatos/PEDIDO.html">', index)
        self.assertIn('<template data-entity-route="papeis/AT.html">', index)
        self.assertIn('<strong>Artefatos</strong><small>1 artefato<', index)
        self.assertIn('data-station-detail="FILA"', index)
        self.assertNotIn('data-phase-shortcut', index)
        self.assertNotIn('data-process-task', index)
        self.assertNotIn('Fluxo informacional e condições aprovados para', index)
        self.assertIn("Registrar solicitação", index)
        self.assertIn('href="secoes/reservas.html"', index)
        self.assertIn('href="secoes/regras.html"', index)
        self.assertNotIn("Regra histórica", index)
        section = (self.pages / "secoes/reservas.html").read_text(encoding="utf-8")
        self.assertIn('href="reservas.html#fluxo"', section)
        self.assertIn('id="fluxo" class="activity-artifacts"', section)
        self.assertNotIn('Fluxo informacional e condições aprovados para', section)
        self.assertIn('href="../artefatos/PEDIDO.html"', section)
        self.assertNotIn("https://example.org/guia", section)
        artifact = (self.pages / "artefatos/PEDIDO.html").read_text(encoding="utf-8")
        self.assertIn('href="../papeis/AT.html"', artifact)
        self.assertIn("Data do pedido", artifact)
        glossary = (self.pages / "glossario.html").read_text(encoding="utf-8")
        self.assertIn('id="G-1"', glossary)
        self.assertIn('href="secoes/regras.html#termo"', glossary)

    def test_glossary_excludes_headings_and_table_headers_but_keeps_body_and_backlinks(self):
        data = document()
        structure = data["estrutura"]
        structure["navegacao"][0]["titulo"] = "Operação"
        structure["secoes"][0]["titulo"] = "Reservas"
        data["catalogo"]["macroatividades"][0]["nome"] = "Organizar empréstimos"
        data["catalogo"]["macroatividades"][0]["subatividades"][0]["nome"] = "Registrar solicitação"
        data["catalogo"]["artefatos"][0]["nome"] = "Pedido de empréstimo"
        structure["secoes"].append({"id": "regras", "titulo": "Regras", "bloco_ids": ["termo"]})
        structure["blocos"]["termo"] = {
            "id": "termo", "secao_id": "regras", "tipo": "paragrafo",
            "texto": "Reserva — Bloqueio temporário de um item.", "trechos": [],
        }
        structure["blocos"]["titulo-reserva"] = {
            "id": "titulo-reserva", "secao_id": "reservas", "tipo": "paragrafo",
            "estilo": "Heading2", "texto": "Sobre a Reserva", "trechos": [],
        }
        structure["blocos"]["corpo-reserva"] = {
            "id": "corpo-reserva", "secao_id": "reservas", "tipo": "paragrafo",
            "estilo": "Normal", "texto": "Primeira Reserva e segunda Reserva.", "trechos": [],
        }
        structure["blocos"]["th-reserva"] = {
            "id": "th-reserva", "secao_id": "reservas", "tipo": "paragrafo",
            "texto": "Reserva no cabeçalho", "trechos": [],
        }
        structure["blocos"]["td-reserva"] = {
            "id": "td-reserva", "secao_id": "reservas", "tipo": "paragrafo",
            "texto": "Reserva um e Reserva dois.", "trechos": [],
        }
        structure["blocos"]["tabela-reserva"] = {
            "id": "tabela-reserva", "secao_id": "reservas", "tipo": "tabela",
            "primeira_linha_cabecalho": True,
            "linhas": [
                {"numero": 1, "celulas": [{"id": "cabecalho", "bloco_ids": ["th-reserva"]}]},
                {"numero": 2, "celulas": [{"id": "dado", "bloco_ids": ["td-reserva"]}]},
            ],
        }
        structure["secoes"][0]["bloco_ids"].extend(["titulo-reserva", "corpo-reserva", "tabela-reserva"])
        data["indices_semanticos"]["glossario"] = [
            {"id": "G-1", "termo": "Reserva", "secao_id": "regras", "bloco_id": "termo"}
        ]
        src = self.root / "glossary-source.json"
        src.write_text(json.dumps(data), encoding="utf-8")
        output = self.root / "glossary-output"
        entry = build_reader(src, output)
        section = (entry.parent / "secoes/reservas.html").read_text(encoding="utf-8")
        self.assertIn('<h3 id="titulo-reserva">Sobre a Reserva</h3>', section)
        self.assertIn('<th scope=col><p id="th-reserva">Reserva no cabeçalho</p></th>', section)
        body = section.split('id="corpo-reserva">', 1)[1].split("</p>", 1)[0]
        self.assertEqual(body.count('class="process-term"'), 2)
        self.assertEqual(body.count("data-definition="), 2)
        cell = section.split('id="td-reserva">', 1)[1].split("</p>", 1)[0]
        self.assertEqual(cell.count('class="process-term"'), 2)
        self.assertEqual(cell.count("data-definition="), 2)
        glossary = (entry.parent / "glossario.html").read_text(encoding="utf-8")
        for block_id in ("titulo-reserva", "corpo-reserva", "th-reserva", "td-reserva"):
            self.assertIn(f'href="secoes/reservas.html#{block_id}"', glossary)

    def test_role_profile_recovers_narrative_and_keeps_structured_operations(self):
        index = self.index.read_text(encoding="utf-8")
        profile = index.split('data-map-role-detail="AT"', 1)[1].split("</article>", 1)[0]
        direct = (self.pages / "papeis/AT.html").read_text(encoding="utf-8")
        for source in (profile, direct):
            self.assertIn("Orientar a pessoa e conferir a solicitação.", source)
            self.assertIn("Registrar o pedido recebido.", source)
            self.assertIn("Criar — Executa", source)
            self.assertIn("Pedido de empréstimo", source)

    def test_all_local_links_and_search_destinations_resolve(self):
        pages = {path: Links(path) for path in self.output.rglob("*.html")}
        for path, page in pages.items():
            self.assertEqual(len(page.ids), len(set(page.ids)), path)
            for reference in page.references:
                self.check_target(path, reference, pages)
        rows = json.loads((self.pages / "indice-busca.json").read_text(encoding="utf-8"))
        indexed = {row["id"]: row["href"] for row in rows}
        activity = next(row for row in rows if row["id"] == "ENTRAR")
        self.assertEqual(activity["mapa"]["estacao"], "FILA")
        self.assertEqual(activity["mapa"]["atividade"], "ENTRAR")
        self.assertEqual(indexed["ENTRAR"], "secoes/reservas.html#regra")
        self.assertEqual(indexed["G-1"], "glossario.html#G-1")
        self.assertEqual(indexed["AT"], "papeis/AT.html")
        self.assertNotIn("regra-antiga", indexed)
        for row in rows:
            self.check_target(self.pages / "busca.html", row["href"], pages)
            self.assertNotIn("Regra histórica", row["texto"])

    def test_versioned_markdown_and_classic_reader_share_the_bpmn(self):
        overview = (self.pages / "visao-geral.html").read_text(encoding="utf-8")
        preview = (self.pages / "documentacao.html").read_text(encoding="utf-8")
        markdown = (self.pages / "documentacao.md").read_text(encoding="utf-8")
        self.assertEqual(self.pages.name, "2.0")
        self.assertIn("Versão 2.0", markdown)
        self.assertIn('<a href="#fluxo">Fluxo</a>', markdown)
        self.assertIn("<table>", markdown)
        self.assertIn("Pedido de empréstimo", markdown)
        self.assertNotIn("Regra histórica", markdown)
        self.assertIn('download>Baixar Markdown', preview)
        self.assertIn('src="processo-bpmn.svg"', overview.split("Macroatividades</h2>")[0])
        self.assertIn('src="processo-bpmn.svg"', preview)
        self.assertIn("![Diagrama BPMN](processo-bpmn.svg)", markdown.split("## Reservas")[0])
        with ZipFile(self.pages / "documentacao.zip") as archive:
            for filename in ("documentacao.md", "processo-bpmn.svg", "processo.bpmn"):
                self.assertEqual(archive.read(filename), (self.pages / filename).read_bytes())

    def check_target(self, path, reference, pages):
        with self.subTest(path=path.name, reference=reference):
            link = urlsplit(reference)
            if link.scheme:
                return
            target = (path.parent / unquote(link.path)).resolve() if link.path else path
            self.assertTrue(target.is_file())
            if link.fragment:
                self.assertIn(unquote(link.fragment), pages[target].ids)


if __name__ == "__main__":
    unittest.main()
