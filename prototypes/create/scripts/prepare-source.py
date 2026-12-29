import base64,hashlib,json,sys
from pathlib import Path
root,out,projection=map(Path,sys.argv[1:])
p=json.loads(projection.read_text())
files={}
binaries={}
for path,digest in p["sourceFiles"].items():
 raw=(root/path).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError("Fonte mudou: "+path)
 files[path]=raw.decode("utf8")
# Optional non-projected files from the revision directory, without changing the source.
base=root/"process-content"/p["processVersion"]
for path in base.rglob("*"):
 if path.is_file():
  rel=path.relative_to(root).as_posix()
  if rel not in files:
   try: files[rel]=path.read_bytes().decode("utf8")
   except UnicodeDecodeError: binaries[rel]=base64.b64encode(path.read_bytes()).decode()
out.write_text(json.dumps({"files":files,"binaries":binaries,"fileHashes":{p:hashlib.sha256(v.encode()).hexdigest() for p,v in files.items()},"assetHashes":{p:hashlib.sha256(base64.b64decode(b)).hexdigest() for p,b in binaries.items()},"projectionSha256":hashlib.sha256(projection.read_bytes()).hexdigest()},ensure_ascii=False))
