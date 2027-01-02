import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    from importlib.machinery import SourceFileLoader
    return SourceFileLoader(name.replace("-", "_").replace(".py", ""), str(REPO / "tools" / name)).load_module()


def _v2_map():
    return {
        "schemaVersion": "2.0",
        "slug": "exemplo-3d",
        "fps": 30,
        "castFormat": "stylized_animals",
        "isolatedPlanningContext": {"isolated": True, "inputsUsed": ["script.json", "subjects", "staging"], "notes": "Planejado em contexto limpo."},
        "subjects": [
            {"name": "Caramelo", "subjectKind": "animal", "motionStyle": "skeletal_rig", "armature": True, "rig": "char_clay_dog_rigged_v1", "personality": "Dramático e calorento"},
            {"name": "Ventilador", "subjectKind": "object", "motionStyle": "physics", "personality": "Velho e cansado"},
        ],
        "staging": {"setting": "Sala quente", "floorZ": 0.0},
        "narrationCoverage": [{"phrase": "Cachorro derretendo no calor", "beatId": "b1", "visualAction": "Caramelo suspira e abaixa orelhas com ossos no calor"}],
        "beats": [{
            "id": "b1", "tStart": 0.0, "tEnd": 2.5, "shows": "Caramelo derretendo de calor enquanto o ventilador velho falha",
            "camera": {"effect": "slow_push_in", "target": "Caramelo", "tStart": 0.0, "tEnd": 2.5, "purpose": "aproxima na expressão derretendo do cachorro no gancho", "easing": "ease_in_out", "intensity": 1.0},
            "motion": {
                "Caramelo": {"role": "speaker", "emotion": "derretendo", "intent": "pedir socorro",
                             "attention": {"target": "camera"},
                             "actions": [{"clip": "caramelo_suspiro", "technique": "squash_stretch", "what": "corpo achata e orelhas caem no suspiro", "tStart": 0.4, "tEnd": 1.4, "why": "mostra o calor logo no gancho"}],
                             "rest": "volta a respirar ofegante devagar", "why": "gancho visual do calor"},
                "Ventilador": {"role": "listener", "emotion": "exausto", "intent": "continuar girando",
                               "actions": [{"clip": "ventilador_balanca", "technique": "physics", "what": "cabeça do ventilador balança devagar e falha", "tStart": 1.5, "tEnd": 2.3, "why": "reage ao drama do cachorro"}],
                               "why": "mostra que o ventilador velho não dá conta"},
            },
        }],
    }


