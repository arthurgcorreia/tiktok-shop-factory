
import copy
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from tsf.character_standard import check_delivery_standard, check_story
from tsf.replacement import match, validate_replacements

spec = importlib.util.spec_from_file_location("retire_superseded", os.path.join(REPO, "scripts", "retire_superseded.py"))
retire = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retire)


def dump(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class FakeClient:
    def __init__(self):
        self.items = {}
        self.content = {}
        self.notes = {}
        self.writes = []
        self.before_patch = None

    def deliveries(self):
        return copy.deepcopy(self.items)

    def get(self, slug):
        if slug not in self.items:
            raise OSError("não encontrado")
        return copy.deepcopy(self.items[slug])

    def request(self, url):
        return self.content[url]

    def feedback(self):
        return copy.deepcopy(self.notes)

    def retire(self, slug):
        self.writes.append(slug)
        self.items[slug]["status"] = "descartado"

    def remote_meta(self, slug, item):
        return None


class ReplacementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = self.tmp.name
        self.client = FakeClient()
        self.entries = []
        self.old = "produto-3d-v1"
        self.new = "produto-3d-v2"
        self.add(self.old, "2027-01-01T10:00:00Z")
        self.add(self.new, "2027-01-01T11:00:00Z")

    def add(self, slug, created, product="Produto", ref="https://www.tiktok.com/@a/video/1", **extra):
        base = os.path.join(self.repo, "deliveries", slug)
        os.makedirs(base, exist_ok=True)
        meta = {"slug": slug, "createdAt": created, "productName": product, "referenceUrl": ref, **extra}
        dump(os.path.join(base, "deliverable.json"), meta)
        dump(os.path.join(base, "card.json"), {"id": slug, "referenceUrl": ref})
        entry = {"id": slug, "createdAt": created, "referenceUrl": ref}
        item = {"id": slug, "createdAt": created, "status": "pronto", "referenceUrl": ref}
        for kind, default in (("video", "video-web.mp4"), ("cover", "cover.jpg")):
            data = (slug + kind).encode()
            with open(os.path.join(base, default), "wb") as f:
                f.write(data)
            url = f"/api/media/{slug}/{kind}"
            entry[kind + "Bytes"] = len(data)
            entry[kind + "Sha1"] = hashlib.sha1(data).hexdigest()
            item[kind + "Url"] = url
            self.client.content[url] = data
        self.entries = [e for e in self.entries if e["id"] != slug] + [entry]
        dump(os.path.join(self.repo, "deliveries", "index.json"), {"deliverables": self.entries})
        self.client.items[slug] = item

    def run_it(self, apply=True, slugs=None):
        self.logs = []
        return retire.run(self.repo, self.client, slugs or [self.new], apply=apply, log=self.logs.append)

    def edit_new(self, **kw):
        p = os.path.join(self.repo, "deliveries", self.new, "deliverable.json")
        d = load(p)
        d.update(kw)
        dump(p, d)

    def test_retires_only_after_verified_and_preserves_feedback_and_files(self):
        self.client.notes[self.old] = {"slug": self.old, "status": "pronto", "note": "ajustar a capa",
                                      "reasons": [], "updatedAt": "2027-01-01T10:30:00Z"}
        before = copy.deepcopy(self.client.notes)
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.client.items[self.old]["status"], "descartado")
        self.assertEqual(self.client.items[self.new]["status"], "pronto")
        self.assertEqual(self.client.notes, before)
        self.assertTrue(os.path.isfile(os.path.join(self.repo, "deliveries", self.old, "video-web.mp4")))
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.client.writes, [self.old])

    def test_dry_run_does_not_write(self):
        self.assertEqual(self.run_it(apply=False), 0)
        self.assertEqual(self.client.writes, [])
        self.assertTrue(any("retiraria" in x for x in self.logs))

    def test_new_not_live_keeps_old(self):
        del self.client.items[self.new]
        self.assertEqual(self.run_it(), 1)
        self.assertEqual(self.client.writes, [])

    def test_media_mismatch_keeps_old(self):
        for kind in ("video", "cover"):
            with self.subTest(kind=kind):
                url = self.client.items[self.new][kind + "Url"]
                original = self.client.content[url]
                self.client.content[url] = b"conteudo antigo"
                self.assertEqual(self.run_it(), 1)
                self.assertEqual(self.client.writes, [])
                self.client.content[url] = original

    def test_discarded_new_version_keeps_old(self):
        self.client.items[self.new]["status"] = "descartado"
        self.assertEqual(self.run_it(),0)
        self.assertEqual(self.client.writes, [])

    def test_preserves_posted_and_discarded(self):
        for status in ("postado", "descartado"):
            self.client.items[self.old]["status"] = status
            self.assertEqual(self.run_it(), 0)
            self.assertEqual(self.client.items[self.old]["status"], status)
        self.assertEqual(self.client.writes, [])

    def test_rechecks_status_after_media_verification(self):
        original = self.client.request
        def request(url):
            self.client.items[self.old]["status"] = "postado"
            return original(url)
        self.client.request = request
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.client.writes, [])

    def test_unrelated_videos_are_not_matched(self):
        self.add("produto-3d-v3", "2027-01-01T12:00:00Z", product="Outro produto")
        self.add("produto-outro-3d-v4", "2027-01-01T13:00:00Z")
        self.add("produto-2d-v4", "2027-01-01T13:00:00Z")
        self.add("produto-3d-v5", "2027-01-01T14:00:00Z", product="Produto", ref="https://www.tiktok.com/@b/video/2")
        self.assertEqual(self.run_it(slugs=["produto-3d-v3", "produto-outro-3d-v4", "produto-2d-v4", "produto-3d-v5"]), 0)
        self.assertEqual(self.client.writes, [])

    def test_explicit_replacement_with_different_name(self):
        renamed = "outro-nome-3d-v1"
        self.add(renamed, "2027-01-01T12:00:00Z", replaces=[self.old])
        self.assertEqual(self.run_it(slugs=[renamed]), 0)
        self.assertEqual(self.client.writes, [self.old])

    def test_opt_out(self):
        self.edit_new(replaces=[])
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.client.writes, [])

    def test_invalid_explicit_replacement(self):
        self.edit_new(replaces=[self.new])
        d = load(os.path.join(self.repo, "deliveries", self.new, "deliverable.json"))
        self.assertTrue(validate_replacements(self.repo, self.new, d))
        d["replaces"] = ["../fora"]
        self.assertTrue(validate_replacements(self.repo, self.new, d))

    def test_manual_restore_after_new_version_is_preserved(self):
        self.client.notes[self.old] = {"status": "pronto", "note": "", "updatedAt": "2027-01-01T12:00:00Z"}
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.client.writes, [])

    def test_feedback_failure_prevents_retirement(self):
        def fail():
            raise OSError("feedback indisponível")
        self.client.feedback = fail
        self.assertEqual(self.run_it(), 1)
        self.assertEqual(self.client.writes, [])

    def test_retained_delivery_is_untouched(self):
        self.add("projetor-hy320-3d-v1", "2026-12-15T00:00:00Z")
        self.add("projetor-hy320-3d-v2", "2026-12-16T00:00:00Z")
        self.assertEqual(self.run_it(slugs=["projetor-hy320-3d-v2"]), 0)
        self.assertEqual(self.client.writes, [])


