"""Generate the local index-to-artifact preview from an adapted process."""

import argparse
import json
from functools import cache, lru_cache
from hashlib import sha256
from html import escape
from tools.studio_navigation import FAVICON, favicon_link, studio_header, theme_button
from pathlib import Path, PurePosixPath
from posixpath import relpath
import re
from shutil import copyfile

from tools.process_studio.adapter import ProcessInputError, read_process


DESIGN_SYSTEM = Path(__file__).resolve().parents[2] / "design-system"
STATIC = PurePosixPath("processes", "static")
PLAYBOOK_ASSETS = {
    "reader.css", "artifact-conditions.css", "artifact-conditions.js", "changelog.css", "changelog.js", "playbook.css", "process-map.js", "map-mascots.js", "process-reading.js", "playbook-search.js", "playbook-search.css",
    "playbook-library.js", "playbook-library.css", "flow-live.js", "flow-live.css", "playbook-terms.js", "role-team.webp",
}
FLOW_LABELS = {
    "entrada": "Entrada",
    "saida": "Saída",
    "intermediario": "Intermediário",
    "referencia_contextual": "Referência contextual",
}
# Operations and flow direction are independent. A published artifact is not
# necessarily concluded; a validation operation is not evidence of approval.
ACTION_BADGES = {
    "U": ("Consultado", "consulted"),
    "C": ("Criado", "created"),
    "A": ("Atualizado", "updated"),
    "V": ("Validado", "validated"),
    "F": ("Concluído", "completed"),
    "P": ("Publicado", "published"),
}


def artifact_actions(artifact, activity_id, operations=None):
    """Use declared operations from this interaction, never infer from flow direction."""
    codes = set()
    for interaction in artifact.get("interacoes", []):
        if interaction.get("atividade_id") != activity_id:
            continue
        for occurrence in interaction.get("ocorrencias", []):
            codes.update(occurrence.get("operacoes", []))
            codes.update(row["operacao"] for row in occurrence.get("por_operacao", []))
    badges = [badge for code, badge in ACTION_BADGES.items() if code in codes]
    for code in sorted(codes - ACTION_BADGES.keys()):
        name = (operations or {}).get(code, {}).get("nome", code)
        badges.append((name, "unspecified"))
    return badges or [("Ação não especificada", "unspecified")]


# Keep predictions separate from observed journey events. A branch is shown only
# for an explicitly alternate flow, never inferred from conditionality or relevance.
CONDITION_ICON = ('<svg class="artifact-condition-icon" viewBox="0 0 24 24" '
                  'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
                  'stroke-linejoin="round" aria-hidden="true" focusable="false">'
                  '<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/>'
                  '<circle cx="18" cy="5" r="2"/><path d="M6 7v10M18 7a12 12 0 0 1-12 12"/></svg>')


def artifact_action_details(artifact, activity_id, operations=None):
    """Preserve each operation's own condition, including mixed occurrences."""
    by_code = {}
    for interaction in artifact.get("interacoes", []):
        if interaction.get("atividade_id") != activity_id:
            continue
        for occurrence in interaction.get("ocorrencias", []):
            rows = {row["operacao"]: row for row in occurrence.get("por_operacao", [])}
            for code in dict.fromkeys([*occurrence.get("operacoes", []), *rows]):
                row = rows.get(code, {})
                conditional = row.get("condicional", occurrence.get("condicional")) is True
                condition = row.get("condicao") or ""
                context = occurrence.get("contexto") or ""
                item = {"conditional": conditional, "condition": condition, "context": context,
                        "flow": row.get("fluxo_operacao", "normal")}
                entries = by_code.setdefault(code, [])
                if item not in entries:
                    entries.append(item)
    order = [code for code in ACTION_BADGES if code in by_code] + sorted(by_code.keys() - ACTION_BADGES.keys())
    return [
        {"label": ACTION_BADGES.get(code, ((operations or {}).get(code, {}).get("nome", code), "unspecified"))[0],
         "tone": ACTION_BADGES.get(code, ("", "unspecified"))[1],
         "conditions": by_code[code]}
        for code in order
    ] or [{"label": "Ação não especificada", "tone": "unspecified", "conditions": []}]


