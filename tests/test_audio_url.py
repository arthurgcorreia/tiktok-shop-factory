"""audioUrl / audioLabel opcionais na entrega, com retrocompatibilidade."""
import json
import os
import shutil
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from tsf.audio_link import (
    extract_tiktok_audio,
    is_tiktok_audio_url,
    validate_optional_audio,
)
from tsf.edit_format import (
    duration_window,
    edit_format_of,
    product_reveal_window,
    reveal_ok,
)


class AudioUrlHelpers(unittest.TestCase):
    def test_accepts_tiktok_audio_urls(self):
        self.assertTrue(is_tiktok_audio_url("https://www.tiktok.com/music/original-sound-7123456789012345678"))
        self.assertTrue(is_tiktok_audio_url("https://vt.tiktok.com/ZSGHyBnoP/"))
        self.assertTrue(is_tiktok_audio_url("https://www.tiktok.com/t/ZTAbcdef/"))
        self.assertTrue(is_tiktok_audio_url("https://www.tiktok.com/@bytestore7/video/7722177208760159508"))

    def test_rejects_foreign_and_product_pages(self):
        self.assertFalse(is_tiktok_audio_url("https://www.youtube.com/watch?v=tmBcEf2jfks"))
        self.assertFalse(is_tiktok_audio_url("https://open.spotify.com/track/abc"))
        self.assertFalse(is_tiktok_audio_url("https://www.tiktok.com/view/product/1731289539049719477"))
        self.assertFalse(is_tiktok_audio_url(""))

    def test_optional_fields_are_backward_compatible(self):
        self.assertEqual(validate_optional_audio(None, None), [])
        self.assertEqual(validate_optional_audio("https://www.tiktok.com/music/phonk-1", "Brazilian Phonk"), [])
        self.assertTrue(validate_optional_audio("https://youtu.be/abc", None))
        self.assertTrue(validate_optional_audio("", None))
        self.assertTrue(validate_optional_audio(None, "só o nome"))

    def test_extracts_from_nested_dicts(self):
        self.assertEqual(
            extract_tiktok_audio({"audioUrl": "https://www.tiktok.com/music/drift-phonk-99"}),
            "https://www.tiktok.com/music/drift-phonk-99",
        )


class EditFormatHelpers(unittest.TestCase):
    def test_default_keeps_explainer_window(self):
        self.assertEqual(edit_format_of({}), "reference")
        self.assertEqual(product_reveal_window("reference"), (0.65, 0.85))
        self.assertTrue(reveal_ok(0.75, "reference"))
        self.assertFalse(reveal_ok(0.40, "reference"))

    def test_drop_and_surprise_reveal_on_the_peak(self):
        self.assertEqual(edit_format_of({"editFormat": "drop-aura"}), "drop-aura")
        self.assertTrue(reveal_ok(0.42, "drop-aura"))
        self.assertTrue(reveal_ok(0.55, "surprise-reveal"))
        self.assertFalse(reveal_ok(0.10, "drop-aura"))
        lo, hi = duration_window("drop-aura")
        self.assertEqual((lo, hi), (25.0, 90.0))


