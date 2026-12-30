"""Candidate projections shared by new and revised processes."""
import copy
import hashlib
import json
from pathlib import Path
from tools.process_studio.bpmn import Diagram
from tools.process_studio.flow_management import FlowManagement
from tools.process_studio.relevance import validate_relevance
from tools.process_studio.preview import ordered_activity_artifacts, ordered_macro_artifacts

def detailed_graph(process):
    kinds={"start":"startEvent","end":"endEvent","decision":"exclusiveGateway","parallel-split":"parallelGateway","parallel-join":"parallelGateway"}
    nodes=[]; lookup={}
    for i,m in enumerate(process["macros"]):
        for j,a in enumerate(m["activities"]):
            nodes.append({"id":a["id"],"kind":"task","label":a["name"],"column":i,"row":j+1,"macro":m["id"]})
            lookup[a["id"]]=m["id"]
    for i,c in enumerate(process["controls"]):
        node={"id":c["id"],"kind":kinds[c["kind"]],"label":c["name"],"column":len(process["macros"]),"row":i}
        if c["kind"].startswith("parallel"): node["direction"]="Diverging" if c["kind"]=="parallel-split" else "Converging"
        nodes.append(node)
    ids={n["id"] for n in nodes}
    if len(ids)!=len(nodes): raise ValueError("IDs repetidos no grafo detalhado")
    flows=[]
    edges=set()
    for t in process["transitions"]:
        pair=(t["source"],t["target"])
        if not set(pair)<=ids or pair in edges or pair[0]==pair[1]: raise ValueError("Transição detalhada inválida")
        if t["kind"] not in ("direct","conditional","otherwise") or (t["kind"]=="conditional" and not t["condition"].strip()): raise ValueError("Condicional sem condição")
        edges.add(pair)
        flows.append({"id":t["id"],"source":t["source"],"target":t["target"],"condition":t["condition"] or ("Senão" if t["kind"]=="otherwise" else ""),"kind":t["kind"]})
    layout={p["id"]:p for p in process["layout"]}
    # Preserve canvas coordinates explicitly; Diagram uses safe integer grid positions.
    return {"schemaVersion":1,"nodes":nodes,"flows":flows,"layout":list(layout.values()),"controls":process["controls"],"notes":"Fluxo detalhado declarado no editor. Não executável."}

def diagram_for(catalog, graph):
    macros={m["id"]:m for m in catalog["macroatividades"]}
    c=copy.deepcopy(catalog)
    c.setdefault("grafo_execucao",{})["bpmn"]=graph
    return Diagram(c,macros)

def relevance_profile(reader, model, old=None):
    detail={r["id"]:r["fields"] for r in model["sections"].get("relevance",[])}
    contexts={}
    for mid,m in reader.macros.items():
        extra=[r for r in reader.catalog.get("contextos_adicionais",[]) if mid in r.get("macro_ids",[])]
        expected={mid:{"roles":reader.macro_roles(mid),"artifacts":[k for k,_ in ordered_macro_artifacts(m,reader.artifacts,extra,reader.operations)]}}
        for a in m["subatividades"]:
            aid=a["id"]
            expected[aid]={"roles":[k for k in reader.roles if aid in reader.role_operations[k]],"artifacts":[r["artefato_id"] for r in ordered_activity_artifacts(a,reader.artifacts,reader.operations)]}
        for key, groups in expected.items():
            contexts[key]={}
            for kind, ids in groups.items():
                f=detail.get(key,{})
                prefix="Role" if kind=="roles" else "Artifact"
                primary=f.get("primary"+prefix+"Ids",[])
                secondary=f.get("secondary"+prefix+"Ids",[])
                if not primary and not secondary: primary=list(ids)
                elif set(primary+secondary)!=set(ids):
                    # Existing classifications can become stale after association edits. Never silently discard explicit choices.
                    if old and old.get("contexts",{}).get(key,{}).get(kind)=={"primary":primary,"secondary":secondary}:
                        primary=[x for x in primary if x in ids]+[x for x in ids if x not in primary+secondary]
                        secondary=[x for x in secondary if x in ids]
                        if not primary and secondary: primary=[secondary.pop(0)]
                    else: raise ValueError(f"{key}/{kind}: ajuste a relevância aos vínculos atuais")
                contexts[key][kind]={"primary":primary,"secondary":secondary}
    p={"schemaVersion":old.get("schemaVersion",2) if old else 2,"processId":reader.process["id"],"processVersion":reader.process["versao_proposta"],"contexts":contexts}
    reader.relevance=validate_relevance(reader,p)
    return p

FLOW_KINDS = {"profile":"Perfil","level":"Nível","board":"Quadro","column":"Coluna","item":"Item","workflow":"Workflow","policy":"Política","class":"Classe","cadence":"Cadência","metric":"Indicador","technique":"Técnica"}

