"""Guards, comandos /3d /2d, capa e entregas legado."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def _run(args):
    return subprocess.run(args, cwd=REPO, capture_output=True, text=True, encoding="utf-8")


class ParserAliases(unittest.TestCase):
    def test_3d_and_2d_commands_exist(self):
        from tsf.cli import build_parser
        p = build_parser()
        a3 = p.parse_args(["3d", "https://vt.tiktok.com/XXXX/"])
        a2 = p.parse_args(["2d", "https://vt.tiktok.com/XXXX/"])
        orig = p.parse_args(["3d", "--original", "--slug", "produto-original-3d-v1"])
        self.assertEqual(a3.format, "3d")
        self.assertEqual(a2.format, "2d")
        self.assertTrue(orig.original)
        self.assertEqual(orig.slug, "produto-original-3d-v1")
        self.assertEqual(p.parse_args(["run", "x"]).format, None)


class ResearchSearchTermOptional(unittest.TestCase):
    def test_research_without_search_term_passes(self):
        from tsf import contracts as K
        r = json.load(open(os.path.join(REPO, "tests", "fixtures", "extratora-wap-3d-v1", "research.json"), encoding="utf-8"))
        r.pop("searchTerm", None)
        r.pop("searchTermEvidence", None)
        self.assertEqual(K.validate_research(r), [])

    def test_csi_rejected(self):
        from tsf import contracts as K
        r = json.load(open(os.path.join(REPO, "tests", "fixtures", "extratora-wap-3d-v1", "research.json"), encoding="utf-8"))
        r["searchTermEvidence"] = {"notes": "conferido no Creator Search Insights"}
        errs = K.validate_research(r)
        self.assertTrue(any("Creator Search Insights" in e for e in errs), errs)


class Guards(unittest.TestCase):
    def test_parity_script(self):
        proc = _run([sys.executable, os.path.join(REPO, "tools", "check-instruction-parity.py")])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_legacy_deliveries_pass(self):
        proc = _run([sys.executable, os.path.join(REPO, "tools", "validate-delivery.py")])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_new_delivery_rejects_fixed_hook(self):
        sys.path.insert(0, os.path.join(REPO, "tools"))
        from importlib.machinery import SourceFileLoader
        mod = SourceFileLoader("validate_delivery", os.path.join(REPO, "tools", "validate-delivery.py")).load_module()
        with tempfile.TemporaryDirectory() as tmp:
            slug_dir = os.path.join(tmp, "produto-novo-3d-v1")
            os.makedirs(slug_dir)
            # reuse a real legacy cover/video so size/dimension pass, then mark as new slug
            src = os.path.join(REPO, "deliveries", "corda-pular-100dias-3d-v1")
            for name in ("cover.jpg", "video-web.mp4"):
                with open(os.path.join(src, name), "rb") as hin, open(os.path.join(slug_dir, name), "wb") as hout:
                    hout.write(hin.read())
            card = {
                "id": "produto-novo-3d-v1",
                "video": "video-web.mp4",
                "cover": "cover.jpg",
                "caption": "Eu sei que você odeia isso #tiktokshopbrasil",
                "productName": "Produto",
                "cartCta": "PRODUTO AQUI",
            }
            deliverable = {
                "slug": "produto-novo-3d-v1",
                "createdAt": "2026-12-20",
                "caption": card["caption"],
                "script": "Eu sei que você odeia isso.",
                "coverNotes": "curto",
            }
            json.dump(card, open(os.path.join(slug_dir, "card.json"), "w", encoding="utf-8"))
            json.dump(deliverable, open(os.path.join(slug_dir, "deliverable.json"), "w", encoding="utf-8"))
            errs = mod.check_delivery(slug_dir)
            self.assertTrue(any("gancho fixo" in e for e in errs), errs)
            self.assertTrue(any("coverNotes" in e for e in errs), errs)


class SyncCommands(unittest.TestCase):
    def test_claude_commands_match_docs(self):
        for name in ("3d.md", "2d.md"):
            a = open(os.path.join(REPO, "docs", "commands", name), encoding="utf-8").read()
            b = open(os.path.join(REPO, ".claude", "commands", name), encoding="utf-8").read()
            self.assertEqual(a, b)


class HookRegistry(unittest.TestCase):
    def test_registry_has_existing_hooks(self):
        path = os.path.join(REPO, "analytics", "ganchos.json")
        data = json.load(open(path, encoding="utf-8"))
        self.assertEqual(data["version"], 1)
        slugs = {e["slug"] for e in data["entries"]}
        self.assertIn("corda-pular-3d-v1", slugs)
        self.assertIn("papa-bolinhas-3d-v2", slugs)
        md = open(os.path.join(REPO, "analytics", "GANCHOS.md"), encoding="utf-8").read()
        self.assertIn("gló, gló, gló", md)
        self.assertIn("corda-pular-3d-v1", md)
