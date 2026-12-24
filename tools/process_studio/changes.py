"""Semantic comparison engine for versioned Living Studio processes.

Counting unit:
    One canonical semantic change per stable identity ``(category_id, id)``
    classified as ``added``, ``changed``, or ``removed``. Derived
    representations (such as artifact interactions inside artifact catalog
    entries, or activity narrative blocks inside generic text lists) are
    deduplicated so totals always match the rendered and filtered items.
"""
from collections import defaultdict
from difflib import SequenceMatcher
from html import escape
import json
import re
from urllib.parse import quote

from tools.process_studio.preview import ACTION_BADGES, FLOW_LABELS, href, label


CATEGORY_ORDER = (
    ("processo", "Processo"),
    ("macroatividades", "Macroatividades"),
    ("atividades", "Atividades"),
    ("papeis", "Papéis"),
    ("responsabilidades", "Responsabilidades"),
    ("artefatos", "Artefatos"),
    ("operacoes-artefatos", "Operações de artefatos"),
    ("fluxos", "Fluxos e conexões"),
    ("habilitadores", "Habilitadores"),
    ("guias", "Guias e técnicas"),
    ("glossario", "Glossário"),
    ("diretrizes", "Diretrizes e referências"),
)
CATEGORY_TITLES = dict(CATEGORY_ORDER)
CATEGORY_RANK = {cid: idx for idx, (cid, _) in enumerate(CATEGORY_ORDER)}

STATUS_META = {
    "added": ("Adicionado", "Adicionados", "+"),
    "changed": ("Alterado", "Alterados", "~"),
    "removed": ("Removido", "Removidos", "−"),
}

OP_ORDER = {code: idx for idx, code in enumerate(ACTION_BADGES)}

RACI_LABELS = {
    "R": "Responsável (R)",
    "A": "Aprovador (A)",
    "C": "Consultado (C)",
    "I": "Informado (I)",
    "responsavel": "Responsável (R)",
    "aprovador": "Aprovador (A)",
    "consultado": "Consultado (C)",
    "informado": "Informado (I)",
}

FLOW_KEYS = (
    "transicoes_macroatividades",
    "grupos_paralelos_macroatividades",
    "regras_mapa_macroatividades",
    "fluxo_principal_mapa",
    "grafo_execucao",
)

FLOW_TITLES = {
    "transicoes_macroatividades": "Transições entre macroatividades",
    "grupos_paralelos_macroatividades": "Grupos paralelos de macroatividades",
    "regras_mapa_macroatividades": "Regras do mapa",
    "fluxo_principal_mapa": "Fluxo principal do mapa",
    "grafo_execucao": "Grafo de execução",
}

CATALOG_GUIDELINE_KEYS = (
    "principios",
    "modelo_aplicabilidade",
    "regras_evidencias_seguranca",
    "resultados_verificacao",
    "controle_transformacao_release",
    "referencias_externas_reutilizaveis",
    "interacoes_transversais",
)

CATALOG_GUIDELINE_TITLES = {
    "principios": "Princípios do processo",
    "modelo_aplicabilidade": "Modelo de aplicabilidade",
    "regras_evidencias_seguranca": "Regras de evidências de segurança",
    "resultados_verificacao": "Resultados de verificação",
    "controle_transformacao_release": "Controle de transformação da release",
    "referencias_externas_reutilizaveis": "Referências externas reutilizáveis",
    "interacoes_transversais": "Interações transversais",
}

SEMANTIC_GUIDELINE_KEYS = (
    "diretrizes",
    "riscos",
    "oportunidades",
    "dimensoes_indicadores",
    "criterios_prontidao_conclusao",
    "flight_levels",
)

SEMANTIC_GUIDELINE_TITLES = {
    "diretrizes": "Diretrizes",
    "riscos": "Riscos",
    "oportunidades": "Oportunidades",
    "dimensoes_indicadores": "Dimensões de indicadores",
    "criterios_prontidao_conclusao": "Critérios de prontidão e conclusão",
    "flight_levels": "Flight Levels",
}

VISUAL_TYPE_LABELS = {
    "ticket": "Ticket",
    "documento": "Documento",
    "diagrama": "Diagrama",
    "codigo": "Código",
    "configuracao": "Configuração",
    "evidencia": "Evidência",
    "pacote": "Pacote",
    "dados": "Dados",
    "registro": "Registro",
    "outro": "Outro",
}

IGNORED_KEYS = {
    "pagina", "estilo", "versao", "versao_proposta", "data", "estado",
    "fonte_base", "data_migracao", "fonte_normativa_atual", "bloco_id",
    "heading_bloco_id", "secao_id", "conteudo_bloco_ids", "html",
    "status_reconciliacao_macroatividades", "status_reconciliacao_diretrizes",
}

FIELD_LABELS = {
    "nome": "Nome",
    "titulo": "Título",
    "descricao": "Descrição",
    "objetivo": "Objetivo",
    "escopo": "Escopo",
    "finalidade": "Finalidade",
    "aplicabilidade": "Aplicabilidade",
    "tipo": "Tipo",
    "tipo_visual": "Classificação visual",
    "fonte_oficial_sugerida": "Fonte oficial sugerida",
    "representacoes": "Representações",
    "conteudo_minimo": "Conteúdo mínimo",
    "criterios_suficiencia": "Critérios de suficiência",
    "ia": "Apoio de IA",
    "resultado_esperado": "Resultado esperado",
    "nota_aplicabilidade": "Nota de aplicabilidade",
    "aplicabilidade_execucao": "Aplicabilidade na execução",
    "regra_transicao": "Regra de transição",
    "modelo_execucao": "Modelo de execução",
    "proposito": "Propósito",
    "capacidades": "Capacidades",
    "beneficios": "Benefícios",
    "orientacao": "Orientação",
    "indicadores": "Indicadores",
    "natureza": "Natureza",
    "escopo_execucao": "Escopo de execução",
}


def normalize_text(value):
    if not isinstance(value, str):
        return value
    return " ".join(value.split())


def normalize(value):
    """Normalize formatting and strip technical metadata without losing order."""
    if isinstance(value, dict):
        return {
            k: normalize(v)
            for k, v in value.items()
            if k not in IGNORED_KEYS and v not in (None, "", [], {})
        }
    if isinstance(value, list):
        items = [normalize(x) for x in value]
        return [x for x in items if x not in (None, "", [], {})]
    if isinstance(value, str):
        return normalize_text(value)
    return value


