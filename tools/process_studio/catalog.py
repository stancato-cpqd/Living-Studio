"""Compose independent process release families into one publication."""
from pathlib import Path, PurePosixPath

from tools.process_studio.preview import segment
from tools.process_studio.releases import Registry, load, published


def registry_paths(path):
    """Accept the legacy singular registry or a catalog of explicit families.

    The catalog contains publishable families only. Draft-only processes stay
    outside it; draft/review revisions inside a family are never rendered.
    Paths are relative to the catalog, with distinct process content roots.
    """
    path = Path(path)
    data = load(path)
    if "processes" not in data:
        data = load(path, "process-releases")
        return {segment(data["processId"]): path}
    data = load(path, "process-catalog")
    root = path.parent.resolve()
    result, identities, directories = {}, set(), set()
    for row in data["processes"]:
        identity = segment(row["processId"])
        if identity.casefold() == "static":
            raise ValueError("Identidade de processo reservada: " + identity)
        relative = row["registry"]
        parts = relative.split("/")
        if any(not part or part in (".", "..") or "\\" in part or ":" in part for part in parts):
            raise ValueError(f"Registro deve ser um caminho relativo seguro: {relative}")
        for part in parts:
            segment(part)
        target = path.parent.joinpath(*parts)
        resolved = target.resolve()
        if not resolved.is_relative_to(root) or resolved == path.resolve() or target.suffix != ".json":
            raise ValueError(f"Registro fora do catálogo ou inválido: {relative}")
        if identity.casefold() in identities:
            raise ValueError(f"Identidade de processo duplicada: {identity}")
        directory = str(resolved.parent).casefold()
        if directory in directories:
            raise ValueError(f"Famílias não podem compartilhar a mesma pasta de conteúdo: {relative}")
        family = load(target, "process-releases")
        if family["processId"] != identity:
            raise ValueError(f"Identidade divergente no registro de {identity}")
        published(family)
        result[identity] = target
        identities.add(identity.casefold())
        directories.add(directory)
    return result


class ProcessCatalog:
    """Keep each reader and every history scoped to its exact process family."""

    def __init__(self, path):
        self.paths = registry_paths(path)
        self.registries = {identity: Registry(source) for identity, source in self.paths.items()}
        self.current_readers = tuple(reg.readers[reg.current] for reg in self.registries.values())
        # There is no arbitrary default process in a multi-process publication.
        self.index = self.current_readers[0].index if len(self.registries) == 1 else PurePosixPath("index.html")
        self.journey_families = {}

    def lookup(self, data):
        identity, version = data["processId"], data["processVersion"]
        registry = self.registries.get(identity)
        if registry is None:
            raise ValueError(f"Processo indisponível: {identity}")
        return registry.lookup(data)

    def resolve(self, data, scenario, route):
        self.lookup(data)
        registry = self.registries[data["processId"]]
        key = scenario["id"]
        if key in self.journey_families:
            raise ValueError(f"Jornada com vínculo duplicado: {key}")
        reader = registry.resolve(data, scenario, route)
        self.journey_families[key] = registry
        return reader

    def decorate(self, page, key):
        return self.journey_families[key].decorate(page, key)

    def journey_entry(self, key):
        # A bound journey's global process link leads to its family's current
        # edition, not a different family; scene links still use exact revision.
        registry = self.journey_families.get(key)
        return registry.index if registry is not None else self.index

    def render(self, *, relationship_map=False, workers=1):
        files, assets, routes = {}, set(), set()
        for registry in self.registries.values():
            bundle, static = registry.render(relationship_map=relationship_map, workers=workers)
            keys = {str(route).casefold() for route in bundle}
            if len(keys) != len(bundle) or routes & keys:
                raise ValueError("Rotas duplicadas no catálogo de processos")
            routes.update(keys)
            files.update(bundle)
            assets.update(static)
        return files, sorted(assets)
