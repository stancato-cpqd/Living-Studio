"""Read and validate the process-as-code export used by the v0.12 draft."""

import argparse
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit


from tools.process_studio.artifact_types import KINDS


SOURCE_SCHEMA = "1.0.0"

REFERENCE_MODES = {
    "mapa_macroatividades": None,
    "responsabilidades_macro": "macroatividade_id",
    "artefatos_macro": "macroatividade_id",
    "fluxo_macro": "macroatividade_id",
    "fluxo_subatividade": "atividade_id",
    "aplicabilidade_catalogo": "chave",
    "catalogo": "chave",
    "fontes_oficiais_catalogo": "chave",
    "templates_catalogo": "chave",
    "governanca_catalogo": "chaves",
    "regras_tematicas_catalogo": "chaves",
}

BLOCK_REFERENCE_FIELDS = (
    "bloco_id", "bloco_ids", "heading_bloco_id", "conteudo_bloco_ids",
    "objetivo_bloco_ids", "responsabilidades_contextuais_bloco_ids", "tabela_id",
    "novo_bloco_id", "blocos_base_ids", "blocos_base_substituidos",
)
HISTORICAL_REFERENCE_FIELDS = {
    "blocos_base_ids", "blocos_base_substituidos", "ordem_original_blocos_raiz",
}


class ProcessInputError(ValueError):
    """The process data cannot be projected without losing or mislinking content."""


def invalid(path, detail):
    raise ProcessInputError(f"{path or '/'}: {detail}")


def object_at(value, path):
    if not isinstance(value, dict):
        invalid(path, "esperado um objeto")
    return value


def array_at(value, path):
    if not isinstance(value, list):
        invalid(path, "esperada uma lista")
    return value


def text_at(value, path):
    if not isinstance(value, str) or not value.strip():
        invalid(path, "esperado texto não vazio")
    return value


def by_id(values, path):
    found = {}
    for i, value in enumerate(array_at(values, path)):
        row = object_at(value, f"{path}/{i}")
        identifier = text_at(row.get("id"), f"{path}/{i}/id")
        if identifier in found:
            invalid(f"{path}/{i}/id", f"ID duplicado: {identifier}")
        found[identifier] = row
    return found


def dictionaries(value, path):
    if isinstance(value, dict):
        yield value, path
        for key, item in value.items():
            yield from dictionaries(item, (*path, key))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from dictionaries(item, (*path, str(i)))


def resolve_ids(values, targets, path):
    for identifier in values:
        text_at(identifier, path)
        if identifier not in targets:
            invalid(path, f"referência sem destino: {identifier}")


def closure(roots, children, path):
    # Visit each table descendant once, while detecting a reference to any open ancestor.
    done = set()
    pending = [(identifier, False) for identifier in reversed(roots)]
    visiting = set()
    while pending:
        identifier, leaving = pending.pop()
        if leaving:
            visiting.remove(identifier)
            done.add(identifier)
        elif identifier in visiting:
            invalid(path, f"ciclo de blocos em {identifier}")
        elif identifier not in children:
            invalid(path, f"bloco sem destino: {identifier}")
        elif identifier not in done:
            visiting.add(identifier)
            pending.append((identifier, True))
            pending.extend((child, False) for child in reversed(children[identifier]))
    return done


