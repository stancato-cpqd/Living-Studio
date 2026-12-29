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
from types import SimpleNamespace
from tools.process_studio.adapter import read_process
from tools.process_studio.operation_flows import apply_operation_flows

def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"

def ident(value):
    return hashlib.sha256(value.encode()).hexdigest()[:20]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def compile_model(model, version):
    require(model.get("format") == "living-studio.authoring-model/1", "Modelo de autoria desconhecido.")
    require(not model.get("base"), "Geração de revisão de um processo oficial ainda bloqueada: é necessário preservar e reconciliar os arquivos originais. Crie um processo novo para testar.")
    require(re.fullmatch(r"\d{2}\.\d{1,2}\.\d+", version) and 1 <= int(version.split(".")[1]) <= 12, "Informe uma versão AA.M.N válida.")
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
        artifact={"id":aid,"nome":r["name"],"finalidade":d.get("finalidade") or r["description"],"descricao":r["description"],"conteudo_minimo":d.get("conteudo_minimo",[]),"criterios_suficiencia":d.get("criterios_suficiencia",[]),"template_ids":d.get("templateIds",[]),"referencia_ids_externas":d.get("referenceIds",[]),"relacionamentos":[{"artefato_id":x} for x in d.get("relatedArtifactIds",[])],"representacoes":d.get("representacoes",[]),"observacoes":d.get("observacoes",""),"papeis":[],"interacoes":[]}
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
            heading=block(sec,aid+"heading",a["name"],estilo="Heading 2")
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
                        if role not in {r["papel_id"] for r in art["papeis"]}: art["papeis"].append({"papel_id":role})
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
    # Governance records are retained in formal text, with their stable IDs in the authoring sidecar.
    for key in ("glossary","playbooks","guidelines","risks","opportunities","indicators","criteria","policies"):
        if not rows(key): continue
        sec=section("governance-"+key,{"glossary":"Glossário","playbooks":"Playbooks","guidelines":"Diretrizes","risks":"Riscos","opportunities":"Oportunidades","indicators":"Indicadores","criteria":"Critérios DoR e DoD","policies":"Políticas"}[key])
        for r in rows(key):
            block(sec,r["id"]+"name",r["name"],estilo="Heading 2")
            text="\n".join(f"{k}: {v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)}" for k,v in r["fields"].items() if v)
            bid=block(sec,r["id"]+"content",text)
            if key=="glossary": semantic["glossario"].append({"id":r["id"],"termo":r["name"],"definicao":r["fields"].get("description",""),"bloco_id":bid,"secao_id":sec["id"]})
    structure["navegacao"]=[{"id":"NAV-01","titulo":"Processo","secao_ids":[s["id"] for s in structure["secoes"]]}]
    settings=fields("processSettings",pid)
    source={"schema_version":"1.0.0","processo":{"id":pid,"nome":process["name"],"versao_proposta":version,"estado":"minuta_process_as_code_em_validacao","modelo_execucao":settings.get("modelo_execucao",""),"regra_transicao":settings.get("regra_transicao","")},"fontes":[],"estrutura":structure,"catalogo":catalog,"indices_semanticos":semantic,"historico_migracao":{},"recursos":{"imagens":[]}}
    add("process",source)
    add("artifact-types",{**legacy,"tipos":types})
    if acc or roles:
        ext("raci",{**versioned,"accountable":acc,"notes":notes})
    role_desc={r["id"]:r["details"].get("description") or r["description"] for r in cats["roles"] if r["details"].get("description") or r["description"]}
    if role_desc: ext("role-profiles",{**versioned,"descriptions":role_desc})
    mappings={r["id"]:r["details"]["roleMapping"] for r in cats["roles"] if r["details"].get("roleMapping")}
    if mappings: add("role-map",{**versioned,"libraryVersion":"2.0","roles":mappings})
    if cats["enablers"]:
        enablers=[]; guidance={}
        for r in cats["enablers"]:
            d=r["details"]
            enablers.append({"id":r["id"],"nome":r["name"],"descricao":r["description"],**{k:d.get(k) for k in ("proposito","capacidades","beneficios","indicadores","orientacao","icone","tom")}})
        for target in associations:
            ref={l["entityId"]:l["description"] for l in links(target,"enablers")}
            if ref: guidance[target]=ref
        add("enablers",{**legacy,"habilitadores":enablers,"orientacoes":guidance})
    if cats["guides"]:
        categories=[{"id":r["id"],"title":r["name"]} for r in rows("guideCategories")]
        guides=[]
        for r in cats["guides"]:
            d=r["details"]; path=f"guides/{ident(r['id'])}/index.md"
            files[prefix+path]=d.get("content") or r["content"]
            guides.append({"id":r["id"],"title":r["name"],"summary":r["description"],"category":d.get("categoryId"),"content":path,"keywords":d.get("keywords",[]),"sources":d.get("sources",[]),"roleIds":d.get("roleIds",[]),"artifactIds":d.get("artifactIds",[])})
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
    add("presentation",{"shortTitles":{m["id"]:fields("macroPresentation",m["id"]).get("shortTitle") or m["name"] for m in macros},"coordinates":{m["id"]:fields("macroPresentation",m["id"]).get("coordinates",[200,180+i*200,160]) for i,m in enumerate(macros)},"world":{"width":400,"height":max(800,len(macros)*220)}, "paths":[]})
    require(not any(not isinstance(v,str) for v in files.values()),"Conteúdo de guia inválido.")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for path,content in files.items():
            target=root/path; target.parent.mkdir(parents=True,exist_ok=True); target.write_text(content,encoding="utf8")
        # Uses exactly the same entry point as the repository CLI, including optional profiles.
        adapted, report=read_process(root/(prefix+"process.json"))
        checks.append("read_process: adaptador canônico e extensões presentes")
        reader=SimpleNamespace(process=adapted["processo"],catalog=adapted["catalogo"],artifacts={r["id"]:r for r in adapted["catalogo"]["artefatos"]})
        apply_operation_flows(reader,profile)
        checks.append("apply_operation_flows: cobertura das operações")
    warnings.append("Grafo detalhado de atividades, controles e condições preservado em authoring-model.json; o motor atual valida a projeção macro, não interpreta esse grafo detalhado.")
    warnings.append("Campos complementares sem projeção oficial (ex.: relevância, FLSA, C/I e associações adicionais) permanecem no modelo de autoria. Não houve publicação nem alteração de releases.json.")
    put("authoring-model.json",model)
    result={"status":"validated-candidate","processId":pid,"version":version,"checks":checks,"canonical":report,"warnings":warnings,"files":list(files)}
    put("validation-report.json",result)
    put("manifest.json",{"schemaVersion":1,"publicationStatus":"draft",**versioned,"files":{p:hashlib.sha256(c.encode()).hexdigest() for p,c in files.items()}})
    archive=io.BytesIO()
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for path,content in files.items(): z.writestr(path,content)
    return {**result,"files":list(files),"zip":base64.b64encode(archive.getvalue()).decode()}

if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path); parser.add_argument("version"); parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=compile_model(json.loads(args.model.read_text()),args.version)
    args.output.write_bytes(base64.b64decode(result.pop("zip")))
    print(dump(result))
