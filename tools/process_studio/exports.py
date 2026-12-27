"""Export the active reader document in its versioned directory."""

from html import escape
from io import BytesIO
import re
from zipfile import ZIP_DEFLATED, ZipFile

from tools.process_studio.bpmn import Diagram
from tools.process_studio.enablers import catalog_html, method_support
from tools.process_studio.preview import PROCESS_STATES, href, label, section


def markdown_text(text):
    text = escape(" ".join(text.split()), quote=False)
    text = re.sub(r"([\\`*_\[\]#!|~])", r"\\\1", text)
    return re.sub(r"^(\d*)([.+-])(?= )", r"\1\\\2", text)


def paragraph_markdown(reader, route, block):
    if not block.get("trechos"):
        return markdown_text(block.get("texto", ""))
    pieces = []
    for run in block["trechos"]:
        if "imagem_id" in run:
            image, name = reader.images[run["imagem_id"]]
            pieces.append(f"![{markdown_text(name)}](<{href(route, image)}>)")
            continue
        raw = run.get("texto", "")
        whitespace = bool(raw) and not raw.strip()
        text = markdown_text(raw)
        if text and run.get("negrito"):
            text = f"**{text}**"
        if text and (link := run.get("link")):
            url = (reader.block_link(route, link["bloco_destino_id"]) if "bloco_destino_id" in link
                   else link["url"])
            url = escape(url, quote=False).replace("\r", "%0D").replace("\n", "%0A")
            text = f"[{text}](<{url}>)"
        before = " " if raw[:1].isspace() else ""
        after = " " if raw[-1:].isspace() else ""
        pieces.append(" " if whitespace else before + text + after)
    return "".join(pieces).strip()


def block_markdown(reader, route, key, *, opening=False):
    block = reader.blocks[key]
    if block["tipo"] in {"tabela", "referencia_estruturada"}:
        return reader.block_html(route, key)
    anchor = f'<a id="{escape(key, quote=True)}"></a>'
    if block["tipo"] in {"espaco", "quebra_secao"} or (opening and block.get("estilo") == "Title"):
        return anchor
    level = {"Title": 3, "Heading1": 3, "Heading2": 4, "Heading3": 5}.get(block.get("estilo"))
    content = paragraph_markdown(reader, route, block)
    return anchor + "\n\n" + ("#" * level + " " if level else "") + content