def block_graph(blocks, catalog):
    children = {}
    table_rows = {}
    for identifier, value in blocks.items():
        path = f"/estrutura/blocos/{identifier}"
        block = object_at(value, path)
        if block.get("id") != identifier:
            invalid(path + "/id", "ID diferente da chave do bloco")
        text_at(block.get("secao_id"), path + "/secao_id")
        kind = block.get("tipo")
        nested = []
        if kind == "tabela":
            numbers = set()
            cells = set()
            for i, value in enumerate(array_at(block.get("linhas"), path + "/linhas")):
                row_path = f"{path}/linhas/{i}"
                row = object_at(value, row_path)
                number = row.get("numero")
                if type(number) is not int or number < 1 or number in numbers:
                    invalid(row_path + "/numero", "número de linha inválido ou repetido")
                numbers.add(number)
                for cell_id, cell in by_id(row.get("celulas"), row_path + "/celulas").items():
                    if cell_id in cells:
                        invalid(row_path + "/celulas", f"ID de célula duplicado: {cell_id}")
                    cells.add(cell_id)
                    cell_path = f"{row_path}/celulas/{cell_id}/bloco_ids"
                    nested.extend(text_at(child, cell_path) for child in array_at(cell.get("bloco_ids"), cell_path))
            table_rows[identifier] = numbers
        elif kind == "referencia_estruturada":
            mode = block.get("modo")
            if not isinstance(mode, str) or mode not in REFERENCE_MODES:
                invalid(path + "/modo", "modo de referência estruturada desconhecido")
            ref_path = path + "/referencia_catalogo"
            reference = object_at(block.get("referencia_catalogo"), ref_path)
            field = REFERENCE_MODES[mode]
            if field == "chaves":
                keys = array_at(reference.get(field), ref_path + "/chaves")
                if not keys:
                    invalid(ref_path + "/chaves", "esperada ao menos uma chave de catálogo")
                resolve_ids(keys, catalog, ref_path + "/chaves")
            elif field == "chave":
                resolve_ids([reference.get(field)], catalog, ref_path + "/chave")
            elif field:
                text_at(reference.get(field), ref_path + f"/{field}")
        elif kind not in ("paragrafo", "espaco", "quebra_secao"):
            invalid(path + "/tipo", "tipo de bloco desconhecido")
        elif kind == "paragrafo" and not isinstance(block.get("texto"), str):
            invalid(path + "/texto", "esperado texto do parágrafo")
        children[identifier] = nested
    for identifier, nested in children.items():
        path = f"/estrutura/blocos/{identifier}/linhas"
        resolve_ids(nested, blocks, path)
        if any(blocks[child]["secao_id"] != blocks[identifier]["secao_id"] for child in nested):
            invalid(path, "célula referencia um bloco de outra seção")
    return children, table_rows


def validate_macro_transitions(catalog, macros):
    field = "transicoes_macroatividades"
    if field not in catalog:
        return
    path = f"/catalogo/{field}"
    seen = set()
    for i, pair in enumerate(array_at(catalog[field], path)):
        item_path = f"{path}/{i}"
        pair = array_at(pair, item_path)
        if len(pair) != 2:
            invalid(item_path, "esperado um par [origem, destino]")
        resolve_ids(pair, macros, item_path)
        edge = tuple(pair)
        if edge in seen:
            invalid(item_path, f"transição duplicada: {edge[0]} → {edge[1]}")
        seen.add(edge)


def validate_parallel_macro_groups(catalog, macros):
    path = "/catalogo/grupos_paralelos_macroatividades"
    assigned = set()
    for i, values in enumerate(array_at(catalog.get("grupos_paralelos_macroatividades", []), path)):
        group_path = f"{path}/{i}"
        members = array_at(values, group_path)
        if len(members) < 2:
            invalid(group_path, "esperadas pelo menos duas macroatividades")
        resolve_ids(members, macros, group_path)
        for key in members:
            if key in assigned:
                invalid(group_path, f"macroatividade repetida em grupos paralelos: {key}")
            assigned.add(key)


def validate_contextual_roles(catalog, indexes):
    path = "/catalogo/responsabilidades_contextuais_macro"
    rows = object_at(catalog.get("responsabilidades_contextuais_macro", {}), path)
    resolve_ids(rows, indexes["macroatividades"], path)
    for macro, values in rows.items():
        target = f"{path}/{macro}"
        roles = object_at(values, target)
        resolve_ids(roles, indexes["papeis"], target)
        for key, description in roles.items():
            text_at(description, f"{target}/{key}")


