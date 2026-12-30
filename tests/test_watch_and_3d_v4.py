"""Testes do padrão 3D v4 (30/12/2026): /watch vendored, imagens oficiais do produto e check-3d-acting-and-grounding."""
import json, os, subprocess, sys, tempfile, unittest
from importlib.machinery import SourceFileLoader

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestWatchAnd3DV4(unittest.TestCase):
    def test_watch_skill_vendored_with_mit_license(self):
        self.assertTrue(os.path.isfile(os.path.join(REPO, "skills", "watch", "SKILL.md")))
        self.assertTrue(os.path.isfile(os.path.join(REPO, "skills", "watch", "LICENSE")))
        self.assertTrue(os.path.isfile(os.path.join(REPO, "skills", "watch", "scripts", "watch_local.py")))
        lic = open(os.path.join(REPO, "skills", "watch", "LICENSE"), encoding="utf-8").read()
        self.assertIn("MIT License", lic)

    def test_watch_command_synced(self):
        for rel in (
            os.path.join("docs", "commands", "watch.md"),
            os.path.join(".claude", "commands", "watch.md"),
            os.path.join(".claude", "skills", "watch", "SKILL.md"),
            os.path.join(".agents", "skills", "watch", "SKILL.md"),
            os.path.join(".cursor", "commands", "watch.md"),
            os.path.join(".gemini", "commands", "watch.toml"),
        ):
            self.assertTrue(os.path.isfile(os.path.join(REPO, rel)), f"falta {rel}")

    def test_acting_grounding_verify_cli(self):
        tool = os.path.join(REPO, "tools", "check-3d-acting-and-grounding.py")
        with tempfile.TemporaryDirectory() as tmp:
            ok_p = os.path.join(tmp, "ok.json")
            bad_p = os.path.join(tmp, "bad.json")
            json.dump({"ok": True, "shots": [{"shot": "s01"}], "errors": []}, open(ok_p, "w"))
            json.dump({"ok": False, "shots": [{"shot": "s01"}], "errors": ["flutuação"]}, open(bad_p, "w"))
            r_ok = subprocess.run([sys.executable, tool, "--verify", ok_p], capture_output=True, text=True)
            r_bad = subprocess.run([sys.executable, tool, "--verify", bad_p], capture_output=True, text=True)
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
            self.assertNotEqual(r_bad.returncode, 0)

    def test_new_v4_3d_delivery_requires_watch_review_and_forbids_product_video(self):
        mod = SourceFileLoader("validate_delivery_v4", os.path.join(REPO, "tools", "validate-delivery.py")).load_module()
        with tempfile.TemporaryDirectory() as tmp:
            slug_dir = os.path.join(tmp, "teste-v4-3d-v1")
            os.makedirs(slug_dir)
            src = os.path.join(REPO, "deliveries", "corda-pular-100dias-3d-v1")
            for name in ("cover.jpg", "video-web.mp4"):
                open(os.path.join(slug_dir, name), "wb").write(open(os.path.join(src, name), "rb").read())
            card = {
                "id": "teste-v4-3d-v1",
                "video": "video-web.mp4",
                "cover": "cover.jpg",
                "caption": "Teste novo #tiktokshopbrasil",
                "referenceUrl": "https://www.tiktok.com/@colchaz.home/video/7646156750726499602",
            }
            deliverable = {
                "slug": "teste-v4-3d-v1",
                "format": "3d-blender",
                "createdAt": "2026-12-30T06:00:00Z",
                "caption": card["caption"],
                "script": "Fala normal de teste.",
                "coverNotes": "Capa dedicada com foto real do produto e título limpo.",
                "productMediaSources": ["assets/product/vendedor.mp4"],
            }
            json.dump(card, open(os.path.join(slug_dir, "card.json"), "w"))
            json.dump(deliverable, open(os.path.join(slug_dir, "deliverable.json"), "w"))
            errs = mod.check_delivery(slug_dir)
            self.assertTrue(any("watch-review.md" in e for e in errs), errs)
            self.assertTrue(any("vídeo de produto" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