RESULT_ACTION_LABELS = {"created": "Criar", "updated": "Atualizar", "validated": "Validar",
                        "completed": "Concluir", "published": "Publicar"}


def artifact_action_badges(artifact, activity_id, operations=None, *, result_text=False, input_text=False, compact=False, essential_only=False):
    markup = []
    for item in artifact_action_details(artifact, activity_id, operations):
        name, tone, conditions = item["label"], item["tone"], item["conditions"]
        if essential_only and tone == "updated":
            continue
        if input_text:
            if tone == "consulted":
                if compact:
                    continue
                name = "Quando aplicável" if conditions and all(c["conditional"] for c in conditions) else "Contexto"
            elif tone == "validated":
                name = "Validar"
        if result_text:
            if tone not in RESULT_ACTION_LABELS:
                continue
            name = RESULT_ACTION_LABELS[tone]
        cls = f"artifact-action action-{tone}"
        # An operation can occur on both paths: preserve both badges and conditions.
        for flow in ("normal", "alternativo"):
            entries = [c for c in conditions if c["flow"] == flow]
            if not entries:
                continue
            alternate = flow == "alternativo"
            if essential_only and alternate:
                continue
            if any(c["conditional"] or c["condition"] or c["context"] for c in entries) or alternate:
                data = escape(json.dumps(entries, ensure_ascii=False), quote=True)
                title = escape(f'{artifact["nome"]} · {name}', quote=True)
                qualifier = " — fluxo alternativo" if alternate else ""
                aria = escape(f'{name}{qualifier}. Consultar condições e contexto de {artifact["nome"]}', quote=True)
                style = " artifact-action-alternative" if alternate else ""
                icon = CONDITION_ICON if alternate else ""
                markup.append(f'<button type="button" class="{cls} artifact-action-disclosure{style}" '
                              f'data-operation-conditions="{data}" data-operation-title="{title}" '
                              f'aria-haspopup="dialog" aria-label="{aria}">{icon}<span>{escape(name)}</span></button>')
            else:
                markup.append(f'<span class="{cls}">{escape(name)}</span>')
        if not conditions:
            markup.append(f'<span class="{cls}">{escape(name)}</span>')
    return ('<span class="artifact-operation-separator" aria-hidden="true"> · </span>'.join(markup)
            if result_text or input_text else "".join(markup))


def badge_context(details):
    """Shared link tooltip data; content is escaped and navigation remains a link."""
    return f' data-badge-context="{escape(json.dumps(details, ensure_ascii=False), quote=True)}"' if details else ""


def artifact_input_context(artifact, activity_id, operations):
    return _artifact_badge_context(artifact_action_details(artifact, activity_id, operations))


def artifact_result_context(actions, *, include_consulted=False):
    """Expose every predicted result operation and condition on the artifact link."""
    return _artifact_badge_context(actions, result=True, include_consulted=include_consulted)


def _artifact_badge_context(actions, *, result=False, include_consulted=False):
    details = []
    for item in actions:
        if result and item["tone"] not in RESULT_ACTION_LABELS and not (include_consulted and item["tone"] == "consulted"):
            continue
        label = (RESULT_ACTION_LABELS.get(item["tone"], "Consultar") if result else item["label"])
        for condition in item["conditions"]:
            qualification = "Quando aplicável" if condition["conditional"] else "Operação prevista"
            if condition["flow"] == "alternativo":
                qualification = "Fluxo alternativo · " + qualification
            details.append({"operation": label, "responsibility": qualification,
                            "condition": condition["condition"], "context": condition["context"]})
    return badge_context(details)


