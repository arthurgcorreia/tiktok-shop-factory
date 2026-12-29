import json
import os
import pathlib
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


class TestAuraDropStandard(unittest.TestCase):
    def test_curated_phonk_catalog(self):
        path = REPO / "config" / "aura_phonk_tracks.json"
        self.assertTrue(path.is_file(), "config/aura_phonk_tracks.json ausente")
        data = json.loads(path.read_text(encoding="utf-8"))
        tracks = data.get("tracks") or []
        self.assertGreaterEqual(len(tracks), 10)
        for t in tracks:
            self.assertTrue(t["audioUrl"].startswith("https://www.tiktok.com/music/"), t)
            self.assertTrue(t["audioLabel"].strip())
            self.assertTrue(t["artist"].strip())

    def test_tiktok_sans_font_and_license(self):
        self.assertTrue((REPO / "assets" / "fonts" / "TikTokSans" / "TikTokSans-Bold.ttf").is_file())
        self.assertTrue((REPO / "assets" / "fonts" / "TikTokSans" / "OFL.txt").is_file())

    def test_vendored_skills_no_parallel_rules_files(self):
        skills_dir = REPO / "skills" / "video-editing"
        self.assertTrue((skills_dir / "README.md").is_file())
        self.assertTrue((skills_dir / "pinned.json").is_file())
        for sub in ("ffmpeg-recipes", "beat-synced-edit", "aeon-music-video"):
            self.assertTrue((skills_dir / sub / "LICENSE").is_file(), f"LICENSE ausente em {sub}")
        forbidden = {"CLAUDE.md", "GEMINI.md", "AGENTS.md", ".cursorrules"}
        for root, _, files in os.walk(skills_dir):
            for fn in files:
                self.assertNotIn(fn, forbidden, f"arquivo paralelo proibido em skills/: {root}/{fn}")

    def test_validate_deliverable_aura_drop_rules(self):
        # Verify validate-deliverable.mjs accepts no-narration drop-aura with valid auraOverlay
        # and rejects colored/missing-stroke overlay
        val_script = str(REPO / "tools" / "validate-deliverable.mjs")
        with tempfile.TemporaryDirectory() as tmp:
            d = {
                "slug": "teste-aura-v1",
                "createdAt": "2026-12-29",
                "format": "2d-hyperframes",
                "editFormat": "drop-aura",
                "referenceUrl": "https://www.tiktok.com/@05gate/video/7724079424047516946",
                "audioUrl": "https://www.tiktok.com/music/METAMORPHOSIS-7034559994680379393",
                "audioLabel": "METAMORPHOSIS - INTERWORLD",
                "caption": "Quem entendeu já clicou. #tiktokshopbrasil #moto #capacete",
                "hashtagCounts": {"#tiktokshopbrasil": 100000, "#moto": 500000, "#capacete": 200000},
                "cartCta": "CAPACETE PEELS AQUI",
                "productRevealPct": 0.42,
                "socialProofUnavailable": True,
                "commentQuestion": "Qual cor você pegaria?",
                "voice": {"narration": False, "voiceId": None, "model": None},
                "auraOverlay": {
                    "centeredText": "Se você anda de moto todo dia, você tem que fazer isso",
                    "fontFamily": "TikTok Sans Bold",
                    "textColor": "#FFFFFF",
                    "strokeColor": "#000000",
                    "strokeWidth": 9,
                    "fixedCenter": True,
                    "singleOverlay": True,
                    "noProductExplanation": True,
                },
            }
            d["audio"] = {"mode": "music-only", "layers": [{"type": "music", "file": "musica.wav"}]}
            d["beatMap"] = {"fps": 30, "duration": 20.0, "beats": [i * 0.5 for i in range(40)], "dropTime": 8.5}
            d["auraTimeline"] = {"cuts": [2.0, 8.5], "effects": [{"type": "flash", "t": 8.5}]}
            d["productRevealPct"] = 8.5 / 20.0
            p = pathlib.Path(tmp) / "deliverable.json"
            p.write_text(json.dumps(d), encoding="utf-8")
            out_ok = subprocess.run(["node", val_script, tmp], capture_output=True, text=True)
            self.assertIn("ok    Aura Drop sem narração", out_ok.stdout)
            self.assertIn("ok    auraOverlay.textColor branco #FFFFFF", out_ok.stdout)
            self.assertIn("ok    auraOverlay.strokeColor contorno preto #000000", out_ok.stdout)
            self.assertNotIn("FALHA voz Will", out_ok.stdout)
            self.assertNotIn("FALHA modelo de voz", out_ok.stdout)

            # Now break auraOverlay (orange glow, no stroke, multiple overlays)
            d["auraOverlay"]["textColor"] = "#FF6600"
            d["auraOverlay"]["strokeWidth"] = 0
            d["auraOverlay"]["singleOverlay"] = False
            p.write_text(json.dumps(d), encoding="utf-8")
            out_bad = subprocess.run(["node", val_script, tmp], capture_output=True, text=True)
            self.assertEqual(out_bad.returncode, 1)
            self.assertIn("FALHA auraOverlay.textColor branco #FFFFFF", out_bad.stdout)
            self.assertIn("FALHA auraOverlay.strokeWidth >= 2 px", out_bad.stdout)
            self.assertIn("FALHA auraOverlay.singleOverlay = true", out_bad.stdout)


if __name__ == "__main__":
    unittest.main()
