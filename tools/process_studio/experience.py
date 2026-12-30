"""Optional presentation policy bound explicitly to a process and revisions."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from tools.character_library import LIBRARY, asset_path, read_catalog
from tools.process_studio.activity_focus import activity_focus

SCHEMA = Path(__file__).resolve().parents[2] / "contracts/process-experience.schema.json"


def validate_experience(model, profile):
    """Validate policy without changing formal operations or creating links."""
    def fail(detail):
        raise ValueError("Perfil de experiência: " + detail)

    for error in Draft202012Validator(json.loads(SCHEMA.read_text())).iter_errors(profile):
        fail(f"{error.json_path}: {error.message}")
    process = model["processo"]
    if profile["processId"] != process["id"]:
        fail("identidade de processo divergente")
    if set(profile["revisions"].values()) - profile["profiles"].keys():
        fail("revisão aponta para perfil inexistente")
    selected = profile["revisions"].get(process["versao_proposta"])
    if selected is None:
        return {}
    profile = profile["profiles"][selected]
    catalog = model["catalogo"]
    activities = {row["id"]: row for macro in catalog["macroatividades"] for row in macro["subatividades"]}
    artifacts = {row["id"]: row for row in catalog["artefatos"]}
    for key, policy in profile.get("activityFocus", {}).items():
        if key not in activities:
            fail(f"atividade desconhecida: {key}")
        focus = activity_focus(activities[key], artifacts, ())
        for kind in ("inputs", "results"):
            if set(policy.get(kind, ())) - set(focus[kind] + focus["other_" + kind]):
                fail(f"{key}: {kind} devem referenciar vínculos formais da direção correspondente")

    if profile.get("inlineSecondary") and not profile.get("essentialOnly"):
        fail("inlineSecondary exige essentialOnly")
    essential_inputs = profile.get("essentialInputs")
    if essential_inputs is not None:
        if not profile.get("essentialOnly"):
            fail("essentialInputs exige essentialOnly")
        if set(essential_inputs) != set(activities):
            fail("essentialInputs deve revisar exatamente todas as atividades")
        for key, ids in essential_inputs.items():
            eligible = activity_focus(activities[key], artifacts, (), essential_only=True)["inputs"]
            if set(ids) - set(eligible):
                fail(f"{key}: essentialInputs devem referenciar entradas existentes no fluxo normal, não criações")
    mascots = profile.get("mascots", {})
    enablers = model.get("habilitadores", {}).get("catalogo", {})
    if mascots:
        _, characters = read_catalog()
        for key, policy in mascots.items():
            if key not in enablers:
                fail(f"habilitador desconhecido: {key}")
            character = characters.get(policy["character"])
            if not character:
                fail(f"personagem desconhecido: {policy['character']}")
            for relative in (character["body"], character["avatar"]):
                asset_path(LIBRARY, relative)
            for state in ("travel", "attention"):
                if state in policy:
                    asset_path(LIBRARY, character["body"].rsplit("/", 1)[0] + "/" + policy[state])
    return {"activityFocus": profile.get("activityFocus", {}), "mascots": mascots, "essentialOnly": profile.get("essentialOnly", False),
            "essentialResultReuse": profile.get("essentialResultReuse", False),
            **({"inlineSecondary": True} if profile.get("inlineSecondary") else {}),
            **({"essentialInputs": essential_inputs} if essential_inputs is not None else {})}

