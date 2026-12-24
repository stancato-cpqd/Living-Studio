"""Presentation-only characters for strategic enablers, using the versioned inverse index."""

from html import escape
import json

from tools.character_library import LIBRARY, asset_path, read_catalog
from tools.process_studio.preview import href

# Stable character IDs are independent of formal roles and process versions.
# Variants are trusted local files; absence of a relationship omits the character.
PROFILES = {
    "jatai": {"character": "jatai-bee", "side": -1,
              "travel": "flight-side.webp", "attention": "front.webp"},
    "ai-assisted": {"character": "ai-agent", "side": 1},
}


def mascot_routes(reader, projection):
    """Derive each itinerary from actual related stations, in visual map order."""
    routes = []
    for key, profile in PROFILES.items():
        related = reader.enabler_inverse.get(key, {})
        if key not in reader.enablers or not related:
            continue
        points = []
        width, height = projection["world"]["width"], projection["world"]["height"]
        for station in projection["stations"]:
            ident = station["macroatividade_id"]
            if ident not in related:
                continue
            # Keep mascots at the edge of the scene, above the station label.
            x = station["x"] + profile["side"] * station["width"] * .58
            y = station["y"] - station["width"] * .46
            guidance = reader.enabler_guidance.get(ident, {}).get(key, {}).get("texto", "")
            if not guidance:
                count = len(related[ident])
                guidance = f"{count} atividade(s) relacionada(s). Consulte a ficha."
            points.append({
                "station": ident,
                "x": round(100 * max(width * .09, min(width * .91, x)) / width, 4),
                "y": round(100 * max(height * .025, min(height * .975, y)) / height, 4),
                "label": f'{station["label"]}: {guidance}',
            })
        if points:
            routes.append((key, profile, points))
    return routes


def publish_character_asset(reader, character, relative):
    source = asset_path(LIBRARY, relative)
    target = reader.index.parent / "mapa-assets" / "personagens" / character["id"] / source.name
    reader.files[target] = source.read_bytes()
    return href(reader.index, target)


def mascot_avatar(reader, key):
    """Use the same registered avatar in the shared contextual enabler card."""
    profile = PROFILES.get(key)
    if not profile:
        return ""
    _, catalog = read_catalog()
    character = catalog[profile["character"]]
    url = publish_character_asset(reader, character, character["avatar"])
    return f'<img class="entity-mascot-avatar" src="{url}" alt="" width="56" height="56">'


def mascot_markup(reader, projection):
    """Publish only the required static assets and links to the existing cards."""
    routes = mascot_routes(reader, projection)
    if not routes:
        return "", ""
    _, catalog = read_catalog()
    links = []
    for key, profile, points in routes:
        character = catalog[profile["character"]]
        body = character["body"]
        variants = {"body": body, "travel": body, "attention": body}
        for state in ("travel", "attention"):
            if state in profile:
                variants[state] = body.rsplit("/", 1)[0] + "/" + profile[state]
        urls = {}
        for state, relative in variants.items():
            urls[state] = publish_character_asset(reader, character, relative)
        name = reader.enablers[key]["nome"]
        label = escape(f"Abrir ficha de {name}", quote=True)
        point = points[0]
        data = escape(json.dumps(points, ensure_ascii=False, separators=(",", ":")), quote=True)
        links.append(
            f'<a class="map-mascot" data-map-mascot="{key}" data-mascot-route="{data}" '
            f'data-mascot-body="{urls["body"]}" data-mascot-travel="{urls["travel"]}" '
            f'data-mascot-attention="{urls["attention"]}" data-mascot-station="{escape(point["station"], quote=True)}" '
            f'style="left:{point["x"]}%;top:{point["y"]}%" href="{href(reader.index, reader.enabler_pages[key])}" '
            f'aria-label="{label}" aria-describedby="mascot-tooltip-{key}" title="{escape(name + " — " + point["label"], quote=True)}">'
            f'<img src="{urls["body"]}" alt="" draggable="false"><span class="map-mascot-tooltip" id="mascot-tooltip-{key}">'
            f'{escape(name)}<span>{escape(point["label"])}</span></span></a>'
        )
    controls = (
        '<button class="theme-button map-mascot-toggle" type="button" data-mascots-toggle aria-controls="process-map-mascots" '
        'aria-pressed="true" aria-label="Mostrar personagens" title="Mostrar ou ocultar personagens"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="6" width="18" height="13" rx="4"/><path d="M12 3v3M8 12h.01M16 12h.01M9 16h6"/></svg></button>'
        '<button class="theme-button map-mascot-pause" type="button" data-mascots-pause aria-controls="process-map-mascots" '
        'aria-pressed="false" aria-label="Pausar personagens" title="Pausar movimento dos personagens"></button>'
    )
    return controls, '<div class="map-mascots" id="process-map-mascots" data-map-mascots>' + "".join(links) + '</div>'
