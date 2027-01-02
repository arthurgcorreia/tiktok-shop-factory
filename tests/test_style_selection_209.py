import json
import os
import tempfile
import unittest

from tsf.style_selection import (
    REPO_ROOT,
    compute_weighted_score,
    validate_style_choice,
    validate_style_library,
)


def _valid_choice():
    s1 = {"product_fit": 5, "hook_strength": 5, "product_clarity": 4, "production_cost_risk": 5, "recent_variety": 4, "feedback_history": 4}
    s2 = {"product_fit": 4, "hook_strength": 4, "product_clarity": 4, "production_cost_risk": 5, "recent_variety": 3, "feedback_history": 5}
    s3 = {"product_fit": 3, "hook_strength": 4, "product_clarity": 3, "production_cost_risk": 4, "recent_variety": 5, "feedback_history": 4}
    return {
        "schemaVersion": "1.0",
        "slug": "teste-estilo-3d-v1",
        "productCategory": "skincare",
        "selectedStyle": "maquete-diorama-explicativo",
        "justification": "O produto atua nas camadas da pele e o diorama explica o mecanismo visualmente sem repetir o estilo da última entrega.",
        "recentDeliveriesChecked": ["barbeador-luatek-daling-3d-v1", "probiotico-brightpet-caes-3d-v2"],
        "feedbackConsulted": True,
        "pacingPlan": {
            "targetShotSecondsMin": 1.4,
            "targetShotSecondsMax": 2.4,
            "sceneChangeBeforeSeconds": 12
        },
        "lightingPlan": {
            "threePointLighting": True,
            "notes": "Key quente no rosto, fill suave e rim azulado recortando o bonequinho do fundo."
        },
        "candidates": [
            {"styleId": "maquete-diorama-explicativo", "scores": s1, "weightedScore": compute_weighted_score(s1), "notes": "Mostra a camada da pele sendo limpa passo a passo."},
            {"styleId": "clay-bonequinhos-cotidiano", "scores": s2, "weightedScore": compute_weighted_score(s2), "notes": "Bom mas usado na maioria das entregas recentes."},
            {"styleId": "desafio-curiosidade-absurda", "scores": s3, "weightedScore": compute_weighted_score(s3), "notes": "Gancho forte mas menos claro no mecanismo."}
        ]
    }


class TestStyleSelection209(unittest.TestCase):
    def test_library_is_valid(self):
        self.assertEqual(validate_style_library(REPO_ROOT), [])

    def test_valid_choice_passes(self):
        self.assertEqual(validate_style_choice(_valid_choice(), repo=REPO_ROOT), [])

    def test_wrong_weighted_score_fails(self):
        data = _valid_choice()
        data["candidates"][0]["weightedScore"] = 50.0
        errs = validate_style_choice(data, repo=REPO_ROOT)
        self.assertTrue(any("diverge do cálculo" in e for e in errs), errs)

    def test_non_winner_without_override_fails(self):
        data = _valid_choice()
        data["selectedStyle"] = "desafio-curiosidade-absurda"
        errs = validate_style_choice(data, repo=REPO_ROOT)
        self.assertTrue(any("overrideReason" in e for e in errs), errs)

    def test_non_winner_with_override_passes(self):
        data = _valid_choice()
        data["selectedStyle"] = "desafio-curiosidade-absurda"
        data["overrideReason"] = "Pedido explícito do Arthur na Fila para testar formato de desafio."
        self.assertEqual(validate_style_choice(data, repo=REPO_ROOT), [])

    def test_needs_components_without_plan_fails(self):
        data = _valid_choice()
        s = {"product_fit": 5, "hook_strength": 5, "product_clarity": 5, "production_cost_risk": 5, "recent_variety": 5, "feedback_history": 5}
        data["candidates"][0] = {
            "styleId": "chibi-escalada-comica",
            "scores": s,
            "weightedScore": compute_weighted_score(s),
            "notes": "Escalada cômica perfeita para constrangimento no encontro."
        }
        data["selectedStyle"] = "chibi-escalada-comica"
        errs = validate_style_choice(data, repo=REPO_ROOT)
        self.assertTrue(any("missingComponentsPlan" in e for e in errs), errs)
        data["missingComponentsPlan"] = ["Construir expr_eyelids_rig_v1 e light_three_point_rim_v1 em library/3d/"]
        self.assertEqual(validate_style_choice(data, repo=REPO_ROOT), [])

    def test_slow_pacing_and_late_scene_change_fail(self):
        data = _valid_choice()
        data["pacingPlan"]["targetShotSecondsMax"] = 4.5
        data["pacingPlan"]["sceneChangeBeforeSeconds"] = 22
        errs = validate_style_choice(data, repo=REPO_ROOT)
        self.assertTrue(any("3.0s" in e for e in errs), errs)
        self.assertTrue(any("<= 15s" in e for e in errs), errs)

    def test_validate_delivery_requires_style_choice_on_new_3d(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "validate_delivery_mod",
            os.path.join(REPO_ROOT, "tools", "validate-delivery.py"),
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "novo-produto-3d-v1")
            os.makedirs(folder)
            with open(os.path.join(folder, "deliverable.json"), "w", encoding="utf-8") as f:
                json.dump({"format": "3d-blender", "createdAt": "2027-01-02T12:00:00Z"}, f)
            errs = mod.check_delivery(folder)
            self.assertTrue(any("contracts/style-choice.json" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
