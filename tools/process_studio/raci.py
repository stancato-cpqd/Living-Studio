"""Version-specific activity accountability and its classic reader projection."""
from html import escape

from tools.process_studio.activity_focus import activity_focus
from tools.process_studio.adapter import invalid, object_at, text_at
from tools.process_studio.preview import href


def validate_raci(model, profile):
    profile = object_at(profile, "/raci")
    process = model["processo"]
    if (profile.get("processId"), profile.get("processVersion")) != (process["id"], process["versao_proposta"]):
        invalid("/raci", "perfil de outro processo ou versão")
    catalog = model["catalogo"]
    activities = {row["id"] for macro in catalog["macroatividades"] for row in macro["subatividades"]}
    activities.update(row["id"] for row in catalog.get("contextos_adicionais", ()))
    roles = {row["id"] for row in catalog["papeis"]}
    accountable = object_at(profile.get("accountable"), "/raci/accountable")
    if accountable.keys() != activities:
        invalid("/raci/accountable", "informe exatamente um A por atividade ou contexto")
    for activity, role in accountable.items():
        path = f"/raci/accountable/{activity}"
        if text_at(role, path) not in roles:
            invalid(path, "papel desconhecido")
    notes = object_at(profile.get("notes", {}), "/raci/notes")
    for activity, note in notes.items():
        path = f"/raci/notes/{activity}"
        if activity not in activities:
            invalid(path, "atividade ou contexto desconhecido")
        text_at(note, path)
    result = {"accountable": accountable, "notes": notes}
    for field in ("consulted", "informed"):
        values = object_at(profile.get(field, {}), "/raci/" + field)
        for activity, members in values.items():
            if (activity not in activities or not isinstance(members, list)
                    or any(not isinstance(role, str) or role not in roles or (field == "consulted" and role == accountable[activity]) for role in members)
                    or len(set(members)) != len(members)):
                invalid(f"/raci/{field}/{activity}", "papéis inválidos")
        if values:
            result[field] = values
    return result


def mark(code, label, *, filled=False):
    style = " raci-mark-a" if filled else ""
    return (f'<span class="raci-mark{style}" title="{escape(label, quote=True)}">'
            f'<span aria-hidden="true">{code}</span><span class="raci-sr">{label}</span></span>')


def matrix_body(reader):
    page = reader.raci_page
    roles = reader.roles
    accountable = reader.accountable
    notes = reader.raci_notes
    headers, role_links = [], []
    for key, role in roles.items():
        url = href(page, reader.role_pages[key])
        name = escape(role["nome"], quote=True)
        headers.append(f'<th scope="col"><a href="{url}" title="{name}" aria-label="{key}, {name}">{key}</a></th>')
        role_links.append(f'<li><a href="{url}"><b>{key}</b> {name}</a></li>')

    def activity_row(activity):
        aid = activity["id"]
        focus = activity_focus(activity, reader.artifacts, roles)
        cells = []
        for role in roles:
            marks = []
            if role == accountable[aid]:
                marks.append(mark("A", "Responde pelo resultado", filled=True))
            if role in focus["executors"]:
                conditional = role in focus["conditional_executors"]
                marks.append(mark("R*" if conditional else "R", "Executa sob condição" if conditional else "Executa"))
            if role in reader.raci_consulted.get(aid, ()) and role not in focus["executors"]:
                marks.append(mark("C*", "Consultado conforme necessidade"))
            if role in getattr(reader, "informed", {}).get(aid, []):
                marks.append(mark("I", "Informado"))
            cells.append(f'<td>{"".join(marks)}</td>')
        note = f'<small>{escape(notes[aid])}</small>' if aid in notes else ""
        return (f'<tr id="raci-{escape(aid, quote=True)}"><th scope="row">'
                f'{reader.activity_link(page, aid)}{note}</th>{"".join(cells)}</tr>')

    groups = [(macro["nome"], macro["subatividades"]) for macro in reader.macros.values()]
    if contexts := reader.catalog.get("contextos_adicionais"):
        groups.append(("Contextos adicionais", contexts))
    bodies = []
    for title, activities in groups:
        rows = "".join(activity_row(activity) for activity in activities)
        bodies.append(f'<tbody><tr class="raci-group"><th scope="rowgroup" colspan="{len(roles) + 1}">'
                      f'<span>{escape(title)}</span></th></tr>{rows}</tbody>')
    return (
        '<p id="raci-intro">Cada linha mostra quem responde pelo resultado da atividade e quais papéis a executam.</p>'
        '<dl class="raci-legend">'
        f'<div><dt>{mark("A", "A", filled=True)}</dt><dd>Responde pelo resultado</dd></div>'
        f'<div><dt>{mark("R", "R")}</dt><dd>Executa</dd></div>'
        f'<div><dt>{mark("R*", "R*")}</dt><dd>Executa sob condição</dd></div>'
        '</dl>'
        + ('<p class="raci-note">C* = consultado conforme necessidade; I = informado, quando definidos no perfil.</p>'
           if getattr(reader, "informed", {}) else '<p class="raci-note">C* = consultado conforme necessidade nas atividades com perfil explícito; I e demais C estão a definir.</p>' if reader.raci_consulted else '<p class="raci-note">C (consultado) e I (informado) estão a definir.</p>')
        + f'<details class="raci-roles"><summary>Papéis da matriz</summary><ul>{"".join(role_links)}</ul></details>' 
        '<p class="raci-scroll-hint">Deslize a tabela para ver todos os papéis.</p>'
        '<div class="raci-scroll" role="region" aria-label="Tabela da matriz RACI" tabindex="0">'
        '<table class="raci-table" aria-describedby="raci-intro"><thead>'
        f'<tr><th scope="col">Atividade</th>{"".join(headers)}</tr></thead>{"".join(bodies)}</table></div>'
    )