def artifact_condition_legend(markup):
    if "data-operation-conditions=" not in markup:
        return ""
    alternate = (f'{CONDITION_ICON}<span>Fluxo alternativo.</span> '
                 if "artifact-action-alternative" in markup else "")
    return (f'<p class="artifact-condition-legend">{alternate}'
            '<span>Selecione um badge para ver condições e contexto.</span></p>')


# Presentation precedence only. Preserve every declared badge and the original
# flow order when two artifacts share the same earliest operation.
ARTIFACT_ACTION_ORDER = {
    "consulted": 0, "created": 1, "updated": 2, "validated": 3,
    "published": 4, "completed": 4, "unspecified": 5,
}


def ordered_activity_artifacts(activity, artifacts, operations=None):
    """Return a stable display order, not a new execution or flow policy."""
    def priority(flow):
        badges = artifact_actions(artifacts[flow["artefato_id"]], activity["id"], operations)
        return min(ARTIFACT_ACTION_ORDER.get(tone, 5) for _, tone in badges)

    return sorted(activity.get("fluxo_artefatos", []), key=priority)


def ordered_macro_artifacts(macro, artifacts, contexts=(), operations=None):
    """First appearance in activity display order; then collaborative and inventory-only links."""
    first_seen = {}
    macro_id = macro["id"]
    activities = list(macro["subatividades"])
    activities.extend(context for context in contexts if macro_id in context.get("macro_ids", []))
    for activity in activities:
        for flow in ordered_activity_artifacts(activity, artifacts, operations):
            artifact_id = flow["artefato_id"]
            first_seen.setdefault(artifact_id, artifacts[artifact_id])
    # Preserve declared macro links with no local or collaborative interaction.
    for artifact_id, artifact in artifacts.items():
        if macro_id in artifact.get("macro_ids", []):
            first_seen.setdefault(artifact_id, artifact)
    return list(first_seen.items())


PROCESS_STATES = {
    "minuta_process_as_code_em_validacao": "Minuta em validação",
    "historical": "Versão histórica",
    "published": "Versão publicada",
    "processo_vigente": "Versão vigente",
}
ARTIFACT_STATES = {
    "proposta_detalhada": "Proposta detalhada",
    "referencia_validada_normalizada": "Referência validada e normalizada",
}


def segment(value):
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?", value):
        raise ProcessInputError(f"Identificador incompatível com a URL da prévia: {value!r}")
    # Device names are reserved even when followed by a file extension on Windows.
    if value.split(".", 1)[0].casefold() in {
        "con", "prn", "aux", "nul", *(f"{port}{n}" for port in ("com", "lpt") for n in range(1, 10)),
    }:
        raise ProcessInputError(f"Identificador reservado no sistema de arquivos: {value!r}")
    return value


@lru_cache(maxsize=32768)
def _relative_href(parent, target):
    # Pure path projection: pages in the same directory share the result.
    return escape(relpath(target, parent), quote=True)


def href(page, target):
    return _relative_href(page.parent, target)


@cache
def asset_revision(name):
    return sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()[:12]


def asset_href(page, name):
    url = href(page, STATIC / name)
    return f"{url}?v={asset_revision(name)}" if name in PLAYBOOK_ASSETS else url


def label(value, labels):
    return labels.get(value, value.replace("_", " ").capitalize())


def section(title, body):
    return f'<section class="panel"><h2>{escape(title)}</h2>{body}</section>' if body else ""


def paragraph(text):
    return f"<p>{escape(text)}</p>" if text else ""


def text_list(values):
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in values) + "</ul>" if values else ""


def block_content(model, identifiers):
    paragraphs = []
    for identifier in identifiers:
        block = model["estrutura"]["blocos"][identifier]
        if block["tipo"] == "paragrafo":
            paragraphs.append(paragraph(block["texto"]))
        elif block["tipo"] == "espaco" or block.get("modo") == "fluxo_subatividade":
            continue
        else:
            raise ProcessInputError(f"Bloco {identifier} fora dos tipos exibidos nesta prévia")
    return "".join(paragraphs)


