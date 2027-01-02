"""Testes da Regra 2.0.8: animação esquelética em seres vivos e cobertura visual da narração."""
import importlib.util
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_tool(name):
    path = os.path.join(REPO, "tools", name)
    spec = importlib.util.spec_from_file_location(name.replace("-", "_").replace(".py", ""), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _valid_map():
    return {
        "schemaVersion": "2.0",
        "slug": "dog-skeletal-test",
        "fps": 30,
        "castFormat": "mixed_bonequinhos",
        "isolatedPlanningContext": {
            "isolated": True,
            "inputsUsed": ["script.json", "subjects", "staging"],
            "notes": "Planejamento isolado com cobertura total da narração.",
        },
        "subjects": [
            {
                "name": "Pacoca",
                "subjectKind": "animal",
                "motionStyle": "skeletal_rig",
                "armature": True,
                "rig": "char_clay_dog_rigged_v1",
                "personality": "Caramelo expressivo",
            },
            {
                "name": "Bia",
                "subjectKind": "clay_bonequinho",
                "motionStyle": "skeletal_rig",
                "armature": True,
                "rig": "char_clay_bonequinho_v1",
                "personality": "Tutora atenciosa",
            },
        ],
        "staging": {"setting": "Sala clara", "floorZ": 0.0},
        "narrationCoverage": [
            {
                "phrase": "Se o seu cachorro não para de lamber a pata",
                "beatId": "s01",
                "visualAction": "Paçoca levanta a pata dianteira direita e lambe com a língua via ossos jaw e tongue_01/02",
            }
        ],
        "beats": [
            {
                "id": "s01",
                "tStart": 0.0,
                "tEnd": 3.0,
                "narration": "Se o seu cachorro não para de lamber a pata",
                "shows": "Paçoca levantando a pata vermelha e lambendo com a língua em close 3/4",
                "camera": {
                    "effect": "slow_push_in",
                    "target": "Pacoca",
                    "tStart": 0.0,
                    "tEnd": 3.0,
                    "purpose": "aproxima na lambida da pata para provar a dor logo no gancho",
                    "easing": "ease_in_out",
                    "intensity": 1.0,
                },
                "motion": {
                    "Pacoca": {
                        "role": "narrated",
                        "emotion": "incomodado",
                        "intent": "aliviar coceira na pata",
                        "attention": {"target": "front_paw_R"},
                        "actions": [
                            {
                                "clip": "pacoca_lick_paw_s01",
                                "technique": "skeletal_rig",
                                "what": "levanta pata dianteira direita e lambe com pescoço, cabeça e língua articulados",
                                "tStart": 0.2,
                                "tEnd": 2.8,
                                "why": "mostra literalmente o que a narração fala no gancho",
                            }
                        ],
                        "why": "mostra a dor real do cachorro",
                    },
                    "Bia": {
                        "role": "listener",
                        "emotion": "preocupada",
                        "intent": "observar o cachorro",
                        "attention": {"target": "Pacoca"},
                        "actions": [
                            {
                                "clip": "bia_head_tilt_s01",
                                "technique": "skeletal_rig",
                                "what": "inclina pescoço e cabeça olhando para o Paçoca com respiração suave na espinha",
                                "tStart": 0.4,
                                "tEnd": 2.6,
                                "why": "reação contida de quem observa",
                            }
                        ],
                        "why": "acompanha o incômodo do pet",
                    },
                },
            }
        ],
    }


class TestSkeletalAndNarrationCoverage(unittest.TestCase):
    def setUp(self):
        self.acting = _load_tool("validate-acting-map.py")
        from tsf.skeletal_coverage import check_skeletal_scene_report
        self.check_scene = check_skeletal_scene_report

    def test_valid_skeletal_and_covered_map_passes(self):
        errs = self.acting.validate_motion_map_v2(_valid_map())
        self.assertEqual(errs, [], errs)

    def test_living_being_without_skeletal_rig_fails(self):
        m = _valid_map()
        m["subjects"][0]["motionStyle"] = "object_transform"
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("2.0.8" in e and "skeletal_rig" in e for e in errs), errs)

    def test_living_being_object_transform_action_fails(self):
        m = _valid_map()
        m["beats"][0]["motion"]["Pacoca"]["actions"][0]["technique"] = "object_transform"
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("2.0.8" in e and "object_transform" in e for e in errs), errs)

    def test_missing_narration_coverage_fails(self):
        m = _valid_map()
        del m["narrationCoverage"]
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("narrationCoverage" in e for e in errs), errs)

    def test_narration_coverage_unknown_beat_fails(self):
        m = _valid_map()
        m["narrationCoverage"][0]["beatId"] = "s99"
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("s99" in e for e in errs), errs)

    def test_missing_beat_shows_fails(self):
        m = _valid_map()
        del m["beats"][0]["shows"]
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("'shows'" in e for e in errs), errs)

    def test_scene_audit_rejects_missing_armature_and_object_only_keyframes(self):
        ok = self.check_scene([{
            "name": "char_Pacoca_rig",
            "is_living": True,
            "has_armature": True,
            "bone_count": 30,
            "pose_bone_keyframes": 66,
            "object_keyframes": 0,
        }])
        self.assertEqual(ok, [])

        no_arm = self.check_scene([{
            "name": "Pacoca",
            "is_living": True,
            "has_armature": False,
            "bone_count": 0,
            "pose_bone_keyframes": 0,
            "object_keyframes": 12,
        }])
        self.assertTrue(any("Armature" in e for e in no_arm), no_arm)

        obj_only = self.check_scene([{
            "name": "char_Bia_rig",
            "is_living": True,
            "has_armature": True,
            "bone_count": 21,
            "pose_bone_keyframes": 0,
            "object_keyframes": 18,
        }])
        self.assertTrue(any("pose.bones" in e for e in obj_only), obj_only)


if __name__ == "__main__":
    unittest.main()
