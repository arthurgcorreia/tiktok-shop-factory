"""Link do vídeo de referência no card de postagem."""
import json
import os
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from tsf.reference import extract_tiktok_reference, is_tiktok_video_url, reference_required


class ReferenceUrlHelpers(unittest.TestCase):
    def test_accepts_tiktok_video_urls(self):
        self.assertTrue(is_tiktok_video_url("https://vt.tiktok.com/ZSGHyBnoP/"))
        self.assertTrue(is_tiktok_video_url("https://www.tiktok.com/@bytestore7/video/7722177208760159508"))
        self.assertTrue(is_tiktok_video_url("https://vm.tiktok.com/ZMabcdef/"))

    def test_rejects_youtube_and_product_page(self):
        self.assertFalse(is_tiktok_video_url("https://www.youtube.com/watch?v=tmBcEf2jfks"))
        self.assertFalse(is_tiktok_video_url("https://www.tiktok.com/view/product/1731289539049719477"))
        self.assertFalse(is_tiktok_video_url(""))

    def test_extracts_from_dict_and_research(self):
        self.assertEqual(
            extract_tiktok_reference({"url": "https://vt.tiktok.com/ZSGQReqNh/", "resolved": "https://www.tiktok.com/@felpera_s/video/7716022228768296210"}),
            "https://www.tiktok.com/@felpera_s/video/7716022228768296210",
        )
        self.assertIsNone(extract_tiktok_reference("https://www.youtube.com/shorts/uflU81dFAMI"))

    def test_required_from_cutoff(self):
        self.assertFalse(reference_required("2026-12-26"))
        self.assertTrue(reference_required("2026-12-27"))


class DeliveryCardReference(unittest.TestCase):
    def test_new_delivery_requires_reference_url(self):
        from importlib.machinery import SourceFileLoader
        mod = SourceFileLoader("validate_delivery", os.path.join(REPO, "tools", "validate-delivery.py")).load_module()
        with tempfile.TemporaryDirectory() as tmp:
            slug_dir = os.path.join(tmp, "produto-novo-2d-v1")
            os.makedirs(slug_dir)
            src = os.path.join(REPO, "deliveries", "corda-pular-100dias-3d-v1")
            for name in ("cover.jpg", "video-web.mp4"):
                with open(os.path.join(src, name), "rb") as hin, open(os.path.join(slug_dir, name), "wb") as hout:
                    hout.write(hin.read())
            card = {
                "id": "produto-novo-2d-v1",
                "video": "video-web.mp4",
                "cover": "cover.jpg",
                "caption": "Como funciona isso? #tiktokshopbrasil",
            }
            deliverable = {
                "slug": "produto-novo-2d-v1",
                "createdAt": "2026-12-27",
                "caption": card["caption"],
                "coverNotes": "Capa dedicada 1080x1920 com alto contraste e produto em destaque sem cobrir o rosto.",
            }
            json.dump(card, open(os.path.join(slug_dir, "card.json"), "w", encoding="utf-8"))
            json.dump(deliverable, open(os.path.join(slug_dir, "deliverable.json"), "w", encoding="utf-8"))
            errs = mod.check_delivery(slug_dir)
            self.assertTrue(any("referenceUrl" in e for e in errs), errs)

            card["referenceUrl"] = "https://vt.tiktok.com/ZSGHyBnoP/"
            json.dump(card, open(os.path.join(slug_dir, "card.json"), "w", encoding="utf-8"))
            errs_ok = mod.check_delivery(slug_dir)
            self.assertFalse(any("referenceUrl" in e for e in errs_ok), errs_ok)

    def test_index_includes_reference_url_when_present(self):
        from importlib.machinery import SourceFileLoader
        idx_mod = SourceFileLoader(
            "build_deliveries_index",
            os.path.join(REPO, "scripts", "build_deliveries_index.py"),
        ).load_module()
        data = idx_mod.build_index(REPO)
        fone = next(item for item in data["deliverables"] if item["id"] == "fone-qkz-enzo-2d-v1")
        self.assertTrue(fone.get("referenceUrl", "").startswith("https://"))
        self.assertIn("tiktok.com", fone["referenceUrl"])