def card(page, target, identifier, title, description="", context="", *, icon=""):
    return f"""
<li>
  <a class="card-link" href="{href(page, target)}" id="{escape(identifier)}">
    <span class="record-id">{escape(identifier)}</span>
    <span class="card-title">{icon}{escape(title)}</span>
    {f'<span class="card-detail">{escape(description)}</span>' if description else ''}
    {f'<span class="card-context">{escape(context)}</span>' if context else ''}
    <span class="card-arrow" aria-hidden="true">→</span>
  </a>
</li>"""


def page_html(
    page, index, process, title, body, ancestors=(), identifier="", states=(),
    *, navigation=(), stylesheets=(), scripts=(), header=None, map_return=False, classic_index=None,
    classic_navigation="", classic_version="",
):
    crumbs = "".join(
        f'<li><a href="{href(page, target)}">{escape(name)}</a></li>'
        for name, target in ancestors
    )
    breadcrumb = (
        f'<nav class="breadcrumbs" aria-label="Localização"><ol>{crumbs}'
        f'<li><span aria-current="page">{escape(title)}</span></li></ol></nav>'
        if crumbs else ""
    )
    badges = "".join(f'<span class="badge">{escape(state)}</span>' for state in states)
    metadata = f'<span class="record-id">{escape(identifier)}</span>' if identifier else ""
    nav_links = "".join(
        f'<a href="{href(page, target)}"' + (' aria-current="page"' if target == page else "") + f'>{escape(name)}</a>'
        for name, target in navigation if name != "Jornadas"
    )
    nav = f'<nav class="studio-nav" aria-label="Process Studio">{nav_links}</nav>' if nav_links else ""
    theme = theme_button()
    journeys_entry = next((target for name, target in navigation if name == "Jornadas"), None)
    back = (f'<a class="studio-tab studio-map-return" href="{href(page, index)}" aria-label="Voltar ao mapa" title="Voltar ao mapa">← <span>Voltar ao mapa</span><small>Mapa</small></a>' if map_return else "")
    topbar = header(nav, theme) if header else studio_header(
        page, process_entry=classic_index or index, journeys_entry=None if classic_index else journeys_entry, active="Processos", settings=theme, actions=back, home_entry=journeys_entry,
    ) + (f'<div class="topbar"><div class="topbar-inner">{nav}</div></div>' if nav else "")
    extra_scripts = "\n".join(f'<script defer src="{asset_href(page, name)}"></script>' for name in scripts)
    styles = "\n".join(
        f'<link rel="stylesheet" href="{asset_href(page, name)}">'
        for name in ("tokens.css", "themes.css", "preview.css", "studio_navigation.css", *stylesheets)
    )
    classic_class = ' class="classic-reader"' if classic_index else ""
    heading_meta = (classic_version or f'<div class="heading-meta"><span class="edition">v{escape(process["versao_proposta"])}</span>{badges}</div>') if classic_index else (
        f'<div class="heading-meta">{metadata}<span class="edition">v{escape(process["versao_proposta"])}</span>{badges}</div>')
    layout_class = "shell classic-shell" if classic_navigation else "shell"
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{escape(title)} · Living Studio</title>
{favicon_link(page)}
{styles}
<script src="{href(page, STATIC / 'theme.js')}"></script>
{extra_scripts}
</head>
<body{classic_class}>
<a class="skip-link" href="#conteudo">Pular para o conteúdo</a>
{topbar}
<div class="{layout_class}">
  {breadcrumb}
  {classic_navigation}
  <main id="conteudo" tabindex="-1" data-process-root="{href(page, index)}">
    <header class="page-heading">
      {heading_meta}
      <h1>{escape(title)}</h1>
    </header>
    {body}
  </main>