def humanize_key(key):
    return FIELD_LABELS.get(key, key.replace("_", " ").capitalize())


def humanize_value(value):
    """Convert structured catalog values into concise human-readable text/lists."""
    value = normalize(value)
    if value in (None, "", [], {}):
        return None
    if isinstance(value, bool):
        return "Sim" if value else "Não"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        out = []
        for item in value:
            formatted = humanize_value(item)
            if isinstance(formatted, list):
                out.extend(formatted)
            elif formatted:
                out.append(formatted)
        return out or None
    if isinstance(value, dict):
        # Compact representation for simple labeled objects
        title = value.get("titulo") or value.get("nome") or value.get("termo") or value.get("regra")
        parts = []
        if title and isinstance(title, str):
            parts.append(title)
        for k, v in value.items():
            if k in {"id", "titulo", "nome", "termo", "regra"} and title:
                continue
            rendered = humanize_value(v)
            if not rendered:
                continue
            if isinstance(rendered, list):
                rendered = "; ".join(rendered)
            parts.append(f"{humanize_key(k)}: {rendered}")
        return " — ".join(parts) if parts else None
    return str(value)


def _raci_label(raw):
    if not raw:
        return ""
    key = normalize_text(str(raw))
    return RACI_LABELS.get(key, RACI_LABELS.get(key.casefold(), label(key, {})))


def _rel_from_family(reader, target):
    """Path relative to processes/<process_id>/ so any version's historico.html resolves it."""
    family_root = reader.index.parent.parent
    return str(target.relative_to(family_root))


def _activity_rel_url(reader, activity_id):
    dest = reader.activity_index.get(activity_id)
    if dest:
        return _rel_from_family(reader, reader.section_pages[dest[0]]) + "#" + quote(dest[1], safe="")
    return _rel_from_family(reader, reader.document_index)


def _macro_rel_url(reader, macro_id):
    sec = reader.macro_index.get(macro_id, {}).get("secao_id")
    target = reader.section_pages.get(sec, reader.document_index)
    return _rel_from_family(reader, target)


def _block_texts(reader, block_ids):
    texts = []
    for bid in block_ids or ():
        block = reader.blocks.get(bid, {})
        text = normalize_text(block.get("texto", ""))
        if text:
            texts.append(text)
    return texts


def _relevance_for(reader, context_id, kind, item_id):
    groups = reader.relevance.get(context_id, {}).get(kind)
    if not groups:
        return None
    if item_id in groups.get("primary", ()):
        return "Principal"
    if item_id in groups.get("secondary", ()):
        return "Secundário"
    return None


def _clean_fields(fields):
    out = {}
    for k, v in fields.items():
        if v in (None, "", [], {}):
            continue
        out[k] = v
    return out


def _format_flow_field(reader, key, value):
    """Turn map/graph structures into human-readable list items."""
    macro_name = lambda mid: f"{mid} · {reader.macros[mid]['nome']}" if mid in reader.macros else str(mid)
    if key == "transicoes_macroatividades" and isinstance(value, list):
        return [f"{macro_name(pair[0])} → {macro_name(pair[1])}" for pair in value if len(pair) == 2]
    if key == "grupos_paralelos_macroatividades" and isinstance(value, list):
        return ["Paralelo: " + " + ".join(macro_name(mid) for mid in group) for group in value if group]
    if key == "regras_mapa_macroatividades" and isinstance(value, list):
        items = []
        for rule in value:
            if not isinstance(rule, dict):
                continue
            mid = rule.get("macroatividade_id") or rule.get("macro_id")
            prefix = f"[{macro_name(mid)}] " if mid else ""
            title = normalize_text(rule.get("titulo", ""))
            desc = normalize_text(rule.get("descricao", ""))
            kind = normalize_text(rule.get("tipo", ""))
            parts = [p for p in (title, desc) if p]
            if kind:
                parts.append(f"Tipo: {kind.replace('_', ' ')}")
            if parts:
                items.append(prefix + " — ".join(parts))
        return items
    if key == "grafo_execucao" and isinstance(value, dict):
        items = []
        for rel in value.get("relacoes", ()):
            if not isinstance(rel, dict):
                continue
            src = macro_name(rel.get("origem", ""))
            dst = macro_name(rel.get("destino", ""))
            kind = normalize_text(str(rel.get("tipo", ""))).replace("_", " ")
            cond = normalize_text(str(rel.get("condicao", "")))
            line = f"{src} → {dst} ({kind})" if kind else f"{src} → {dst}"
            if cond:
                line += f" — {cond}"
            items.append(line)
        return items or humanize_value(value)
    return humanize_value(value)


