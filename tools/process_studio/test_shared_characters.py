"""Shared cast registration and exact-version process associations."""
from hashlib import sha256
import json
import unittest
from pathlib import PurePosixPath
from tempfile import TemporaryDirectory
from pathlib import Path

from PIL import Image

from tools.character_library import LIBRARY, asset_path, process_role_characters, read_catalog
from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader
from tools.process_studio.test_adapter import document
from engine.compiler import selected_shared_characters


class SharedCharactersTests(unittest.TestCase):
    def setUp(self):
        self.map = json.loads((LIBRARY / "process-role-map.json").read_text())
        self.roles = {role: {"id": role, "nome": role} for role in self.map["roles"]}
        self.process = {"id": self.map["processId"], "versao_proposta": self.map["processVersion"]}

    def test_registered_images_and_legacy_identity(self):
        version, characters = read_catalog()
        self.assertEqual(version, self.map["libraryVersion"])
        self.assertEqual(len(characters), 14)
        for ident in ("security-specialist", "sre", "jatai-bee"):
            row = characters[ident]
            for key in ("avatar", "body"):
                with Image.open(asset_path(LIBRARY, row[key])) as im:
                    self.assertEqual(im.format, "WEBP")
                    self.assertEqual(im.mode, "RGBA")
                    self.assertEqual(im.getchannel("A").getextrema(), (0, 255))
                    if key == "body":
                        self.assertEqual(list(im.size), row["dimensions"])

    def test_role_mappings_complete_and_versioned(self):
        mapped = process_role_characters(self.process, self.roles)
        self.assertEqual(set(mapped), set(self.roles))
        for role, ids in {"SEG": ["security-specialist"], "IMP": ["sre"], "REL": ["devops"],
                          "REV": ["architect"], "DEV": ["frontend", "backend"]}.items():
            self.assertEqual([c["id"] for c in mapped[role]], ids)
        self.assertEqual(process_role_characters({**self.process, "versao_proposta": "0.13"}, self.roles), {})
        with self.assertRaisesRegex(ValueError, "incompatível"):
            process_role_characters(self.process, {})

    def test_process_reader_reuses_one_avatar_for_multiple_roles(self):
        data = document()
        data["processo"].update(self.process)
        data["estrutura"]["navegacao"][0]["titulo"] = "Operação"
        data["estrutura"]["secoes"][0]["titulo"] = "Reservas"
        data["indices_semanticos"]["macroatividades"] = [{"macroatividade_id": "FILA", "secao_id": "reservas", "subatividades": [{"atividade_id": "ENTRAR", "heading_bloco_id": "regra"}]}]
        data["catalogo"]["macroatividades"][0]["nome"] = "Atividade de teste"
        data["catalogo"]["macroatividades"][0]["subatividades"][0]["nome"] = "Subatividade de teste"
        data["catalogo"]["artefatos"][0]["nome"] = "Artefato de teste"
        data["catalogo"]["papeis"] = list(self.roles.values())
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "process.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            legacy = asset_path(LIBRARY, read_catalog()[1]["architect"]["body"]).read_bytes()
            (path.parent / "legacy.webp").write_bytes(legacy)
            profile = path.with_name("map.json")
            profile.write_text(json.dumps({
                "schema_version": 1,
                "processo": {"id": self.process["id"]},
                "rig_artboard": [1, 1],
                "effects_artboard": [1, 1],
                "stations": [],
                "role_portraits": {"AR": {"illustration": "legacy.webp", "sha256": sha256(legacy).hexdigest()}},
            }), encoding="utf-8")
            model, _ = read_process(path)
            reader = ProcessReader(model, profile)
            index, pages, assets = reader.render_bundle()
        root = PurePosixPath("processes/cpqd-desenvolver-software/0.12/papeis")
        self.assertEqual(pages[root / "retratos/AR.webp"], legacy)
        home = pages[index]
        self.assertNotIn("retratos/AR.webp", home)
        self.assertIn("role-team.webp", assets)
        self.assertIn('class="playbook-art" aria-hidden="true"><img src="../../static/role-team.webp?v=', home)
        gallery = home.split('data-role-gallery>', 1)[1].split('</div>', 1)[0]
        development = home.split('data-map-role-detail="DEV"', 1)[1].split('</article>', 1)[0]
        for name in ("frontend", "backend"):
            image = f'src="papeis/personagens/{name}.webp"'
            self.assertIn(image, gallery)
            self.assertIn(image, development)
            self.assertIn(f'class="avatar-frame map-role-avatar" data-character="{name}"', development)
        for role in ("AR", "REV"):
            self.assertIn('src="personagens/architect.webp"', pages[root / f"{role}.html"])
        self.assertIn('src="personagens/security-specialist.webp"', pages[root / "SEG.html"])
        self.assertIn('src="personagens/sre.webp"', pages[root / "IMP.html"])
        for name in ("frontend", "backend"):
            self.assertIn(f'src="personagens/{name}.webp"', pages[root / "DEV.html"])
            self.assertIn(f'class="avatar-frame role-portrait-frame" data-character="{name}"',
                          pages[root / "DEV.html"])
        self.assertIn("avatar-framing.css", home)
        self.assertIn("avatar-framing.css", pages[root / "DEV.html"])
        self.assertEqual(pages[root / "personagens/sre.webp"],
                         asset_path(LIBRARY, read_catalog()[1]["sre"]["avatar"]).read_bytes())

    def test_explicit_selection_does_not_enlarge_existing_cast(self):
        self.assertEqual(selected_shared_characters({"beats": [{"speaker": "architect"}]}), ())
        self.assertEqual(selected_shared_characters({"beats": [{"speaker": "jatai-bee"}]}), ("jatai-bee",))
        self.assertNotIn("jatai-bee", {ident for ids in self.map["roles"].values() for ident in ids})
        self.assertEqual(selected_shared_characters({"beats": [{"speaker": "sre"}],
            "actorAvatars": {"x": "security-specialist"}}), ("security-specialist", "sre"))


if __name__ == "__main__":
    unittest.main()
