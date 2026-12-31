"""Piso do garimpo (Arthur, 31/12/2026 13:43 BRT): mais de 10.000 curtidas verificadas."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g = load("garimpo_videos_ia")
mrg = load("garimpo_merge_browser")


def vid(n):
    return str(7700000000000000000 + n)


def url(n):
    return "https://www.tiktok.com/@x/video/" + vid(n)


def cand(n, likes, views=1000, source="radar", **kw):
    c = {"videoId": vid(n), "videoUrl": url(n), "creator": "@x", "source": source,
         "product": "", "views": views, "viewsText": "", "likes": likes,
         "likesVerified": likes is not None, "likesSource": "yt-dlp-radar" if likes is not None else None}
    c.update(kw)
    return c


def page(n, likes, ec=1, extra=None):
    item = {"id": vid(n), "desc": "", "stats": {"diggCount": likes, "playCount": 20000}, "isECVideo": ec}
    data = {"item": item}
    if extra:
        data = {"recommended": extra, "item": item}
    return '<script type="application/json">' + json.dumps(data) + "</script>"


class MinLikesFloor(unittest.TestCase):
    def setUp(self):
        g._PAGE_STATE.update(blocked=False, failures=0)

    def test_default_floor_is_10000_likes(self):
        self.assertEqual(g.MIN_LIKES_DEFAULT, 10000)
        with open(os.path.join(REPO, "scripts", "garimpo_videos_ia.py"), encoding="utf-8") as fh:
            self.assertIn('"--min-likes"', fh.read())

    def test_requires_strictly_more_than_10000_verified_likes(self):
        for v in (None, 0, 58, 9999, 10000, "", "n/d", True):
            self.assertFalse(g.passes_min_likes(cand(1, v, views=9000000)), v)
        for v in (10001, 12000, "12,5 mil", "10.1K", "1,2M"):
            self.assertTrue(g.passes_min_likes(cand(1, v)), v)
        self.assertFalse(g.passes_min_likes(cand(1, 50000, likesVerified=False)))
        self.assertFalse(g.passes_min_likes(cand(1, 50000, likesSource=None)))

    def test_parse_like_display(self):
        expected = {"10.000": 10000, "10,001": 10001, "12.5K": 12500, "12,5 mil": 12500,
                    "1.2M": 1200000, "59": 59, "-20": None, "abc 12000": None, "10K": 10000}
        for text, value in expected.items():
            self.assertEqual(g.normalize_likes(text), value, text)

    def test_filter_content_and_sort_by_likes(self):
        pool = [
            cand(1, None, views=9000000), cand(2, 58), cand(3, 10000), cand(4, 10001),
            cand(5, 90000, title="infográfico 2d"), cand(6, 12000, title="animação 3d"),
            cand(7, 40000, shopSignal=False), cand(8, 40000, title="pessoas reais filmadas"),
        ]
        kept, dropped = g.apply_viral_floor(pool, 10000)
        self.assertEqual([c["videoId"] for c in kept], [vid(5), vid(6), vid(4)])
        self.assertEqual(dropped, {"curtidasDesconhecidas": 1, "abaixoDoPiso": 2,
                                   "semTikTokShop": 1, "pessoasReais": 1})
        self.assertEqual([r["videoId"] for r in g.sort_daily([g.daily_entry(c) for c in kept])],
                         [vid(6), vid(5), vid(4)])

    def test_page_uses_only_requested_video(self):
        other = {"id": vid(99), "stats": {"diggCount": 999999}}
        data = g.parse_video_page(page(1, 1200, ec=0, extra=other), vid(1))
        self.assertEqual(data["likes"], 1200)
        self.assertIs(data["shop"], False)
        self.assertEqual(g.parse_video_page(page(2, 99000), vid(1)), {})

    def test_fetch_fallbacks_and_never_estimate_from_views(self):
        with mock.patch.object(g, "page_metadata", return_value={"likes": 15000, "shop": True}):
            c = g.fetch_likes(cand(1, None))
            self.assertEqual((c["likes"], c["likesSource"]), (15000, "pagina-publica"))
        with mock.patch.object(g, "page_metadata", return_value={}), \
             mock.patch.object(g, "oembed", return_value={"like_count": 13000}), \
             mock.patch.object(g, "ytdlp_likes", return_value={}):
            self.assertEqual(g.fetch_likes(cand(1, None))["likesSource"], "oembed")
        with mock.patch.object(g, "page_metadata", return_value={}), \
             mock.patch.object(g, "oembed", return_value={}), \
             mock.patch.object(g, "ytdlp_likes", return_value={}) as yd:
            c = g.fetch_likes(cand(1, None, _soldtrackLikes=11000))
            self.assertEqual(c["likesSource"], "soldtrack")
            yd.return_value = {"likes": 14000}
            self.assertEqual(g.fetch_likes(cand(2, None))["likesSource"], "yt-dlp-video")
            yd.return_value = {}
            c = g.fetch_likes(cand(3, None, views=9000000))
            self.assertFalse(g.passes_min_likes(c))
            self.assertIsNone(c["likes"])

    def test_recheck_overrides_old_radar_count(self):
        c = cand(1, 11000)
        with mock.patch.object(g, "page_metadata", return_value={"likes": 9000, "shop": True}):
            g.recheck_selected([c])
        self.assertFalse(g.passes_min_likes(c))

    def test_parse_views_mil_is_thousands(self):
        self.assertEqual(g.parse_views("45,3 mil"), 45300)
        self.assertEqual(g.parse_views("595,7 mil"), 595700)
        self.assertEqual(g.parse_views("5,2 mi"), 5200000)

    def test_radar_window_default_is_wide(self):
        self.assertGreaterEqual(g.RADAR_LIMIT_DEFAULT, 25)

    def test_grid_header_floor_label(self):
        self.assertEqual(g.fmt_floor(10000), "> 10 mil curtidas")

    def run_main(self, out, items):
        from PIL import Image

        def fake_download(u, dest, **kw):
            Image.new("RGB", (10, 10)).save(dest, "JPEG")
            return dest

        argv = ["garimpo", "--out-dir", out, "--min-likes", "10000"]
        with contextlib.ExitStack() as st:
            st.enter_context(mock.patch.object(sys, "argv", argv))
            st.enter_context(mock.patch.object(g, "fetch_soldtrack_videos", return_value=([], None)))
            st.enter_context(mock.patch.object(g, "fetch_soldtrack_products", return_value={}))
            st.enter_context(mock.patch.object(g, "load_radar", return_value=({}, ["x"])))
            st.enter_context(mock.patch.object(g, "radar_profile", return_value=("x", items, None)))
            st.enter_context(mock.patch.object(g, "delivered_ids", return_value=(set(), set())))
            st.enter_context(mock.patch.object(g, "page_metadata", return_value={}))
            st.enter_context(mock.patch.object(g, "oembed", return_value={}))
            st.enter_context(mock.patch.object(g, "ytdlp_likes", return_value={}))
            st.enter_context(mock.patch.object(g, "enrich", return_value={"oembedOk": True, "thumb": "http://x"}))
            st.enter_context(mock.patch.object(g, "download_image", side_effect=fake_download))
            st.enter_context(contextlib.redirect_stdout(io.StringIO()))
            st.enter_context(contextlib.redirect_stderr(io.StringIO()))
            return g.main()

    def test_main_writes_daily_file_without_marking_seen(self):
        with tempfile.TemporaryDirectory() as out:
            code = self.run_main(out, [cand(1, 20000, title="2d"), cand(2, 11000, title="3d"),
                                       cand(3, 10000, views=5000000), cand(4, None)])
            self.assertEqual(code, 0)
            with open(os.path.join(out, g.DAILY_FILE), encoding="utf-8") as fh:
                daily = json.load(fh)
            self.assertEqual([r["videoId"] for r in daily["references"]], [vid(2), vid(1)])
            for r in daily["references"]:
                for k in ("url", "creator", "product", "likes", "format", "cover"):
                    self.assertIn(k, r)
            self.assertFalse(os.path.exists(os.path.join(out, "seen.json")))

    def test_main_empty_run_clears_old_daily_results(self):
        with tempfile.TemporaryDirectory() as out:
            self.assertEqual(self.run_main(out, [cand(1, 20000)]), 0)
            self.assertEqual(self.run_main(out, [cand(2, 10)]), 2)
            with open(os.path.join(out, g.DAILY_FILE), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["references"], [])
            self.assertFalse(os.path.exists(os.path.join(out, "grade.jpg")))


class BrowserMerge(unittest.TestCase):
    def setUp(self):
        import datetime as dt
        from PIL import Image
        self.tmp = tempfile.TemporaryDirectory()
        self.out = self.tmp.name
        self.deliveries = os.path.join(self.out, "deliveries")
        os.makedirs(self.deliveries)
        items = [cand(1, 20000, title="2d", coverFile=""), cand(2, 30000), cand(3, 15000)]
        g.write_daily(self.out, dt.datetime.now().astimezone(), 10000, items)
        os.makedirs(os.path.join(self.out, "screenshots"))
        for n in range(1, 8):
            Image.new("RGB", (10, 10)).save(os.path.join(self.out, "screenshots", vid(n) + ".png"))
        self.input = os.path.join(self.out, "navegador.json")

    def tearDown(self):
        self.tmp.cleanup()

    def obs(self, n, **kw):
        o = {"url": url(n), "product": "Produto", "likes": "21.5K", "orangeCart": True,
             "format": "3d", "screenshot": "screenshots/" + vid(n) + ".png"}
        o.update(kw)
        return o

    def run_merge(self, observations):
        with open(self.input, "w", encoding="utf-8") as fh:
            json.dump({"observations": observations}, fh)
        with contextlib.redirect_stderr(io.StringIO()):
            return mrg.merge(self.out, self.input, deliveries=self.deliveries)

    def test_merge_confirms_adds_removes_and_is_idempotent(self):
        observations = [
            self.obs(1),
            self.obs(2, format="live_action"),
            self.obs(4, likes=40000),
            self.obs(5, orangeCart=False),
            self.obs(6, likes="10K"),
            self.obs(7, screenshot="screenshots/nao-existe.png"),
        ]
        d = self.run_merge(observations)
        self.assertEqual([r["videoId"] for r in d["references"]], [vid(4), vid(1), vid(3)])
        by = {r["videoId"]: r for r in d["references"]}
        self.assertEqual(by[vid(1)]["status"], "confirmado")
        self.assertEqual(by[vid(1)]["likes"], 21500)
        self.assertEqual(by[vid(3)]["status"], "pendente_revisao_visual")
        self.assertTrue(os.path.isfile(os.path.join(self.out, by[vid(4)]["cover"])))
        self.assertEqual({r["videoId"] for r in d["rejected"]}, {vid(2), vid(5), vid(6), vid(7)})
        again = self.run_merge(observations)
        self.assertEqual([r["videoId"] for r in again["references"]], [vid(4), vid(1), vid(3)])
        self.assertFalse(os.path.exists(os.path.join(self.out, "seen.json")))

    def test_blocked_browser_keeps_free_results(self):
        with open(os.path.join(self.out, g.DAILY_FILE), encoding="utf-8") as fh:
            before = json.load(fh)["references"]
        d = mrg.mark_blocked(self.out)
        self.assertEqual(d["references"], before)
        self.assertEqual(d["browser"]["status"], "bloqueado")


if __name__ == "__main__":
    unittest.main()