def build_snapshot(reader):
    """Extract canonical, normalized semantic records from a ProcessReader."""
    version = reader.process["versao_proposta"]
    records = {}

    def put(category_id, ident, name, fields, rel_url, *, context="", related_ids=()):
        cleaned = _clean_fields(fields)
        if not cleaned:
            return
        key = f"{category_id}::{ident}"
        records[key] = {
            "categoryId": category_id,
            "category": CATEGORY_TITLES[category_id],
            "id": ident,
            "name": normalize_text(name),
            "context": normalize_text(context) if context else "",
            "url": rel_url,
            "relatedIds": sorted({ident, *(str(x) for x in related_ids if x)}),
            "fields": cleaned,
        }

    # 1. Processo
    proc_fields = {
        "Nome": normalize_text(reader.process.get("nome", "")),
        "Regra de transição": humanize_value(reader.process.get("regra_transicao")),
        "Modelo de execução": humanize_value(reader.process.get("modelo_execucao")),
    }
    put("processo", reader.process["id"], reader.process["nome"], proc_fields, _rel_from_family(reader, reader.document_index))

    # Map activity -> parent macro
    activity_parent = {}
    for mid, macro in reader.macros.items():
        for sub in macro.get("subatividades", ()):
            activity_parent[sub["id"]] = (mid, macro["nome"])

    # 2. Macroatividades
    for mid, macro in reader.macros.items():
        m_idx = reader.macro_index.get(mid, {})
        obj_texts = _block_texts(reader, m_idx.get("objetivo_bloco_ids", ()))
        app_texts = _block_texts(reader, m_idx.get("aplicabilidade_bloco_ids", ()))
        crit_texts = _block_texts(reader, m_idx.get("criterios_conclusao_bloco_ids", ()))
        sub_list = [f"{sub['id']} · {normalize_text(sub['nome'])}" for sub in macro.get("subatividades", ())]
        guides = sorted(
            f"{gid} · {normalize_text(reader.guides[gid]['title'])}" if gid in reader.guides else gid
            for gid in (macro.get("guias") or ())
        )
        enabler_notes = []
        for eid, note in sorted((reader.enabler_guidance.get(mid) or {}).items()):
            ename = reader.enablers.get(eid, {}).get("nome", eid)
            val = humanize_value(note)
            if val:
                enabler_notes.append(f"{ename}: {'; '.join(val) if isinstance(val, list) else val}")
        fields = {
            "Nome": normalize_text(macro["nome"]),
            "Natureza": humanize_value(macro.get("natureza")),
            "Escopo de execução": humanize_value(macro.get("escopo_execucao")),
            "Objetivo": "\n".join(obj_texts) if obj_texts else None,
            "Aplicabilidade": "\n".join(app_texts) if app_texts else None,
            "Critérios de conclusão": crit_texts or None,
            "Atividades": sub_list or None,
            "Guias associados": guides or None,
            "Orientações de habilitadores": enabler_notes or None,
        }
        put("macroatividades", mid, macro["nome"], fields, _macro_rel_url(reader, mid), related_ids=(mid,))

    # 3. Atividades (subatividades + contextos adicionais)
    activity_blocks = {
        sub["atividade_id"]: sub.get("conteudo_bloco_ids", ())
        for m in reader.macro_index.values()
        for sub in m.get("subatividades", ())
    }
    for aid, act in reader.activities.items():
        parent = activity_parent.get(aid)
        macro_label = f"{parent[0]} · {normalize_text(parent[1])}" if parent else ""
        b_ids = activity_blocks.get(aid, ())
        narrative, applicability, assisted, _ = reader.activity_parts(b_ids) if b_ids else ([], [], [], [])
        desc_parts = _block_texts(reader, narrative)
        app_parts = _block_texts(reader, applicability)
        if act.get("nota_aplicabilidade"):
            note = normalize_text(act["nota_aplicabilidade"])
            if note and note not in app_parts:
                app_parts.append(note)
        if act.get("aplicabilidade_execucao"):
            ae = humanize_value(act["aplicabilidade_execucao"])
            if ae:
                app_parts.append("; ".join(ae) if isinstance(ae, list) else ae)
        ai_parts = _block_texts(reader, assisted)
        enabler_notes = []
        if ai_parts:
            enabler_notes.append("IA-Assisted: " + " ".join(ai_parts))
        gains = reader.enabler_gains.get(aid, {})
        for eid, note in sorted((reader.enabler_guidance.get(aid) or {}).items()):
            if eid in gains:
                continue
            ename = reader.enablers.get(eid, {}).get("nome", eid)
            val = humanize_value(note)
            if val:
                enabler_notes.append(f"{ename}: {'; '.join(val) if isinstance(val, list) else val}")
        guides = sorted(
            f"{gid} · {normalize_text(reader.guides[gid]['title'])}" if gid in reader.guides else gid
            for gid in (act.get("guias") or ())
        )
        fields = {
            "Nome": normalize_text(act["nome"]),
            "Macroatividade": macro_label or None,
            "Resultado esperado": humanize_value(act.get("resultado_esperado")),
            "Descrição": "\n".join(desc_parts) if desc_parts else None,
            "Aplicabilidade": "\n".join(app_parts) if app_parts else None,
            "Guias associados": guides or None,
            "Orientações de habilitadores": enabler_notes or None,
            "Ganhos dos habilitadores": [f"{reader.enablers[eid]['nome']}: {entry['texto']}"
                                         for eid, entry in sorted(gains.items())] or None,
            "Referências externas": humanize_value(act.get("referencias_externas_contextuais")),
        }
        put(
            "atividades", aid, act["nome"], fields, _activity_rel_url(reader, aid),
            context=macro_label,
            related_ids=(aid, parent[0] if parent else ""),
        )

    # 4. Papéis (definição canônica)
    for rid, role in reader.roles.items():
        fields = {"Nome": normalize_text(role["nome"])}
        for k, v in role.items():
            if k in {"id", "nome"} or k in IGNORED_KEYS:
                continue
            val = humanize_value(v)
            if val:
                fields[humanize_key(k)] = val
        put("papeis", rid, role["nome"], fields, _rel_from_family(reader, reader.role_pages[rid]), related_ids=(rid,))

    # 5. Responsabilidades (RACI por papel x atividade e contribuição por papel x macro)
    role_act_details = defaultdict(list)
    for art in reader.artifacts.values():
        for inter in art.get("interacoes", ()):
            aid = inter["atividade_id"]
            for occ in inter.get("ocorrencias", ()):
                for op in occ.get("por_operacao", ()):
                    op_name = reader.operations.get(op["operacao"], {}).get("nome", op["operacao"])
                    for resp in op.get("responsabilidades", ()):
                        rid = resp["papel_id"]
                        raci = _raci_label(resp.get("tipo", ""))
                        role_act_details[rid, aid].append(f"{normalize_text(art['nome'])} · {op_name}: {raci}")
    role_act_contexts = set(role_act_details) | {
        (rid, aid)
        for aid in reader.activities
        for rid in reader.roles
        if _relevance_for(reader, aid, "roles", rid) is not None
    }
    for rid, aid in sorted(role_act_contexts):
        if rid not in reader.roles or aid not in reader.activities:
            continue
        rname = normalize_text(reader.roles[rid]["nome"])
        aname = normalize_text(reader.activities[aid]["nome"])
        parent = activity_parent.get(aid)
        ctx = f"{parent[0]} · {normalize_text(parent[1])} › {aid} · {aname}" if parent else f"{aid} · {aname}"
        entries = sorted(set(role_act_details.get((rid, aid), ())))
        rel = _relevance_for(reader, aid, "roles", rid)
        fields = {
            "Papel": rname,
            "Atividade": f"{aid} · {aname}",
            "Atuação (RACI)": entries or None,
            "Relevância": rel,
        }
        put(
            "responsabilidades", f"{rid}@{aid}", f"{rname} em {aname}", fields,
            _activity_rel_url(reader, aid),
            context=ctx,
            related_ids=(rid, aid, parent[0] if parent else ""),
        )
    # Macro-level contextual role responsibilities
    macro_role_pairs = {
        (rid, mid)
        for mid, roles_map in reader.context_roles.items()
        for rid in roles_map
    } | {
        (rid, mid)
        for mid in reader.macros
        for rid in reader.roles
        if _relevance_for(reader, mid, "roles", rid) is not None
    }
    for rid, mid in sorted(macro_role_pairs):
        if rid not in reader.roles or mid not in reader.macros:
            continue
        rname = normalize_text(reader.roles[rid]["nome"])
        mname = normalize_text(reader.macros[mid]["nome"])
        contrib = normalize_text(reader.context_roles.get(mid, {}).get(rid, ""))
        rel = _relevance_for(reader, mid, "roles", rid)
        if not contrib and not rel:
            continue
        fields = {
            "Papel": rname,
            "Macroatividade": f"{mid} · {mname}",
            "Contribuição esperada": contrib or None,
            "Relevância": rel,
        }
        put(
            "responsabilidades", f"{rid}@{mid}", f"{rname} em {mname}", fields,
            _macro_rel_url(reader, mid),
            context=f"{mid} · {mname}",
            related_ids=(rid, mid),
        )

    # 6. Artefatos (somente definição de catálogo — sem interacoes/macro_ids/papeis)
    for art_id, art in reader.artifacts.items():
        visual_code = art.get("tipo_visual")
        fields = {
            "Nome": normalize_text(art["nome"]),
            "Tipo": humanize_value(art.get("tipo")),
            "Classificação visual": VISUAL_TYPE_LABELS.get(visual_code, visual_code) if visual_code else None,
            "Escopo": humanize_value(art.get("escopo")),
            "Finalidade": humanize_value(art.get("finalidade")),
            "Aplicabilidade": humanize_value(art.get("aplicabilidade")),
            "Fonte oficial sugerida": humanize_value(art.get("fonte_oficial_sugerida")),
            "Representações": humanize_value(art.get("representacoes")),
            "Conteúdo mínimo": humanize_value(art.get("conteudo_minimo")),
            "Critérios de suficiência": humanize_value(art.get("criterios_suficiencia")),
            "Apoio de IA": humanize_value(art.get("ia")),
        }
        put("artefatos", art_id, art["nome"], fields, _rel_from_family(reader, reader.artifact_pages[art_id]), related_ids=(art_id,))

    # 7. Operações de artefatos (relacionamentos artefato x atividade)
    for art_id, art in reader.artifacts.items():
        aname = normalize_text(art["nome"])
        for inter in art.get("interacoes", ()):
            aid = inter["atividade_id"]
            if aid not in reader.activities:
                continue
            act_name = normalize_text(reader.activities[aid]["nome"])
            parent = activity_parent.get(aid)
            ctx = f"{parent[0]} · {normalize_text(parent[1])} › {aid} · {act_name}" if parent else f"{aid} · {act_name}"
            op_codes = set()
            flow_modes = set()
            conditions = []
            flow_roles = set()
            for occ in inter.get("ocorrencias", ()):
                op_codes.update(occ.get("operacoes", ()))
                for fr in occ.get("papeis_fluxo", ()):
                    flow_roles.add(FLOW_LABELS.get(fr, fr.replace("_", " ").capitalize()))
                if occ.get("condicao"):
                    conditions.append(normalize_text(occ["condicao"]))
                for po in occ.get("por_operacao", ()):
                    code = po["operacao"]
                    op_codes.add(code)
                    op_label = ACTION_BADGES.get(code, (reader.operations.get(code, {}).get("nome", code),))[0]
                    if po.get("fluxo_operacao"):
                        mode_label = "Alternativo" if po["fluxo_operacao"] == "alternativo" else "Normal"
                        flow_modes.add(f"{op_label}: {mode_label}")
                    if po.get("condicao"):
                        conditions.append(f"{op_label}: {normalize_text(po['condicao'])}")
            ordered_ops = [
                ACTION_BADGES[c][0] if c in ACTION_BADGES else reader.operations.get(c, {}).get("nome", c)
                for c in sorted(op_codes, key=lambda c: (OP_ORDER.get(c, 99), c))
            ]
            rel = _relevance_for(reader, aid, "artifacts", art_id)
            unique_conditions = list(dict.fromkeys(c for c in conditions if c))
            fields = {
                "Artefato": aname,
                "Atividade": f"{aid} · {act_name}",
                "Operações": ordered_ops or ["Ação não especificada"],
                "Fluxo da operação": sorted(flow_modes) or None,
                "Condicionalidade": unique_conditions or None,
                "Relevância": rel,
                "Papel no fluxo": sorted(flow_roles) or None,
            }
            put(
                "operacoes-artefatos", f"{art_id}@{aid}", f"{aname} em {act_name}", fields,
                _activity_rel_url(reader, aid),
                context=ctx,
                related_ids=(art_id, aid, parent[0] if parent else ""),
            )

    # 8. Fluxos e conexões
    map_url = _rel_from_family(reader, reader.overview)
    for key in FLOW_KEYS:
        val = reader.catalog.get(key)
        if not val:
            continue
        formatted = _format_flow_field(reader, key, val)
        if formatted:
            put("fluxos", key, FLOW_TITLES[key], {"Definição": formatted}, map_url, related_ids=(key,))

    # 9. Habilitadores
    for eid, en in reader.enablers.items():
        fields = {
            "Nome": normalize_text(en["nome"]),
            "Descrição": humanize_value(en.get("descricao")),
            "Propósito": humanize_value(en.get("proposito")),
            "Capacidades": humanize_value(en.get("capacidades")),
            "Benefícios": humanize_value(en.get("beneficios")),
            "Orientação": humanize_value(en.get("orientacao")),
            "Indicadores": humanize_value(en.get("indicadores")),
        }
        put("habilitadores", eid, en["nome"], fields, _rel_from_family(reader, reader.enabler_pages[eid]), related_ids=(eid,))

    # 10. Guias e técnicas
    for gid, guide in reader.guides.items():
        cat_id = guide.get("category", "")
        cat_title = reader.guide_categories.get(cat_id, {}).get("title", cat_id)
        contexts = sorted(
            f"{cid} · {normalize_text(reader.activities[cid]['nome'])}"
            if cid in reader.activities else
            f"{cid} · {normalize_text(reader.macros[cid]['nome'])}"
            if cid in reader.macros else cid
            for cid in reader.guide_inverse.get(gid, ())
        )
        fields = {
            "Título": normalize_text(guide["title"]),
            "Categoria": normalize_text(cat_title) if cat_title else None,
            "Resumo": normalize_text(guide.get("summary", "")) or None,
            "Palavras-chave": sorted(normalize_text(k) for k in guide.get("keywords", ()) if k) or None,
            "Conteúdo": normalize_text(guide.get("markdown", "")) or None,
            "Contextos associados": contexts or None,
        }
        put("guias", gid, guide["title"], fields, _rel_from_family(reader, reader.guide_pages[gid]),
            context=cat_title, related_ids=(gid, *reader.guide_inverse.get(gid, ())))

    # 11. Glossário
    glossary_rel = _rel_from_family(reader, reader.glossary)
    for term in reader.semantic.get("glossario", ()):
        tid = term["id"]
        fields = {
            "Termo": normalize_text(term["termo"]),
            "Definição": normalize_text(reader.glossary_definition(term)),
        }
        put("glossario", tid, term["termo"], fields, f"{glossary_rel}#{quote(tid, safe='')}", related_ids=(tid,))

    # 12. Diretrizes e referências (deduplicadas de macro/atividade)
    doc_url = _rel_from_family(reader, reader.document_index)
    for key in CATALOG_GUIDELINE_KEYS:
        val = humanize_value(reader.catalog.get(key))
        if val:
            put("diretrizes", f"catalogo.{key}", CATALOG_GUIDELINE_TITLES[key], {"Conteúdo": val}, doc_url, related_ids=(key,))
    for key in SEMANTIC_GUIDELINE_KEYS:
        val = humanize_value(reader.semantic.get(key))
        if val:
            put("diretrizes", f"semantico.{key}", SEMANTIC_GUIDELINE_TITLES[key], {"Conteúdo": val}, doc_url, related_ids=(key,))

    return {
        "schemaVersion": 1,
        "processId": reader.process["id"],
        "processName": normalize_text(reader.process["nome"]),
        "version": version,
        "records": records,
    }


