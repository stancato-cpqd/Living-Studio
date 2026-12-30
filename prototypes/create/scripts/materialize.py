"""Compile a new Create draft into a non-published Process-as-Code candidate."""
import base64
import copy
import hashlib
import io
import json
import re
import tempfile
import zipfile
from pathlib import Path
from revision import reconcile, reconcile_governance, NATIVE_GOVERNANCE, deletion_reference_check
from projections import detailed_graph,diagram_for,relevance_profile,flow_profile,validate_ci,macro_bpmn,flow_policy_sections
from tools.process_studio.reader import ProcessReader
from tools.process_studio.preview import write_preview
from tools.process_studio.adapter import read_process
from tools.process_studio.operation_flows import apply_operation_flows

def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"

def ident(value):
    return hashlib.sha256(value.encode()).hexdigest()[:20]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def compile_model(model, version, snapshot=None):
    require(model.get("format") == "living-studio.authoring-model/1", "Modelo de autoria desconhecido.")
    require(re.fullmatch(r"\d{2}\.\d{1,2}\.\d+", version) and 1 <= int(version.split(".")[1]) <= 12, "Informe uma versão AA.M.N válida.")
    if model.get("base"):
        files,source,oldflow=reconcile(model,version,snapshot)
        return finish(model,version,files,source,oldflow,["Fonte integral reconciliada por hash; os originais não foram modificados."])
    process = model["process"]
    pid = model["processId"]
    macros = process["macros"]
    require(macros and all(m["activities"] for m in macros), "Crie ao menos uma atividade em cada macroatividade.")
    sections = model["sections"]
    cats = model["catalogs"]
    associations = {r["targetId"]: r["catalogs"] for r in model["associations"]}
    def rows(key): return sections.get(key, [])
    def fields(key, id): return next((r["fields"] for r in rows(key) if r["id"] == id), {})
    def links(id, kind): return associations[id][kind]
    def named(key): return [{"id":r["id"],"nome":r["name"],**r["fields"]} for r in rows(key)]
    warnings = []
    checks = []
    files = {}
    prefix = f"process-content/{version}/"
    def put(path, data): files[path] = dump(data)
    def add(name, data): put(prefix+name+".json", data)
    def ext(name,data): put(f"process-content/{name}/{version}.json",data)
    versioned = {"processId":pid,"processVersion":version}
    legacy = {"processo_id":pid,"versao":version}
    structure = {"abertura":{"id":"PRE-01","titulo":"Abertura","bloco_ids":[]},"secoes":[],"navegacao":[],"blocos":{}}
    def block(section, key, value, **extra):
        bid = section["id"]+"-"+ident(key)
        require(bid not in structure["blocos"], "Bloco duplicado.")
        structure["blocos"][bid] = {"id":bid,"secao_id":section["id"],"tipo":"paragrafo","texto":value,"estilo":"Normal","trechos":[{"texto":value}],**extra}
        section["bloco_ids"].append(bid)
        return bid
    def section(key,title):
        obj={"id":"SEC-"+ident(key),"titulo":title,"titulo_original":title,"bloco_ids":[],"grupo":"Processo"}
        structure["secoes"].append(obj)
        return obj
    block(structure["abertura"],"title",process["name"],estilo="Title")
    block(structure["abertura"],"description",process["description"])
    roles = [{"id":r["id"],"nome":r["name"],"descricao":r["description"],"responsabilidades":r["details"].get("responsibilities",[])} for r in cats["roles"]]
    artifacts = {}
    types = {}
    for r in cats["artifacts"]:
        d=r["details"]; aid=r["id"]
        artifact={"id":aid,"nome":r["name"],"finalidade":d.get("finalidade",r["description"]),"descricao":r["description"],"conteudo_minimo":d.get("conteudo_minimo",[]),"criterios_suficiencia":d.get("criterios_suficiencia",[]),"template_ids":d.get("templateIds",[]),"referencia_ids_externas":d.get("referenceIds",[]),"relacionamentos":[{"artefato_id":x} for x in d.get("relatedArtifactIds",[])],"representacoes":d.get("representacoes",[]),"observacoes":d.get("observacoes",""),"papeis":[],"interacoes":[]}
        for key in ("tipo","escopo","aplicabilidade","referencias_processo"):
            if d.get(key): artifact[key]=d[key]
        if d.get("categoryId"): artifact["categoria_id"]=d["categoryId"]
        types[aid]=d.get("classification") or "outro"
        artifacts[aid]=artifact
    operations={"C":"Criar","A":"Atualizar","U":"Utilizar","V":"Validar","P":"Publicar"}
    catalog={"titulo":"Catálogo — "+process["name"],"versao":version,"estado":"minuta","papeis":roles,"artefatos":list(artifacts.values()),"categorias":named("artifactCategories"),"operacoes":[{"id":k,"nome":v} for k,v in operations.items()],"macroatividades":[],"contextos_adicionais":named("contexts"),"templates":{"lista":named("templates")},"referencias_externas_reutilizaveis":{"lista":named("references")},"principios":[r["fields"].get("description") or r["name"] for r in rows("principles")],"interacoes_transversais":[r["fields"] for r in rows("transversal")],"responsabilidades_contextuais_macro":{}}
    semantic={"macroatividades":[],"glossario":[],"diretrizes":[],"riscos":[],"oportunidades":[],"dimensoes_indicadores":[],"playbooks_referencia":[],"criterios_prontidao_conclusao":[],"flight_levels":[]}
    acc = {}; notes = {}; contextual = {}; activity_ids=set(); owners={}; operation_classes={}
    for m in macros:
        mid=m["id"]; md=fields("activityDetails",mid); sec=section(mid,m["name"])
        objective=block(sec,"objective",m["description"])
        macro={"id":mid,"nome":m["name"],"natureza":md.get("natureza") or "fluxo_principal","escopo_execucao":md.get("escopo_execucao") or "item","papeis_contextuais":[r["entityId"] for r in links(mid,"roles")],"guias":[r["entityId"] for r in links(mid,"guides")],"subatividades":[]}
        if not md.get("natureza") or not md.get("escopo_execucao"): warnings.append(f"{m['name']}: natureza/escopo não preenchidos; utilizados fluxo_principal/item.")
        catalog["macroatividades"].append(macro)
        catalog["responsabilidades_contextuais_macro"][mid]={r["entityId"]:r["description"] for r in links(mid,"roles") if r["description"]}
        sem={"macroatividade_id":mid,"secao_id":sec["id"],"objetivo_bloco_ids":[objective],"responsabilidades_contextuais_bloco_ids":[],"subatividades":[]}
        semantic["macroatividades"].append(sem)
        for a in m["activities"]:
            aid=a["id"]; owners[aid]=mid; activity_ids.add(aid); ad=fields("activityDetails",aid)
            heading=block(sec,aid+"heading",a["name"],estilo="Heading2")
            content=[block(sec,aid+"goal",a["description"])]
            ref=block(sec,aid+"flow","",tipo="referencia_estruturada",modo="fluxo_subatividade",referencia_catalogo={"atividade_id":aid})
            content.append(ref)
            for i,orientation in enumerate(ad.get("orientacoes",[])): content.append(block(sec,aid+"orientation"+str(i),str(orientation)))
            sem["subatividades"].append({"atividade_id":aid,"heading_bloco_id":heading,"conteudo_bloco_ids":content,"catalogo_macroatividade_id":mid})
            entry={"id":aid,"nome":a["name"],"resultado_esperado":a["description"],"guias":[r["entityId"] for r in links(aid,"guides")],"fluxo_artefatos":[]}
            for k in ("aplicabilidade_execucao","nota_aplicabilidade","referencias_externas_contextuais"):
                if ad.get(k): entry[k]=ad[k]
            macro["subatividades"].append(entry)
            if ad.get("accountable"): acc[aid]=ad["accountable"]
            if ad.get("raci_note"): notes[aid]=ad["raci_note"]
            contextual[aid]={r["entityId"]:r["description"] for r in links(aid,"roles") if r["description"]}
            if contextual[aid]: entry["responsabilidades_contextuais"]=contextual[aid]
            for l in links(aid,"artifacts"):
                detail=copy.deepcopy(l["detail"]); art=artifacts[l["entityId"]]
                if l["description"]: detail["descricao_associacao"]=l["description"]
                entry["fluxo_artefatos"].append(detail)
                inverse={k:v for k,v in detail.items() if k!="artefato_id"}
                art["interacoes"].append({"atividade_id":aid,**inverse})
                for o in detail["ocorrencias"]:
                    for role in o["papel_ids"]:
                        if role not in {r["papel_id"] for r in art["papeis"]}: art["papeis"].append({"papel_id":role,"contribuicao":"Participação definida nas operações associadas."})
    # Macro graph is a projection only; preserve every explicit canvas node/edge separately.
    for c in process["controls"]:
        if c.get("macroId"): owners[c["id"]]=c["macroId"]
    relations=[]; pairs=[]
    for t in process["transitions"]:
        src=owners.get(t["source"]); dst=owners.get(t["target"])
        if src and dst and src!=dst:
            support={m["id"] for m in catalog["macroatividades"] if m["natureza"]=="habilitacao"}
            kind="habilitacao" if src in support else "acionamento" if dst in support else "sequencia"
            relations.append({"id":t["id"],"origem":src,"destino":dst,"tipo":kind,"condicao":t["condition"] or ("Senão" if t["kind"]=="otherwise" else "Sem condição explícita")})
            if [src,dst] not in pairs: pairs.append([src,dst])
    catalog["fluxo_principal_mapa"]={"etapas":[{"macroatividade_id":m["id"]} for m in catalog["macroatividades"] if m["natureza"]!="habilitacao"],"apoio":[m["id"] for m in catalog["macroatividades"] if m["natureza"]=="habilitacao"]}
    catalog["transicoes_macroatividades"]=pairs
    catalog["grafo_execucao"]={"schema_version":1,"relacoes":relations}
    structure["navegacao"]=[{"id":"NAV-01","titulo":"Processo","secao_ids":[s["id"] for s in structure["secoes"]]}]
    settings=fields("processSettings",pid)
    source={"schema_version":"1.0.0","processo":{"id":pid,"nome":process["name"],"versao_proposta":version,"estado":"minuta_process_as_code_em_validacao","modelo_execucao":settings.get("modelo_execucao") or process["description"],"regra_transicao":settings.get("regra_transicao","")},"fontes":[],"estrutura":structure,"catalogo":catalog,"indices_semanticos":semantic,"historico_migracao":{},"recursos":{"imagens":[]}}
    reconcile_governance(source,model)
    add("process",source)
    add("artifact-types",{**legacy,"tipos":types})
    if acc or roles:
        ext("raci",validate_ci(model,source,{**versioned,"accountable":acc,"notes":notes}))
    role_desc={r["id"]:r["details"].get("description",r["description"]) for r in cats["roles"] if r["details"].get("description",r["description"])}
    if role_desc: ext("role-profiles",{**versioned,"descriptions":role_desc})
    mappings={r["id"]:r["details"]["roleMapping"] for r in cats["roles"] if r["details"].get("roleMapping")}
    if mappings: add("role-map",{**versioned,"libraryVersion":"2.0","roles":mappings})
    if cats["enablers"]:
        enablers=[]; guidance={}; gains={}; methods=[]
        for r in cats["enablers"]:
            d=r["details"]
            enablers.append({"id":r["id"],"nome":r["name"],"descricao":r["description"],**{k:d.get(k) for k in ("proposito","capacidades","beneficios","indicadores","orientacao","icone","tom")}})
            methods.extend({**m,"habilitador":r["id"]} for m in d.get("methods",[]))
        for target in associations:
            ref={l["entityId"]:l["description"] for l in links(target,"enablers") if l["description"]}
            if ref: (gains if target in activity_ids else guidance)[target]=ref
        add("enablers",{**legacy,"habilitadores":enablers,"orientacoes":guidance,"ganhos":gains,"orientacoes_processo":{}})
        if methods: ext("enabler-methods",{**legacy,"metodos":methods})
    if cats["guides"]:
        categories=[{"id":r["id"],"title":r["name"]} for r in rows("guideCategories")]
        guides=[]
        for r in cats["guides"]:
            d=r["details"]; path=f"guides/{ident(r['id'])}/index.md"
            files[prefix+path]=d.get("content",r["content"])
            guides.append({"id":r["id"],"title":r["name"],"summary":r["description"],"category":d.get("categoryId"),"content":path,"keywords":d.get("keywords",[]),"sources":d.get("sources",[]),"roleIds":d.get("roleIds",[]),"artifactIds":d.get("artifactIds",[]),**({"showFlow":d["showFlow"]} if "showFlow" in d else {})})
        add("guides",{"schemaVersion":1,**versioned,"categories":categories,"guides":guides})
    for aid in owners:
        for r in fields("operationClassification",aid).get("operations",[]): operation_classes[r["reference"]]=r["classification"]
    expected={}
    for art in artifacts.values():
        for interaction in art["interacoes"]:
            for i,o in enumerate(interaction["ocorrencias"]):
                k=f"{art['id']}/{interaction['atividade_id']}/{i}"
                expected[k]=operation_classes.pop(k,{op:"normal" for op in o["operacoes"]})
    require(not operation_classes, "Classificação de operações contém ocorrências inexistentes.")
    transversal={f"{r['artefato_id']}/{aid}/{r['operacao']}":"normal" for r in catalog["interacoes_transversais"] for aid in r["atividade_ids"]}
    for aid in owners:
        for r in fields("operationClassification",aid).get("transversal",[]):
            require(r["reference"] in transversal,"Classificação transversal inexistente.")
            transversal[r["reference"]]=r["classification"]
    profile={"schemaVersion":1,**versioned,"operations":expected,"transversal":transversal}
    ext("operation-flows",profile)
    add("presentation",{"shortTitles":{m["id"]:fields("macroPresentation",m["id"]).get("shortTitle") or m["name"] for m in macros},"coordinates":{m["id"]:fields("macroPresentation",m["id"]).get("coordinates") if all(x>0 for x in fields("macroPresentation",m["id"]).get("coordinates",[])) else [200,180+i*200,160] for i,m in enumerate(macros)},"world":{"width":400,"height":max(800,len(macros)*220)}, "paths":[],"topology":{},"projecao_grafo":{}})
    return finish(model,version,files,source,None,warnings)

