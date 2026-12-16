"""Retenção: casamento de legenda, curva do Studio e o gate que não quebra entrega antiga."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
STUDIO = os.path.join(REPO, "tests", "fixtures", "insights", "studio-curves-2026-12-16.json")
APP = os.path.join(REPO, "tests", "fixtures", "insights", "app-deliverables.json")
AS_OF = "2026-12-16T15:05:00-03:00"


def _factory(*args, env=None):
    e = dict(os.environ)
    e["TSF_NO_DOTENV"] = "1"
    for key in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN", "TIKTOK_BUSINESS_ID"):
        e.pop(key, None)
    if env:
        e.update(env)
    return subprocess.run([sys.executable, os.path.join(REPO, "factory.py"), *args], capture_output=True, text=True, env=e, encoding="utf-8")


class Match(unittest.TestCase):
    def test_studio_caption_matches_app_and_not_the_other_version(self):
        from tools.tiktok_insights.match import score_caption
        app = json.load(open(APP, encoding="utf-8"))["deliverables"]
        by_id = {row["id"]: row["caption"] for row in app}
        studio = json.load(open(STUDIO, encoding="utf-8"))
        self.assertGreaterEqual(score_caption(studio["posts"][2]["caption"], by_id["papa-bolinhas-3d-v2"]), 0.95)
        self.assertGreaterEqual(score_caption(studio["posts"][6]["caption"], by_id["projetor-hy320-3d-v1"]), 0.95)
        v2 = json.load(open(os.path.join(REPO, "deliveries", "projetor-hy320-3d-v2", "deliverable.json"), encoding="utf-8"))
        self.assertLess(score_caption(studio["posts"][6]["caption"], v2["caption"]), 0.72)
        self.assertGreaterEqual(score_caption(studio["posts"][0]["caption"], by_id["hand-grip-3d-v1"]), 0.95)
        self.assertLess(score_caption(studio["posts"][0]["caption"], by_id["hand-grip-3d-v2"]), 0.72)
        self.assertGreaterEqual(score_caption(studio["posts"][8]["caption"], by_id["ent_escova_v3"]), 0.9)


class StudioImport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.env = {"TSF_ANALYTICS_DIR": self.tmp, "TSF_NO_DOTENV": "1"}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        os.environ.pop("TSF_ANALYTICS_DIR", None)

    def test_import_builds_baseline_and_maps_known_scenes(self):
        os.environ["TSF_ANALYTICS_DIR"] = self.tmp
        proc = _factory(
            "insights", "import", STUDIO, "--as-of", AS_OF, "--app-json", APP,
            env=self.env,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        papa = json.load(open(os.path.join(self.tmp, "papa-bolinhas-3d-v2", "post.json"), encoding="utf-8"))
        self.assertEqual(papa["tiktokPostId"], "7719133484073127188")
        self.assertGreaterEqual(papa["matchConfidence"], 0.9)
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "papa-bolinhas-3d-v2", "snapshot-48h.json")))
        self.assertFalse(os.path.isfile(os.path.join(self.tmp, "papa-bolinhas-3d-v2", "snapshot-7d.json")))
        early = json.load(open(os.path.join(self.tmp, "papa-bolinhas-3d-v2", "snapshot-48h.json"), encoding="utf-8"))
        self.assertFalse(early["early"])
        vitc = json.load(open(os.path.join(self.tmp, "skincare-vitc-3d-v1", "snapshot-48h.json"), encoding="utf-8"))
        self.assertTrue(vitc["early"])
        insights = open(os.path.join(self.tmp, "papa-bolinhas-3d-v2", "insights.md"), encoding="utf-8").read()
        self.assertIn("O que a retenção mostrou", insights)
        self.assertIn("s01", insights)
        self.assertIn("tecido", insights.lower())
        learnings = open(os.path.join(self.tmp, "LEARNINGS.md"), encoding="utf-8").read()
        baseline = open(os.path.join(self.tmp, "BASELINE.md"), encoding="utf-8").read()
        for text in (learnings, baseline):
            self.assertIn("30%", text)
            self.assertIn("64%", text)
            self.assertIn("papa-bolinhas-3d-v2", text)
            self.assertIn("skincare-vitc-3d-v1", text)
            self.assertIn("projetor-hy320-3d-v1", text)
            self.assertIn("9,3", text)
        self.assertIn("lente", learnings.lower())
        self.assertIn("primeiro frame", learnings.lower())
        self.assertIn("hand-grip-3d-v2", baseline)
        self.assertFalse(os.path.isfile(os.path.join(self.tmp, "hand-grip-3d-v2", "post.json")))
        self.assertFalse(os.path.isfile(os.path.join(self.tmp, "pasta-roxa-3d-v1", "post.json")))
        projetor = json.load(open(os.path.join(self.tmp, "projetor-hy320-3d-v1", "insights.json"), encoding="utf-8"))
        self.assertAlmostEqual(projetor["at1"], 0.36, places=2)
        self.assertIn("lente", (projetor.get("firstScene") or "").lower())

    def test_csv_and_gate_and_daily_without_secrets(self):
        os.environ["TSF_ANALYTICS_DIR"] = self.tmp
        csv_path = os.path.join(self.tmp, "curva.csv")
        with open(csv_path, "w", encoding="utf-8") as handle:
            handle.write("slug,second,percentage\npasta-roxa-3d-v1,0,100\npasta-roxa-3d-v1,1,40\npasta-roxa-3d-v1,2,20\n")
        proc = _factory("insights", "import", csv_path, "--as-of", AS_OF, "--no-app", "--slug", "pasta-roxa-3d-v1", env=self.env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        text = open(os.path.join(self.tmp, "pasta-roxa-3d-v1", "insights.md"), encoding="utf-8").read()
        self.assertIn("O que a retenção mostrou", text)
        daily = _factory("insights", "daily", "--no-app", env=self.env)
        self.assertEqual(daily.returncode, 0, daily.stdout + daily.stderr)
        self.assertIn("aguardando credenciais/aprovação da API", daily.stdout)
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "pasta-roxa-3d-v1", "insights.md")))
        from tools.tiktok_insights.gate import deliverable_errors, script_errors
        os.environ["TSF_ANALYTICS_DIR"] = self.tmp
        old = {"createdAt": "2026-12-14", "prerenderNotes": "nada"}
        self.assertEqual(deliverable_errors(old), [])
        self.assertTrue(deliverable_errors({"createdAt": "2026-12-20", "prerenderNotes": "sem o assunto"}))
        self.assertEqual(deliverable_errors({
            "createdAt": "2026-12-20",
            "prerenderNotes": "o gancho abre no primeiro frame, no close do objeto",
        }), [])
        self.assertEqual(script_errors({"createdAt": "2026-12-14", "checks": {}}), [])


class ClientRefresh(unittest.TestCase):
    def test_refresh_and_pagination_do_not_echo_the_token(self):
        from tools.tiktok_insights.client import Client

        class Transport:
            def __init__(self):
                self.calls = []

            def request(self, method, url, headers=None, body=None, timeout=60):
                self.calls.append((method, url, headers, body))
                if url.endswith("/refresh_token/"):
                    return {"code": 0, "message": "OK", "data": {"access_token": "act.secret-value", "refresh_token": "same-refresh", "open_id": "open-1"}}
                if "cursor" not in url:
                    return {"code": 0, "data": {"videos": [{"item_id": "1", "caption": "a"}], "has_more": True, "cursor": 10}}
                return {"code": 0, "data": {"videos": [{"item_id": "2", "caption": "b"}], "has_more": False, "cursor": 0}}

        transport = Transport()
        client = Client("key", "secret", "same-refresh", "open-1", transport=transport)
        videos = client.list_videos(fields=["item_id", "caption"])
        self.assertEqual([v["item_id"] for v in videos], ["1", "2"])
        self.assertEqual(transport.calls[1][2]["Access-Token"], "act.secret-value")
        self.assertIsNone(client.rotated_refresh_token)
        auth = Client("key", "secret", "", "", transport=Transport())

        def boom(method, url, headers=None, body=None, timeout=60):
            return {"code": 40105, "message": "Access token is invalid"}

        auth.transport.request = boom
        from tools.tiktok_insights.client import TikTokAuthError
        with self.assertRaises(TikTokAuthError):
            auth.refresh()


class WorkflowFile(unittest.TestCase):
    def test_daily_cron_is_noon_utc(self):
        text = open(os.path.join(REPO, ".github", "workflows", "insights-daily.yml"), encoding="utf-8").read()
        self.assertIn("0 12 * * *", text)
        self.assertIn("workflow_dispatch", text)
        for name in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN", "TIKTOK_BUSINESS_ID"):
            self.assertIn(name, text)
        self.assertIn("insights daily", text)


if __name__ == "__main__":
    unittest.main()
