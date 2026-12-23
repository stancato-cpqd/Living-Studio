"""Project each published process revision into the opt-in relationship map."""

import json
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote

from tools.process_studio.preview import href


ASSETS = Path(__file__).with_name("relationship_map")
PAGE = "mapa-3d.html"
NODE_TYPES = {
    "macro": "Macroatividades", "activity": "Subatividades", "context": "Contextos adicionais",
    "role": "Papéis", "artifact": "Artefatos", "enabler": "Habilitadores",
}
EDGE_TYPES = {
    "hierarchy": "Hierarquia", "transition": "Transições", "flow": "Fluxo informacional",
    "operation": "Operações de artefato", "assignment": "Atuação na atividade",
    "macro-role": "Atuação na macroatividade", "artifact-role": "Papel no artefato",
    "dependency": "Relações entre artefatos", "enabler-guidance": "Aplicação de habilitadores",
}
FLOW_LABELS = {
    "entrada": "Entrada", "saida": "Saída", "intermediario": "Intermediário",
    "referencia_contextual": "Referência contextual",
}


def project(reader):
    route = reader.index.with_name(PAGE)
    nodes, edges = {}, {}
    catalog = reader.catalog

    def node(kind, row, target, fields, parents=(), anchor=""):
        key = f"{kind}:{row['id']}"
        nodes[key] = {
            "key": key, "id": row["id"], "name": row["nome"], "kind": kind,
            "url": href(route, target) + anchor, "parents": list(parents),
            "fields": {name: value for name, value in fields.items() if value},
        }
        return key

    def relate(kind, start, end, source, fields=None, *, directed=False):
        identity = kind, start, end, directed
        if start not in nodes or end not in nodes:
            raise ValueError(f"Mapa 3D: vínculo sem nó em {source}: {start}, {end}")
        edge = edges.setdefault(identity, {
            "key": "|".join((kind, start, end, str(directed))), "kind": kind,
            "start": start, "end": end, "directed": directed, "records": [],
        })
        entry = {"source": source, "fields": fields or {}}
        if entry not in edge["records"]:
            edge["records"].append(entry)

    def block_text(ids):
        return [reader.blocks[key]["texto"] for key in ids if reader.blocks[key].get("texto")]

    activity_blocks = {row["atividade_id"]: row.get("conteudo_bloco_ids", ())
                       for macro in reader.macro_index.values()
                       for row in macro.get("subatividades", ())}
    for mid, macro in reader.macros.items():
        index = reader.macro_index.get(mid, {})
        target = reader.section_pages.get(index.get("secao_id"), reader.index)
        macro_key = node("macro", macro, target, {
            "Objetivo": block_text(index.get("objetivo_bloco_ids", ())),
            "Aplicabilidade": block_text(index.get("aplicabilidade_bloco_ids", ())),
            "Escopo": macro.get("escopo_execucao"),
        })
        for aid in macro["subatividades"]:
            section, heading = reader.activity_index.get(aid["id"], (None, ""))
            narrative, applicability, _, _ = reader.activity_parts(activity_blocks.get(aid["id"], ()))
            key = node("activity", aid, reader.section_pages.get(section, target), {
                "Descrição": block_text(narrative),
                "Resultado esperado": aid.get("resultado_esperado"),
                "Aplicabilidade": block_text(applicability) or aid.get("nota_aplicabilidade"),
            }, [mid], "#" + quote(heading, safe="") if heading else "")
            relate("hierarchy", macro_key, key, f"catalogo.macroatividades[{mid}].subatividades", directed=True)

    for row in catalog.get("contextos_adicionais", ()):
        key = node("context", row, reader.index, {
            "Tipo de contexto": row.get("tipo"), "Resultado esperado": row.get("resultado_esperado"),
            "Referência": row.get("referencia"),
        }, row.get("macro_ids", ()))
        for mid in row.get("macro_ids", ()):
            relate("hierarchy", f"macro:{mid}", key, f"catalogo.contextos_adicionais[{row['id']}].macro_ids",
                   {"Vínculo": "Contexto compartilhado"})

    for rid, row in reader.roles.items():
        node("role", row, reader.role_pages[rid], {
            "Descrição": row.get("descricao"),
        })
    for artifact, row in reader.artifacts.items():
        node("artifact", row, reader.artifact_pages[artifact], {
            "Finalidade": row.get("finalidade"), "Aplicabilidade": row.get("aplicabilidade"),
        })

    activity_keys = {row["id"]: key for key, row in nodes.items() if row["kind"] in ("activity", "context")}
    for key, row in reader.enablers.items():
        node("enabler", row, reader.enabler_pages[key], {
            "Descrição": row["descricao"], "Propósito": row["proposito"],
            "Orientação geral": row["orientacao"], "Benefícios": row["beneficios"],
        })
    for target, entries in reader.enabler_guidance.items():
        target_key = f"macro:{target}" if target in reader.macros else activity_keys[target]
        for key, entry in entries.items():
            fields = {"Orientação": entry["texto"]}
            if entry.get("blocos"):
                fields["Blocos de origem"] = entry["blocos"]
                source = "process.json · estrutura.blocos"
            else:
                source = f"enablers.json · orientacoes[{target}][{key}]"
            relate("enabler-guidance", f"enabler:{key}", target_key, source, fields)

    for aid, row in reader.activities.items():
        for flow in row.get("fluxo_artefatos", ()):
            artifact = f"artifact:{flow['artefato_id']}"
            activity = activity_keys[aid]
            for mode in flow["papeis_fluxo"]:
                start, end = (artifact, activity) if mode == "entrada" else (activity, artifact)
                relate("flow", start, end, f"catalogo[{aid}].fluxo_artefatos",
                       {"Fluxo": FLOW_LABELS.get(mode, mode)}, directed=mode in ("entrada", "saida"))
        for assignment in row.get("papeis_contextuais", ()):
            rid = assignment if isinstance(assignment, str) else assignment["papel_id"]
            fields = {} if isinstance(assignment, str) else assignment
            relate("assignment", f"role:{rid}", activity_keys[aid], f"catalogo[{aid}].papeis_contextuais", fields)

    for aid, rid in reader.accountable.items():
        relate("assignment", f"role:{rid}", activity_keys[aid], f"raci.accountable[{aid}]",
               {"Atividade": aid, "Responsabilidade": "Responsável final (A na RACI)"})

    for mid, macro in reader.macros.items():
        for rid in macro.get("papeis_contextuais", ()):
            relate("macro-role", f"role:{rid}", f"macro:{mid}",
                   f"catalogo.macroatividades[{mid}].papeis_contextuais")
        declared = catalog.get("responsabilidades_contextuais_macro", {}).get(mid, {})
        for rid, detail in reader.context_roles.get(mid, {}).items():
            source = (f"catalogo.responsabilidades_contextuais_macro[{mid}]"
                      if rid in declared else f"indice_semantico[{mid}].responsabilidades_contextuais_bloco_ids")
            relate("macro-role", f"role:{rid}", f"macro:{mid}", source, {"Contribuição": detail})

    def operation_name(code):
        return reader.operations.get(code, {}).get("nome", code)

    for artifact, row in reader.artifacts.items():
        target = f"artifact:{artifact}"
        source = f"catalogo.artefatos[{artifact}]"
        for role in row.get("papeis", ()):
            relate("artifact-role", f"role:{role['papel_id']}", target, source + ".papeis",
                   {"Contribuição": role.get("contribuicao")})
        for relation in row.get("relacionamentos", ()):
            relate("dependency", target, f"artifact:{relation['artefato_id']}", source + ".relacionamentos",
                   {"Relação declarada": relation["relacao"]}, directed=True)
        for interaction in row.get("interacoes", ()):
            aid = interaction["atividade_id"]
            activity = activity_keys[aid]
            for idx, occurrence in enumerate(interaction.get("ocorrencias", ())):
                origin = f"{source}.interacoes[{aid}].ocorrencias[{idx}]"
                operations = occurrence.get("por_operacao") or [
                    {"operacao": code} for code in occurrence.get("operacoes", ())
                ]
                for op in operations:
                    fields = {
                        "Atividade": aid, "Artefato": artifact, "Operação": operation_name(op["operacao"]),
                        "Contexto": occurrence.get("contexto"), "Condição": op.get("condicao"),
                        "Condicional": op.get("condicional", occurrence.get("condicional")),
                        "Fluxo operacional": op.get("fluxo_operacao"),
                    }
                    responsibilities = op.get("responsabilidades", ())
                    if responsibilities:
                        fields["Papéis"] = [f"{r['papel_id']} · {r['tipo'].replace('_', ' ')}" for r in responsibilities]
                    op_source = origin + (f".por_operacao[{op['operacao']}]" if occurrence.get("por_operacao") else ".operacoes")
                    relate("operation", activity, target, op_source, fields)
                    for responsibility in responsibilities:
                        role = f"role:{responsibility['papel_id']}"
                        assignment = {**fields, "Responsabilidade": responsibility["tipo"].replace("_", " ")}
                        relate("assignment", role, activity, op_source, assignment)
                        relate("artifact-role", role, target, op_source, assignment)
                if not occurrence.get("por_operacao"):
                    for rid in occurrence.get("papel_ids", ()):
                        relate("assignment", f"role:{rid}", activity, origin + ".papel_ids",
                               {"Artefato": artifact, "Contexto": occurrence.get("contexto")})

    for idx, row in enumerate(catalog.get("interacoes_transversais", ())):
        artifact = row["artefato_id"]
        for aid in row["atividade_ids"]:
            relate("operation", activity_keys[aid], f"artifact:{artifact}",
                   f"catalogo.interacoes_transversais[{idx}]", {
                       "Atividade": aid, "Operação": operation_name(row["operacao"]),
                       "Condição": row.get("condicao"), "Condicional": row.get("condicional"),
                       "Responsabilidade": row.get("responsabilidade"), "Alcance": "Transversal",
                       "Fluxo operacional": getattr(reader, "operation_flows", {}).get("transversal", {}).get(
                           f"{artifact}/{aid}/{row['operacao']}"),
                   })

    if "grafo_execucao" in catalog:
        for row in catalog["grafo_execucao"]["relacoes"]:
            relate("transition", f"macro:{row['origem']}", f"macro:{row['destino']}",
                   f"catalogo.grafo_execucao.relacoes[{row['id']}]",
                   {"Tipo": row["tipo"], "Condição": row.get("condicao")}, directed=True)
    else:
        for start, end in catalog.get("transicoes_macroatividades", ()):
            relate("transition", f"macro:{start}", f"macro:{end}", "catalogo.transicoes_macroatividades",
                   directed=True)
    return {"nodes": list(nodes.values()), "edges": list(edges.values()),
            "nodeTypes": NODE_TYPES, "edgeTypes": EDGE_TYPES}


def write_preview(output, registry):
    template = Template((ASSETS / "index.html").read_text(encoding="utf-8"))
    for name in ("relationship-map.js", "relationship-map.css"):
        (output / name).write_bytes((ASSETS / name).read_bytes())
    for version, reader in registry.readers.items():
        route = reader.index.with_name(PAGE)
        editions = []
        for edition, other in registry.readers.items():
            label = f"{edition} · {'Vigente' if edition == registry.current else 'Histórica'}"
            url = href(route, other.index.with_name(PAGE))
            selected = " selected" if edition == version else ""
            editions.append(f'<option value="{escape(url)}"{selected}>{escape(label)}</option>')
        graph = json.dumps(project(reader), ensure_ascii=False).replace("<", r"\u003c")
        (output / route).write_text(template.substitute(
            process=escape(reader.process["nome"]), editions="".join(editions), graph=graph,
        ), encoding="utf-8")
