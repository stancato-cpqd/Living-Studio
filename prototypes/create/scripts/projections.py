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

def flow_profile(reader, model, old=None):
    sec=model["sections"]; rows=lambda key:sec.get(key,[])
    if not rows("flowEntities") and not old: return None
    version=reader.process["versao_proposta"]; pid=reader.process["id"]
    def clean(d):return {k:v for k,v in d.items() if v not in ("",[],None) or k in ("sourcePages","fields")}
    old=old or {}
    catalog=copy.deepcopy(old)
    # A revision gets its own FLSA catalog ID, even if the content was unchanged.
    cid="flow-"+hashlib.sha256((pid+"/"+version).encode()).hexdigest()[:20]
    catalog.update({"schemaVersion":1,"catalogId":cid,"title":old.get("title","Gestão do fluxo"),"description":old.get("description","Entidades e relações declaradas no editor."),"referenceStatus":old.get("referenceStatus","Proposta de autoria"),"formalTitle":old.get("formalTitle","Definição formal"),"source":old.get("source",{"title":"Modelo de autoria da minuta","sha256":hashlib.sha256(json.dumps(model["process"],sort_keys=True,ensure_ascii=False).encode()).hexdigest(),"pages":"Autoria digital"}),"formalSections":old.get("formalSections",list(reader.sections)),"guides":old.get("guides",[]),"reconciliation":old.get("reconciliation",["Proposta gerada a partir da autoria digital."])})
    catalog["groups"]=[{"id":r["id"],"title":r["name"],"itemLabel":r["fields"].get("itemLabel") or r["name"]} for r in rows("flowGroups")]
    catalog["entities"]=[]
    oldentities={r["id"]:r for r in old.get("entities",[])}
    # Only canonical supported fields are projected, but reject unknown nonempty values.
    props=reader.flow_management # None, schema is validated below
    allowed={"kind","description","sourcePages","sourceNote","fields","profileId","levelId","itemIds","relatedItemIds","columnIds","states","transitions","statusMappings","itemType","legacyIds","markers","aliases","workflowId","parentId","expectedName"}
    for r in rows("flowEntities"):
        d=r["fields"]; prior=oldentities.get(r["id"],{})
        if prior and all(prior.get(k)==v for k,v in d.items()): entity=copy.deepcopy(prior)
        else:
            entity={**prior,"id":r["id"],"title":r["name"],**clean(d)}
            entity.setdefault("sourcePages",[])
            if not entity["sourcePages"]:entity.setdefault("sourceNote","Cadastro novo na minuta digital")
            # New template has empty fields for every kind. Omit noncanonical empty values.
            entity.pop("aliases",None) if not entity.get("aliases") else None
        catalog["entities"].append(entity)
    catalog["relations"]=[clean(r["fields"]) for r in rows("flowRelations")]
    catalog["references"]=[clean(r["fields"]) for r in rows("flowReferences")]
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