def _word_diff(old_text, new_text):
    """Return compact inline word-diff segments: list of (op, text)."""
    old_tokens = re.findall(r"\S+|\s+", old_text or "")
    new_tokens = re.findall(r"\S+|\s+", new_text or "")
    matcher = SequenceMatcher(None, old_tokens, new_tokens, autojunk=False)
    before_segs, after_segs = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        a = "".join(old_tokens[i1:i2])
        b = "".join(new_tokens[j1:j2])
        if tag == "equal":
            before_segs.append(("equal", a))
            after_segs.append(("equal", b))
        elif tag == "delete":
            before_segs.append(("del", a))
        elif tag == "insert":
            after_segs.append(("ins", b))
        elif tag == "replace":
            before_segs.append(("del", a))
            after_segs.append(("ins", b))
    return before_segs, after_segs


def _diff_field(label_name, old_val, new_val):
    if old_val == new_val:
        return None
    if isinstance(old_val, list) or isinstance(new_val, list):
        old_list = old_val if isinstance(old_val, list) else ([old_val] if old_val else [])
        new_list = new_val if isinstance(new_val, list) else ([new_val] if new_val else [])
        old_set, new_set = set(old_list), set(new_list)
        added = [x for x in new_list if x not in old_set]
        removed = [x for x in old_list if x not in new_set]
        reordered = not added and not removed and old_list != new_list
        return {
            "label": label_name,
            "kind": "list",
            "before": old_list,
            "after": new_list,
            "added": added,
            "removed": removed,
            "reordered": reordered,
        }
    old_str = "" if old_val is None else str(old_val)
    new_str = "" if new_val is None else str(new_val)
    before_segs, after_segs = _word_diff(old_str, new_str)
    return {
        "label": label_name,
        "kind": "text",
        "before": old_str,
        "after": new_str,
        "beforeSegments": before_segs,
        "afterSegments": after_segs,
    }