def validate_map_rules(catalog, macros):
    path = "/catalogo/regras_mapa_macroatividades"
    rules = array_at(catalog.get("regras_mapa_macroatividades", []), path)
    transitions = {tuple(pair) for pair in catalog.get("transicoes_macroatividades", [])}
    seen = set()
    for i, value in enumerate(rules):
        rule_path = f"{path}/{i}"
        rule = object_at(value, rule_path)
        key = text_at(rule.get("macroatividade_id"), rule_path + "/macroatividade_id")
        resolve_ids([key], macros, rule_path + "/macroatividade_id")
        kind = text_at(rule.get("tipo"), rule_path + "/tipo")
        if kind not in {"condicional", "prontidao", "retorno", "bloqueio", "autorizacao"}:
            invalid(rule_path + "/tipo", "tipo de regra do mapa desconhecido")
        if (key, kind) in seen:
            invalid(rule_path, "tipo de regra repetido na macroatividade")
        seen.add((key, kind))
        for field in ("titulo", "descricao", "bloco_id"):
            text_at(rule.get(field), f"{rule_path}/{field}")
        if kind == "retorno":
            targets = array_at(rule.get("macro_ids"), rule_path + "/macro_ids")
            resolve_ids(targets, macros, rule_path + "/macro_ids")
            if not targets or len(set(targets)) != len(targets):
                invalid(rule_path + "/macro_ids", "informe destinos de retorno distintos")
            for target in targets:
                if (key, target) not in transitions:
                    invalid(rule_path + "/macro_ids", f"retorno sem transição declarada: {key} → {target}")
        elif "macro_ids" in rule:
            invalid(rule_path + "/macro_ids", "destinos de retorno só se aplicam ao tipo retorno")


def validate_main_map_flow(catalog, macros, semantic):
    field = "fluxo_principal_mapa"
    if field not in catalog:
        return
    path = f"/catalogo/{field}"
    flow = object_at(catalog[field], path)
    levels = by_id(semantic.get("flight_levels", []), "/indices_semanticos/flight_levels")
    used = set()

    def visit(rows, address):
        nodes = array_at(rows, address)
        if not nodes:
            invalid(address, "esperada ao menos uma etapa")
        for i, value in enumerate(nodes):
            item_path = f"{address}/{i}"
            node = object_at(value, item_path)
            if "macroatividade_id" in node:
                key = text_at(node["macroatividade_id"], item_path + "/macroatividade_id")
                resolve_ids([key], macros, item_path + "/macroatividade_id")
                if key in used:
                    invalid(item_path, f"macroatividade repetida no mapa: {key}")
                used.add(key)
                continue
            kind = text_at(node.get("tipo"), item_path + "/tipo")
            if kind not in {"grupo", "subprocesso", "paralelo"}:
                invalid(item_path + "/tipo", "tipo de agrupamento desconhecido")
            text_at(node.get("titulo"), item_path + "/titulo")
            if "flight_level_id" in node:
                resolve_ids([node["flight_level_id"]], levels, item_path + "/flight_level_id")
            children = array_at(node.get("etapas"), item_path + "/etapas")
            if kind == "paralelo" and len(children) < 2:
                invalid(item_path + "/etapas", "paralelo exige pelo menos dois ramos")
            visit(children, item_path + "/etapas")

    visit(flow.get("etapas"), path + "/etapas")
    support = array_at(flow.get("apoio", []), path + "/apoio")
    resolve_ids(support, macros, path + "/apoio")
    if len(support) != len(set(support)) or used.intersection(support):
        invalid(path + "/apoio", "macroatividade de apoio repetida ou presente no fluxo principal")
    if used.union(support) != macros.keys():
        invalid(path, "inclua todas as macroatividades no fluxo principal ou no apoio")


def catalog_indexes(catalog):
    indexes = {
        field: by_id(catalog.get(field, []), f"/catalogo/{field}")
        for field in ("macroatividades", "contextos_adicionais", "artefatos", "papeis", "categorias", "operacoes")
    }
    activities = dict(indexes["contextos_adicionais"])
    for macro_id, macro in indexes["macroatividades"].items():
        path = f"/catalogo/macroatividades/{macro_id}/subatividades"
        for identifier, row in by_id(macro.get("subatividades"), path).items():
            if identifier in activities:
                invalid(path, f"ID de atividade duplicado: {identifier}")
            activities[identifier] = row
    indexes["atividades"] = activities
    for field in ("templates", "referencias_externas_reutilizaveis"):
        group = object_at(catalog.get(field, {}), f"/catalogo/{field}")
        indexes[field] = by_id(group.get("lista", []), f"/catalogo/{field}/lista")
    return indexes