</div>
<script>
  if (window.SGTheme) {{
    const theme = document.getElementById('theme');
    theme.hidden = false;
    theme.addEventListener('click', () => SGTheme.open());
  }}
</script>
</body>
</html>
"""


def artifact_body(artifact, roles, back, *, back_label="Voltar à atividade", linked_roles=None):
    details = (
        section("Conteúdo mínimo", text_list(artifact.get("conteudo_minimo", [])))
        + section("Critérios de suficiência", text_list(artifact.get("criterios_suficiencia", [])))
    )
    source = artifact.get("fonte_oficial_sugerida", {})
    role_rows = []
    for entry in artifact.get("papeis", []):
        role_id = entry["papel_id"]
        name = escape(roles[role_id])
        if linked_roles is not None:
            name = f'<a href="{linked_roles[role_id]}">{name}</a>'
        role_rows.append(f'<li>{name} — {escape(entry["contribuicao"])}</li>')
    related = "<ul>" + "".join(role_rows) + "</ul>" if role_rows else ""
    context = (
        section("Aplicabilidade", paragraph(artifact.get("aplicabilidade")))
        + section("Representação", paragraph(artifact.get("representacoes")))
        + section("Fonte oficial sugerida", paragraph(source.get("orientacao")))
        + section("Papéis", related)
    )
    return f"""
<div class="reading-grid">
  <div class="column">{paragraph(artifact.get("finalidade"))}{details}</div>
  <aside class="column" aria-label="Contexto do artefato">{context}</aside>
</div>
{f'<a class="back-link" href="{back}">← {escape(back_label)}</a>' if back else ''}"""


def preview_pages(model, macro_id, activity_id):
    process = model["processo"]
    catalog = model["catalogo"]
    try:
        macro = next(row for row in catalog["macroatividades"] if row["id"] == macro_id)
        activity = next(row for row in macro["subatividades"] if row["id"] == activity_id)
        macro_index = next(
            row for row in model["indices_semanticos"].get("macroatividades", [])
            if row["macroatividade_id"] == macro_id
        )
        activity_index = next(row for row in macro_index["subatividades"] if row["atividade_id"] == activity_id)
    except StopIteration as exc:
        raise ProcessInputError(f"Macroatividade {macro_id} ou atividade {activity_id} não encontrada no catálogo e no índice") from exc

    root = PurePosixPath("processes", segment(process["id"].lower()), segment(process["versao_proposta"]))
    index = root / "index.html"
    macro_page = root / "macroatividades" / (segment(macro_id) + ".html")
    activity_page = root / "atividades" / (segment(activity_id) + ".html")
    origin = ((process["nome"], index),)
    lineage = (*origin, (macro["nome"], macro_page))
    process_state = label(process["estado"], PROCESS_STATES)

    objectives = macro_index.get("objetivo_bloco_ids", [])
    description = " ".join(model["estrutura"]["blocos"][key]["texto"] for key in objectives
                           if model["estrutura"]["blocos"][key]["tipo"] == "paragrafo")
    pages = {
        index: page_html(
            index, index, process, process["nome"],
            section("Macroatividades", '<ul class="cards">' + card(index, macro_page, macro_id, macro["nome"], description) + "</ul>"),
            states=(process_state,),
        ),
        macro_page: page_html(
            macro_page, index, process, macro["nome"],
            section("Objetivo", block_content(model, objectives))
            + section("Atividades", '<ul class="cards">' + card(
                macro_page, activity_page, activity_id, activity["nome"], activity.get("resultado_esperado", ""),
            ) + "</ul>"),
            ancestors=origin, identifier=macro_id, states=(process_state,),
        ),
    }

    artifacts = {row["id"]: row for row in catalog.get("artefatos", [])}
    roles = {row["id"]: row["nome"] for row in catalog.get("papeis", [])}
    links = []
    operations = {row["id"]: row for row in catalog.get("operacoes", [])}
    for flow in ordered_activity_artifacts(activity, artifacts, operations):
        artifact_id = flow["artefato_id"]
        artifact = artifacts[artifact_id]
        artifact_page = root / "artefatos" / (segment(artifact_id) + ".html")
        context = " · ".join(name for name, _ in artifact_actions(artifact, activity["id"], operations))
        links.append(card(activity_page, artifact_page, artifact_id, artifact["nome"], context=context))
        state = label(artifact.get("status_ficha", ""), ARTIFACT_STATES)
        pages[artifact_page] = page_html(
            artifact_page, index, process, artifact["nome"],
            artifact_body(artifact, roles, href(artifact_page, activity_page) + "#" + escape(artifact_id)),
            ancestors=(*lineage, (activity["nome"], activity_page)),
            identifier=artifact_id, states=tuple(value for value in (artifact.get("tipo"), state) if value),
        )

    linked_artifacts = (
        '<ul class="cards">' + "".join(links) + "</ul>" if links else "<p>Nenhum artefato vinculado.</p>"
    )
    jump = '<a class="artifact-jump" href="#artefatos">Ver artefatos da atividade ↓</a>' if links else ""
    pages[activity_page] = page_html(
        activity_page, index, process, activity["nome"], f"""
{jump}
<div class="reading-grid">
  <div class="column">
    {section("Resultado esperado", paragraph(activity.get("resultado_esperado")))}
    {section("Orientações", block_content(model, activity_index.get("conteudo_bloco_ids", [])))}
    {section("Referências contextuais", paragraph(activity.get("referencias_externas_contextuais")))}
  </div>
  <aside class="column" id="artefatos" tabindex="-1" aria-label="Artefatos">
    {section("Artefatos da atividade", linked_artifacts + paragraph(activity.get("nota_aplicabilidade")))}
  </aside>