class DeliveryAudioFields(unittest.TestCase):
    def _copy_media(self, slug_dir):
        src = os.path.join(REPO, "deliveries", "corda-pular-100dias-3d-v1")
        for name in ("cover.jpg", "video-web.mp4"):
            shutil.copy2(os.path.join(src, name), os.path.join(slug_dir, name))

    def test_delivery_without_audio_url_still_passes_audio_checks(self):
        from importlib.machinery import SourceFileLoader
        mod = SourceFileLoader("validate_delivery", os.path.join(REPO, "tools", "validate-delivery.py")).load_module()
        with tempfile.TemporaryDirectory() as tmp:
            slug_dir = os.path.join(tmp, "produto-sem-som-3d-v1")
            os.makedirs(slug_dir)
            self._copy_media(slug_dir)
            card = {
                "id": "produto-sem-som-3d-v1",
                "video": "video-web.mp4",
                "cover": "cover.jpg",
                "caption": "Como funciona isso? #tiktokshopbrasil",
                "referenceUrl": "https://vt.tiktok.com/ZSGHyBnoP/",
            }
            deliverable = {
                "slug": "produto-sem-som-3d-v1",
                "createdAt": "2026-12-27",
                "caption": card["caption"],
                "coverNotes": "Capa dedicada 1080x1920 com alto contraste e produto em destaque sem cobrir o rosto.",
                "referenceUrl": card["referenceUrl"],
            }
            json.dump(card, open(os.path.join(slug_dir, "card.json"), "w", encoding="utf-8"))
            json.dump(deliverable, open(os.path.join(slug_dir, "deliverable.json"), "w", encoding="utf-8"))
            errs = mod.check_delivery(slug_dir)
            self.assertFalse(any("audioUrl" in e or "audioLabel" in e for e in errs), errs)

    def test_invalid_audio_url_fails(self):
        from importlib.machinery import SourceFileLoader
        mod = SourceFileLoader("validate_delivery", os.path.join(REPO, "tools", "validate-delivery.py")).load_module()
        with tempfile.TemporaryDirectory() as tmp:
            slug_dir = os.path.join(tmp, "produto-som-ruim-3d-v1")
            os.makedirs(slug_dir)
            self._copy_media(slug_dir)
            card = {
                "id": "produto-som-ruim-3d-v1",
                "video": "video-web.mp4",
                "cover": "cover.jpg",
                "caption": "Como funciona isso? #tiktokshopbrasil",
                "referenceUrl": "https://vt.tiktok.com/ZSGHyBnoP/",
                "audioUrl": "https://www.youtube.com/watch?v=tmBcEf2jfks",
            }
            deliverable = {
                "slug": "produto-som-ruim-3d-v1",
                "createdAt": "2026-12-28",
                "caption": card["caption"],
                "coverNotes": "Capa dedicada 1080x1920 com alto contraste e produto em destaque sem cobrir o rosto.",
                "referenceUrl": card["referenceUrl"],
                "audioUrl": card["audioUrl"],
            }
            json.dump(card, open(os.path.join(slug_dir, "card.json"), "w", encoding="utf-8"))
            json.dump(deliverable, open(os.path.join(slug_dir, "deliverable.json"), "w", encoding="utf-8"))
            errs = mod.check_delivery(slug_dir)
            self.assertTrue(any("audioUrl" in e for e in errs), errs)

    def test_index_omits_audio_when_absent_and_copies_when_present(self):
        from importlib.machinery import SourceFileLoader
        idx_mod = SourceFileLoader(
            "build_deliveries_index",
            os.path.join(REPO, "scripts", "build_deliveries_index.py"),
        ).load_module()
        data = idx_mod.build_index(REPO)
        fone = next(item for item in data["deliverables"] if item["id"] == "fone-qkz-enzo-2d-v1")
        self.assertNotIn("audioUrl", fone)

        with tempfile.TemporaryDirectory() as tmp:
            repo = tmp
            slug = "entrega-com-som-3d-v1"
            folder = os.path.join(repo, "deliveries", slug)
            os.makedirs(folder)
            src = os.path.join(REPO, "deliveries", "corda-pular-100dias-3d-v1")
            for name in ("cover.jpg", "video-web.mp4"):
                shutil.copy2(os.path.join(src, name), os.path.join(folder, name))
            card = {
                "id": slug,
                "video": "video-web.mp4",
                "cover": "cover.jpg",
                "caption": "Olha o drop #tiktokshopbrasil",
                "productName": "Produto",
                "cartCta": "PRODUTO AQUI",
                "referenceUrl": "https://vt.tiktok.com/ZSGHyBnoP/",
                "audioUrl": "https://www.tiktok.com/music/brazilian-phonk-123",
                "audioLabel": "Brazilian Phonk",
            }
            deliverable = {
                "slug": slug,
                "createdAt": "2026-12-28",
                "format": "3d-explainer",
                "productName": "Produto",
                "caption": card["caption"],
                "cartCta": "PRODUTO AQUI",
                "sfxProfile": "padrao-v3",
                "referenceUrl": card["referenceUrl"],
                "audioUrl": card["audioUrl"],
                "audioLabel": card["audioLabel"],
            }
            json.dump(card, open(os.path.join(folder, "card.json"), "w", encoding="utf-8"))
            json.dump(deliverable, open(os.path.join(folder, "deliverable.json"), "w", encoding="utf-8"))
            built = idx_mod.build_index(repo)
            item = built["deliverables"][0]
            self.assertEqual(item["audioUrl"], card["audioUrl"])
            self.assertEqual(item["audioLabel"], "Brazilian Phonk")


class ValidateDeliverableAudio(unittest.TestCase):
    def test_optional_audio_url_on_deliverable(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node ausente")
        src = os.path.join(REPO, "deliveries", "corda-pular-100dias-3d-v1")
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy2(os.path.join(src, "cover.jpg"), os.path.join(tmp, "cover.jpg"))
            shutil.copy2(os.path.join(src, "video-web.mp4"), os.path.join(tmp, "video-web.mp4"))
            shutil.copy2(os.path.join(src, "video-web.mp4"), os.path.join(tmp, "video.mp4"))
            base = json.load(open(os.path.join(src, "deliverable.json"), encoding="utf-8"))
            json.dump(base, open(os.path.join(tmp, "deliverable.json"), "w", encoding="utf-8"))
            import subprocess
            p_old = subprocess.run(
                [node, os.path.join(REPO, "tools", "validate-deliverable.mjs"), tmp],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotIn("audioUrl vazio", p_old.stdout)
            self.assertNotIn("audioUrl do TikTok válido", p_old.stdout)

            good = dict(base)
            good["audioUrl"] = "https://www.tiktok.com/music/apocalypse-1"
            good["audioLabel"] = "Apocalypse"
            json.dump(good, open(os.path.join(tmp, "deliverable.json"), "w", encoding="utf-8"))
            p_ok = subprocess.run(
                [node, os.path.join(REPO, "tools", "validate-deliverable.mjs"), tmp],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertIn("ok    audioUrl do TikTok válido", p_ok.stdout)

            bad = dict(base)
            bad["audioUrl"] = "https://open.spotify.com/track/abc"
            json.dump(bad, open(os.path.join(tmp, "deliverable.json"), "w", encoding="utf-8"))
            p_bad = subprocess.run(
                [node, os.path.join(REPO, "tools", "validate-deliverable.mjs"), tmp],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_bad.returncode, 1)
            self.assertIn("audioUrl do TikTok válido", p_bad.stdout)
