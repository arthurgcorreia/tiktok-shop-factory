"""Testes da Biblioteca de Componentes 3D paramétricos (library/3d/ e tsf/library3d.py)."""
import importlib.util
import json
import os
import tempfile
import unittest

from tsf.library3d import (
    compose_spec,
    get_component,
    is_banned_identifier,
    list_components,
    load_registry,
    register_usage,
    resolve_params,
)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_validator():
    path = os.path.join(REPO, "tools", "validate-3d-library.py")
    spec = importlib.util.spec_from_file_location("validate_3d_library", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Test3DComponentLibrary(unittest.TestCase):
    def test_registry_validator_passes(self):
        mod = _load_validator()
        self.assertEqual(mod.check(), [])

    def test_seeded_components_present_and_non_banned(self):
        reg = load_registry()
        ids = {c["id"] for c in reg["components"]}
        self.assertIn("char_quadruped_dog_v1", ids)
        self.assertIn("set_living_room_diorama_v1", ids)
        self.assertIn("mat_real_product_card_v1", ids)
        self.assertIn("expr_catchlight_eyes_v1", ids)
        self.assertIn("anim_breathe_v1", ids)
        for comp in reg["components"]:
            self.assertFalse(is_banned_identifier(comp["id"]))
            self.assertFalse(is_banned_identifier(comp["module"]))
            self.assertFalse(is_banned_identifier(comp["entrypoint"]))

    def test_list_components_filters(self):
        sets = list_components(category="sets", status="ready")
        self.assertGreaterEqual(len(sets), 3)
        self.assertTrue(all(c["category"] == "sets" for c in sets))
        aura = list_components(tags=["aura"])
        self.assertTrue(any(c["id"] == "prop_sparkles_v1" for c in aura))
        with self.assertRaises(ValueError):
            list_components(category="invalida")

    def test_resolve_params_variants_and_overrides(self):
        p = resolve_params("char_quadruped_dog_v1", variant="caramelo_calor", overrides={"frames": 90})
        self.assertEqual(p["pose"], "lie_flat")
        self.assertEqual(p["mood"], "hot")
        self.assertTrue(p["panting"])
        self.assertEqual(p["frames"], 90)
        with self.assertRaises(ValueError):
            resolve_params("char_quadruped_dog_v1", variant="nao_existe")
        with self.assertRaises(ValueError):
            resolve_params("char_quadruped_dog_v1", overrides={"pose": "voando"})

    def test_compose_spec_and_ban_enforcement(self):
        plan = compose_spec([
            {"id": "set_living_room_diorama_v1", "variant": "sala_calor"},
            {"id": "char_quadruped_dog_v1", "variant": "caramelo_aliviado", "params": {"frames": 45}},
        ])
        self.assertEqual(len(plan), 2)
        self.assertEqual(plan[1]["params"]["frames"], 45)
        self.assertIn("eyes_catchlight", plan[1]["subComponents"])
        for bad in ("character3d_v1", "man-rigged", "human-muscles-rigged", "character_v2"):
            with self.assertRaises(ValueError):
                compose_spec([{"id": bad}])

    def test_register_usage_without_duplicating(self):
        with tempfile.TemporaryDirectory() as tmp:
            reg_copy = os.path.join(tmp, "registry.json")
            with open(reg_copy, "w", encoding="utf-8") as fh:
                json.dump(load_registry(), fh)
            c1 = register_usage("prop_mug_v1", "teste-video-3d-v1", save=True, registry_path=reg_copy)
            c2 = register_usage("prop_mug_v1", "teste-video-3d-v1", save=True, registry_path=reg_copy)
            self.assertEqual(c1["usedInVideos"].count("teste-video-3d-v1"), 1)
            self.assertEqual(c2["usedInVideos"].count("teste-video-3d-v1"), 1)
            loaded = get_component("prop_mug_v1", registry_path=reg_copy)
            self.assertIn("teste-video-3d-v1", loaded["usedInVideos"])

    def test_validator_rejects_banned_component(self):
        mod = _load_validator()
        reg = load_registry()
        reg["components"].append({
            "id": "char_old_bad",
            "name": "Proibido",
            "category": "characters",
            "module": "lib/blender/character3d.py",
            "entrypoint": "character_v2",
            "tags": ["proibido"],
            "params": {},
            "variants": {},
            "subComponents": [],
            "previewThumbnail": None,
            "usedInVideos": [],
            "status": "ready",
        })
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "registry.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(reg, fh)
            errs = mod.check(p)
            self.assertTrue(any("banida" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