def _build_item_summary(status, category, fields, *, renamed=False, old_name="", new_name="", moved=False, old_ctx="", new_ctx=""):
    if status == "added":
        return f"Novo elemento adicionado em {category}."
    if status == "removed":
        return f"Elemento removido de {category}."
    notes = []
    if renamed and old_name and new_name:
        notes.append(f'Renomeado de "{old_name}" para "{new_name}".')
    if moved and old_ctx and new_ctx:
        notes.append(f'Movido de "{old_ctx}" para "{new_ctx}".')
    changed_labels = [f["label"] for f in fields if f["label"] not in {"Nome", "Macroatividade"}]
    if changed_labels:
        if len(changed_labels) == 1:
            f = next(x for x in fields if x["label"] == changed_labels[0])
            if f["kind"] == "text" and len(f["before"]) <= 40 and len(f["after"]) <= 40 and f["before"] and f["after"]:
                notes.append(f'{f["label"]} alterado de "{f["before"]}" para "{f["after"]}".')
            else:
                notes.append(f'{changed_labels[0]} atualizado.')
        elif len(changed_labels) <= 3:
            notes.append(", ".join(changed_labels[:-1]) + f" e {changed_labels[-1]} atualizados.")
        else:
            notes.append(f"{', '.join(changed_labels[:2])} e mais {len(changed_labels) - 2} campos atualizados.")
    return " ".join(notes) if notes else "Conteúdo semântico atualizado."


