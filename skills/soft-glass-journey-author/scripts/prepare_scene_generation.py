"""Prepare image prompts and references from configured beats and their events."""
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def reference(root, path):
    image = (root / path).resolve()
    if not image.is_relative_to(root) or not image.is_file():
        raise ValueError(f"Referência visual ausente ou inválida: {path}")
    return str(image)


def prepare(package, plan, catalog_path):
    scenario = package["scenario"]
    catalog = read(catalog_path)
    root = catalog_path.resolve().parent
    characters = {character["id"]: character for character in catalog["characters"]}
    environments = {scene["id"]: scene for scene in catalog["scenes"]}
    beats = scenario["beats"]
    events = scenario["events"]
    cursors = {event["id"]: index for index, event in enumerate(events, 1)}
    avatars = scenario.get("actorAvatars", {})
    by_id = {}
    previous_cursor = 0

    for beat in beats:
        cursor = 0 if beat["throughEvent"] is None else cursors[beat["throughEvent"]]
        if cursor < previous_cursor:
            raise ValueError(f"Cursor regressivo: {beat['id']}")
        by_id[beat["id"]] = {
            "id": beat["id"],
            "speaker": beat["speaker"],
            "text": beat["text"],
            "events": events[previous_cursor:cursor],
        }
        previous_cursor = cursor

    covered = [beat for shot in plan for beat in shot["beats"]]
    if covered != [beat["id"] for beat in beats] or any(not shot["beats"] for shot in plan):
        raise ValueError("O plano deve cobrir todos os beats em ordem, uma vez cada")
    if len({shot["id"] for shot in plan}) != len(plan):
        raise ValueError("IDs de imagem duplicados")

    output = []
    for shot in plan:
        frames = [by_id[beat] for beat in shot["beats"]]
        cast = shot["cast"]
        scene_actions = [event for frame in frames for event in frame["events"]]
        event_actors = {
            avatars.get(event["actor"]["id"], event["actor"]["id"])
            for event in scene_actions if event["actor"]["kind"] != "system"
        }
        required_cast = {frame["speaker"] for frame in frames} | (event_actors & characters.keys())
        missing = required_cast - set(cast)
        if missing:
            raise ValueError(f"{shot['id']}: faltam personagens em cena: {', '.join(sorted(missing))}")
        if len(set(cast)) != len(cast) or not set(cast) <= characters.keys():
            raise ValueError(f"{shot['id']}: elenco duplicado ou fora do catálogo")

        environment = environments[shot["environment"]]
        attachments = [reference(root, environment["file"])]
        roles = []
        for ident in cast:
            character = characters[ident]
            roles.append(f"{character['role']} ({ident})")
            attachments.append(reference(root, character["body"]))
        prompt = [
            f"Gere uma cena completa 16:9 em {shot['environment']}. A referência 1 mostra o ambiente.",
            f"Use somente estas identidades em cena, na ordem das referências seguintes: {', '.join(roles)}.",
            shot["direction"],
            "Conserve a arquitetura e a luz da referência. Não desenhe falas, legendas, balões ou interface.",
            "Use as falas e eventos abaixo como contexto de atuação.",
        ]
        for frame in frames:
            prompt.append(f"{frame['id']} · {frame['speaker']}: {frame['text']}")
            for event in frame["events"]:
                actor = event["actor"]
                prompt.append(
                    f"{event['id']} · {event['type']} · {avatars.get(actor['id'], actor['id'])}"
                )
        output.append({
            "id": shot["id"], "beats": shot["beats"], "cast": cast,
            "references": attachments, "prompt": "\n".join(prompt),
        })
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journey", type=Path)
    parser.add_argument("plan", type=Path, help="JSON com id, environment, beats, cast e direction por imagem")
    parser.add_argument("--catalog", type=Path, required=True, help="asset-manifest.json do destino")
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(read(args.journey), read(args.plan), args.catalog), ensure_ascii=False, indent=2))
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))