class TestNonHumanStandard(unittest.TestCase):
    def setUp(self):
        self.val = _load("validate-acting-map.py")

    def test_v2_motion_map_passes(self):
        self.assertEqual(self.val.validate_motion_map_v2(_v2_map()), [])

    def test_v2_requires_every_subject_each_beat(self):
        m = _v2_map()
        del m["beats"][0]["motion"]["Ventilador"]
        self.assertTrue(any("Ventilador" in e for e in self.val.validate_motion_map_v2(m)))

    def test_v2_rejects_human_subject_and_retired_rigs(self):
        m = _v2_map()
        m["subjects"][0]["subjectKind"] = "human"
        self.assertTrue(any("subjectKind" in e for e in self.val.validate_motion_map_v2(m)))
        m = _v2_map()
        m["subjects"][0]["rig"] = "char_rocketbox_native_v1"
        self.assertTrue(any("aposentado" in e for e in self.val.validate_motion_map_v2(m)))

    def test_v2_listener_cannot_be_hyperactive(self):
        m = _v2_map()
        a = m["beats"][0]["motion"]["Ventilador"]["actions"][0]
        m["beats"][0]["motion"]["Ventilador"]["actions"] = [dict(a), dict(a)]
        self.assertTrue(any("máx. 1" in e for e in self.val.validate_motion_map_v2(m)))

    def test_v2_rejects_too_fast_action(self):
        m = _v2_map()
        m["beats"][0]["motion"]["Caramelo"]["actions"][0]["tEnd"] = 0.5
        self.assertTrue(any("rápida demais" in e for e in self.val.validate_motion_map_v2(m)))

    def test_cli_rejects_legacy_human_map_for_new_production_but_not_deliveries(self):
        legacy = {"schemaVersion": "1.0", "slug": "x"}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "acting-map.json")
            json.dump(legacy, open(p, "w"))
            r = subprocess.run([sys.executable, str(REPO / "tools" / "validate-acting-map.py"), p], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("aposentado", r.stdout)
            p2 = os.path.join(d, "acting-map-v2.json")
            json.dump(_v2_map(), open(p2, "w"))
            r = subprocess.run([sys.executable, str(REPO / "tools" / "validate-acting-map.py"), p2], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(self.val._is_delivered(str(REPO / "deliveries" / "x" / "contracts" / "acting-map.json")))

    def test_check_tool_does_not_demand_human_bones_for_v2(self):
        src = (REPO / "tools" / "check-3d-acting-and-grounding.py").read_text(encoding="utf-8")
        self.assertIn("legacy_human_map and is_multi_frame and info[\"is_armature\"] and info[\"clavicle_quats\"]", src)
        self.assertIn("check_mapped_motion_v2", src)
        self.assertIn("RETIRED_HUMAN_NAME_TOKENS", src)
        self.assertIn("tts_allow_airborne", src)

    def test_docs_require_nonhuman_cast(self):
        for rel in ("AGENTS.md", "docs/commands/3d.md", ".claude/commands/3d.md", "docs/commands/watch.md",
                    "docs/FORMATO_3D_PADRAO.md", ".agents/skills/tiktok-3d-producer/SKILL.md",
                    ".agents/skills/blender-3d-director/SKILL.md", ".agents/skills/tiktok-3d-storyteller/SKILL.md",
                    ".agents/skills/blender-component-library/SKILL.md"):
            txt = (REPO / rel).read_text(encoding="utf-8").lower()
            self.assertIn("bonequinhos simples de massinha", txt, rel)
            self.assertIn("15:21", txt, rel)


if __name__ == "__main__":
    unittest.main()


class TestBonequinhoStandard(unittest.TestCase):
    def test_component_registered_with_variants_and_motions(self):
        reg = json.loads((REPO / "library" / "3d" / "registry.json").read_text(encoding="utf-8"))
        ids = {c["id"]: c for c in reg["components"]}
        c = ids["char_clay_bonequinho_v1"]
        self.assertEqual(c["status"], "ready")
        self.assertGreaterEqual(len(c["variants"]), 4)
        self.assertTrue((REPO / c["module"]).is_file())
        self.assertTrue((REPO / c["previewThumbnail"]).is_file())
        self.assertIn("anim_bonequinho_motions_v1", ids)
        for cid in ("char_studio_human_v1", "char_rocketbox_native_v1"):
            self.assertEqual(ids[cid]["status"], "deprecated", cid)
        src = (REPO / c["module"]).read_text(encoding="utf-8")
        self.assertNotIn("import character3d", src)
        for fn in ("build_bonequinho", "animate_idle", "animate_blink", "animate_head_turn", "animate_wave", "animate_hop"):
            self.assertIn("def " + fn, src)

    def test_library_api_preserves_selected_bonequinho_variant(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("bonequinho_library_api", REPO / "library/3d/api.py")
        api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(api)
        comp = api.get_component("char_clay_bonequinho_v1")
        for variant in comp["variants"]:
            p = api.resolve_params("char_clay_bonequinho_v1", variant=variant)
            self.assertEqual(p["variant"], variant)
            self.assertIsNone(p["colors"])
        p = api.resolve_params("char_clay_bonequinho_v1", variant="moca_cabelo_longo", overrides={"pose": "wave"})
        self.assertEqual(p["pose"], "wave")

    def test_story_accepts_bonequinho_cast_and_still_blocks_retired_humans(self):
        vs = _load("validate-story.py")
        self.assertIn("clay_bonequinhos", vs.CAST_FORMATS)
        self.assertIn("clay_bonequinho", vs.SUBJECT_KINDS)
        for bad in ("char_studio_human_v1", "char_rocketbox_native_v1", "char_stylized_human_v1", "character_v2"):
            self.assertTrue(vs.RETIRED_HUMAN_RE.search(bad) or vs.BANNED_RE.search(bad), bad)
        self.assertFalse(vs.RETIRED_HUMAN_RE.search("char_clay_bonequinho_v1"))

    def test_acting_map_accepts_bonequinho_subject(self):
        va = _load("validate-acting-map.py")
        m = _v2_map()
        m["castFormat"] = "clay_bonequinhos"
        m["subjects"][0]["subjectKind"] = "clay_bonequinho"
        self.assertEqual(va.validate_motion_map_v2(m), [])

    def test_old_deliveries_still_validate(self):
        vs = _load("validate-story.py")
        p = REPO / "deliveries" / "lencol-colchaz-casal-3d-v2" / "contracts" / "story.json"
        if p.is_file():
            self.assertEqual(vs.check_file(str(p)), [])


class TestCameraPlanRule(unittest.TestCase):
    def setUp(self):
        self.val = _load("validate-acting-map.py")

    def test_v2_requires_camera_plan_each_beat(self):
        m = _v2_map()
        del m["beats"][0]["camera"]
        errs = self.val.validate_motion_map_v2(m)
        self.assertTrue(any("camera" in e for e in errs), errs)

    def test_v2_rejects_static_or_locked_camera(self):
        m = _v2_map()
        m["beats"][0]["camera"]["effect"] = "static"
        errs = self.val.validate_motion_map_v2(m)
        self.assertTrue(any("inválido ou estático" in e for e in errs), errs)
        m2 = _v2_map()
        m2["beats"][0]["camera"]["static"] = True
        errs2 = self.val.validate_motion_map_v2(m2)
        self.assertTrue(any("estática/travada" in e for e in errs2), errs2)

    def test_camera_library_component_registered(self):
        reg = json.loads((REPO / "library" / "3d" / "registry.json").read_text(encoding="utf-8"))
        ids = {c["id"]: c for c in reg["components"]}
        self.assertIn("anim_camera_moves_v1", ids)
        self.assertEqual(ids["anim_camera_moves_v1"]["status"], "ready")
        self.assertTrue((REPO / ids["anim_camera_moves_v1"]["module"]).is_file())
