"""Testes das correções de animação mocap, lip-sync por fonemas, limpeza espectral de áudio e banimento de risadas."""
import os, unittest
from importlib.machinery import SourceFileLoader

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class TestMocapAudioAndLipsync(unittest.TestCase):
    def test_clean_narration_rejects_laughter(self):
        mod = SourceFileLoader("clean_narration", os.path.join(REPO, "tools", "clean-narration-audio.py")).load_module()
        bad_script = {
            "voiceSegments": [
                {"id": "s1", "text": "[laughs] Oi tudo bem?", "intonation": "normal"},
                {"id": "s2", "text": "Hahaha isso é demais", "intonation": "normal"},
                {"id": "s3", "text": "Calma amor", "intonation": "Rindo sem graça"},
            ]
        }
        errs = mod.validate_script_no_laughter(bad_script)
        self.assertGreaterEqual(len(errs), 3, errs)
        good_script = {
            "voiceSegments": [
                {"id": "s1", "text": "Vem cá, gato... peraí! Que lixa é essa na sua cama?!", "intonation": "Começa provocante e corta em choque"},
            ]
        }
        self.assertEqual(mod.validate_script_no_laughter(good_script), [])

    def test_ptbr_viseme_mapping(self):
        mod = SourceFileLoader("facial_acting_v1", os.path.join(REPO, "library", "3d", "animations", "facial_acting_v1.py")).load_module()
        self.assertIn("BMP", mod.word_to_visemes_pt("bolinha"))
        self.assertIn("OU", mod.word_to_visemes_pt("roubou"))
        self.assertIn("AA", mod.word_to_visemes_pt("cama"))
        self.assertIn("FV", mod.word_to_visemes_pt("vó"))

    def test_mocap_catalog_conversational_only_and_licensed(self):
        mod = SourceFileLoader("mocap_retarget_v1", os.path.join(REPO, "library", "3d", "animations", "mocap_retarget_v1.py")).load_module()
        self.assertGreaterEqual(len(mod.CLIP_CATALOG), 12)
        for cid, meta in mod.CLIP_CATALOG.items():
            self.assertIn(meta["license"], ("CC0-1.0", "CMU-Mocap-Free-Commercial"))
            for banned in ("hit", "punch", "sword", "death"):
                self.assertNotIn(banned, cid.lower())

    def test_acting_grounding_measures_def_bones_and_renders_dir(self):
        src = open(os.path.join(REPO, "tools", "check-3d-acting-and-grounding.py"), encoding="utf-8").read()
        self.assertIn("def-", src)
        self.assertIn("armDeformMotionEnergy", src)
        self.assertIn("MAX_ARM_ENERGY_PER_SEC", src)
        self.assertIn("MAX_LISTENER_ARM_ENERGY_PER_SEC", src)
        self.assertIn("MAX_WRIST_ANGLE_DEG", src)
        self.assertIn("MAX_EYE_ANGLE_DEG", src)
        self.assertIn("--renders-dir", src)

if __name__ == "__main__":
    unittest.main()
