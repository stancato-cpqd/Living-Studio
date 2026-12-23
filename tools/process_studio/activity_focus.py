"""Read-only execution focus for the interactive process map."""

RESULT_OPERATIONS = frozenset(("C", "A", "V", "P", "F"))
DECISION_TYPES = frozenset((
    "revisa_avalia",
    "decide_se_autorizado_ou_obtem_decisao_competente",
    "decide_escopo_se_autorizado",
    "conduz_atualizacao_funcional",
    "manifesta_aceite_se_autorizado",
    "recomenda",
    "executa_distribuicao_autorizada",
    "registra_e_confere",
))


def activity_focus(activity, artifacts, roles, relevance=None, *, limit=3):
    """Partition all links without changing the catalog or relevance profile."""
    aid = activity["id"]
    artifact_ids = list(dict.fromkeys(row["artefato_id"]
                                     for row in activity.get("fluxo_artefatos", ())))
    actions = {key: set() for key in artifact_ids}
    involved, executors, consulting, decisions = set(), set(), set(), set()
    for key in artifact_ids:
        for interaction in artifacts[key].get("interacoes", ()):
            if interaction["atividade_id"] != aid:
                continue
            for occurrence in interaction.get("ocorrencias", ()):
                actions[key].update(occurrence.get("operacoes", ()))
                for operation in occurrence.get("por_operacao", ()):
                    code = operation["operacao"]
                    actions[key].add(code)
                    for role in operation.get("responsabilidades", ()):
                        rid, kind = role["papel_id"], role["tipo"]
                        involved.add(rid)
                        if kind == "executa":
                            if code in RESULT_OPERATIONS:
                                executors.add(rid)
                            elif code == "U":
                                consulting.add(rid)
                        if code in RESULT_OPERATIONS and kind in DECISION_TYPES:
                            decisions.add(rid)
    if not executors and not decisions:
        executors = consulting
    primary = set((relevance or {}).get("artifacts", {}).get("primary", artifact_ids))
    results = [key for key in artifact_ids if actions[key] & RESULT_OPERATIONS]
    # Stable presentation precedence: relevance, creation/publication, source order.
    # The visual cap is not a reclassification of the versioned editorial profile.
    results.sort(key=lambda key: (key not in primary, not bool(actions[key] & {"C", "P"})))
    return {
        "executors": [key for key in roles if key in executors],
        "decisions": [key for key in roles if key in decisions - executors],
        "other_roles": [key for key in roles if key in involved - executors - decisions],
        "results": results[:limit],
        "other_results": results[limit:],
        "consulted": [key for key in artifact_ids if actions[key] == {"U"}],
        "other_artifacts": [key for key in artifact_ids
                            if key not in results and actions[key] != {"U"}],
    }
