import base64,hashlib,json,sys
from pathlib import Path
root,out,projection=map(Path,sys.argv[1:])
sys.path.insert(0,str(root.resolve()))
from tools.process_studio.catalog import registry_paths
families=registry_paths(root/"process-content/releases.json")

def snapshot(projection,registry):
 p=json.loads(projection.read_text())
 files={}
 binaries={}
 content_root=registry.parent
 for path,digest in p["sourceFiles"].items():
  source=registry if path=="process-content/releases.json" else content_root/path.removeprefix("process-content/")
  raw=source.read_bytes()
  if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError("Fonte mudou: "+path)
  files[path]=raw.decode("utf8")
 base=content_root/p["processVersion"]
 for path in base.rglob("*"):
  if path.is_file():
   rel="process-content/"+path.relative_to(content_root).as_posix()
   if rel not in files:
    try: files[rel]=path.read_bytes().decode("utf8")
    except UnicodeDecodeError: binaries[rel]=base64.b64encode(path.read_bytes()).decode()
 return json.dumps({"files":files,"binaries":binaries,"fileHashes":{p:hashlib.sha256(v.encode()).hexdigest() for p,v in files.items()},"assetHashes":{p:hashlib.sha256(base64.b64decode(b)).hexdigest() for p,b in binaries.items()},"projectionSha256":hashlib.sha256(projection.read_bytes()).hexdigest()},ensure_ascii=False)

catalog=json.loads((projection.parent/"catalog.json").read_text())
bases=out.parent/"bases"
bases.mkdir(exist_ok=True)
for index,row in enumerate(catalog["processes"]):
 package=projection.parent/row["package"]
 payload=snapshot(package,families[row["processId"]])
 (bases/(row["sha256"]+".json")).write_text(payload)
 if index==0: out.write_text(payload)
for old in bases.glob("*.json"):
 if old.name not in {r["sha256"]+".json" for r in catalog["processes"]}: old.unlink()
