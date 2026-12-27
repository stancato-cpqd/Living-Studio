"""Trusted shared visual library; process associations are presentation metadata."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "assets/v2"


def read_catalog(library=LIBRARY):
    data = json.loads((library / "asset-manifest.json").read_text(encoding="utf-8"))
    characters = {row["id"]: row for row in data["characters"]}
    if len(characters) != len(data["characters"]):
        raise ValueError("IDs de personagem duplicados")
    return data["version"], characters


def asset_path(library, relative):
    path = (library / relative).resolve()
    if not path.is_relative_to((library / "assets/characters").resolve()) or path.suffix != ".webp" or not path.is_file():
        raise ValueError(f"Asset de personagem inválido: {relative}")
    return path


def process_role_characters(process, roles, library=LIBRARY, mapping=None):
    """Resolve only the exact process/version, and reject stale or incomplete mappings."""
    explicit = mapping is not None
    if not explicit:
        mapping = json.loads((library / "process-role-map.json").read_text(encoding="utf-8"))
    if not isinstance(mapping, dict):
        raise ValueError("Mapeamento de papéis incompatível com processo ou biblioteca")
    if (mapping.get("processId"), mapping.get("processVersion")) != (process["id"], process["versao_proposta"]):
        if explicit:
            raise ValueError("Mapeamento de papéis incompatível com processo ou versão")
        return {}
    version, characters = read_catalog(library)
    if mapping.get("libraryVersion") != version or not isinstance(mapping.get("roles"), dict) or set(mapping["roles"]) != set(roles):
        raise ValueError("Mapeamento de papéis incompatível com processo ou biblioteca")
    result = {}
    for role, ids in mapping["roles"].items():
        if not isinstance(ids, list) or not ids or len(set(ids)) != len(ids) or any(i not in characters for i in ids):
            raise ValueError(f"Personagem inválido no mapeamento de {role}")
        result[role] = [characters[i] for i in ids]
    return result
