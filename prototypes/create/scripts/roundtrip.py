"""Validate a candidate archive without extracting paths or executing its contents."""
import hashlib
import io
import json
import zipfile
from pathlib import PurePosixPath

def verify_candidate_zip(data):
    if len(data)>64*1024*1024:
        raise ValueError("ZIP excede 64 MB.")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos=archive.infolist()
        paths=[i.filename for i in infos]
        if len(infos)>5000 or len(paths)!=len(set(paths)) or len(paths)!=len({p.casefold() for p in paths}) or sum(i.file_size for i in infos)>150*1024*1024:
            raise ValueError("ZIP excede limites ou possui entradas duplicadas.")
        for i in infos:
            p=PurePosixPath(i.filename)
            if p.is_absolute() or ".." in p.parts or "\\" in i.filename or str(p)!=i.filename or i.is_dir() or i.flag_bits&1:
                raise ValueError("Caminho ou entrada de ZIP inválido.")
        if "manifest.json" not in paths or "authoring-model.json" not in paths:
            raise ValueError("Pacote sem manifesto ou modelo de autoria.")
        manifest=json.loads(archive.read("manifest.json"))
        if manifest.get("schemaVersion")!=1 or manifest.get("publicationStatus")!="draft" or not isinstance(manifest.get("files"),dict):
            raise ValueError("Manifesto não corresponde a uma minuta candidata.")
        if set(manifest["files"])!=set(paths)-{"manifest.json"}:
            raise ValueError("Inventário de arquivos divergente.")
        for path,digest in manifest["files"].items():
            if hashlib.sha256(archive.read(path)).hexdigest()!=digest:
                raise ValueError("Hash divergente: "+path)
        model=json.loads(archive.read("authoring-model.json"))
        version=manifest["processVersion"]
        source=json.loads(archive.read(f"process-content/{version}/process.json"))
        if model.get("processId")!=manifest["processId"] or source["processo"]["id"]!=model["processId"] or source["processo"]["versao_proposta"]!=version:
            raise ValueError("Identidade ou versão divergente no pacote.")
        return {"model":model,"version":version,"files":len(paths)}