</div>""",
        ancestors=lineage, identifier=activity_id, states=(process_state,),
    )
    if len({str(route).casefold() for route in pages}) != len(pages):
        raise ProcessInputError("IDs geram URLs indistintas no sistema de arquivos")
    return index, pages



def write_process_files(output, files, extra_assets=()):
    if len({str(route).casefold() for route in files}) != len(files):
        raise ProcessInputError("IDs geram URLs indistintas no sistema de arquivos")
    static = output / STATIC
    static.parent.mkdir()
    static.mkdir()
    for asset in ("tokens.css", "themes.css", "theme.js", "studio_navigation.css", "onboarding.js", "onboarding.css"):
        copyfile(DESIGN_SYSTEM / asset, static / asset)
    for asset in ("preview.css", *extra_assets):
        target = static / asset
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(Path(__file__).parent / asset, target)
    for route, content in files.items():
        target = output / route
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8", newline="\n")


def write_preview(output, files, extra_assets=()):
    output.mkdir(parents=True, exist_ok=False)
    copyfile(DESIGN_SYSTEM / FAVICON, output / FAVICON)
    write_process_files(output, files, extra_assets=extra_assets)


def build_preview(source, output, macro_id, activity_id):
    model, _ = read_process(source)
    index, pages = preview_pages(model, macro_id, activity_id)
    write_preview(output, pages)
    return output / index


def main():
    parser = argparse.ArgumentParser(description="Gera uma prévia estática local do Process Studio.")
    parser.add_argument("source", type=Path, help="JSON de origem")
    parser.add_argument("--output", type=Path, required=True, help="novo diretório de saída")
    parser.add_argument("--macro", required=True, help="ID da macroatividade")
    parser.add_argument("--activity", required=True, help="ID da atividade")
    args = parser.parse_args()
    try:
        entry = build_preview(args.source, args.output, args.macro, args.activity)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Prévia indisponível: {exc}\n")
    print(entry.resolve())


if __name__ == "__main__":
    main()