def macro_bpmn(model, catalog):
    """Reconcile only explicit macro edits; never infer them from task adjacency."""
    import math
    import re
    rows=model["sections"].get("macroBpmn",[])
    authored=any(r["section"]=="macroBpmn" for r in model["draft"].get("extended",{}).get("records",[]))
    if not authored: return None
    if len(rows)!=1: raise ValueError("BPMN macro: registro único obrigatório")
    fields=rows[0]["fields"]
    nodes=[];ids=set();macros={m["id"] for m in catalog["macroatividades"]}
    for r in fields.get("nodes",[]):
        node={k:v for k,v in r.items() if k in ("id","kind","macro","label","column","row","direction") and v not in ("",None)}
        key=node.get("id");kind=node.get("kind","task")
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*",key) or key in ids or kind not in ("task","startEvent","endEvent","exclusiveGateway","parallelGateway"):
            raise ValueError("BPMN macro: ID ou tipo de nó inválido")
        if any(type(node.get(k)) not in (int,float) or not math.isfinite(node[k]) or not 0<=node[k]<=100 for k in ("column","row")):
            raise ValueError("BPMN macro: coordenadas inválidas")
        if "macro" in node and (node["macro"] not in macros or kind!="task"):
            raise ValueError("BPMN macro: macroatividade inexistente ou tipo incompatível")
        if kind=="parallelGateway":
            if node.get("direction","Unspecified") not in ("Diverging","Converging","Unspecified"):raise ValueError("BPMN macro: direção de gateway inválida")
        else:node.pop("direction",None)
        if not node.get("kind") or kind=="task" and "macro" in node:node.pop("kind",None)
        ids.add(key);nodes.append(node)
    if not nodes:raise ValueError("BPMN macro: declare ao menos um nó")
    byid={n["id"]:n for n in nodes};pairs=set();flows=[]
    for r in fields.get("flows",[]):
        pair=(r.get("source"),r.get("target"))
        if not set(pair)<=ids or pair[0]==pair[1] or pair in pairs or byid[pair[0]].get("kind")=="endEvent" or byid[pair[1]].get("kind")=="startEvent":
            raise ValueError("BPMN macro: conexão inválida ou duplicada")
        if not isinstance(r.get("condition",""),str):raise ValueError("BPMN macro: condição inválida")
        pairs.add(pair);flows.append({"source":pair[0],"target":pair[1],**({"condition":r["condition"]} if r.get("condition") else {})})
    graph={"nodes":nodes,"flows":flows,"notes":fields.get("notes","")}
    return graph

def flow_policy_sections(source, model):
    """Turn new formal flow policies into real, indexed document sections."""
    st=source["estrutura"];sections={s["id"]:s for s in st["secoes"]}
    for r in model["sections"].get("flowPolicies",[]):
        f=r["fields"];kind=f.get("targetKind","guide" if r["id"].startswith("flow-guide-") else "section")
        sid="SEC-FLOW-"+hashlib.sha256(r["id"].encode()).hexdigest()[:20];bid=sid+"-CONTENT"
        if kind!="section" or f.get("reference") not in (None,"",sid):continue
        if sid in sections and not any(x["section"]=="flowPolicies" and x["id"]==r["id"] for x in model["draft"].get("extended",{}).get("records",[])):continue
        text=f.get("content") or f.get("description") or r["name"]
        sec=sections.get(sid)
        if sec is None:
            sec={"id":sid,"titulo":r["name"],"titulo_original":r["name"],"grupo":"Gestão do fluxo","bloco_ids":[bid]}
            st["secoes"].append(sec)
            nav=next((n for n in st["navegacao"] if n["titulo"]=="Gestão do fluxo"),None)
            if nav is None:
                nav={"id":"NAV-CREATE-FLOW","titulo":"Gestão do fluxo","secao_ids":[]};st["navegacao"].append(nav)
            nav["secao_ids"].append(sid)
        sec["titulo"]=r["name"]
        st["blocos"][bid]={"id":bid,"secao_id":sid,"tipo":"paragrafo","estilo":"Normal","texto":text,"trechos":[{"texto":text}]}

