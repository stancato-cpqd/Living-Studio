"""Responsibility labels and details derived from individual operations."""

from html import escape
import json


LABELS = {
    "executa": "Executa",
    "contribui": "Colabora",
    "utiliza_ou_contribui": "Usa ou colabora",
    "revisa_avalia": "Revisa",
    "recomenda": "Recomenda",
    "subsidia_controles": "Subsidia controles",
    "decide_se_autorizado_ou_obtem_decisao_competente": "Decide se autorizado",
    "decide_escopo_se_autorizado": "Decide escopo se autorizado",
    "conduz_atualizacao_funcional": "Conduz atualização funcional",
    "manifesta_aceite_se_autorizado": "Manifesta aceite se autorizado",
    "consulta_e_confere_suficiencia": "Confere suficiência",
    "executa_distribuicao_autorizada": "Distribui se autorizado",
    "registra_e_confere": "Registra e confere",
    "consome_interface_externa": "Interface externa",
}


def badges(groups, subject):
    markup = []
    for kind, details in groups.items():
        name = LABELS.get(kind, kind.replace("_", " ").capitalize())
        payload = escape(json.dumps(details, ensure_ascii=False), quote=True)
        aria = escape(f"{name} · {subject}", quote=True)
        markup.append(f'<button type="button" class="role-responsibility-badge" '
                      f'data-responsibility="{payload}" aria-label="{aria}">{escape(name)}</button>')
    return f'<span class="role-responsibility-badges">{"".join(markup)}</span>' if markup else ""
