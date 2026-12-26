"""Piso viral do garimpo (Arthur, 26/12/2026): referência flopada ou sem views é proibida.

Caso real: roda-abdominal-100-dias-2d-v1 usou @achadinhostikkot/video/7723457775338114312 com 58 views.
"""
import importlib.util
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("garimpo_videos_ia", os.path.join(REPO, "scripts", "garimpo_videos_ia.py"))
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)


def cand(vid, views, source="radar"):
    return {"videoId": str(vid), "videoUrl": "https://www.tiktok.com/@x/video/%s" % vid,
            "creator": "@x", "source": source, "views": views, "viewsText": ""}


class MinViewsFloor(unittest.TestCase):
    def test_default_floor_is_50000(self):
        self.assertEqual(g.MIN_VIEWS_DEFAULT, 50000)
        with open(os.path.join(REPO, "scripts", "garimpo_videos_ia.py"), encoding="utf-8") as fh:
            self.assertIn('"--min-views"', fh.read())

    def test_rejects_none_58_and_49999(self):
        for v in (None, 58, 49999, "", "n/d"):
            self.assertFalse(g.passes_min_views(cand(1, v), 50000), v)

    def test_accepts_50000_and_above(self):
        for v in (50000, 50001, 3_600_000, "120000"):
            self.assertTrue(g.passes_min_views(cand(1, v), 50000), v)

    def test_apply_floor_drops_and_sorts_desc(self):
        pool = [cand(1, None), cand(2, 58), cand(3, 49999), cand(4, 50000),
                cand(5, 3_600_000, "soldtrack-videos"), cand(6, 120_000), cand(7, 32)]
        kept, dropped = g.apply_viral_floor(pool, 50000)
        self.assertEqual([c["videoId"] for c in kept], ["5", "6", "4"])
        self.assertEqual([c["views"] for c in kept], [3_600_000, 120_000, 50000])
        self.assertEqual(dropped, {"viewsDesconhecidas": 1, "abaixoDoPiso": 3})

    def test_soldtrack_mil_is_thousands_not_millions(self):
        # "45,3 mil" = 45.300 views (flopado); antes virava 45,3 milhões e passaria no piso.
        self.assertEqual(g.parse_views("45,3 mil"), 45300)
        self.assertEqual(g.parse_views("595,7 mil"), 595700)
        self.assertEqual(g.parse_views("5,2 mi"), 5200000)
        kept, _ = g.apply_viral_floor([cand(1, g.parse_views("45,3 mil"), "soldtrack-videos")], 50000)
        self.assertEqual(kept, [])

    def test_radar_window_default_is_wide(self):
        self.assertGreaterEqual(g.RADAR_LIMIT_DEFAULT, 25)

    def test_grid_header_floor_label(self):
        self.assertEqual(g.fmt_floor(50000), ">= 50 mil views")


if __name__ == "__main__":
    unittest.main()