def finish(model,version,files,source,oldflow,warnings):
    pid=model["processId"];prefix=f"process-content/{version}/";versioned={"processId":pid,"processVersion":version}
    checks=[]
    def put(path,data): files[path]=dump(data)
    def ext(name,data):put(f"process-content/{name}/{version}.json",data)
    cat=source["catalogo"]
    # Native graph and structured associations; the sidecar is no longer the only carrier.
    if model["process"]["transitions"] or model["process"]["controls"] or not model.get("base") or cat.get("grafo_execucao",{}).get("bpmn_detalhado"):
        graph=detailed_graph(model["process"])
        cat.setdefault("grafo_execucao",{"schema_version":1,"relacoes":[]})["bpmn_detalhado"]=graph
        if not model.get("base"):
            macros=cat["macroatividades"]
            cat["grafo_execucao"]["bpmn"]={"nodes":[{"id":"macro-"+m["id"],"macro":m["id"],"column":0,"row":i} for i,m in enumerate(macros)],"flows":[{"source":"macro-"+src,"target":"macro-"+dst,"condition":" / ".join(r["condicao"] for r in cat["grafo_execucao"]["relacoes"] if r["origem"]==src and r["destino"]==dst)} for src,dst in cat["transicoes_macroatividades"]],"notes":"Projeção macro das conexões explícitas. Consulte o fluxo detalhado."}
        diagram=diagram_for(cat,graph)
        xml,svg=diagram.render(source["processo"]["nome"])
        files[prefix+"fluxo-detalhado.bpmn"]=xml.decode() if isinstance(xml,bytes) else xml
        files[prefix+"fluxo-detalhado.svg"]=svg.decode() if isinstance(svg,bytes) else svg
        checks.append("BPMN detalhado: nós, controles, condições e exportação nativa")
    macro=macro_bpmn(model,cat)
    if macro:
        cat.setdefault("grafo_execucao",{})["bpmn"]=macro
        diagram=diagram_for(cat,macro)
        xml,svg=diagram.render(source["processo"]["nome"])
        files[prefix+"fluxo-macro.bpmn"]=xml.decode() if isinstance(xml,bytes) else xml
        files[prefix+"fluxo-macro.svg"]=svg.decode() if isinstance(svg,bytes) else svg
        checks.append("BPMN macro: nós e transições declarados, exportação nativa")
    flow_policy_sections(source,model)
    authored={(r["section"],r["id"]) for r in model["draft"].get("extended",{}).get("records",[])}
    linked={(l["section"],l["recordId"]) for a in model["associations"] for l in a["additional"] if l["section"]!="flowEntities"}
    native={"glossary","playbooks","guidelines","risks","opportunities","indicators","criteria","policies","principles","templates","references","flowPolicies","flowGroups","flowRelations","flowReferences","transversal","activityDetails","macroPresentation","mapSettings"}
    persisted={(r["section"],r["id"]):r for r in cat.get("registros_autoria", [])}
    cat["registros_autoria"]=[{**r,**({"canonical":True} if key in NATIVE_GOVERNANCE and ((key,r["id"]) in authored or (key,r["id"]) in linked or persisted.get((key,r["id"]),{}).get("canonical")) else {}),"alterado":(key,r["id"]) in authored or persisted.get((key,r["id"]),{}).get("alterado",False)} for key in sorted(native) for r in model["sections"].get(key,[]) if (key,r["id"]) in authored|linked|persisted.keys() or (not model.get("base") and key in {"flowPolicies","macroPresentation","mapSettings"})]
    explicit={(r["targetId"],r["kind"]) for r in model["draft"].get("catalogs",{}).get("links",[])}
    previous_notes={(a["targetId"],n["kind"],n["entityId"]) for a in cat.get("associacoes_autoria",[]) for n in a.get("notes",[])}
    macro_ids={m["id"] for m in cat["macroatividades"]}
    cat["associacoes_autoria"]=[{"targetId":a["targetId"],"links":a["additional"],"notes":[{"kind":k,"entityId":r["entityId"],"description":r["description"]} for k in ("roles","artifacts","guides") for r in a["catalogs"][k] if r.get("description") and ((a["targetId"],k) in explicit or (a["targetId"],k,r["entityId"]) in previous_notes)],"catalogs":{k:[{"entityId":r["entityId"],"description":r["description"],**({"detail":r["detail"]} if k=="artifacts" and a["targetId"] in macro_ids and r.get("detail") else {})} for r in a["catalogs"][k]] for k in ("roles","artifacts","enablers","guides")}} for a in model["associations"]]
    put(prefix+"process.json",source)
    raci_path=f"process-content/raci/{version}.json"
    if raci_path in files:ext("raci",validate_ci(model,source,json.loads(files[raci_path])))
    # Recompute operation coverage for newly added/changed artifact occurrences.
    op_path=f"process-content/operation-flows/{version}.json"
    oldops=json.loads(files[op_path]) if op_path in files else {}
    explicit={}
    for row in model["sections"].get("operationClassification",[]):
        for r in row["fields"].get("operations",[]):explicit[r["reference"]]=r["classification"]
    operations={}
    for art in cat["artefatos"]:
        for interaction in art.get("interacoes",[]):
            for i,o in enumerate(interaction.get("ocorrencias",[])):
                k=f"{art['id']}/{interaction['atividade_id']}/{i}"
                previous=explicit.get(k,oldops.get("operations",{}).get(k,{}))
                operations[k]={op:previous.get(op,"normal") for op in o["operacoes"]}
    transversal={f"{r['artefato_id']}/{aid}/{r['operacao']}":oldops.get("transversal",{}).get(f"{r['artefato_id']}/{aid}/{r['operacao']}","normal") for r in cat.get("interacoes_transversais",[]) for aid in r["atividade_ids"]}
    for row in model["sections"].get("operationClassification",[]):
        for r in row["fields"].get("transversal",[]):
            if r["reference"] in transversal:transversal[r["reference"]]=r["classification"]
    profile={"schemaVersion":1,**versioned,"operations":operations,"transversal":transversal}
    ext("operation-flows",profile)
    deletion_reference_check(model,files,source,version)
    require(not any(not isinstance(v,(str,bytes)) for v in files.values()),"Conteúdo inválido.")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for path,content in files.items():
            target=root/path; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(content.encode() if isinstance(content,str) else content)
        # Uses exactly the same entry point as the repository CLI, including optional profiles.
        adapted, report=read_process(root/(prefix+"process.json"))
        checks.append("read_process: adaptador canônico e extensões presentes")
        map_path=root/(prefix+"map.json")
        reader=ProcessReader(adapted,map_path if map_path.exists() else None)
        relpath=f"process-content/relevance/{version}.json"
        oldrel=json.loads(files[relpath]) if relpath in files else None
        rel=relevance_profile(reader,model,oldrel)
        ext("relevance",rel)
        checks.append("validate_relevance: classificação e cobertura")
        flow=flow_profile(reader,model,oldflow)
        if flow:
            binding,fc=flow
            ext("flow-management",binding)
            put("process-content/flow-management/catalogs/"+fc["catalogId"]+".json",fc)
            checks.append("FlowManagement: contrato e referências FLSA")
        
        deletion_reference_check(model,files,source,version,after_flow=True)
        apply_operation_flows(reader,profile)
        checks.append("apply_operation_flows: cobertura das operações")
        explore=None
        entry, rendered, assets=reader.render_bundle()
        html=rendered[entry]
        require(isinstance(html,str) and source["processo"]["nome"] in html,"Explore não renderizou o processo.")
        # Keep the actual Explore output in the package, not a mock.
        output=root/"explore"
        write_preview(output,rendered,extra_assets=assets)
        rendered_files={}
        for path in output.rglob("*"):
            if not path.is_file():continue
            rel=path.relative_to(output).as_posix()
            content=path.read_bytes()
            files["explore/"+rel]=content
            if not rel.startswith("processes/static/") and rel!="favicon.png":
                rendered_files[rel]=base64.b64encode(content).decode()
        explore={"entry":str(entry),"pages":sum(str(k).endswith(".html") for k in rendered),"files":rendered_files}
        checks.append("Explore: ProcessReader.render_bundle executado com sucesso")
    warnings.append("Minuta candidata; não modifica releases.json ou vigência. O Explore utiliza o leitor canônico, incluindo referências complementares.")


    put("authoring-model.json",model)
    result={"status":"validated-candidate","processId":pid,"version":version,"checks":checks,"canonical":report,"warnings":warnings,"files":list(files)}
    put("validation-report.json",result)
    put("manifest.json",{"schemaVersion":1,"publicationStatus":"draft",**versioned,"files":{p:hashlib.sha256(c.encode() if isinstance(c,str) else c).hexdigest() for p,c in files.items()}})
    archive=io.BytesIO()
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for path,content in files.items(): z.writestr(path,content)
    return {**result,"files":list(files),"explore":explore,"zip":base64.b64encode(archive.getvalue()).decode()}

if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",type=Path); parser.add_argument("model",type=Path); parser.add_argument("version"); parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=compile_model(json.loads(args.model.read_text()),args.version,json.loads(args.base.read_text()) if args.base else None)
    args.output.write_bytes(base64.b64decode(result.pop("zip")))
    result.pop("explore",None)
    print(dump(result))
