"""Versioned presentation classification, independent from applicability and relevance."""
FLOWS = {"normal", "alternativo"}


def apply_operation_flows(reader, profile):
    """Require exact coverage of every declared occurrence; annotate only the in-memory model."""
    if (profile.get("schemaVersion"), profile.get("processId"), profile.get("processVersion")) != (
            1, reader.process["id"], reader.process["versao_proposta"]):
        raise ValueError("Perfil de fluxo de operações incompatível")
    rows = profile["operations"]
    seen = set()
    for artifact in reader.artifacts.values():
        for interaction in artifact.get("interacoes", []):
            for index, occurrence in enumerate(interaction.get("ocorrencias", [])):
                key = f"{artifact['id']}/{interaction['atividade_id']}/{index}"
                if key in seen or key not in rows:
                    raise ValueError(f"Operação sem classificação de fluxo: {key}")
                seen.add(key)
                expected = set(occurrence["operacoes"])
                declared = rows[key]
                if set(declared) != expected or not set(declared.values()) <= FLOWS:
                    raise ValueError(f"Classificação de fluxo inválida: {key}")
                for operation in occurrence.get("por_operacao", []):
                    operation["fluxo_operacao"] = declared[operation["operacao"]]
    if seen != set(rows):
        raise ValueError("Classificação de fluxo contém ocorrências inexistentes")
    transversal = profile.get("transversal", {})
    expected = {f"{row['artefato_id']}/{activity}/{row['operacao']}"
                for row in reader.catalog.get("interacoes_transversais", [])
                for activity in row["atividade_ids"]}
    if set(transversal) != expected or not set(transversal.values()) <= FLOWS:
        raise ValueError("Classificação de operações transversais inválida")
    return profile
