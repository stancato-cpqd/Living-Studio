"""Check v2.5.5 golden assets and test harness integrity; no auto-update."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
m=json.loads((R/'EXPERIENCE_SHA256.json').read_text());bad=[]
for n,d in m['files'].items():
 p=R/n
 if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=d:bad.append(n)
if bad:print('FAIL: '+', '.join(bad),file=sys.stderr);sys.exit(1)
print(f"PASS: {len(m['files'])} experience protection files match SHA-256")