def compare_snapshots(old_snap, new_snap, *, references=None, page=None):
    """Compare two normalized semantic snapshots directly (consecutive or arbitrary)."""
    old_v = old_snap["version"]
    new_v = new_snap["version"]
    if old_v == new_v:
        return {
            "processId": new_snap["processId"],
            "processName": new_snap["processName"],
            "fromVersion": old_v,
            "toVersion": new_v,
            "sameVersion": True,
            "counts": {"added": 0, "changed": 0, "removed": 0, "total": 0},
            "categories": [],
            "items": [],
            "journeyImpacts": [],
            "hasJourneyTraceability": bool(references),
        }

    before_map = old_snap["records"]
    after_map = new_snap["records"]
    items = []
    changed_ids = {}
    broad = False

    def resolve_link(rel_path):
        if not rel_path:
            return ""
        return "../" + rel_path

    for key in sorted(before_map.keys() | after_map.keys()):
        a = before_map.get(key)
        b = after_map.get(key)
        if a and b and a["fields"] == b["fields"]:
            continue
        if not a:
            status = "added"
            rec = b
            fields = [
                {"label": k, "kind": "list" if isinstance(v, list) else "text", "after": v}
                for k, v in rec["fields"].items()
            ]
            renamed, moved, old_name, old_ctx = False, False, "", ""
            links = {"after": resolve_link(rec["url"])}
        elif not b:
            status = "removed"
            rec = a
            fields = [
                {"label": k, "kind": "list" if isinstance(v, list) else "text", "before": v}
                for k, v in rec["fields"].items()
            ]
            renamed, moved, old_name, old_ctx = False, False, "", ""
            links = {"before": resolve_link(rec["url"])}
        else:
            status = "changed"
            rec = b
            field_keys = list(dict.fromkeys([*a["fields"].keys(), *b["fields"].keys()]))
            fields = []
            for fk in field_keys:
                diff = _diff_field(fk, a["fields"].get(fk), b["fields"].get(fk))
                if diff:
                    fields.append(diff)
            if not fields:
                continue
            old_name = a["name"]
            renamed = old_name != b["name"]
            old_ctx = a.get("context", "")
            moved = (
                rec["categoryId"] == "atividades"
                and a["fields"].get("Macroatividade") != b["fields"].get("Macroatividade")
                and bool(a["fields"].get("Macroatividade"))
                and bool(b["fields"].get("Macroatividade"))
            )
            links = {"before": resolve_link(a["url"]), "after": resolve_link(b["url"])}

        summary = _build_item_summary(
            status, rec["category"], fields,
            renamed=renamed, old_name=old_name, new_name=rec["name"],
            moved=moved, old_ctx=old_ctx, new_ctx=rec.get("context", ""),
        )
        item = {
            "key": key,
            "status": status,
            "categoryId": rec["categoryId"],
            "category": rec["category"],
            "id": rec["id"],
            "name": rec["name"],
            "oldName": old_name if renamed else "",
            "renamed": renamed,
            "moved": moved,
            "context": rec.get("context", ""),
            "oldContext": old_ctx if moved else "",
            "summary": summary,
            "fields": fields,
            "links": links,
            "relatedIds": sorted(set((a or {}).get("relatedIds", ())) | set((b or {}).get("relatedIds", ()))),
        }
        items.append(item)
        for rid in item["relatedIds"]:
            changed_ids.setdefault(rid, []).append((rec["id"], rec["name"], rec["category"], status))
        if rec["categoryId"] in {"processo", "macroatividades", "fluxos", "diretrizes"}:
            broad = True

    # Sort deterministically by category order, status (added, changed, removed), context, name, id
    status_order = {"added": 0, "changed": 1, "removed": 2}
    items.sort(key=lambda x: (
        CATEGORY_RANK.get(x["categoryId"], 99),
        status_order[x["status"]],
        x["context"].casefold(),
        x["name"].casefold(),
        x["id"],
    ))

    counts = {
        "added": sum(1 for x in items if x["status"] == "added"),
        "changed": sum(1 for x in items if x["status"] == "changed"),
        "removed": sum(1 for x in items if x["status"] == "removed"),
        "total": len(items),
    }

    by_cat = defaultdict(list)
    for item in items:
        by_cat[item["categoryId"]].append(item)
    categories = [
        {
            "id": cid,
            "title": title,
            "counts": {
                "added": sum(1 for x in by_cat[cid] if x["status"] == "added"),
                "changed": sum(1 for x in by_cat[cid] if x["status"] == "changed"),
                "removed": sum(1 for x in by_cat[cid] if x["status"] == "removed"),
                "total": len(by_cat[cid]),
            },
            "items": by_cat[cid],
        }
        for cid, title in CATEGORY_ORDER
        if by_cat[cid]
    ]

    # Journey impact analysis (Section 12)
    journey_impacts = []
    if references:
        for data, scenario, route in references.values():
            if data["processVersion"] != old_v:
                continue
            used = set(data.get("actorRoles", {}).values()) | set(data.get("instances", {}).values())
            for row in [*data.get("scenes", ()), *data.get("scope", ())]:
                used.update(x for x in (
                    row.get("activityId"), row.get("roleId"),
                    *row.get("artifactIds", ()), *row.get("enablerIds", ()),
                ) if x)
            hits = sorted(set(changed_ids) & used)
            matched = []
            seen_match = set()
            for hid in hits:
                for eid, ename, ecat, estatus in changed_ids[hid]:
                    token = (hid, estatus)
                    if token in seen_match:
                        continue
                    seen_match.add(token)
                    matched.append({
                        "id": hid,
                        "name": ename,
                        "category": ecat,
                        "status": estatus,
                        "statusLabel": STATUS_META[estatus][0],
                    })
            if hits:
                review_state = "review_migration"
                note = f"Revisar {', '.join(hits)} ao migrar para v{new_v}."
            elif broad and counts["total"]:
                review_state = "general_review"
                note = f"Mudanças estruturais ou diretrizes gerais alteradas; revisar se desejar migrar para v{new_v}."
            else:
                review_state = "no_direct_impact"
                note = f"Sem referência direta alterada entre v{old_v} e v{new_v}."
            journey_url = href(page, route) if page is not None else str(route)
            journey_impacts.append({
                "id": scenario["id"],
                "title": scenario["title"],
                "processVersion": data["processVersion"],
                "url": journey_url,
                "state": review_state,
                "historicalNote": f"Permanece válida na versão original v{old_v}.",
                "note": note,
                "matchedIds": hits,
                "matched": matched,
            })

    return {
        "processId": new_snap["processId"],
        "processName": new_snap["processName"],
        "fromVersion": old_v,
        "toVersion": new_v,
        "sameVersion": False,
        "counts": counts,
        "categories": categories,
        "items": items,
        "journeyImpacts": journey_impacts,
        "hasJourneyTraceability": bool(references),
    }


