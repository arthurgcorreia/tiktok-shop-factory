"""Regra 2.0.7: sem animacao/camera repetida e CTA gritada por personagem."""
import copy
import importlib.util
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name):
    path = os.path.join(REPO, "tools", name)
    spec = importlib.util.spec_from_file_location(name.replace("-", "_").replace(".py", ""), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _beat(bid, effect, clip_a, clip_b, t0):
    return {
        "id": bid, "tStart": t0, "tEnd": t0 + 2.0,
        "camera": {"effect": effect, "target": "Ana", "tStart": t0, "tEnd": t0 + 2.0,
                   "purpose": "efeito proprio deste beat", "easing": "ease_in_out", "intensity": 1.0},
        "motion": {
            "Ana": {"role": "speaker", "emotion": "assustada", "intent": "avisar",
                    "attention": {"target": "camera"},
                    "actions": [{"clip": clip_a, "technique": "gesture", "what": "gesto proprio do beat",
                                 "tStart": t0 + 0.2, "tEnd": t0 + 1.2, "why": "marca a fala"}],
                    "rest": "respira", "why": "acao do beat"},
            "Bia": {"role": "listener", "emotion": "atenta", "intent": "ouvir",
                    "actions": [{"clip": clip_b, "technique": "reaction", "what": "reacao contida",
                                 "tStart": t0 + 0.4, "tEnd": t0 + 1.4, "why": "escuta"}],
                    "why": "ouve"},
        },
    }


def _map():
    effects = ["slow_push_in", "orbit_subtle", "whip_transition", "tilt_reveal", "dolly_out_reveal", "pan_truck"]
    beats = []
    for i, effect in enumerate(effects):
        beats.append(_beat(f"s{i+1:02d}", effect, f"ana_{i}", f"bia_{i}", i * 2.0))
    return {
        "schemaVersion": "2.0",
        "slug": "variedade-3d",
        "fps": 30,
        "castFormat": "clay_bonequinhos",
        "isolatedPlanningContext": {"isolated": True, "inputsUsed": ["script.json"], "notes": "contexto limpo"},
        "subjects": [
            {"name": "Ana", "subjectKind": "clay_bonequinho", "motionStyle": "simple_rig", "personality": "apressada"},
            {"name": "Bia", "subjectKind": "clay_bonequinho", "motionStyle": "simple_rig", "personality": "calma"},
        ],
        "staging": {"setting": "sala", "floorZ": 0.0},
        "beats": beats,
    }


class TestVarietyCta(unittest.TestCase):
    def setUp(self):
        self.acting = _load("validate-acting-map.py")
        self.story = _load("validate-story.py")

    def test_varied_map_passes(self):
        errs = self.acting.validate_motion_map_v2(_map())
        self.assertEqual([e for e in errs if "2.0.7" in e], [], errs)

    def test_adjacent_camera_repeat_fails(self):
        m = _map()
        m["beats"][1]["camera"]["effect"] = m["beats"][0]["camera"]["effect"]
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("mesmo efeito de camera" in e for e in errs), errs)

    def test_near_camera_repeat_fails(self):
        m = _map()
        m["beats"][2]["camera"]["effect"] = m["beats"][0]["camera"]["effect"]
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("mesmo efeito de camera" in e for e in errs), errs)

    def test_dominant_camera_effect_fails(self):
        m = _map()
        for i in (0, 3, 5):
            m["beats"][i]["camera"]["effect"] = "zoom_punch"
        # keep distance > 2 between repeats so dominance is the issue
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("domina" in e or "distintos" in e for e in errs), errs)

    def test_back_to_back_clip_fails(self):
        m = _map()
        m["beats"][1]["motion"]["Ana"]["actions"][0]["clip"] = m["beats"][0]["motion"]["Ana"]["actions"][0]["clip"]
        errs = self.acting.validate_motion_map_v2(m)
        self.assertTrue(any("clip" in e and "2.0.7" in e for e in errs), errs)

    def test_cta_calm_narrator_fails(self):
        from tsf.variety_cta import check_cta
        errs = check_cta({
            "delivery": "calmo",
            "speaker": "narrador",
            "line": "Toca em enxaguante aqui embaixo.",
            "acting": "narrador calmo",
            "voice": {"intensity": "normal", "emotion": "neutro", "volume": "normal"},
        }, "story.json")
        self.assertTrue(errs)

    def test_cta_shouted_character_passes(self):
        from tsf.variety_cta import check_cta
        errs = check_cta({
            "delivery": "grito_desesperado",
            "speaker": "Chiclete",
            "speakerKind": "character",
            "line": "Corre, pega o enxaguante no carrinho!",
            "acting": "grita assustado e desesperado",
            "voice": {"intensity": "grito", "emotion": "assustado desesperado", "volume": "mais_alto"},
        }, "story.json")
        self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main()