class CharacterStandardTests(unittest.TestCase):
    def story(self, slug="camiseta-canelada-3d-v2"):
        return load(os.path.join(REPO, "deliveries", slug, "contracts", "story.json"))

    def test_current_couple_story_with_flirty_humor_is_allowed(self):
        d = self.story()
        d["situation"]["premise"] = "Casal adulto flerta de forma leve no quarto."
        self.assertEqual(check_story(d), [])

    def test_rejected_colchaz_is_blocked_as_new_story(self):
        d = self.story("lencol-colchaz-casal-3d-v2")
        self.assertTrue(check_story(d))
        d["castFormat"] = "clay_bonequinhos"
        for ch in d["characters"]:
            ch["subjectKind"] = "clay_bonequinho"
            ch["components"].append({"id": "char_clay_bonequinho_v1"})
        self.assertTrue(any("char_studio_human_v1" in e for e in check_story(d)))

    def test_other_retired_humans_and_realistic_texture(self):
        for cid in ("char_stylized_human_v1", "char_stylized_human_v2", "char_rocketbox_native_v1"):
            d = self.story()
            d["componentMap"]["reused"].append({"id": cid})
            self.assertTrue(check_story(d), cid)
        d = self.story()
        d["texturesAndLighting"]["characterTextures"] = ["subsurface_skin_pbr"]
        self.assertTrue(check_story(d))
        d["texturesAndLighting"]["characterTextures"] = ["Massinha fosca, sem texturas realistas"]
        self.assertEqual(check_story(d), [])

    def test_new_delivery_requires_story_and_rejects_retired_character(self):
        with tempfile.TemporaryDirectory() as repo:
            folder = os.path.join(repo, "deliveries", "novo-3d-v1")
            os.makedirs(folder)
            meta = {"format": "3d-explainer"}
            self.assertTrue(check_delivery_standard(folder, meta, repo=repo))
            dump(os.path.join(folder, "contracts", "story.json"), self.story())
            self.assertEqual(check_delivery_standard(folder, meta, repo=repo), [])
            dump(os.path.join(folder, "contracts", "story.json"), self.story("lencol-colchaz-casal-3d-v2"))
            self.assertTrue(check_delivery_standard(folder, meta, repo=repo))

    def test_historical_delivery_remains_untouched(self):
        folder = os.path.join(REPO, "deliveries", "lencol-colchaz-casal-3d-v2")
        meta = load(os.path.join(folder, "deliverable.json"))
        self.assertEqual(check_delivery_standard(folder, meta), [])


if __name__ == "__main__":
    unittest.main()