def activity_flows(indexes):
    """Check both directions of the catalog's declared informational flows."""
    from_activity = {}
    macro_activities = indexes["atividades"].keys() - indexes["contextos_adicionais"].keys()
    for activity_id in sorted(macro_activities):
        activity = indexes["atividades"][activity_id]
        path = f"/catalogo/macroatividades/{activity_id}/fluxo_artefatos"
        for item in array_at(activity.get("fluxo_artefatos", []), path):
            item = object_at(item, path)
            artifact_id = text_at(item.get("artefato_id"), path + "/artefato_id")
            key = (activity_id, artifact_id)
            if key in from_activity:
                invalid(path, f"fluxo duplicado para {artifact_id}")
            from_activity[key] = flow_roles(item.get("papeis_fluxo"), path)

    from_artifact = {}
    for artifact_id, artifact in indexes["artefatos"].items():
        path = f"/catalogo/artefatos/{artifact_id}/interacoes"
        for item in array_at(artifact.get("interacoes", []), path):
            item = object_at(item, path)
            activity_id = text_at(item.get("atividade_id"), path + "/atividade_id")
            if activity_id not in macro_activities or not item.get("papeis_fluxo"):
                continue
            key = (activity_id, artifact_id)
            if key in from_artifact:
                invalid(path, f"fluxo duplicado para {activity_id}")
            from_artifact[key] = flow_roles(item["papeis_fluxo"], path)

    for activity_id, artifact_id in sorted(from_activity.keys() | from_artifact.keys()):
        key = (activity_id, artifact_id)
        if from_activity.get(key) != from_artifact.get(key):
            invalid("/catalogo", f"fluxo divergente entre a atividade {activity_id} e o artefato {artifact_id}")
    return len(from_activity)


def flow_roles(values, path):
    path += "/papeis_fluxo"
    roles = array_at(values, path)
    if not roles:
        invalid(path, "esperado ao menos um papel de fluxo")
    resolve_ids(roles, {"entrada", "saida", "intermediario", "referencia_contextual"}, path)
    return set(roles)


def image_index(resources):
    images = by_id(resources.get("imagens", []), "/recursos/imagens")
    for identifier, row in images.items():
        path = f"/recursos/imagens/{identifier}"
        data = text_at(row.get("conteudo_base64"), path + "/conteudo_base64")
        try:
            decoded = base64.b64decode(data, validate=True)
        except ValueError:
            invalid(path + "/conteudo_base64", "Base64 inválido")
        if type(row.get("bytes")) is not int or len(decoded) != row["bytes"]:
            invalid(path + "/bytes", "tamanho diferente do conteúdo")
        if sha256(decoded).hexdigest() != row.get("sha256"):
            invalid(path + "/sha256", "hash diferente do conteúdo")
    return images


def validate_references(data, targets, blocks, table_rows, active):
    stats = Counter()
    used_images = set()

    for row, address in dictionaries(data, ()):
        path = "".join("/" + part.replace("~", "~0").replace("/", "~1") for part in address)
        owner = address[2] if len(address) >= 3 and address[:2] == ("estrutura", "blocos") else None
        live = owner in active if owner is not None else address[:1] != ("historico_migracao",)
        for key, value in row.items():
            if key not in targets:
                continue
            if (address, key) in (
                (("catalogo",), "operacoes"),
                (("historico_migracao",), "blocos_base_substituidos"),
            ):
                continue
            destination = targets[key]
            if live and key in BLOCK_REFERENCE_FIELDS and key not in HISTORICAL_REFERENCE_FIELDS:
                destination = active
            ref_path = f"{path}/{key}"
            list_field = key.endswith("_ids") or key in HISTORICAL_REFERENCE_FIELDS or key in (
                "operacoes", "referencia_ids_externas",
            )
            values = array_at(value, ref_path) if list_field else [value]
            resolve_ids(values, destination, ref_path)
            stats["referencias_verificadas"] += len(values)
            if key == "tabela_id" and value not in table_rows:
                invalid(ref_path, "o destino não é uma tabela")
            if key == "imagem_id" and live:
                used_images.add(value)

        if address[:1] == ("indices_semanticos",) and "secao_id" in row:
            for key in ("bloco_id", "heading_bloco_id", "tabela_id"):
                if key in row and row["secao_id"] != blocks[row[key]]["secao_id"]:
                    invalid(path + "/secao_id", f"seção não corresponde a {key}")
        if "tabela_id" in row and "linha" in row:
            if type(row["linha"]) is not int or row["linha"] not in table_rows.get(row["tabela_id"], ()):
                invalid(path + "/linha", "linha sem destino na tabela")
            stats["linhas_indexadas"] += 1

        if "link" in row:
            ref_path = path + "/link"
            link = object_at(row["link"], ref_path)
            url = text_at(link.get("url"), ref_path + "/url")
            parsed = urlsplit(url)
            if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
                invalid(ref_path + "/url", "URL HTTP(S) inválida")
            if "bloco_destino_id" in link or "secao_destino_id" in link:
                identifier = link.get("bloco_destino_id")
                resolve_ids([identifier], active if live else blocks, ref_path + "/bloco_destino_id")
                if link.get("secao_destino_id") != blocks[identifier].get("secao_id"):
                    invalid(ref_path + "/secao_destino_id", "seção não corresponde ao bloco de destino")
                stats["links_internos"] += 1
                stats["links_internos_ativos"] += int(live)
            else:
                stats["links_externos"] += 1
                stats["links_externos_ativos"] += int(live)
    return stats, used_images


