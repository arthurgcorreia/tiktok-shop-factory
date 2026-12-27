"""Testes da biblioteca 3D v3 (clay_studio3d, diorama3d, clay_actor3d, template e auditor)."""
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
            "clay_textured", "tile_mat", "wood_mat", "metal_mat", "glass_mat", "emissive_mat",
            "lighting_preset", "cam_dolly_arc", "cam_micro_shake", "bounce_in", "pulse_scale", "float_bob",
        ):
            self.assertIn(fn, defs, "clay3d.py sem " + fn)

    def test_clay_studio3d_exports(self):
        defs = _top_defs(os.path.join("lib", "blender", "clay_studio3d.py"))
        for fn in (
            "srgb", "apply_color_management", "configure_cycles", "clear_scene",
            "mat_pbr", "mat_image_card", "mat_tile_floor", "add_box", "add_sphere",
            "add_cyl", "add_capsule", "add_image_plane", "setup_camera", "move_camera",
            "set_world_and_lights", "add_heat_waves", "add_sparkles", "add_thermal_arrow",
            "real_product_plane", "hero_photo_stage",
        ):
            self.assertIn(fn, defs, "clay_studio3d.py sem " + fn)

    def test_diorama3d_exports(self):
        defs = _top_defs(os.path.join("lib", "blender", "diorama3d.py"))
        for fn in (
            "build_interior", "furnish_living", "build_furnished_diorama",
            "prop_armchair", "prop_standing_fan", "prop_thermometer", "prop_plant",
        ):
            self.assertIn(fn, defs, "diorama3d.py sem " + fn)
        src = open(os.path.join(REPO, "lib", "blender", "diorama3d.py"), encoding="utf-8").read()
        self.assertNotIn("DioramaHuman", src)
        self.assertNotIn("add_stylized_diorama_human", src)

    def test_clay_actor3d_exports(self):
        defs = _top_defs(os.path.join("lib", "blender", "clay_actor3d.py"))
        for fn in (
            "actor_mats", "add_catchlight_eyes", "animate_breathe", "animate_idle_head",
            "animate_wag", "build_quadruped",
        ):
            self.assertIn(fn, defs, "clay_actor3d.py sem " + fn)

    def test_scene_kit3d_exports(self):
        defs = _top_defs(os.path.join("lib", "blender", "scene_kit3d.py"))
        for fn in (
            "env_bathroom", "env_cafe_date", "env_living_room", "env_bedroom", "env_studio_stage",
            "gauge_3d", "timer_3d", "hero_product_stage", "prop_sparkles",
        ):
            self.assertIn(fn, defs, "scene_kit3d.py sem " + fn)

    def test_template_supports_s_cover_and_v3_kit(self):
        src = open(os.path.join(REPO, "templates", "blender-3d-explainer", "scenes_template.py"), encoding="utf-8").read()
        ast.parse(src)
        self.assertIn("clay_studio3d as CS", src)
        self.assertIn("diorama3d as DR", src)
        self.assertIn("clay_actor3d as CA", src)
        self.assertNotIn("character3d as P3", src)
        self.assertIn("s_cover", src)
        self.assertIn("hero_product_stage", src)
        self.assertIn("apply_color_management", src)

    def test_audit_script_flags_simple_banned_and_passes_rich(self):
        from importlib.machinery import SourceFileLoader
        mod = SourceFileLoader("audit_3d", os.path.join(REPO, "tools", "audit-3d-scene.py")).load_module()
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad_3d.py")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("def s01():\n    # TODO_AGENT\n    C.sphere((0,0,0), 1)\n")
            errs, _, _ = mod.audit_file(bad)
            self.assertTrue(any("TODO_AGENT" in e for e in errs), errs)
            self.assertTrue(any("poucos shots" in e for e in errs), errs)

            banned = os.path.join(tmp, "banned_3d.py")
            lines = ["import clay_studio3d as CS, diorama3d as DR, clay_actor3d as CA"]
            for i in range(1, 13):
                lines.append(
                    f"def s{i:02d}():\n"
                    "    DR.build_furnished_diorama()\n"
                    "    CA.build_quadruped()\n"
                    "    CS.add_sparkles((0,0,0))\n"
                    "    EVF('appear', 1, 'cena')\n"
                    "    cam_look((0,-2,1),(0,0,0.4))\n"
                )
            lines.append("def s_cover():\n    DR.build_interior()\n")
            lines.append("P3.character_v2(C)\n")
            with open(banned, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            errs, _, _ = mod.audit_file(banned)
            self.assertTrue(any("character_v2" in e for e in errs), errs)

            good = os.path.join(tmp, "good_3d.py")
            lines = ["import clay_studio3d as CS, diorama3d as DR, clay_actor3d as CA, scene_kit3d as SK"]
            for i in range(1, 13):
                lines.append(
                    f"def s{i:02d}():\n"
                    "    studio_shot('cool')\n"
                    "    diorama('cool')\n"
                    "    actor(pose='sit')\n"
                    "    CS.add_sparkles((0,0,0.1))\n"
                    "    real_product(ROOT + '/assets/cutout/produto.png')\n"
                    "    EVF('appear', 1, 'cena')\n"
                    "    cam_look((0,-2.4,0.8),(0,0,0.35))\n"
                )
            lines.append("def s_cover():\n    diorama('hot')\n    actor()\n")
            with open(good, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            errs, warns, info = mod.audit_file(good)
            self.assertEqual(errs, [], errs)
            self.assertEqual(info["shots"], 12)
            self.assertTrue(info["hasCoverFn"])
            self.assertEqual(info["standard"], "3d-v3-diorama")


class OverlayKaraoke(unittest.TestCase):
    def test_karaoke_chunks_and_draw(self):
        sys.path.insert(0, os.path.join(REPO, "lib", "blender"))
        import overlay_lib as O
        words = [
            {"word": "Eu", "start": 0.0, "end": 0.2},
            {"word": "tô", "start": 0.2, "end": 0.4},
            {"word": "derretendo.", "start": 0.4, "end": 0.8},
            {"word": "Olha", "start": 1.0, "end": 1.2},
        ]
        chunks = O.karaoke_chunks(words)
        self.assertGreaterEqual(len(chunks), 2)
        from PIL import Image
        im = Image.new("RGBA", (1080, 1920), (40, 80, 120, 255))
        O.draw_karaoke(im, chunks, 0.3)
        O.draw_cart_badge(im, "TAPETE GELADO AQUI", 0.4)
        self.assertEqual(im.size, (1080, 1920))


class BlenderKitSmoke(unittest.TestCase):
    def test_blender_renders_v3_diorama_frame(self):
        bl = _find_blender()
        if not bl:
            self.skipTest("Blender indisponível neste ambiente")
        with tempfile.TemporaryDirectory() as tmp:
            out_png = os.path.join(tmp, "smoke.png")
            photo = os.path.join(tmp, "produto.png")
            from PIL import Image
            Image.new("RGBA", (64, 64), (80, 160, 220, 255)).save(photo)
            script = os.path.join(tmp, "smoke.py")
            lib_dir = os.path.join(REPO, "lib", "blender")
            with open(script, "w", encoding="utf-8") as f:
                f.write(
                    f"import sys, math\nsys.path.insert(0, {lib_dir!r})\n"
                    "import clay_studio3d as CS, diorama3d as DR, clay_actor3d as CA\n"
                    "CS.clear_scene(samples=2, res=(180, 320), fps=30, frames=8)\n"
                    "CS.set_world_and_lights('cool')\n"
                    "root = DR.build_furnished_diorama(mood='cool', frames=8, fan_spin=True, mercury_high=False)\n"
                    "CA.build_quadruped(loc=(-0.1, 0.0, 0.0), pose='sit', mood='cool', frames=8, wag=True)\n"
                    f"CS.real_product_plane({photo!r}, width=0.9, loc=(0.15, 0.1, 0.02))\n"
                    "CS.add_sparkles((0.1, 0.0, 0.05), count=4, frames=8)\n"
                    "cam, tgt = CS.setup_camera((0.0, -2.5, 0.9), (0.0, 0.0, 0.35), lens=38.0, dof_dist=2.4)\n"
                    "CS.move_camera(cam, tgt, [(1, (0.0, -2.55, 0.92), (0.0, 0.0, 0.35)), (8, (0.08, -2.25, 0.82), (0.02, 0.0, 0.32))])\n"
                    f"sc = CS.bpy.context.scene\nsc.frame_set(4)\nsc.render.filepath = {out_png!r}\n"
                    "sc.render.resolution_x, sc.render.resolution_y = 180, 320\n"
                    "CS.bpy.ops.render.render(write_still=True)\n"
                )
            proc = subprocess.run([bl, "-b", "--factory-startup", "-P", script], capture_output=True, text=True, timeout=240)
            self.assertEqual(proc.returncode, 0, proc.stdout[-1500:] + proc.stderr[-1500:])
            self.assertTrue(os.path.isfile(out_png) and os.path.getsize(out_png) > 1000)


if __name__ == "__main__":
    unittest.main()
