"""Preview-only presentation metadata from the existing visual library."""
from tools.character_library import LIBRARY, asset_path, read_catalog
from tools.process_studio.artifact_types import KINDS
from tools.process_studio.enablers import DRAWINGS
from tools.process_studio.playbook import ICONS
from tools.process_studio.preview import href

# Shared, approved pictograms, plus distinct symbols for graph-only entities.
SYMBOLS = {
    "macro": ICONS["layers"], "activity": ICONS["activity"],
    "context": ICONS["collaboration"], "role": ICONS["roles"],
    "artifact": ICONS["artifact"], "enabler": ICONS["blocks"],
    "ticket": KINDS["ticket"][1], "flow-entity": ICONS["flow"],
    "flow-state": '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2.5"/>',
    "guide": ICONS["book"], "section": ICONS["overview"],
    "journey": '<circle cx="6" cy="5" r="2"/><circle cx="18" cy="19" r="2"/><path d="M8 5h7a4 4 0 0 1 0 8H9a3 3 0 0 0 0 6h7"/>',
    "board": ICONS["overview"], "column": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 8h16"/>',
    "workflow": ICONS["flow"], "policy": ICONS["shield"], "cadence": '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    "metric": '<path d="M4 4v16h16M8 16v-5m4 5V7m4 9v-3"/>',
    "technique": ICONS["guide"], "level": ICONS["layers"],
    "profile": ICONS["roles"], "class": ICONS["blocks"], "item": ICONS["checklist"],
    **{f"artifact-{key}": row[1] for key, row in KINDS.items() if key != "ticket"},
    **{f"enabler-{key}": value for key, value in DRAWINGS.items()},
}


def mascot_assets(reader):
    if not reader.mascot_profiles:
        return {}
    _, library = read_catalog()
    result = {}
    for key, profile in reader.mascot_profiles.items():
        character = library[profile["character"]]
        source = asset_path(LIBRARY, character["avatar"])
        target = reader.index.parent / "mapa-assets" / "personagens" / character["id"] / source.name
        result[key] = (target, source)
    return result


def apply_visuals(graph, reader, route):
    mascots = mascot_assets(reader)
    for row in graph.nodes.values():
        kind, key = row["kind"], row["id"]
        visual = {"symbol": kind}
        if kind == "role":
            visual["portraits"] = [href(route, path) for path, _ in reader.portraits.get(key, ())]
        elif kind == "artifact":
            # Historic artifacts presented as tickets are still formal artifacts.
            nature = reader.artifacts[key].get("tipo_visual", "outro")
            symbol = f"artifact-{nature}"
            visual["symbol"] = symbol if symbol in SYMBOLS else "artifact-registro"
        elif kind == "enabler":
            visual["symbol"] = f"enabler-{reader.enablers[key]['icone']}"
            if key in mascots:
                visual["portraits"] = [href(route, mascots[key][0])]
        elif kind == "flow-entity":
            subtype = reader.flow_management.entities[key]["kind"]
            visual["symbol"] = subtype if subtype in SYMBOLS else kind
        elif kind == "ticket":
            # Preserve catalog identities, including custom ticket types.
            visual["badge"] = row["name"][:3].upper()
        row["visual"] = visual


def write_symbols(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for name, drawing in SYMBOLS.items():
        # These are trusted shared design-system shapes, not catalog HTML.
        drawing = drawing.replace('fill="var(--sg-surface)"', 'fill="none"')
        (directory / f"{name}.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
            'fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round">{drawing}</svg>', encoding="utf-8")