def flow_profile(reader, model, old=None):
    sec=model["sections"]; rows=lambda key:sec.get(key,[])
    if not rows("flowEntities") and not old:return None
    version=reader.process["versao_proposta"];pid=reader.process["id"]
    old=old or {};catalog=copy.deepcopy(old)
    cid="flow-"+hashlib.sha256((pid+"/"+version).encode()).hexdigest()[:20]
    catalog.update({"schemaVersion":1,"catalogId":cid,"title":old.get("title","Gestão do fluxo"),"description":old.get("description","Entidades e relações declaradas no editor."),"referenceStatus":old.get("referenceStatus","Proposta de autoria"),"formalTitle":old.get("formalTitle","Definição formal"),"source":old.get("source",{"title":"Modelo de autoria da minuta","sha256":hashlib.sha256(json.dumps(model["process"],sort_keys=True,ensure_ascii=False).encode()).hexdigest(),"pages":"Autoria digital"}),"reconciliation":old.get("reconciliation",["Proposta gerada a partir da autoria digital."])})
    # Native formal sections and guides, including new document sections.
    formal=[];guide_ids=[]
    for r in rows("flowPolicies"):
        f=r["fields"];kind=f.get("targetKind","guide" if r["id"].startswith("flow-guide-") else "section")
        if kind not in ("section","guide"):raise ValueError("Política do fluxo: tipo de referência inválido")
        ref=f.get("reference") or ("SEC-FLOW-"+hashlib.sha256(r["id"].encode()).hexdigest()[:20] if kind=="section" else "")
        target=formal if kind=="section" else guide_ids
        if not ref or ref in target:raise ValueError("Política do fluxo: referência ausente ou duplicada")
        target.append(ref)
    catalog["formalSections"]=formal or (old.get("formalSections") if old else list(reader.sections))
    catalog["guides"]=guide_ids
    catalog["groups"]=[{"id":r["id"],"title":r["name"],"itemLabel":r["fields"].get("itemLabel") or r["name"]} for r in rows("flowGroups")]
    groups={g["id"] for g in catalog["groups"]}
    oldentities={r["id"]:r for r in old.get("entities",[])}
    catalog["entities"]=[]
    common={"description","sourcePages","sourceNote","fields","aliases","legacyIds"}
    perkind={"item":{"itemType"},"board":{"profileId","levelId","itemIds","relatedItemIds","columnIds"},"workflow":{"itemIds","states","transitions"},"column":{"statusMappings","markers"}}
    required={"board":{"profileId","levelId","itemIds","columnIds"},"workflow":{"itemIds","states","transitions"},"column":{"statusMappings","markers"}}
    for r in rows("flowEntities"):
        d=r["fields"];prior=oldentities.get(r["id"]);kind=d.get("kind")
        if kind not in FLOW_KINDS:raise ValueError("Tipo FLSA inválido: "+str(kind))
        if prior and kind!=prior["kind"]:raise ValueError("Tipo da entidade oficial é protegido: "+r["id"])
        if prior and prior["title"]==r["name"] and all(prior.get(k)==v for k,v in d.items()):entity=copy.deepcopy(prior)
        else:
            entity={"id":r["id"],"kind":kind,"title":r["name"]}
            permitted=common|perkind.get(kind,set())
            for k,v in d.items():
                if k in permitted and (v not in ("",[],None) or k in required.get(kind,set())|{"sourcePages","fields"}):entity[k]=v
                elif k not in permitted|{"kind"} and v not in ("",[],None):
                    raise ValueError(f"{r['name']}: campo {k} não pertence ao tipo {kind}")
            entity.setdefault("sourcePages",[])
            if not entity["sourcePages"]:entity.setdefault("sourceNote","Cadastro novo na minuta digital")
        if kind not in groups:
            catalog["groups"].append({"id":kind,"title":FLOW_KINDS[kind],"itemLabel":FLOW_KINDS[kind]});groups.add(kind)
        catalog["entities"].append(entity)
    catalog["relations"]=[{"sourceId":r["fields"].get("sourceId"),"targetId":r["fields"].get("targetId"),"label":r["fields"].get("label") or r["name"]} for r in rows("flowRelations")]
    catalog["references"]=[{k:v for k,v in r["fields"].items() if k in ("entityId","targetKind","targetId","representation","parentId") and v not in ("",[],None)} for r in rows("flowReferences")]
    catalog["contexts"]=[{"activityId":a["targetId"],"entityId":l["recordId"],"description":l["description"]} for a in model["associations"] for l in a["additional"] if l["section"]=="flowEntities"]
    binding={"schemaVersion":1,"processId":pid,"processVersion":version,"catalogId":cid}
    flow=FlowManagement(reader,binding,catalog)
    reader.flow_management=flow
    reader.navigation+=((flow.data["title"],flow.index),)
    return binding,catalog

def validate_ci(model, source, profile):
    activities={a["id"] for m in source["catalogo"]["macroatividades"] for a in m["subatividades"]}
    roles={r["id"] for r in source["catalogo"]["papeis"]}
    for row in model["sections"]["activityDetails"]:
        if row["id"] not in activities: continue
        for field in ("consulted","informed"):
            values=row["fields"].get(field,[])
            if len(values)!=len(set(values)) or not set(values)<=roles: raise ValueError("RACI "+field+": papel inválido")
            if values: profile.setdefault(field,{})[row["id"]]=values
            else: profile.get(field,{}).pop(row["id"],None)
    return profile
