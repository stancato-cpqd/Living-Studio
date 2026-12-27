"""Adapt the validated ProcessReader revision to the normalized read model.

The reader is the only compatibility boundary; no JSON source is rewritten.
"""
from urllib.parse import quote

from tools.process_studio.preview import href
from tools.process_studio.relationship_graph import PAGE, RelationshipGraph
from tools.process_studio.relationship_layers import project_layers
from tools.process_studio.relationship_visuals import apply_visuals

FLOW_LABELS = {
    "entrada": "Entrada", "saida": "Saída", "intermediario": "Intermediário",
    "referencia_contextual": "Referência contextual",
}


def project(reader):
    route = reader.index.with_name(PAGE)
    graph = RelationshipGraph(reader.process["id"], reader.process["versao_proposta"])
    catalog = reader.catalog

    def node(kind, row, target, fields, parents=(), anchor=""):
        return graph.node(kind, row["id"], row["nome"], href(route, target) + anchor, fields, parents)

    relate = graph.relate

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

    activity_keys = {row["id"]: key for key, row in graph.nodes.items() if row["kind"] in ("activity", "context")}
    for key, row in reader.enablers.items():
        node("enabler", row, reader.enabler_pages[key], {
            "Descrição": row["descricao"], "Propósito": row["proposito"],
            "Orientação geral": row["orientacao"], "Benefícios": row["beneficios"],
        })
    # The legacy reader index includes gains for compatibility, but a gain
    # is not an instruction. Keep both explicit projections and their sources.
    def enabler_links(index, kind, field, source_for):
        for target, entries in index.items():
            target_key = f"macro:{target}" if target in reader.macros else activity_keys[target]
            for key, entry in entries.items():
                if kind == "enabler-guidance" and key in reader.enabler_gains.get(target, {}):
                    continue
                fields = {field: entry["texto"]}
                source = source_for(target, key, entry)
                if entry.get("blocos"):
                    fields["Blocos de origem"] = entry["blocos"]
                if entry.get("bloco"):
                    fields["Bloco de origem"] = entry["bloco"]
                relate(kind, f"enabler:{key}", target_key, source, fields)

    enabler_links(reader.enabler_guidance, "enabler-guidance", "Orientação",
                  lambda target, key, entry: "process.json · estrutura.blocos" if entry.get("blocos")
                  else f"enablers.json · orientacoes[{target}][{key}]")
    enabler_links(reader.enabler_gains, "enabler-gain", "Ganho",
                  lambda target, key, entry: f"enablers.json · ganhos[{target}][{key}]")
    enabler_links(reader.enabler_process_guidance, "enabler-process-guidance", "Orientação do processo",
                  lambda target, key, entry: f"process.json · estrutura.blocos[{entry['bloco']}]")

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
        relate("accountability", f"role:{rid}", activity_keys[aid], f"raci.accountable[{aid}]",
               {"Atividade": aid, "Responsabilidade": "Responsável final (A na RACI)",
                "Nota de responsabilidade": reader.raci_notes.get(aid)})

    for mid, macro in reader.macros.items():
        for rid in macro.get("papeis_contextuais", ()):
            relate("macro-role", f"role:{rid}", f"macro:{mid}",
                   f"catalogo.macroatividades[{mid}].papeis_contextuais")
        declared = catalog.get("responsabilidades_contextuais_macro", {}).get(mid, {})
        for rid, detail in reader.context_roles.get(mid, {}).items():
            source = (f"catalogo.responsabilidades_contextuais_macro[{mid}]"
                      if rid in declared else f"indice_semantico[{mid}].responsabilidades_contextuais_bloco_ids")
            relate("macro-role", f"role:{rid}", f"macro:{mid}", source, {"Contribuição": detail},
                   basis="declared" if rid in declared else "derived")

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
                        "Regra de origem": occurrence.get("regra_origem"),
                        "Fluxo operacional": op.get("fluxo_operacao") or getattr(reader, "operation_flows", {}).get(
                            "operations", {}).get(f"{artifact}/{aid}/{idx}", {}).get(op["operacao"]),
                    }
                    if not fields["Regra de origem"]:
                        fields.pop("Regra de origem")
                    responsibilities = op.get("responsabilidades", ())
                    if responsibilities:
                        fields["Papéis"] = [f"{r['papel_id']} · {r['tipo'].replace('_', ' ')}" for r in responsibilities]
                    op_source = origin + (f".por_operacao[{op['operacao']}]" if occurrence.get("por_operacao") else ".operacoes")
                    relate("operation", activity, target, op_source, fields)
                    for responsibility in responsibilities:
                        role = f"role:{responsibility['papel_id']}"
                        assignment = {**fields, "Responsabilidade": responsibility["tipo"].replace("_", " ")}
                        relate("assignment", role, activity, op_source, assignment, basis="derived")
                        relate("artifact-role", role, target, op_source, assignment, basis="derived")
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
        typed_cycles = any(row["tipo"] == "ciclo" for row in catalog["grafo_execucao"]["relacoes"])
        for row in catalog["grafo_execucao"]["relacoes"]:
            fields = {"Tipo": row["tipo"], "Condição": row.get("condicao")}
            if typed_cycles:
                fields["Classificação"] = {"ciclo": "Ciclo normal", "retorno": "Retorno excepcional",
                    "acionamento": "Apoio", "habilitacao": "Apoio"}.get(row["tipo"], "Fluxo normal")
            relate("transition", f"macro:{row['origem']}", f"macro:{row['destino']}",
                   f"catalogo.grafo_execucao.relacoes[{row['id']}]", fields, directed=True)
    else:
        for start, end in catalog.get("transicoes_macroatividades", ()):
            relate("transition", f"macro:{start}", f"macro:{end}", "catalogo.transicoes_macroatividades",
                   directed=True)
    project_layers(graph, reader, route, activity_keys)
    apply_visuals(graph, reader, route)
    return graph.export()
