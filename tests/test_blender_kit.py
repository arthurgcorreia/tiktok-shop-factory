"""Testes da biblioteca 3D v2 (clay3d, character3d, scene_kit3d, template e auditor)."""
import ast
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def _find_blender():
    b = os.environ.get("BLENDER_BIN")
    if b and os.path.isfile(b):
        return b
    for root in (REPO, os.path.dirname(os.path.dirname(REPO))):
        cand = os.path.join(root, ".tools", "blender-4.5.17-linux-x64", "blender")
        if os.path.isfile(cand):
            return cand
    return shutil.which("blender")


def _top_defs(rel_path):
    src = open(os.path.join(REPO, rel_path), encoding="utf-8").read()
    tree = ast.parse(src, filename=rel_path)
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


class BlenderKitAST(unittest.TestCase):
    def test_clay3d_exports_legacy_and_v2(self):
        defs = _top_defs(os.path.join("lib", "blender", "clay3d.py"))
        for fn in (
            "srgb", "new_scene", "sky_world", "flat_world", "studio_lights", "clay",
            "knit_clay", "image_cutout_mat", "assign", "smooth", "cube", "sphere",
            "cylinder", "floor", "fuzzy_pill", "add_fuzz", "fiber_tube", "metaball_blob",
            "key_meta", "cross_section", "camera", "move", "key", "orbit", "pop_in", "spin", "render",
            # 3D v2
            "clay_textured", "tile_mat", "wood_mat", "metal_mat", "glass_mat", "emissive_mat",
            "lighting_preset", "cam_dolly_arc", "cam_micro_shake", "bounce_in", "pulse_scale", "float_bob",
        ):
            self.assertIn(fn, defs, "clay3d.py sem " + fn)

    def test_character3d_exports_legacy_and_v2(self):
        defs = _top_defs(os.path.join("lib", "blender", "character3d.py"))
        for fn in (
            "character_mats", "person", "hold_front", "shake",
            "character_v2_mats", "character_v2", "set_expression", "set_pose",
            "animate_blink", "animate_breathe", "animate_talk",
        ):
            self.assertIn(fn, defs, "character3d.py sem " + fn)

    def test_scene_kit3d_exports(self):
        defs = _top_defs(os.path.join("lib", "blender", "scene_kit3d.py"))
        for fn in (
            "env_bathroom", "env_cafe_date", "env_living_room", "env_bedroom", "env_studio_stage",
            "gauge_3d", "timer_3d", "progress_bar_3d", "badge_check_3d", "badge_x_3d",
            "magnifier_ring_3d", "split_divider_3d", "cutaway_slab_3d", "water_jet_3d",
            "particle_burst_3d", "hero_product_stage",
            "prop_plant", "prop_mug", "prop_mirror", "prop_toothbrush", "prop_toothpick",
            "prop_gear", "prop_piston_pump", "prop_heart_3d", "prop_sweat_drop",
            "prop_stink_waves", "prop_sparkles",
        ):
            self.assertIn(fn, defs, "scene_kit3d.py sem " + fn)

    def test_template_supports_s_cover_and_imports_kit(self):
        src = open(os.path.join(REPO, "templates", "blender-3d-explainer", "scenes_template.py"), encoding="utf-8").read()
        ast.parse(src)
        self.assertIn("scene_kit3d as SK", src)
        self.assertIn("character3d as P3", src)
        self.assertIn("s_cover", src)
        self.assertIn("hero_product_stage", src)

    def test_audit_script_flags_simple_and_passes_rich(self):
        from importlib.machinery import SourceFileLoader
        mod = SourceFileLoader("audit_3d", os.path.join(REPO, "tools", "audit-3d-scene.py")).load_module()
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad_3d.py")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("def s01():\n    # TODO_AGENT\n    C.sphere((0,0,0), 1)\n")
            errs, _, _ = mod.audit_file(bad)
            self.assertTrue(any("TODO_AGENT" in e for e in errs), errs)
            self.assertTrue(any("poucos shots" in e for e in errs), errs)
            self.assertTrue(any("s01" in e for e in errs), errs)

            good = os.path.join(tmp, "good_3d.py")
            lines = ["import scene_kit3d as SK, character3d as P3"]
            for i in range(1, 13):
                lines.append(
                    f"def s{i:02d}():\n"
                    "    SK.env_bathroom(C)\n"
                    "    ch = P3.character_v2(C)\n"
                    "    SK.gauge_3d(C, (1,0,2))\n"
                    "    EVF('appear', 1, 'cena')\n"
                    "    camera((0,-6,2),(0,0,2),(0,-5,2),(0,0,2))\n"
                )
            lines.append("def s_cover():\n    SK.env_studio_stage(C)\n")
            with open(good, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            errs, warns, info = mod.audit_file(good)
            self.assertEqual(errs, [], errs)
            self.assertEqual(info["shots"], 12)
            self.assertTrue(info["hasCoverFn"])


class BlenderKitSmoke(unittest.TestCase):
    def test_blender_renders_v2_kit_frame(self):
        bl = _find_blender()
        if not bl:
            self.skipTest("Blender indisponível neste ambiente")
        with tempfile.TemporaryDirectory() as tmp:
            out_png = os.path.join(tmp, "smoke.png")
            script = os.path.join(tmp, "smoke.py")
            lib_dir = os.path.join(REPO, "lib", "blender")
            with open(script, "w", encoding="utf-8") as f:
                f.write(
                    f"import sys, math\nsys.path.insert(0, {lib_dir!r})\n"
                    "import clay3d as C, character3d as P3, scene_kit3d as SK\n"
                    "C.new_scene(10, res=(180, 320), samples=2, engine='CYCLES')\n"
                    "C.sky_world((0.5, 0.8, 1.0), (0.9, 0.96, 1.0))\n"
                    "SK.env_bathroom(C)\n"
                    "ch = P3.character_v2(C, (-0.8, 0.2, 0.0), beard=True, watch=True)\n"
                    "P3.set_expression(C, ch, 'big_smile', 1)\n"
                    "P3.set_pose(C, ch, 'thumbs_up', 1)\n"
                    "SK.gauge_3d(C, (1.2, 0.0, 2.8), val0=0.2, val1=0.9, f0=1, f1=10)\n"
                    "SK.prop_heart_3d(C, (0.0, -0.3, 3.8), s=0.35)\n"
                    "C.lighting_preset('bathroom_clean', target=(0, 0.4, 2.0))\n"
                    "C.camera((0.0, -5.8, 2.5), (0.0, 0.5, 2.1), lens=42)\n"
                    f"sc = C.bpy.context.scene\nsc.frame_set(5)\nsc.render.filepath = {out_png!r}\n"
                    "C.bpy.ops.render.render(write_still=True)\n"
                )
            proc = subprocess.run([bl, "-b", "--factory-startup", "-P", script], capture_output=True, text=True, timeout=180)
            self.assertEqual(proc.returncode, 0, proc.stdout[-1000:] + proc.stderr[-1000:])
            self.assertTrue(os.path.isfile(out_png) and os.path.getsize(out_png) > 1000)


if __name__ == "__main__":
    unittest.main()
