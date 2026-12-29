"""Package exact reader assets for local Explore previews and ZIPs."""
import base64,json,sys
from pathlib import Path
root=Path(sys.argv[1]) if sys.argv[1]!="-" else None
out=Path(sys.argv[2]); public=Path(sys.argv[3])
design="tokens.css themes.css theme.js studio_navigation.css onboarding.js onboarding.css favicon.png".split()
reader="reader.css artifact-conditions.css artifact-conditions.js changelog.css changelog.js search.js process-reading.js flow-management.css raci.css classic.css classic.js process-map.css process-map.js map-mascots.js playbook.css playbook-search.js playbook-search.css playbook-library.js playbook-library.css playbook-terms.js process-onboarding.js preview.css fonts/inter-OFL.txt fonts/jetbrains-mono-OFL.txt fonts/inter.woff2 fonts/jetbrains-mono.woff2 artifact-gallery.webp role-team.webp".split()
if root:
 paths=["design-system/"+n for n in design]+["tools/process_studio/"+n for n in reader]
 data={p:base64.b64encode((root/p).read_bytes()).decode() for p in paths}
 out.write_text(json.dumps(data))
else:data=json.loads(out.read_text())
for p,b in data.items():
 name=p.split("/",1)[1] if p.startswith("design-system/") else p.split("/",2)[2]
 dest=public/("favicon.png" if name=="favicon.png" else "processes/static/"+name)
 dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(base64.b64decode(b))