class ProcessExports:
    def __init__(self, root, catalog, macros):
        self.markdown = root / "documentacao.md"
        self.view = root / "documentacao.html"
        self.archive = root / "documentacao.zip"
        self.bpmn = root / "processo.bpmn"
        self.image = root / "processo-bpmn.svg"
        self.diagram = Diagram(catalog, macros) if macros else None

    def diagram_transitions(self):
        """Describe the actual BPMN edges, not the legacy macro ID mapping."""
        def name(key):
            node = self.diagram.nodes[key]
            if node.kind == "parallelGateway":
                direction = self.diagram.directions.get(key, node.name)
                return {"Diverging": "Abertura paralela", "Converging": "Junção paralela"}.get(
                    direction, node.name)
            return node.name
        return [
            f"{name(source)} → {name(target)}" +
            (f" (condição: {self.diagram.conditions[source, target]})"
             if (source, target) in self.diagram.conditions else "")
            for source, target in self.diagram.flows
        ]

    def figure(self, route, *, downloads=False):
        if self.diagram is None:
            return ""
        image, bpmn = href(route, self.image), href(route, self.bpmn)
        transitions = "".join(
            f"<li>{escape(row)}</li>" for row in self.diagram_transitions()
        )
        tasks = "".join(f"<li>{escape(name)}</li>" for name in self.diagram.names.values())
        transitions = f"<p>Transições</p><ul>{transitions}</ul>" if transitions else ""
        description = (f'<details><summary>Diagrama em texto</summary><p>Macroatividades</p>'
                       f'<ul>{tasks}</ul>{transitions}</details>')
        links = (f' <a href="{href(route, self.view)}">Visualizar documentação</a> '
                 f'<a href="{href(route, self.markdown)}" download>Baixar Markdown</a>' if downloads else "")
        return section("BPMN de macroatividades", (
            '<figure class="process-bpmn"><div class="process-bpmn-scroll" role="region" '
            'tabindex="0" aria-label="Diagrama BPMN">'
            f'<a href="{image}"><img src="{image}" alt="Ampliar diagrama BPMN de macroatividades"></a></div>'
            f'<figcaption>{escape(self.diagram.note)}</figcaption></figure>{description}'
            f'<p class="process-export-links"><a href="{bpmn}" download>Baixar BPMN</a>{links}</p>'
        ))

    def write(self, reader):
        process = reader.process
        status = f'Versão {process["versao_proposta"]} · {label(process["estado"], PROCESS_STATES)}'
        opening = reader.structure["abertura"]["bloco_ids"]
        keys = reader.section_order()
        parts = ["# " + markdown_text(process["nome"]), markdown_text(status)]
        parts.extend(block_markdown(reader, self.markdown, key, opening=True) for key in opening)
        if reader.enablers:
            parts.append("## Habilitadores estratégicos")
            for key, row in reader.enablers.items():
                parts.append("### " + markdown_text(row["nome"]))
                parts.append(markdown_text(row["proposito"]))
                if any(key in refs for refs in reader.enabler_process_guidance.values()):
                    parts.append("**Orientações gerais de utilização** — " + markdown_text(row["orientacao"]))
                for method in reader.enabler_methods.values():
                    if method["habilitador"] == key:
                        parts.extend(("#### " + markdown_text(method["nome"]), markdown_text(method["descricao"]),
                                      markdown_text(method["orientacao"])))
                        if steps := method.get("como_comecar"):
                            parts.append("##### Como começar")
                            parts.append("\n".join(f"{i}. {markdown_text(step)}" for i, step in enumerate(steps, 1)))
                        parts.append("##### Referências oficiais")
                        parts.extend(f"- [{markdown_text(s['titulo'])}]({s['url']})" for s in method["fontes"])
        body = [f'<p>{escape(status)}</p>']
        for key in opening:
            if reader.blocks[key].get("estilo") == "Title":
                body.append(f'<span id="{escape(key, quote=True)}"></span>')
            else:
                body.append(reader.block_html(self.view, key))
        if reader.enablers:
            body.append(section("Habilitadores estratégicos", catalog_html(reader, self.view)))
        files = reader.files
        if self.diagram is not None:
            files[self.bpmn], files[self.image] = self.diagram.render(process["nome"])
            parts.extend(("## BPMN de macroatividades", f"![Diagrama BPMN]({self.image.name})",
                          self.diagram.note, f"[Baixar BPMN]({self.bpmn.name})"))
            if transitions := self.diagram_transitions():
                parts.extend(("### Transições do BPMN", "\n".join("- " + markdown_text(row) for row in transitions)))
            body.append(self.figure(self.view))
        body.append('<article class="panel document">')
        for key in keys:
            row = reader.sections[key]
            title = row["titulo"]
            parts.append("## " + markdown_text(title))
            for block in reader.section_block_order(row):
                parts.append(block_markdown(reader, self.markdown, block))
                if block in reader.enabler_after:
                    target, macro = reader.enabler_after[block]
                    for enabler, entry in reader.enabler_guidance.get(target, {}).items():
                        if not macro and entry.get("blocos"):
                            continue  # already present in the source paragraph above
                        title = reader.enablers[enabler]["nome"]
                        if enabler in reader.enabler_gains.get(target, {}):
                            title += " — ganho do habilitador"
                        parts.append("**" + markdown_text(title) + "** — " + markdown_text(entry["texto"]))
                    for method in reader.enabler_methods.values():
                        if target in method["orientacoes"]:
                            parts.append("**" + markdown_text(method["nome"]) + "** — "
                                         + method_support(method, target) + ". " + markdown_text(method["orientacoes"][target]))
                            artifacts = ", ".join(
                                f'[{markdown_text(reader.artifacts[item]["nome"])}]({href(self.markdown, reader.artifact_pages[item])})'
                                for item in method.get("artefatos", {}).get(target, ())
                            )
                            if artifacts:
                                parts.append("Artefatos relacionados: " + artifacts)
            body.append(f"<h2>{escape(title)}</h2>")
            body.append(reader.render_blocks(self.view, reader.section_block_order(row)))
        body.append('</article>')
        if reader.guides:
            parts.append("## Guias e técnicas (complementares)")
            parts.extend(f"- [{markdown_text(row['title'])}]({href(self.markdown, reader.guide_pages[key].with_name('index.md'))})"
                         for key, row in reader.guides.items())
            body.append(section("Guias e técnicas", f'<a href="{href(self.view, reader.guide_index)}">Explorar catálogo de guias</a>'))
        files[self.markdown] = "\n\n".join(parts) + "\n"
        attachments = [self.markdown, *(path for path, _ in reader.images.values())]
        if self.diagram is not None:
            attachments.extend((self.image, self.bpmn))
        attachments.extend(path for path in files if path.is_relative_to(reader.guide_index.parent) and path.suffix != ".html")
        archive = BytesIO()
        with ZipFile(archive, "w") as bundle:
            for path in attachments:
                bundle.writestr(path.relative_to(self.markdown.parent).as_posix(), files[path], ZIP_DEFLATED)
        files[self.archive] = archive.getvalue()
        actions = (f'<p class="process-export-links"><a href="{self.markdown.name}" download>Baixar Markdown</a> '
                   f'<a href="{self.archive.name}" download>Baixar Markdown e imagens (ZIP)</a></p>')
        reader.page(self.view, "Documentação do processo", actions + "".join(body),
                    ((process["nome"], reader.index),))
