"""Trusted registry and validated declarative journey options."""
from pathlib import Path
from presentation_assets import manifest as load_manifest
import json
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def validate(name,data):
    Draft202012Validator(read("contracts/"+name+".schema.json")).validate(data)
def platform():
    p=read("configuration/platform.json");validate("platform",p)
    if p["importCategory"] not in p["categories"]:raise ValueError("Categoria padrão não cadastrada")
    return p
def resolve(options=None):
    options={} if options is None else options
    validate("journey-options",options);p=platform();r=read("configuration/registry.json")
    w=options.get("workflow",p["defaultWorkflow"]);t=options.get("terminology",p["defaultTerminology"])
    if w not in r["workflows"] or t not in r["terminology"]:raise ValueError("Perfil desconhecido: "+w+" / "+t)
    pr=options.get("presentation","soft-glass@1")
    if pr not in r["presentation"]:raise ValueError("Perfil de apresentação desconhecido: "+pr)
    presentation=read(r["presentation"][pr]);validate("presentation",presentation)
    workflow=read(r["workflows"][w]);validate("workflow",workflow)
    terms=read(r["terminology"][t]);validate("terminology",terms)
    category=options.get("category",p["importCategory"])
    if category not in p["categories"]:raise ValueError("Categoria não cadastrada: "+category)
    scene=options.get("cover",p["defaultCover"])
    scenes={a["id"]:a["file"] for a in load_manifest(presentation)["scenes"]}
    if scene not in scenes:raise ValueError("Capa não cadastrada: "+scene)
    mp=options.get("metrics")
    if mp is not None and mp not in r["metrics"]:raise ValueError("Perfil de indicadores desconhecido: "+mp)
    metrics=read(r["metrics"][mp]) if mp else None
    if metrics is not None:validate("metrics-profile",metrics)
    return {"metrics":metrics,"presentation":presentation,"workflow":workflow,"terminology":terms,"category":category,"cover":ROOT/"runtime"/scenes[scene],"references":{**({"metrics":mp} if mp else {}),"presentation":pr,"workflow":w,"terminology":t,"category":category,"cover":scene},"platformVersion":p["version"]}
