"""Check shipped reference integrity before implementation. Do not regenerate manifest in CI."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
manifest=json.loads((R/'FROZEN_SHA256.json').read_text())
errors=[]
for name,expected in manifest['files'].items():
    p=R/name
    if not p.is_file():errors.append('Missing: '+name);continue
    if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:errors.append('Changed: '+name)
if errors:
    print('\n'.join(errors),file=sys.stderr);sys.exit(1)
print(f"PASS: {len(manifest['files'])} frozen files match SHA-256 manifest")
