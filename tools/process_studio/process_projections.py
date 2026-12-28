"""Pure projections used by the process reader compatibility facade."""

import unicodedata

from tools.process_studio.activity_focus import DECISION_TYPES, RESULT_OPERATIONS


def fold(text):
    """Normalize text for accent-insensitive catalog matching."""
    return "".join(ch for ch in unicodedata.normalize("NFD", text)
                   if not unicodedata.combining(ch)).casefold()


def activity_parts(block_ids, blocks, enabler_ai_blocks):
    """Partition an activity's declared blocks without changing source order."""
    narrative, applicability, assisted, flows = [], [], [], []
    for key in block_ids:
        block = blocks[key]
        text = fold(block.get("texto", "").strip())
        if block.get("modo") == "fluxo_subatividade":
            flows.append(key)
        elif text.startswith("aplicabilidade:"):
            applicability.append(key)
        elif key in enabler_ai_blocks:
            assisted.append(key)
        else:
            narrative.append(key)
    return narrative, applicability, assisted, flows


def activity_block_order(block_ids, blocks, enabler_ai_blocks):
    """Group activity context before artifact flow only when a flow is present."""
    ids = list(block_ids)
    narrative, applicability, assisted, flows = activity_parts(ids, blocks, enabler_ai_blocks)
    return narrative + applicability + assisted + flows if flows else ids


def contextual_role_descriptions(catalog, macro_index, blocks, roles):
    """Recover narrative responsibility tables without redefining formal roles."""
    names = {fold(row["nome"]).strip(): (key,) for key, row in roles.items()}
    aliases = {
        "arquiteto e desenvolvedor": ("AR", "DEV"),
        "product designer / ux e analista de negocio": ("UX", "AN"),
        "seguranca": ("SEG",),
        "equipe de implantacao": ("IMP",),
    }
    for name, keys in aliases.items():
        names.setdefault(name, tuple(key for key in keys if key in roles))

    def cell_text(cell):
        return " ".join(blocks[key].get("texto", "").strip()
                        for key in cell.get("bloco_ids", ()) if key in blocks).strip()

    result = {key: dict(values)
              for key, values in catalog.get("responsabilidades_contextuais_macro", {}).items()}
    for macro_key, macro in macro_index.items():
        for block_id in macro.get("responsabilidades_contextuais_bloco_ids", ()):
            block = blocks.get(block_id, {})
            if block.get("tipo") != "tabela":
                continue
            rows = [tuple(cell_text(cell) for cell in row.get("celulas", ()))
                    for row in block.get("linhas", ())]
            if not rows or len(rows[0]) != 2 or not (
                fold(rows[0][0]).startswith("perfil ou papel")
                and fold(rows[0][1]) == "contribuicao esperada"
            ):
                continue
            for row in rows[1:]:
                if len(row) != 2 or not row[1]:
                    continue
                for key in names.get(fold(row[0]), ()):
                    result.setdefault(macro_key, {}).setdefault(key, row[1])
    return result


def result_responsibilities(role_badges, operations, role_id, activity_id, artifact_id, *, input_only=False):
    """Select exact role assignments relevant to an artifact input or result."""
    codes = {"U", "V"} if input_only else RESULT_OPERATIONS
    names = {operations.get(code, {}).get("nome", code) for code in codes}
    groups = role_badges.get(role_id, {}).get(activity_id, {}).get(artifact_id, {})
    return {
        kind: [row for row in rows if row["operation"] in names]
        for kind, rows in groups.items()
        if (kind == "executa" or kind in DECISION_TYPES)
        and any(row["operation"] in names for row in rows)
    }
