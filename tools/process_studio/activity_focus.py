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

def flow_kind(flow, codes):
    """Information direction is independent of operations (especially V)."""
    directions = set(flow.get("papeis_fluxo", ()))
    if "entrada" in directions and "saida" not in directions:
        return "input"
    if codes & RESULT_OPERATIONS and ("saida" in directions or "intermediario" in directions):
        return "result"
    return "reference"


def activity_focus(activity, artifacts, roles, relevance=None, *, limit=3, policy=None, essential_only=False, essential_inputs=None):
    """Partition all links without changing the catalog or relevance profile."""
    policy = policy or {}
    aid = activity["id"]
    artifact_ids = list(dict.fromkeys(row["artefato_id"]
                                     for row in activity.get("fluxo_artefatos", ())))
    actions = {key: set() for key in artifact_ids}
    flows = {row["artefato_id"]: row for row in activity.get("fluxo_artefatos", ())}
    required = set()
    involved, executors, consulting, decisions = set(), set(), set(), set()
    regular_executors, regular_consulting = set(), set()
    for key in artifact_ids:
        for interaction in artifacts[key].get("interacoes", ()):
            if interaction["atividade_id"] != aid:
                continue
            for occurrence in interaction.get("ocorrencias", ()):
                actions[key].update(occurrence.get("operacoes", ()))
                for operation in occurrence.get("por_operacao", ()):
                    code = operation["operacao"]
                    actions[key].add(code)
                    regular = operation.get("condicional", occurrence.get("condicional")) is False
                    if regular:
                        required.add(key)
                    for role in operation.get("responsabilidades", ()):
                        rid, kind = role["papel_id"], role["tipo"]
                        involved.add(rid)
                        if kind == "executa":
                            if code in RESULT_OPERATIONS:
                                executors.add(rid)
                                if regular:
                                    regular_executors.add(rid)
                            elif code == "U":
                                consulting.add(rid)
                                if regular:
                                    regular_consulting.add(rid)
                        if code in RESULT_OPERATIONS and kind in DECISION_TYPES:
                            decisions.add(rid)
    if not executors and not decisions:
        executors = consulting
        regular_executors = regular_consulting
    primary = set((relevance or {}).get("artifacts", {}).get("primary", artifact_ids))
    kinds = {key: flow_kind(flows[key], actions[key]) for key in artifact_ids}
    results = [key for key in artifact_ids if kinds[key] == "result"]
    inputs = [key for key in artifact_ids if kinds[key] == "input"]
    main_inputs = primary | required | set(policy.get("inputs", ()))
    # Stable presentation precedence: relevance, creation/publication, source order.
    # The visual cap is not a reclassification of the versioned editorial profile.
    results.sort(key=lambda key: (key not in policy.get("results", ()),
                                  key not in primary, not bool(actions[key] & {"C", "P"})))
    if essential_only:
        # Preserve formal operations in the catalogue; the main view shows only
        # normal-flow creations and essential existing inputs.
        normal = {key: {op["operacao"] for interaction in artifacts[key].get("interacoes", ())
                        if interaction["atividade_id"] == aid
                        for occurrence in interaction.get("ocorrencias", ())
                        for op in occurrence.get("por_operacao", ())
                        if op.get("fluxo_operacao", "normal") == "normal"}
                  for key in artifact_ids}
        results = [key for key in artifact_ids if "C" in normal[key]]
        inputs = [key for key in artifact_ids if key in primary and key not in results
                  and normal[key] and ("entrada" in flows[key].get("papeis_fluxo", ()) or
                       bool(normal[key] & {"A", "U", "V"}))]
        if essential_inputs is not None:
            # Exact editorial selection, independent from legacy primary/secondary relevance.
            inputs = [key for key in essential_inputs if key in artifact_ids and key not in results
                      and normal[key] and ("entrada" in flows[key].get("papeis_fluxo", ()) or
                                           bool(normal[key] & {"A", "U", "V"}))]
        return {
            "executors": [key for key in roles if key in executors],
            "conditional_executors": [key for key in roles if key in executors - regular_executors],
            "decisions": [key for key in roles if key in decisions - executors],
            "other_roles": [key for key in roles if key in involved - executors - decisions],
            "results": results, "other_results": [],
            "inputs": inputs, "other_inputs": [], "other_artifacts": [],
        }
    return {
        "executors": [key for key in roles if key in executors],
        "conditional_executors": [key for key in roles if key in executors - regular_executors],
        "decisions": [key for key in roles if key in decisions - executors],
        "other_roles": [key for key in roles if key in involved - executors - decisions],
        "results": results[:limit],
        "other_results": results[limit:],
        "inputs": [key for key in inputs if key in main_inputs],
        "other_inputs": [key for key in inputs if key not in main_inputs],
        "other_artifacts": [key for key in artifact_ids if kinds[key] == "reference"],
    }



def inline_activity_groups(activity, artifacts, roles, relevance, focus, accountable=None):
    """Display only directional, normal-flow secondary links; leave formal data intact.

    Keep the audited essential inputs and normal creations exactly as approved.
    Secondary relevance is necessary for supplementary consumption/transformation.
    Publishing existing package contents does not create or transform them.
    """
    secondary_artifacts = set(relevance.get("artifacts", {}).get("secondary", ()))
    role_groups = relevance.get("roles", {})
    primary_roles = list(dict.fromkeys(([accountable] if accountable else []) +
                                       list(role_groups.get("primary", ()))))
    visible = set(focus["inputs"] + focus["results"])
    extra_inputs, extra_results, normal_roles = [], [], set()
    aid = activity["id"]
    for flow in activity.get("fluxo_artefatos", ()):
        key = flow["artefato_id"]
        operations = [op for interaction in artifacts[key].get("interacoes", ())
                      if interaction["atividade_id"] == aid
                      for occurrence in interaction.get("ocorrencias", ())
                      for op in occurrence.get("por_operacao", ())
                      if op.get("fluxo_operacao", "normal") == "normal"]
        codes = {op["operacao"] for op in operations}
        normal_roles.update(r["papel_id"] for op in operations for r in op.get("responsabilidades", ()))
        if key in visible or not codes:
            continue
        directions = set(flow.get("papeis_fluxo", ()))
        if "entrada" in directions and codes == {"P"}:
            # Existing documentation/SBOM that may accompany publication.
            extra_inputs.append(key)
        elif key in secondary_artifacts:
            if "saida" in directions and "A" in codes:
                extra_results.append(key)
            elif "entrada" in directions and "saida" not in directions and codes & {"U", "V", "A"}:
                extra_inputs.append(key)
    secondary_roles = [rid for rid in role_groups.get("secondary", ())
                       if rid in normal_roles and rid in roles and rid not in primary_roles]
    return {"inputs": list(dict.fromkeys(extra_inputs)), "results": list(dict.fromkeys(extra_results)),
            "primary_roles": primary_roles, "secondary_roles": secondary_roles}
