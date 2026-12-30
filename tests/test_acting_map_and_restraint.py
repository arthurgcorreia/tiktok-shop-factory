"""Testes do contrato isolado acting-map.json e das travas contra convulsão/jitter (30/12/2026)."""
import os
import unittest
from importlib.machinery import SourceFileLoader

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _valid_acting_map():
    return {
        "schemaVersion": "1.0",
        "slug": "teste-casal-3d",
        "fps": 30,
        "isolatedPlanningContext": {
            "isolated": True,
            "inputsUsed": ["timeline.json", "characters", "staging"],
            "notes": "Planejado em contexto limpo apenas com roteiro, personagens e staging.",
        },
        "characters": [
            {"name": "Leo", "rig": "snow", "defaultRestPose": "rest_lap", "personality": "Descontraído e tentando desconversar"},
            {"name": "Bia", "rig": "rain", "defaultRestPose": "rest_lap", "personality": "Direta, expressiva e irônica"},
        ],
        "staging": {
            "setting": "Quarto aconchegante na beira da cama",
            "floorZ": 0.0,
            "minCharacterSpacingMeters": 0.96,
            "positions": {"Leo": [-0.48, -0.04, 0.0], "Bia": [0.48, -0.04, 0.0]},
        },
        "beats": [
            {
                "id": "line_02",
                "tStart": 0.15,
                "tEnd": 4.45,
                "speaker": "Leo",
                "lineText": "Calma, amor, é só meu lençol... esquece isso e vem cá!",
                "acting": {
                    "Leo": {
                        "role": "speaker",
                        "emotion": "desconcertado tentando acalmar",
                        "intent": "minimizar o problema do lençol e trazer Bia de volta pro clima",
                        "gaze": {"target": "Bia", "worldPoint": [0.35, -0.9, 1.18], "startSec": 0.15, "endSec": 4.45, "why": "mantém contato visual buscando aprovação"},
                        "face": {"expression": "awkward_plead", "intensity": 0.85, "brows": "levemente erguidas em pedido", "blinks": "piscadas calmas", "why": "tenta parecer tranquilo"},
                        "head": {"action": "leve inclinação para Bia", "yawDeg": 12, "pitchDeg": 2, "startSec": 0.15, "endSec": 4.45, "why": "fala diretamente com ela"},
                        "torso": {"action": "leve inclinação para frente", "leanDeg": 4, "yawDeg": 8, "why": "busca proximidade"},
                        "arms": {
                            "restPose": "rest_lap",
                            "gesturePreset": "gesture_calm_open",
                            "emphasisBeats": [
                                {"tStart": 0.4, "tApex": 0.95, "tEnd": 1.65, "preset": "gesture_calm_open", "why": "abre as mãos suavemente ao dizer 'Calma, amor'"},
                            ],
                            "startSec": 0.15,
                            "endSec": 4.45,
                            "why": "um gesto contido na ênfase e retorno ao colo",
                        },
                        "hands": {"action": "relaxadas abertas", "curl": 0.30, "why": "postura acolhedora sem rigidez"},
                        "why": "Léo tenta acalmar o clima sem exagerar nos gestos",
                    },
                    "Bia": {
                        "role": "listener",
                        "emotion": "cética e desconfiada",
                        "intent": "avaliar a desculpa dele sem interromper ainda",
                        "gaze": {"target": "Leo", "worldPoint": [-0.35, -0.9, 1.24], "startSec": 0.15, "endSec": 4.45, "why": "encara Léo julgando a desculpa"},
                        "face": {"expression": "skeptical", "intensity": 0.85, "brows": "uma sobrancelha erguida", "blinks": "piscada lenta", "why": "mostra descrença silenciosa"},
                        "head": {"action": "micro-inclinação lateral", "yawDeg": -12, "pitchDeg": -2, "rollDeg": 5, "startSec": 0.15, "endSec": 4.45, "why": "reação sutil de quem não comprou a desculpa"},
                        "torso": {"action": "ereta e calma", "leanDeg": -2, "yawDeg": -8, "why": "mantém distância sutil"},
                        "arms": {"restPose": "rest_lap", "gesturePreset": "rest_lap", "emphasisBeats": [], "startSec": 0.15, "endSec": 4.45, "why": "ouvinte permanece calma com braços no colo"},
                        "hands": {"action": "pousadas no colo", "curl": 0.34, "why": "repouso natural"},
                        "why": "Bia escuta em silêncio calmo antes de cortar",
                    },
                },
            }
        ],
    }


class TestActingMapAndRestraint(unittest.TestCase):
    def setUp(self):
        self.val = SourceFileLoader("validate_acting_map", os.path.join(REPO, "tools", "validate-acting-map.py")).load_module()

    def test_valid_acting_map_passes(self):
        errs = self.val.validate_acting_map(_valid_acting_map())
        self.assertEqual(errs, [], errs)

    def test_listener_with_active_arm_gesture_fails(self):
        bad = _valid_acting_map()
        bad["beats"][0]["acting"]["Bia"]["arms"]["gesturePreset"] = "gesture_disbelief_one_hand"
        errs = self.val.validate_acting_map(bad)
        self.assertTrue(any("ouvinte (listener)" in e for e in errs), errs)

    def test_missing_listener_character_in_beat_fails(self):
        bad = _valid_acting_map()
        del bad["beats"][0]["acting"]["Bia"]
        errs = self.val.validate_acting_map(bad)
        self.assertTrue(any("Bia" in e for e in errs), errs)

    def test_non_isolated_planning_fails(self):
        bad = _valid_acting_map()
        bad["isolatedPlanningContext"]["isolated"] = False
        errs = self.val.validate_acting_map(bad)
        self.assertTrue(any("isolatedPlanningContext" in e for e in errs), errs)

    def test_joint_limits_and_eye_clamps_exist(self):
        mocap = SourceFileLoader("mocap_retarget_v1", os.path.join(REPO, "library", "3d", "animations", "mocap_retarget_v1.py")).load_module()
        facial = SourceFileLoader("facial_acting_v1", os.path.join(REPO, "library", "3d", "animations", "facial_acting_v1.py")).load_module()
        self.assertIn("hand_l", mocap.JOINT_LIMITS_RAD)
        self.assertLessEqual(mocap.JOINT_LIMITS_RAD["hand_l"][0], 0.45)
        self.assertTrue(hasattr(mocap, "apply_acting_map_body"))
        self.assertTrue(hasattr(mocap, "ground_character_feet"))
        self.assertTrue(hasattr(facial, "clamp_eye_bones"))
        self.assertTrue(hasattr(facial, "apply_acting_map_face"))


if __name__ == "__main__":
    unittest.main()
