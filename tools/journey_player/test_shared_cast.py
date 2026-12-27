"""Smoke-test new shared character IDs against the real pinned compiler."""
import base64
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.journey_player.build import compile_journey
from tools.character_library import LIBRARY, asset_path, read_catalog


def cast(html):
    match = re.search(rb'<script>\s*(?:const|window\.)?\s*DATA\s*=\s*(\{.*?\})\s*;?\s*</script>', html, re.S)
    return {row['id']: row for row in json.loads(match.group(1))['cast']}


def main():
    package = json.loads((ROOT / 'archive/journey-regression/piloto-narrador.journey.json').read_text())
    # This smoke test targets cast resolution, independently of Mermaid/Chromium.
    package['documents'] = {key: doc.replace('```mermaid', '```text') for key, doc in package['documents'].items()}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        baseline = root / 'original.journey.json'
        updated = root / 'shared.journey.json'
        baseline.write_text(json.dumps(package))
        scenario = package['scenario']
        scenario['speechBubble'] = 'detached'
        talks = [beat for beat in scenario['beats'] if beat.get('speaker')]
        talks[0]['speaker'], talks[1]['speaker'] = 'security-specialist', 'sre'
        updated.write_text(json.dumps(package))
        _, report, html = compile_journey(updated, root)
        assert report['status'] == 'valid', report
        shared = cast(html)
        _, report, html = compile_journey(baseline, root)
        assert report['status'] == 'valid', report
        old = cast(html)
        assert set(shared) - set(old) == {'security-specialist', 'sre'}
        assert all(shared[key] == value for key, value in old.items())
        for key in set(shared) - set(old):
            for field in ('avatar', 'body'):
                expected = asset_path(LIBRARY, read_catalog()[1][key][field]).read_bytes()
                assert base64.b64decode(shared[key][field].split(',', 1)[1]) == expected
    print('Shared cast smoke: approved assets embedded; historical cast unchanged.')


if __name__ == '__main__':
    main()