def adapt(data):
    """Return (active reading model, validation report) for a parsed source document."""
    data = object_at(data, "")
    if data.get("schema_version") != SOURCE_SCHEMA:
        invalid("/schema_version", f"esperada versão de formato {SOURCE_SCHEMA}")
    process = object_at(data.get("processo"), "/processo")
    for field in ("id", "nome", "versao_proposta", "estado"):
        text_at(process.get(field), f"/processo/{field}")
    structure = object_at(data.get("estrutura"), "/estrutura")
    opening = object_at(structure.get("abertura"), "/estrutura/abertura")
    sections = by_id(structure.get("secoes"), "/estrutura/secoes")
    navigation = by_id(structure.get("navegacao"), "/estrutura/navegacao")
    opening_id = text_at(opening.get("id"), "/estrutura/abertura/id")
    if opening_id in sections:
        invalid("/estrutura/abertura/id", f"ID duplicado: {opening_id}")
    all_sections = {opening_id: opening, **sections}
    catalog = object_at(data.get("catalogo"), "/catalogo")
    indexes = catalog_indexes(catalog)
    for key, macro in indexes["macroatividades"].items():
        path = f"/catalogo/macroatividades/{key}/papeis_contextuais"
        roles = array_at(macro.get("papeis_contextuais", []), path)
        if len(roles) != len(set(roles)) or any(role not in indexes["papeis"] for role in roles):
            invalid(path, "Papéis contextuais duplicados ou desconhecidos")
    exception_path = "/catalogo/excecoes_operacionais"
    for key, rule in by_id(catalog.get("excecoes_operacionais", []), exception_path).items():
        path = f"{exception_path}/{key}"
        for field, index in (("atividade_id", "atividades"), ("artefato_id", "artefatos")):
            if rule.get(field) not in indexes[index]:
                invalid(path, f"Referência desconhecida em {field}")
        if rule["atividade_id"] in indexes["contextos_adicionais"]:
            invalid(path, "A exceção deve pertencer a uma subatividade com orientações próprias")
        if rule.get("operacao") not in {"C", "U", "A", "V", "P"}:
            invalid(path, "Operação de exceção desconhecida")
        for field in ("gatilho", "contexto", "evidencia"):
            text_at(rule.get(field), f"{path}/{field}")
        if any(target not in indexes["atividades"] for target in array_at(rule.get("retornos"), path)):
            invalid(path, "Destino de retorno desconhecido")
        roles = array_at(rule.get("responsabilidades"), path)
        if not roles:
            invalid(path, "Exceção sem responsável")
        for role in roles:
            role = object_at(role, path)
            if role.get("papel_id") not in indexes["papeis"]:
                invalid(path, "Papel de exceção desconhecido")
            text_at(role.get("tipo"), path + "/tipo")
    for key, artifact in indexes["artefatos"].items():
        kind = artifact.get("tipo_visual", "outro")
        if not isinstance(kind, str) or kind not in KINDS:
            invalid(f"/catalogo/artefatos/{key}/tipo_visual", "tipo visual desconhecido")
    validate_macro_transitions(catalog, indexes["macroatividades"])
    validate_parallel_macro_groups(catalog, indexes["macroatividades"])
    validate_contextual_roles(catalog, indexes)
    validate_map_rules(catalog, indexes["macroatividades"])
    semantic = object_at(data.get("indices_semanticos", {}), "/indices_semanticos")
    validate_main_map_flow(catalog, indexes["macroatividades"], semantic)
    from tools.process_studio.execution_graph import validate_execution_graph
    validate_execution_graph(catalog, indexes["macroatividades"])
    glossary = by_id(semantic.get("glossario", []), "/indices_semanticos/glossario")
    resources = object_at(data.get("recursos", {}), "/recursos")
    images = image_index(resources)
    blocks = object_at(structure.get("blocos"), "/estrutura/blocos")
    children, table_rows = block_graph(blocks, catalog)
    roots = []
    for identifier, section in all_sections.items():
        path = f"/estrutura/{identifier}/bloco_ids"
        for root in array_at(section.get("bloco_ids"), path):
            resolve_ids([root], blocks, path)
            if blocks[root].get("secao_id") != identifier:
                invalid(path, f"bloco {root} pertence a outra seção")
            roots.append(root)
    if len(set(roots)) != len(roots):
        invalid("/estrutura", "bloco raiz repetido na navegação de conteúdo")
    active = closure(roots, children, "/estrutura/blocos")
    history = object_at(data.get("historico_migracao", {}), "/historico_migracao")
    original = array_at(history.get("ordem_original_blocos_raiz", []), "/historico_migracao/ordem_original_blocos_raiz")
    resolve_ids(original, blocks, "/historico_migracao/ordem_original_blocos_raiz")
    archived = closure(original, children, "/historico_migracao/ordem_original_blocos_raiz") - active
    orphaned = blocks.keys() - active - archived
    if orphaned:
        invalid("/estrutura/blocos", f"{len(orphaned)} bloco(s) sem vínculo ativo ou histórico: {min(orphaned)}")

    targets = dict.fromkeys(BLOCK_REFERENCE_FIELDS, blocks)
    targets.update({
        "ordem_original_blocos_raiz": blocks,
        "secao_id": all_sections.keys() | {blocks[i]["secao_id"] for i in archived},
        "secao_ids": sections,
        "imagem_id": images,
        "macroatividade_id": indexes["macroatividades"],
        "catalogo_macroatividade_id": indexes["macroatividades"],
        "macro_ids": indexes["macroatividades"],
        "atividade_id": indexes["atividades"],
        "atividade_ids": indexes["atividades"],
        "contexto_ids": indexes["macroatividades"].keys() | indexes["atividades"].keys(),
        "artefato_id": indexes["artefatos"],
        "artefato_ids": indexes["artefatos"],
        "papel_id": indexes["papeis"],
        "papel_ids": indexes["papeis"],
        "operacao": indexes["operacoes"],
        "operacoes": indexes["operacoes"],
        "categoria_id": indexes["categorias"],
        "template_id": indexes["templates"],
        "template_ids": indexes["templates"],
        "referencia_ids_externas": indexes["referencias_externas_reutilizaveis"],
    })
    stats, used_images = validate_references(data, targets, blocks, table_rows, active)

    report = {
        "schema_version": SOURCE_SCHEMA,
        "processo_id": process["id"],
        "versao_processo": process["versao_proposta"],
        "estado_processo": process["estado"],
        "secoes": len(sections),
        "grupos_navegacao": len(navigation),
        "macroatividades": len(indexes["macroatividades"]),
        "subatividades": len(indexes["atividades"]) - len(indexes["contextos_adicionais"]),
        "contextos_adicionais": len(indexes["contextos_adicionais"]),
        "papeis": len(indexes["papeis"]),
        "artefatos": len(indexes["artefatos"]),
        "vinculos_atividade_artefato": activity_flows(indexes),
        "verbetes": len(glossary),
        "blocos_total": len(blocks),
        "blocos_raiz_ativos": len(roots),
        "blocos_ativos": len(active),
        "blocos_historicos": len(archived),
        "blocos_por_tipo_ativo": dict(Counter(blocks[i]["tipo"] for i in blocks if i in active)),
        "referencias_estruturadas_ativas": sum(blocks[i]["tipo"] == "referencia_estruturada" for i in active),
        "referencias_verificadas": stats["referencias_verificadas"],
        "linhas_indexadas": stats["linhas_indexadas"],
        "links_internos": stats["links_internos"],
        "links_internos_ativos": stats["links_internos_ativos"],
        "links_externos": stats["links_externos"],
        "links_externos_ativos": stats["links_externos_ativos"],
        "imagens_verificadas": len(images),
        "imagens_ativas": len(used_images),
    }
    model = {
        "versao_modelo_leitura": 1,
        "schema_version": SOURCE_SCHEMA,
        "processo": process,
        "estrutura": {
            "abertura": opening,
            "secoes": list(sections.values()),
            "navegacao": list(navigation.values()),
            "blocos": {
                identifier: {k: v for k, v in block.items() if k not in HISTORICAL_REFERENCE_FIELDS}
                for identifier, block in blocks.items() if identifier in active
            },
        },
        "catalogo": catalog,
        "indices_semanticos": semantic,
        "recursos": {"imagens": [row for identifier, row in images.items() if identifier in used_images]},
    }
    return model, report


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            invalid("", f"chave JSON duplicada: {key}")
        result[key] = value
    return result


