"""Apply explicitly reviewed, version-bound reader corrections to archival sources."""
from tools.process_studio.adapter import ProcessInputError


def apply_editorial(model, profile):
    """Only edit presentation prose; reject stale IDs, changed text and rich paragraphs."""
    process = model["processo"]
    if not isinstance(profile, dict) or set(profile) != {
        "processId", "processVersion", "description", "descriptions",
        "paragraphs", "templateReferences",
    } or (profile["processId"], profile["processVersion"]) != (
        process["id"], process["versao_proposta"]
    ):
        raise ProcessInputError("Perfil editorial incompatível com a versão do processo")

    blocks = model["estrutura"]["blocos"]
    templates = {row["id"]: row for row in model["catalogo"].get("templates", {}).get("lista", [])}
    pending = []
    seen = set()
    for group, records, field, kind in (
        ("descriptions", blocks, "descricao", "referencia_estruturada"),
        ("paragraphs", blocks, "texto", "paragrafo"),
        ("templateReferences", templates, "referencia", None),
    ):
        entries = profile[group]
        if not isinstance(entries, list):
            raise ProcessInputError(f"Perfil editorial: lista inválida em {group}")
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"id", "expected", "replacement"}:
                raise ProcessInputError(f"Perfil editorial: entrada inválida em {group}")
            key, expected, replacement = entry["id"], entry["expected"], entry["replacement"]
            if not isinstance(key, str) or not isinstance(expected, str) or not expected.strip():
                raise ProcessInputError(f"Perfil editorial: ID ou texto inválido em {group}")
            if replacement is None:
                if group != "descriptions":
                    raise ProcessInputError(f"Perfil editorial: remoção não permitida em {key}")
            elif not isinstance(replacement, str) or not replacement.strip() or replacement == expected:
                raise ProcessInputError(f"Perfil editorial: substituição inválida em {key}")
            row = records.get(key)
            if (group, key) in seen or not row or row.get(field) != expected or (
                kind and row.get("tipo") != kind
            ):
                raise ProcessInputError(f"Perfil editorial: referência divergente ou duplicada em {key}")
            seen.add((group, key))
            if group == "paragraphs":
                if row.get("trechos") != [{"texto": expected}]:
                    raise ProcessInputError(f"Perfil editorial: parágrafo com formatação ou links em {key}")
            pending.append((row, field, replacement, group))

    for row, field, replacement, group in pending:
        if replacement is None:
            del row[field]
        else:
            row[field] = replacement
            if group == "paragraphs":
                row["trechos"] = [{"texto": replacement}]
    return len(pending)
