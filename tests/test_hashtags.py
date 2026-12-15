"""Testes da regra obrigatória de hashtags (sem rede real): python -m unittest tests/test_hashtags.py -v"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

FIX = os.path.join(REPO, "tests", "fixtures", "extratora-wap-3d-v1")
CHECK_BIN = os.path.join(REPO, "tools", "check-hashtags.py")
VALIDATOR = os.path.join(REPO, "tools", "validate-deliverable.mjs")


def _load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def _make_script_2026_12_15():
    s = _load_json(os.path.join(FIX, "script.json"))
    s = copy.deepcopy(s)
    s["createdAt"] = "2026-12-15"
    s["voiceText"] = s["voiceText"].replace(
        "Como funciona uma extratora de sujeira?",
        "Seu sofá parece limpo.",
        1,
    )
    s["title"] = ["seu sofá", "mente"]
    s["cover"]["titleLines"] = ["seu sofá", "mente"]
    s["shots"].insert(1, {
        "id": "s22",
        "kind": "character",
        "desc": "boneco tentando limpar sofá com pano",
        "startWord": "Olha o",
    })
    # manter ordem e ids sNN únicos/válidos; ajustamos s02..s22 ou deixamos s22 no fim
    s["shots"].pop(1)
    s["shots"].insert(-1, {
        "id": "s22",
        "kind": "character",
        "desc": "boneco resolvido no fim",
        "startWord": "E depois",
    })
    s["checks"]["relatableCharacter"] = {"ok": True, "note": "personagem aparece no início e no fim"}
    s["caption"] = "Olha o que sai do sofá 😳 #tiktokshopbrasil #limpezadesofa #extratora #spotcleaner #dicasdecasa"
    s["hashtagCounts"] = {
        "#tiktokshopbrasil": 2500000,
        "#limpezadesofa": 180000,
        "#extratora": 95000,
        "#spotcleaner": 64000,
        "#dicasdecasa": 4200000,
    }
    return s


class FakeTikTokChallenge(BaseHTTPRequestHandler):
    responses = {}

    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        tag = (parse_qs(parsed.query).get("challengeName") or [""])[0].lower()
        if tag not in FakeTikTokChallenge.responses:
            body = json.dumps({"statusCode": 10202, "statusMsg": "challenge not found"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = json.dumps(FakeTikTokChallenge.responses[tag]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class ContractsHashtagsTests(unittest.TestCase):
    def setUp(self):
        self.r = _load_json(os.path.join(FIX, "research.json"))
        self.legacy_s = _load_json(os.path.join(FIX, "script.json"))
        self.s = _make_script_2026_12_15()

    def test_legacy_fixture_2026_12_14_passes_without_hashtag_counts(self):
        from tsf import contracts as K
        errs, warns = K.validate_script(self.legacy_s, self.r)
        self.assertEqual(errs, [], warns)

    def test_valid_2026_12_15_with_normalized_keys_passes(self):
        from tsf import contracts as K
        s = copy.deepcopy(self.s)
        s["hashtagCounts"] = {
            "TikTokShopBrasil": 2500000,
            "#LIMPEZADESOFA": {"videoCount": 180000},
            "extratora": {"posts": 95000},
            "#spotcleaner": {"count": 64000},
            "#dicasdecasa": 4200000,
        }
        errs, warns = K.validate_script(s, self.r)
        self.assertEqual(errs, [])
        self.assertFalse(any("posts (alvo" in w for w in warns), warns)

    def test_missing_hashtag_counts_fails(self):
        from tsf import contracts as K
        s = copy.deepcopy(self.s)
        del s["hashtagCounts"]
        errs, _ = K.validate_script(s, self.r)
        self.assertTrue(any("hashtagCounts" in e for e in errs), errs)

    def test_requires_exact_tiktokshopbrasil_only(self):
        from tsf import contracts as K
        for cap, counts in (
            ("Teste #tiktokshop #dicasdecasa", {"#tiktokshop": 900000, "#dicasdecasa": 900000}),
            ("Teste #tiktokshopbrasil #tiktokshop", {"#tiktokshopbrasil": 900000, "#tiktokshop": 900000}),
        ):
            s = copy.deepcopy(self.s)
            s["caption"] = cap
            s["hashtagCounts"] = counts
            errs, _ = K.validate_script(s, self.r)
            self.assertTrue(any("#tiktokshopbrasil" in e for e in errs), (cap, errs))

    def test_forbidden_duplicate_and_too_many_tags_fail(self):
        from tsf import contracts as K
        for bad_tag in ("#fyp", "#viral", "#foryou", "#fy", "#parati", "#pravoce"):
            s = copy.deepcopy(self.s)
            s["caption"] = f"Teste #tiktokshopbrasil {bad_tag}"
            s["hashtagCounts"] = {"#tiktokshopbrasil": 500000, bad_tag: 500000}
            errs, _ = K.validate_script(s, self.r)
            self.assertTrue(any("proibida" in e for e in errs), (bad_tag, errs))

        s_dup = copy.deepcopy(self.s)
        s_dup["caption"] = "Teste #tiktokshopbrasil #dicasdecasa #DicasDeCasa"
        s_dup["hashtagCounts"] = {"#tiktokshopbrasil": 500000, "#dicasdecasa": 500000}
        errs, _ = K.validate_script(s_dup, self.r)
        self.assertTrue(any("repetidas" in e for e in errs), errs)

        s_many = copy.deepcopy(self.s)
        s_many["caption"] = "Teste #tiktokshopbrasil #taga #tagb #tagc #tagd #tage"
        s_many["hashtagCounts"] = {k: 80000 for k in ("#tiktokshopbrasil", "#taga", "#tagb", "#tagc", "#tagd", "#tage")}
        errs, _ = K.validate_script(s_many, self.r)
        self.assertTrue(any("1–5" in e for e in errs), errs)

    def test_below_15k_bool_and_string_fail_while_15k_to_50k_warns(self):
        from tsf import contracts as K
        s_low = copy.deepcopy(self.s)
        s_low["hashtagCounts"]["#extratora"] = 14999
        errs, _ = K.validate_script(s_low, self.r)
        self.assertTrue(any("15.000" in e and "#extratora" in e for e in errs), errs)

        for bad_val in (True, "95000"):
            s_bad = copy.deepcopy(self.s)
            s_bad["hashtagCounts"]["#extratora"] = bad_val
            errs, _ = K.validate_script(s_bad, self.r)
            self.assertTrue(any("contagem inteira válida" in e and "#extratora" in e for e in errs), (bad_val, errs))

        s_warn = copy.deepcopy(self.s)
        s_warn["hashtagCounts"]["#extratora"] = 25000
        errs, warns = K.validate_script(s_warn, self.r)
        self.assertEqual(errs, [])
        self.assertTrue(any("#extratora" in w and "50.000" in w for w in warns), warns)


class PostDeliverableHashtagsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = {k: os.environ.get(k) for k in ("TSF_WORK_DIR", "TSF_NO_DOTENV")}
        os.environ["TSF_WORK_DIR"] = self.tmp
        os.environ["TSF_NO_DOTENV"] = "1"
        from tsf import config as C
        C.load(reload=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        from tsf import config as C
        C.load(reload=True)

    def test_build_deliverable_copies_and_preserves_hashtag_counts_and_card_excludes_it(self):
        from tsf.util import Project
        from tsf import post
        P = Project("teste-tags-v1").ensure()
        s = _make_script_2026_12_15()
        _write_json(P.contract("script.json"), s)
        _write_json(P.contract("research.json"), _load_json(os.path.join(FIX, "research.json")))
        _write_json(P.p("overlay.json"), {"productRevealPct": 0.72})
        _write_json(P.p("audio", "voice.json"), {"name": "Will", "voiceId": "CstacWqMhJQlnfLPxRG4", "model": "eleven_v4"})

        d = post.build_deliverable(P, qa_passed=True)
        self.assertEqual(d["hashtagCounts"], s["hashtagCounts"])

        # Preserva hashtagCounts existente em deliverable.json se script.json não tiver
        s_no_hc = copy.deepcopy(s)
        del s_no_hc["hashtagCounts"]
        _write_json(P.contract("script.json"), s_no_hc)
        d2 = post.build_deliverable(P, qa_passed=True)
        self.assertEqual(d2["hashtagCounts"], s["hashtagCounts"])

        # card.json para o app não inclui hashtagCounts
        card = post.deliver(P)
        self.assertNotIn("hashtagCounts", card)
        card_disk = _load_json(P.p("app", "card.json"))
        self.assertNotIn("hashtagCounts", card_disk)


class CheckHashtagsCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeTikTokChallenge)
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.srv.server_address[1]}/detail"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        FakeTikTokChallenge.responses = {
            "tiktokshopbrasil": {"challengeInfo": {"stats": {"videoCount": 1200000}}},
            "dicasdecasa": {"challengeInfo": {"statsV2": {"videoCount": "340000"}}},
            "limpeza": {"stats": {"videoCount": 85000}},
            "nichomedio": {"challengeInfo": {"stats": {"videoCount": 25000}}},
            "nichopiqueno": {"challengeInfo": {"stats": {"videoCount": 12000}}},
            "fyp": {"challengeInfo": {"stats": {"videoCount": 99999999}}},
            "tiktokshop": {"challengeInfo": {"stats": {"videoCount": 900000}}},
            "taga": {"stats": {"videoCount": 60000}},
            "tagb": {"stats": {"videoCount": 60000}},
            "tagc": {"stats": {"videoCount": 60000}},
            "tagd": {"stats": {"videoCount": 60000}},
            "tage": {"stats": {"videoCount": 60000}},
        }

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run_cli(self, *args):
        return subprocess.run(
            [sys.executable, CHECK_BIN, "--base-url", self.base_url, *args],
            capture_output=True, text=True, encoding="utf-8",
        )

    def test_valid_and_warn_and_failures(self):
        r_ok = self._run_cli("--json", "#tiktokshopbrasil", "#dicasdecasa", "#limpeza")
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
        data = json.loads(r_ok.stdout)
        self.assertTrue(data["passed"])
        self.assertEqual(data["hashtagCounts"], {"#tiktokshopbrasil": 1200000, "#dicasdecasa": 340000, "#limpeza": 85000})

        r_warn = self._run_cli("--json", "#tiktokshopbrasil", "#nichomedio")
        self.assertEqual(r_warn.returncode, 0, r_warn.stdout + r_warn.stderr)
        wdata = json.loads(r_warn.stdout)
        self.assertTrue(wdata["passed"])
        self.assertTrue(any("#nichomedio" in w for w in wdata["warnings"]), wdata)

        for bad_args in (
            ("#tiktokshopbrasil", "#nichopiqueno"),
            ("#tiktokshopbrasil", "#fyp"),
            ("#tiktokshop", "#dicasdecasa"),
            ("#tiktokshopbrasil", "#taga", "#tagb", "#tagc", "#tagd", "#tage"),
            ("#tiktokshopbrasil", "#naoexiste_no_tiktok"),
        ):
            r_bad = self._run_cli("--json", *bad_args)
            self.assertEqual(r_bad.returncode, 1, (bad_args, r_bad.stdout))
            bdata = json.loads(r_bad.stdout)
            self.assertFalse(bdata["passed"])

    def test_from_write_only_writes_when_valid(self):
        script_path = os.path.join(self.tmp, "script.json")
        _write_json(script_path, {"caption": "Sofá limpo #tiktokshopbrasil #dicasdecasa #limpeza"})
        r_ok = self._run_cli("--from", script_path, "--write", "--json")
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
        saved = _load_json(script_path)
        self.assertEqual(saved["hashtagCounts"], {"#tiktokshopbrasil": 1200000, "#dicasdecasa": 340000, "#limpeza": 85000})

        bad_path = os.path.join(self.tmp, "bad_script.json")
        _write_json(bad_path, {"caption": "Sofá limpo #tiktokshopbrasil #nichopiqueno"})
        r_bad = self._run_cli("--from", bad_path, "--write", "--json")
        self.assertEqual(r_bad.returncode, 1, r_bad.stdout + r_bad.stderr)
        not_saved = _load_json(bad_path)
        self.assertNotIn("hashtagCounts", not_saved)


class ValidateDeliverableJsTests(unittest.TestCase):
    def setUp(self):
        from tsf import config as C
        C.load(reload=True)
        self.node = C.detect_tool("node")
        if not self.node:
            self.skipTest("node ausente")
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run_validator(self, deliverable):
        dpath = os.path.join(self.tmp, "deliverable.json")
        _write_json(dpath, deliverable)
        p = subprocess.run(
            [self.node, VALIDATOR, self.tmp],
            capture_output=True, text=True, encoding="utf-8",
        )
        return p.stdout + "\n" + p.stderr

    def _base_deliverable(self, created_at="2026-12-15"):
        d = _load_json(os.path.join(REPO, "examples", "extratora-wap-3d-v1", "deliverable.json"))
        d = copy.deepcopy(d)
        d["createdAt"] = created_at
        return d

    def test_legacy_2026_12_14_has_no_hashtag_counts_failure(self):
        out = self._run_validator(self._base_deliverable("2026-12-14"))
        self.assertNotIn("FALHA hashtagCounts", out, out)
        self.assertIn("ok    1 hashtag de TikTok Shop", out, out)

    def test_2026_12_15_hashtag_checks(self):
        d_missing = self._base_deliverable("2026-12-15")
        out_missing = self._run_validator(d_missing)
        self.assertIn("FALHA hashtagCounts presente no deliverable.json", out_missing, out_missing)

        d_shop = self._base_deliverable("2026-12-15")
        d_shop["caption"] = "Sofá limpo 😳 #tiktokshop #dicasdecasa"
        d_shop["hashtagCounts"] = {"#tiktokshop": 90000, "#dicasdecasa": 90000}
        out_shop = self._run_validator(d_shop)
        self.assertIn("FALHA exatamente 1 hashtag #tiktokshopbrasil", out_shop, out_shop)

        d_low = self._base_deliverable("2026-12-15")
        d_low["hashtagCounts"] = {
            "#tiktokshopbrasil": 2500000,
            "#limpezadesofa": 180000,
            "#extratora": 12000,
            "#spotcleaner": 64000,
            "#dicasdecasa": 4200000,
        }
        out_low = self._run_validator(d_low)
        self.assertIn("FALHA hashtag #extratora ≥ 15.000 posts (tem 12000)", out_low, out_low)

        d_warn = self._base_deliverable("2026-12-15")
        d_warn["hashtagCounts"] = {
            "#tiktokshopbrasil": 2500000,
            "#limpezadesofa": 180000,
            "#extratora": 25000,
            "#spotcleaner": 64000,
            "#dicasdecasa": 4200000,
        }
        out_warn = self._run_validator(d_warn)
        self.assertIn("ok    hashtag #extratora ≥ 15.000 posts (tem 25000)", out_warn, out_warn)
        self.assertIn("AVISO hashtag #extratora tem 25000 posts (alvo ≥ 50.000)", out_warn, out_warn)

        d_ok = self._base_deliverable("2026-12-15")
        d_ok["hashtagCounts"] = {
            "#tiktokshopbrasil": 2500000,
            "#limpezadesofa": 180000,
            "#extratora": 95000,
            "#spotcleaner": 64000,
            "#dicasdecasa": 4200000,
        }
        out_ok = self._run_validator(d_ok)
        self.assertIn("ok    exatamente 1 hashtag #tiktokshopbrasil", out_ok, out_ok)
        self.assertIn("ok    hashtagCounts presente no deliverable.json", out_ok, out_ok)
        self.assertIn("ok    hashtag #dicasdecasa ≥ 15.000 posts (tem 4200000)", out_ok, out_ok)
        self.assertNotIn("AVISO hashtag", out_ok, out_ok)


if __name__ == "__main__":
    unittest.main()
