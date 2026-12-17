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
            "speaker": beat.get("speaker"),
            "kind": beat.get("kind", "dialogue"),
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
    previous_camera = None
    for shot in plan:
        frames = [by_id[beat] for beat in shot["beats"]]
        blocking = shot["blocking"]
        cast = list(blocking)
        scene_actions = [event for frame in frames for event in frame["events"]]
        event_actors = {
            avatars.get(event["actor"]["id"], event["actor"]["id"])
            for event in scene_actions if event["actor"]["kind"] != "system"
        }
        required_cast = {frame["speaker"] for frame in frames if frame["speaker"] is not None} | (event_actors & characters.keys())
        missing = required_cast - set(cast)
        if missing:
            raise ValueError(f"{shot['id']}: faltam personagens em cena: {', '.join(sorted(missing))}")
        if not set(cast) <= characters.keys():
            raise ValueError(f"{shot['id']}: personagem fora do catálogo")

        environment = environments[shot["environment"]]
        attachments = [reference(root, environment["file"])]
        roles = []
        for ident in cast:
            character = characters[ident]
            roles.append(f"{character['role']} ({ident})")
            attachments.append(reference(root, character["body"]))
        camera = shot["camera"]
        framing, angle = camera["framing"], camera["angle"]
        if not all(isinstance(field, str) and field.strip() for field in (framing, angle)):
            raise ValueError(f"{shot['id']}: informe enquadramento e ângulo")
        repeat = (framing, angle) == previous_camera
        repeat_reason = camera.get("repeatReason")
        if repeat and not (isinstance(repeat_reason, str) and repeat_reason.strip()):
            raise ValueError(f"{shot['id']}: justifique a repetição da câmera")
        previous_camera = (framing, angle)
        prompt = [
            f"Gere uma cena completa 16:9 em {shot['environment']}. A referência 1 mostra o ambiente.",
            f"Use somente estas identidades em cena, na ordem das referências seguintes: {', '.join(roles)}.",
            f"Enquadramento e distância: {framing}. Ângulo: {angle}.",
        ]
        if repeat:
            prompt.append(f"Repita a câmera da composição anterior. {repeat_reason}")
        for ident, acting in blocking.items():
            position, posture, action = (acting[name] for name in ("position", "posture", "action"))
            if not all(isinstance(field, str) and field.strip() for field in (position, posture, action)):
                raise ValueError(f"{shot['id']}/{ident}: informe posição, postura e ação")
            prompt.append(f"{ident} · posição: {position} · postura: {posture} · ação: {action}.")
        prompt += [
            shot["direction"],
            "Conserve a arquitetura e a luz da referência e siga o enquadramento e as posturas do plano. "
            "Não desenhe falas, legendas, balões ou interface.",
            "Use as falas e eventos abaixo como contexto de atuação.",
        ]
        if any(frame["kind"] == "narration" for frame in frames):
            prompt.append("Narração externa à cena: não desenhe narrador, texto ou balão. Reserve área inferior livre de rostos.")
        for frame in frames:
            prompt.append(f"{frame['id']} · {frame['speaker'] or 'Narrador (fora de cena)'}: {frame['text']}")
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
    parser.add_argument("plan", type=Path, help="JSON com id, environment, beats, camera, blocking e direction por imagem")
    default_catalog = Path(__file__).resolve().parents[3] / "assets/v2/asset-manifest.json"
    parser.add_argument("--catalog", type=Path, help="asset-manifest.json do destino (v2 no repositório)")
    args = parser.parse_args()
    catalog = args.catalog or default_catalog
    if not args.catalog and not catalog.is_file():
        parser.error("Informe --catalog com o asset-manifest.json da biblioteca visual do destino")
    try:
        print(json.dumps(prepare(read(args.journey), read(args.plan), catalog), ensure_ascii=False, indent=2))
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))
