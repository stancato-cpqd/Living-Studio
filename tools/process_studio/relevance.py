"""Editorial display priority, independent from formal process responsibilities."""
from html import escape

from tools.process_studio.preview import artifact_actions, ordered_activity_artifacts, ordered_macro_artifacts


def validate_relevance(reader, profile):
    expected = {}
    for key, macro in reader.macros.items():
        contexts = [row for row in reader.catalog.get("contextos_adicionais", [])
                    if key in row.get("macro_ids", [])]
        expected[key] = {
            "roles": reader.macro_roles(key),
            "artifacts": [k for k, _ in ordered_macro_artifacts(macro, reader.artifacts, contexts, reader.operations)],
        }
        for activity in macro["subatividades"]:
            identifier = activity["id"]
            expected[identifier] = {
                "roles": [k for k in reader.roles if identifier in reader.role_operations[k]],
                "artifacts": [row["artefato_id"] for row in ordered_activity_artifacts(
                    activity, reader.artifacts, reader.operations)],
            }
    if profile.get("schemaVersion") not in (1, 2) or (profile.get("processId"), profile.get("processVersion")) != (
        reader.process["id"], reader.process["versao_proposta"]
    ):
        raise ValueError("Classificação de relevância incompatível com a revisão")
    contexts = profile["contexts"]
    if set(contexts) != set(expected):
        raise ValueError("Classificação de relevância: contextos incompletos ou desconhecidos")
    for key, kinds in expected.items():
        if set(contexts[key]) != set(kinds):
            raise ValueError(f"{key}: categorias de relevância inválidas")
        for kind, ids in kinds.items():
            groups = contexts[key][kind]
            if set(groups) != {"primary", "secondary"}:
                raise ValueError(f"{key}/{kind}: grupos inválidos")
            primary, secondary = groups["primary"], groups["secondary"]
            if (not isinstance(primary, list) or not isinstance(secondary, list) or
                len(primary + secondary) != len(ids) or set(primary + secondary) != set(ids) or
                (ids and not primary)):
                raise ValueError(f"{key}/{kind}: classificação incompleta, duplicada ou desconhecida")
    if profile["schemaVersion"] == 2:
        # Archived v1 editorial choices stay readable. New profiles must expose
        # every created artifact in both its activity and consolidated macro.
        for key, macro in reader.macros.items():
            activities = list(macro["subatividades"])
            additional = [row for row in reader.catalog.get("contextos_adicionais", [])
                          if key in row.get("macro_ids", [])]
            for activity in activities + additional:
                aid = activity["id"]
                for flow in activity.get("fluxo_artefatos", []):
                    artifact = flow["artefato_id"]
                    actions = artifact_actions(reader.artifacts[artifact], aid, reader.operations)
                    if not any(tone == "created" for _, tone in actions):
                        continue
                    for context in (key, aid) if aid in contexts else (key,):
                        if artifact not in contexts[context]["artifacts"]["primary"]:
                            raise ValueError(f"{context}/{artifact}: artefato criado deve ser principal")
    return contexts


def disclosure(reader, context, kind, rows, wrap):
    """Retain original ordering inside each group; legacy views remain complete."""
    classification = reader.relevance.get(context, {}).get(kind)
    if not classification or not classification["secondary"]:
        return wrap([markup for _, markup in rows])
    secondary = set(classification["secondary"])
    if reader.experience.get("essentialOnly"):
        return wrap([markup for key, markup in rows if key not in secondary])
    main = [markup for key, markup in rows if key not in secondary]
    others = [markup for key, markup in rows if key in secondary]
    title = "Outros papéis" if kind == "roles" else "Outros artefatos"
    return (wrap(main) + f'<details class="phase-relevance" data-relevance="{escape(kind)}">'
            f'<summary><span class="relevance-closed">{title} ({len(others)})</span>'
            '<span class="relevance-open">Recolher</span></summary>'
            f'{wrap(others)}</details>')



def inline_disclosure(rows, secondary_ids, wrap, *, tag, kind, label):
    """Keep the toggle in the same flex sequence as its essential/secondary items."""
    secondary_ids = set(secondary_ids)
    main, others = [], []
    for key, markup in rows:
        if key in secondary_ids:
            others.append(markup.replace("<" + tag, "<" + tag + ' data-inline-secondary hidden', 1))
        else:
            main.append(markup)
    if not others:
        return wrap(main)
    button = (f'<button type="button" class="inline-more" data-inline-more="{escape(kind)}" '
              f'aria-expanded="false" aria-label="Mais {len(others)} {escape(label)}" '
              f'data-more-label="{escape(label)}" data-more-count="{len(others)}">'
              f'+ Mais ({len(others)})</button>')
    if tag == "li":
        button = f'<li class="inline-more-item">{button}</li>'
    return wrap(main + [button] + others)