def _status_icon(status):
    if status == "added":
        return (
            '<svg class="cl-icon" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true" '
            'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'
            '<path d="M10 4v12M4 10h12"/></svg>'
        )
    if status == "removed":
        return (
            '<svg class="cl-icon" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true" '
            'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'
            '<path d="M4 10h12"/></svg>'
        )
    return (
        '<svg class="cl-icon" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M13.5 3.5 16.5 6.5 7 16H4v-3l9.5-9.5Z"/></svg>'
    )


def _render_segments(segments):
    parts = []
    for op, text in segments:
        escaped = escape(text)
        if op == "del":
            parts.append(f'<del class="cl-diff-del">{escaped}</del>')
        elif op == "ins":
            parts.append(f'<ins class="cl-diff-ins">{escaped}</ins>')
        else:
            parts.append(escaped)
    return "".join(parts)


def _render_field_value(value, *, highlight_set=None, highlight_cls=""):
    if isinstance(value, list):
        if not value:
            return '<p class="cl-empty-val">Nenhum item</p>'
        lis = []
        for entry in value:
            cls = f' class="{highlight_cls}"' if highlight_set and entry in highlight_set else ""
            prefix = "+ " if cls and "ins" in highlight_cls else "− " if cls and "del" in highlight_cls else ""
            lis.append(f"<li{cls}>{prefix}{escape(str(entry))}</li>")
        return '<ul class="cl-val-list">' + "".join(lis) + "</ul>"
    return f'<p class="cl-val-text">{escape(str(value))}</p>' if value else '<p class="cl-empty-val">—</p>'


def _render_field_diff(field, status):
    label_html = f'<h5 class="cl-field-label">{escape(field["label"])}</h5>'
    if status == "added":
        return f'<div class="cl-field">{label_html}<div class="cl-single-pane">{_render_field_value(field["after"])}</div></div>'
    if status == "removed":
        return f'<div class="cl-field">{label_html}<div class="cl-single-pane">{_render_field_value(field["before"])}</div></div>'

    if field["kind"] == "list":
        removed_set = set(field.get("removed", ()))
        added_set = set(field.get("added", ()))
        before_html = _render_field_value(field["before"], highlight_set=removed_set, highlight_cls="cl-list-del")
        after_html = _render_field_value(field["after"], highlight_set=added_set, highlight_cls="cl-list-ins")
        note = '<p class="cl-reorder-note">Ordem dos itens alterada.</p>' if field.get("reordered") else ""
    else:
        before_html = (
            f'<p class="cl-val-text">{_render_segments(field["beforeSegments"])}</p>'
            if field.get("before") else '<p class="cl-empty-val">Não definido</p>'
        )
        after_html = (
            f'<p class="cl-val-text">{_render_segments(field["afterSegments"])}</p>'
            if field.get("after") else '<p class="cl-empty-val">Removido</p>'
        )
        note = ""
    return (
        f'<div class="cl-field">{label_html}{note}'
        '<div class="cl-compare-grid">'
        f'<div class="cl-pane cl-pane--before"><span class="cl-pane-title">Antes</span>{before_html}</div>'
        f'<div class="cl-pane cl-pane--after"><span class="cl-pane-title">Depois</span>{after_html}</div>'
        "</div></div>"
    )


def _render_item(item, old_v, new_v):
    status = item["status"]
    status_label = STATUS_META[status][0]
    tags = []
    if item["renamed"]:
        tags.append('<span class="cl-tag">Renomeado</span>')
    if item["moved"]:
        tags.append('<span class="cl-tag">Movido</span>')
    context_html = f'<span class="cl-item-context">{escape(item["context"])}</span>' if item["context"] else ""

    nav_links = []
    if status == "added" and item["links"].get("after"):
        nav_links.append(f'<a data-release-switch href="{escape(item["links"]["after"], quote=True)}">Abrir elemento</a>')
    elif status == "removed" and item["links"].get("before"):
        nav_links.append(f'<a data-release-switch href="{escape(item["links"]["before"], quote=True)}">Abrir na v{escape(old_v)}</a>')
    elif status == "changed":
        if item["links"].get("after"):
            nav_links.append(f'<a data-release-switch href="{escape(item["links"]["after"], quote=True)}">Abrir na v{escape(new_v)}</a>')
        if item["links"].get("before"):
            nav_links.append(f'<a data-release-switch href="{escape(item["links"]["before"], quote=True)}">Abrir na v{escape(old_v)}</a>')

    fields_html = "".join(_render_field_diff(f, status) for f in item["fields"])
    detail_label = "Comparar antes e depois" if status == "changed" else "Ver detalhes"
    search_blob = " ".join(filter(None, [
        item["name"], item["oldName"], item["id"], item["category"], item["context"], item["summary"],
    ]))
    return (
        f'<article class="cl-item cl-item--{status}" data-cl-item data-status="{status}" '
        f'data-category="{escape(item["categoryId"], quote=True)}" data-search="{escape(search_blob, quote=True)}">'
        '<div class="cl-item-head">'
        f'<span class="cl-status cl-status--{status}">{_status_icon(status)}<span>{status_label}</span></span>'
        f'<h4 class="cl-item-title">{escape(item["name"])}</h4>'
        f'{"".join(tags)}'
        f'<span class="cl-item-id">{escape(item["id"])}</span>'
        "</div>"
        f'{context_html}'
        f'<p class="cl-item-summary">{escape(item["summary"])}</p>'
        '<div class="cl-item-footer">'
        f'<details class="cl-item-diff"><summary>{detail_label}</summary><div class="cl-diff-body">{fields_html}</div></details>'
        f'<div class="cl-item-links">{"".join(nav_links)}</div>'
        "</div>"
        "</article>"
    )