def reject_constant(value):
    invalid("", f"valor JSON inválido: {value}")


def apply_artifact_types(data, profile):
    """Attach the version-bound catalog extension; reject missing or stale IDs."""
    profile = object_at(profile, "/tipos_visuais")
    process = data["processo"]
    if (profile.get("processo_id"), profile.get("versao")) != (process["id"], process["versao_proposta"]):
        invalid("/tipos_visuais", "processo ou versão divergente")
    types = object_at(profile.get("tipos"), "/tipos_visuais/tipos")
    artifacts = by_id(data["catalogo"]["artefatos"], "/catalogo/artefatos")
    if set(types) != set(artifacts):
        invalid("/tipos_visuais/tipos", "classificação deve cobrir exatamente os IDs do catálogo")
    for key, kind in types.items():
        if not isinstance(kind, str) or kind not in KINDS:
            invalid(f"/tipos_visuais/tipos/{key}", "tipo visual desconhecido")
        artifacts[key]["tipo_visual"] = kind


def read_process(source):
    """Read a UTF-8 source file and attach its byte-level provenance to both outputs."""
    raw = source.read_bytes()
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys, parse_constant=reject_constant)
    profile = source.with_name("artifact-types.json")
    if profile.is_file():
        types_raw = profile.read_bytes()
        apply_artifact_types(data, json.loads(types_raw.decode("utf-8-sig"),
                                              object_pairs_hook=unique_keys, parse_constant=reject_constant))
    model, report = adapt(data)
    if profile.is_file():
        model["sha256_tipos_visuais"] = report["sha256_tipos_visuais"] = sha256(types_raw).hexdigest()
    enabler_profile = source.with_name("enablers.json")
    if enabler_profile.is_file():
        from tools.process_studio.enablers import index_enablers
        enabler_raw = enabler_profile.read_bytes()
        model["habilitadores"] = index_enablers(model, json.loads(
            enabler_raw.decode("utf-8-sig"), object_pairs_hook=unique_keys, parse_constant=reject_constant))
        model["sha256_habilitadores"] = report["sha256_habilitadores"] = sha256(enabler_raw).hexdigest()
        report["habilitadores"] = len(model["habilitadores"]["catalogo"])
    methods_profile = source.parent.parent / "enabler-methods" / (source.parent.name + ".json")
    if methods_profile.is_file():
        from tools.process_studio.enablers import index_methods
        methods_raw = methods_profile.read_bytes()
        model["enabler_methods"] = index_methods(model, json.loads(
            methods_raw.decode("utf-8-sig"), object_pairs_hook=unique_keys, parse_constant=reject_constant))
        model["sha256_enabler_methods"] = report["sha256_enabler_methods"] = sha256(methods_raw).hexdigest()
    guide_profile = source.with_name("guides.json")
    if guide_profile.is_file():
        from tools.process_studio.guides import load_guides
        guide_raw = guide_profile.read_bytes()
        model["guides"] = load_guides(model, source, json.loads(
            guide_raw.decode("utf-8-sig"), object_pairs_hook=unique_keys, parse_constant=reject_constant))
        report["guias"] = len(model["guides"]["guides"])
        report["sha256_guias"] = sha256(guide_raw).hexdigest()
    elif any(row.get("guias") for macro in model["catalogo"]["macroatividades"]
             for row in [macro, *macro["subatividades"]]):
        invalid("/catalogo", "referências a guias sem guides.json")
    for name in ("presentation", "role-map"):
        file = source.with_name(name + ".json")
        if file.exists():
            model[name] = object_at(json.loads(file.read_text(), object_pairs_hook=unique_keys, parse_constant=reject_constant), "/" + name)
    role_profiles = source.parent.parent / "role-profiles" / (source.parent.name + ".json")
    if role_profiles.is_file():
        profile = json.loads(role_profiles.read_text(encoding="utf-8-sig"),
                             object_pairs_hook=unique_keys, parse_constant=reject_constant)
        process = model["processo"]
        if not isinstance(profile, dict) or (profile.get("processId"), profile.get("processVersion")) != (
                process["id"], process["versao_proposta"]):
            invalid("/role-profiles", "processo ou versão divergente")
        descriptions = profile.get("descriptions")
        roles = {row["id"] for row in model["catalogo"].get("papeis", ())}
        if not isinstance(descriptions, dict) or any(
                key not in roles or not isinstance(text, str) or not text.strip()
                for key, text in descriptions.items()):
            invalid("/role-profiles/descriptions", "papel desconhecido ou descrição inválida")
        model["role_descriptions"] = descriptions
    # Published source folders are immutable. Editorial reader corrections live beside them,
    # scoped by exact revision and expected original text, not by global substring filters.
    editorial = source.parent.parent / "editorial" / (source.parent.name + ".json")
    if editorial.is_file():
        from tools.process_studio.editorial import apply_editorial
        editorial_raw = editorial.read_bytes()
        report["correcoes_editoriais"] = apply_editorial(model, json.loads(
            editorial_raw.decode("utf-8-sig"), object_pairs_hook=unique_keys, parse_constant=reject_constant))
        model["sha256_editorial"] = report["sha256_editorial"] = sha256(editorial_raw).hexdigest()
    raci = source.parent.parent / "raci" / (source.parent.name + ".json")
    if raci.is_file():
        from tools.process_studio.raci import validate_raci
        raci_raw = raci.read_bytes()
        model["raci"] = validate_raci(model, json.loads(
            raci_raw.decode("utf-8-sig"), object_pairs_hook=unique_keys, parse_constant=reject_constant))
        model["sha256_raci"] = report["sha256_raci"] = sha256(raci_raw).hexdigest()
    experience = source.parent.parent / "experience.json"
    if experience.is_file():
        from tools.process_studio.experience import validate_experience
        experience_raw = experience.read_bytes()
        model["experience"] = validate_experience(model, json.loads(
            experience_raw.decode("utf-8-sig"), object_pairs_hook=unique_keys, parse_constant=reject_constant))
        if model["experience"]:
            model["sha256_experience"] = report["sha256_experience"] = sha256(experience_raw).hexdigest()
    digest = sha256(raw).hexdigest()
    model["sha256_origem"] = report["sha256_origem"] = digest
    return model, report

def main():
    parser = argparse.ArgumentParser(description="Valida um processo local no formato 1.0.0.")
    parser.add_argument("source", type=Path, help="caminho do JSON de origem")
    parser.add_argument("--model", action="store_true", help="emite o modelo de leitura em vez do relatório")
    args = parser.parse_args()
    try:
        model, report = read_process(args.source)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Processo inválido: {exc}\n")
    result = model if args.model else report
    encoded = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    sys.stdout.buffer.write(encoded.encode("utf-8"))


if __name__ == "__main__":
    main()