def render_journey_impacts(model):
    impacts = model["journeyImpacts"]
    if not impacts:
        return ""
    rows = []
    for entry in impacts:
        matched_html = ""
        if entry["matched"]:
            chips = "".join(
                f'<li><span class="cl-status cl-status--{m["status"]}">{escape(m["statusLabel"])}</span> '
                f'{escape(m["name"])} <span class="cl-item-id">{escape(m["id"])}</span></li>'
                for m in entry["matched"]
            )
            matched_html = f'<ul class="cl-impact-elements">{chips}</ul>'
        rows.append(
            f'<li class="cl-impact-card cl-impact-card--{entry["state"]}">'
            '<div class="cl-impact-head">'
            f'<a href="{escape(entry["url"], quote=True)}">{escape(entry["title"])}</a>'
            f'<span class="cl-impact-version">Vinculada à v{escape(entry["processVersion"])}</span>'
            "</div>"
            f'<p class="cl-impact-valid">{escape(entry["historicalNote"])}</p>'
            f'<p class="cl-impact-note">{escape(entry["note"])}</p>'
            f"{matched_html}"
            "</li>"
        )
    return (
        '<section class="cl-impacts" aria-label="Jornadas potencialmente afetadas">'
        "<h3>Jornadas potencialmente afetadas</h3>"
        '<p class="cl-impacts-intro">Alterações no processo não invalidam jornadas históricas; os apontamentos abaixo apoiam uma eventual revisão de migração.</p>'
        f'<ul class="cl-impact-list">{"".join(rows)}</ul>'
        "</section>"
    )


def render_comparison_html(model):
    """Render a semantic comparison model as accessible, filterable HTML."""
    old_v = model["fromVersion"]
    new_v = model["toVersion"]
    counts = model["counts"]

    if model.get("sameVersion"):
        return '<p class="cl-empty-state">As versões selecionadas são iguais. Nenhuma alteração a exibir.</p>'
    if counts["total"] == 0:
        return (
            f'<div class="cl-panel-body" data-cl-scope>'
            f'<p class="cl-empty-state">Nenhuma alteração semântica identificada entre v{escape(old_v)} e v{escape(new_v)}.</p>'
            f'{render_journey_impacts(model)}'
            "</div>"
        )

    cat_options = "".join(
        f'<option value="{escape(cat["id"], quote=True)}">{escape(cat["title"])} ({cat["counts"]["total"]})</option>'
        for cat in model["categories"]
    )
    controls = (
        '<div class="cl-controls" data-cl-controls>'
        '<div class="cl-filter-group" role="group" aria-label="Filtrar por tipo de alteração">'
        f'<button type="button" class="cl-filter-btn" data-cl-status="all" aria-pressed="true">Todas ({counts["total"]})</button>'
        f'<button type="button" class="cl-filter-btn cl-filter-btn--added" data-cl-status="added" aria-pressed="false">Adicionados ({counts["added"]})</button>'
        f'<button type="button" class="cl-filter-btn cl-filter-btn--changed" data-cl-status="changed" aria-pressed="false">Alterados ({counts["changed"]})</button>'
        f'<button type="button" class="cl-filter-btn cl-filter-btn--removed" data-cl-status="removed" aria-pressed="false">Removidos ({counts["removed"]})</button>'
        "</div>"
        '<div class="cl-filter-fields">'
        f'<label class="cl-select-wrap"><span>Categoria</span><select data-cl-category><option value="">Todas as categorias</option>{cat_options}</select></label>'
        '<label class="cl-search-wrap"><span>Buscar</span><input type="search" data-cl-query placeholder="Nome ou identificador"></label>'
        "</div>"
        f'<p class="cl-filter-status" role="status" data-cl-status-text>Exibindo {counts["total"]} de {counts["total"]} alterações</p>'
        "</div>"
    )

    sections = []
    for cat in model["categories"]:
        rendered_items = "".join(_render_item(item, old_v, new_v) for item in cat["items"])
        sections.append(
            f'<section class="cl-category" data-cl-category-section="{escape(cat["id"], quote=True)}">'
            f'<h3 class="cl-category-title">{escape(cat["title"])} '
            f'<span class="cl-category-count" data-cl-cat-count>({cat["counts"]["total"]})</span></h3>'
            f'<div class="cl-category-items">{rendered_items}</div>'
            "</section>"
        )

    empty_filtered = (
        '<div class="cl-empty-state" data-cl-empty hidden>'
        "<p>Nenhuma alteração corresponde aos filtros selecionados.</p>"
        '<button type="button" class="theme-button" data-cl-reset>Limpar filtros</button>'
        "</div>"
    )

    tech_payload = json.dumps(
        {
            "processId": model["processId"],
            "fromVersion": old_v,
            "toVersion": new_v,
            "counts": counts,
            "items": [
                {
                    "status": i["status"],
                    "category": i["category"],
                    "id": i["id"],
                    "name": i["name"],
                    "context": i["context"],
                    "renamed": i["renamed"],
                    "moved": i["moved"],
                    "fields": [
                        {k: v for k, v in f.items() if k not in {"beforeSegments", "afterSegments"}}
                        for f in i["fields"]
                    ],
                }
                for i in model["items"]
            ],
        },
        ensure_ascii=False,
        indent=2,
    )
    technical = (
        '<details class="cl-technical">'
        "<summary>Ver dados técnicos</summary>"
        '<div class="cl-technical-bar">'
        '<button type="button" class="theme-button" data-cl-copy-json>Copiar JSON</button>'
        '<span class="cl-copy-feedback" role="status" aria-live="polite"></span>'
        "</div>"
        f'<pre class="cl-json"><code>{escape(tech_payload)}</code></pre>'
        "</details>"
    )

    return (
        '<div class="cl-panel-body" data-cl-scope>'
        f"{render_journey_impacts(model)}"
        f"{controls}"
        f'{"".join(sections)}'
        f"{empty_filtered}"
        f"{technical}"
        "</div>"
    )


def comparison_model(registry, old, new, page=None):
    """Compute a semantic comparison model between two versions in a Registry."""
    snaps = getattr(registry, "_snapshots", None)
    if snaps is None:
        snaps = {}
        registry._snapshots = snaps
    for v in (old, new):
        if v not in snaps:
            snaps[v] = build_snapshot(registry.readers[v])
    return compare_snapshots(snaps[old], snaps[new], references=registry.references, page=page)


def comparison(registry, old, new, page):
    """Return rendered HTML for the semantic comparison between two versions."""
    return render_comparison_html(comparison_model(registry, old, new, page))


def snapshot_script(snapshot):
    """Serialize a version snapshot as a lazy-loadable JS file (works on https:// and file://)."""
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"))
    # Escape </script> defensively in case markdown content ever contains it.
    payload = payload.replace("</", "<\\/")
    return f"window.__livingStudioSnapshot&&window.__livingStudioSnapshot({payload});\n"

