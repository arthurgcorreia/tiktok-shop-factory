"""Testes do factory (sem rede, sem gastar API, sem render longo): python -m unittest discover -s tests -v"""
import json, multiprocessing, os, shutil, subprocess, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
FIX = os.path.join(REPO, "tests", "fixtures", "extratora-wap-3d-v1")
EX = os.path.join(REPO, "examples", "extratora-wap-3d-v1")


def _factory(*args, env=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run([sys.executable, os.path.join(REPO, "factory.py"), *args], capture_output=True, text=True, env=e, encoding="utf-8")


def _claimer(qdir, n, out):
    os.environ["TSF_NO_DOTENV"] = "1"
    os.environ.pop("FACTORY_QUEUE_TOKEN", None)
    os.environ["TSF_QUEUE_DIR"] = qdir
    from tsf import config as C; C.load(reload=True)
    from tsf import queue as Q
    got = []
    for _ in range(n):
        it = Q.claim(worker="w%d" % os.getpid())
        if it: got.append(it["id"])
    out.put(got)


class Config(unittest.TestCase):
    def test_mini_yaml_matches_pyyaml(self):
        from tsf import config as C
        txt = open(os.path.join(REPO, "factory.config.yaml"), encoding="utf-8").read()
        mine = C.mini_yaml(txt)
        try:
            import yaml
        except ImportError:
            self.skipTest("sem PyYAML")
        self.assertEqual(mine, yaml.safe_load(txt))

    def test_defaults_will_v4(self):
        from tsf import config as C
        cfg = C.load(reload=True)
        self.assertEqual(cfg["voice"]["voice_id"], "CstacWqMhJQlnfLPxRG4")
        self.assertEqual(cfg["voice"]["model_id"], "eleven_v4")
        self.assertIn(cfg["render"]["backend"], ("auto", "local-cpu", "local-gpu", "runpod"))
        self.assertEqual(cfg["render"]["backend"], "runpod")  # padrão desde 18/12/2026

    def test_no_hardcoded_workspace_paths(self):
        bad = []
        for d in ("tsf", "lib", "tools", "runpod", "templates", "scripts"):
            for root, _, files in os.walk(os.path.join(REPO, d)):
                for f in files:
                    if f.endswith((".py", ".mjs", ".sh", ".ps1")):
                        p = os.path.join(root, f); s = open(p, encoding="utf-8", errors="ignore").read()
                        if "/workspace/" in s and "tests" not in root: bad.append(os.path.relpath(p, REPO))
        self.assertEqual(bad, [], "caminhos /workspace fixos: %s" % bad)


class Contracts(unittest.TestCase):
    def setUp(self):
        self.s = json.load(open(os.path.join(FIX, "script.json"), encoding="utf-8"))
        self.r = json.load(open(os.path.join(FIX, "research.json"), encoding="utf-8"))

    def test_approved_video_passes(self):
        from tsf import contracts as K
        errs, _ = K.validate_script(self.s, self.r)
        self.assertEqual(errs, [])
        self.assertEqual(K.validate_research(self.r), [])

    def test_rules_enforced(self):
        from tsf import contracts as K
        for field, value, frag in (("cartCta", "Extratora wap aqui", "CAIXA ALTA"), ("cartCta", "CARRINHO LARANJA AQUI", "cor"),
                                   ("caption", "oi #tiktokshop #fyp", "proibida"), ("caption", "oi #tiktokshop #a #b #c #d #e", "1–5"),
                                   ("spokenCta", "toca no carrinho laranja", "laranja")):
            s = dict(self.s, **{field: value})
            errs, _ = K.validate_script(s, self.r)
            self.assertTrue(any(frag.lower() in e.lower() for e in errs), (field, value, errs))

    def _hook_base(self, created):
        checks = dict(self.s["checks"])
        checks["relatableCharacter"] = {"ok": True, "note": "boneco no sofá no início e resolvido no fim"}
        base = dict(self.s, createdAt=created, title=["seu sofá", "mente"], checks=checks, hashtagCounts={
            "#tiktokshopbrasil": 2500000, "#limpezadesofa": 180000, "#extratora": 95000,
            "#spotcleaner": 64000, "#dicasdecasa": 4200000,
        })
        base["cover"] = dict(self.s["cover"], titleLines=["seu sofá", "mente"])
        return base

    def test_new_hook_opening_is_free(self):
        # 18/12/2026: nenhuma abertura é proibida; o vídeo que viralizou abre com "Como funciona ...?".
        from tsf import contracts as K
        base = self._hook_base("2026-12-18")
        for opener in (
            "Como funciona uma extratora de sujeira?",
            "Você sabe como funciona uma extratora?",
            "Sabe como funciona isso?",
            "Você sabia que o sofá guarda isso?",
            "Seu sofá parece limpo.",
            "Eu sei: você esconde esse sofá.",
        ):
            s = dict(base, voiceText=self.s["voiceText"].replace("Como funciona uma extratora de sujeira?", opener, 1))
            errs, _ = K.validate_script(s, self.r)
            self.assertEqual([e for e in errs if "notas não dizem" not in e], [], (opener, errs))
        titled = dict(base, title=["como funciona a", "extratora?"])
        titled["cover"] = dict(base["cover"], titleLines=["você sabe", "como funciona?"])
        errs, _ = K.validate_script(titled, self.r)
        self.assertFalse(any("gancho" in e and "notas não dizem" not in e for e in errs), errs)

    def test_wound_hook_rule_revoked_18_12(self):
        # 18/12/2026: painPoint e fala em 2ª pessoa deixaram de ser exigidos.
        from tsf import contracts as K
        base = self._hook_base("2026-12-18")
        self.assertNotIn("painPoint", base)
        for opener in ("Eu sei: você esconde esse sofá.", "O sofá guarda poeira, suor e gordura escondidas.",
                       "Como funciona uma corda de pular com rolamento?"):
            s = dict(base, voiceText=self.s["voiceText"].replace("Como funciona uma extratora de sujeira?", opener, 1))
            errs, _ = K.validate_script(s, self.r)
            self.assertFalse(any("painPoint" in e or "2ª pessoa" in e for e in errs), (opener, errs))
        tpl = K.script_template({}, {})
        self.assertNotIn("painPoint", tpl)

    def test_legacy_hook_opening_is_free_too(self):
        # 18/12/2026: roteiro antigo (fixture de 14/12) também não precisa mais abrir com "Como funciona ...?".
        from tsf import contracts as K
        self.assertEqual(self.s.get("createdAt"), "2026-12-14")
        before, _ = K.validate_script(self.s, self.r)
        s = dict(self.s, voiceText=self.s["voiceText"].replace(
            "Como funciona uma extratora de sujeira?", "Seu sofá parece limpo.", 1))
        errs, _ = K.validate_script(s, self.r)
        self.assertFalse(any("Como funciona" in e for e in errs), errs)
        self.assertEqual(errs, before)

    def test_no_invented_social_proof(self):
        from tsf import contracts as K
        r = dict(self.r, soldCount=None)
        errs, _ = K.validate_script(self.s, r)
        self.assertTrue(any("não inventar" in e for e in errs))


class Queue(unittest.TestCase):
    def test_concurrent_claims_never_duplicate(self):
        saved_token = os.environ.pop("FACTORY_QUEUE_TOKEN", None)  # este teste é da fila local em arquivo
        saved_no_dotenv = os.environ.get("TSF_NO_DOTENV")
        os.environ["TSF_NO_DOTENV"] = "1"
        tmp = tempfile.mkdtemp()
        try:
            os.environ["TSF_QUEUE_DIR"] = tmp
            from tsf import config as C; C.load(reload=True)
            from tsf import queue as Q
            ids = [Q.add("https://vt.tiktok.com/T%02d/" % i)["id"] for i in range(12)]
            ctx = multiprocessing.get_context("spawn"); out = ctx.Queue()
            ps = [ctx.Process(target=_claimer, args=(tmp, 6, out)) for _ in range(3)]
            for p in ps: p.start()
            got = [x for _ in ps for x in out.get(timeout=60)]
            for p in ps: p.join(30)
            self.assertEqual(sorted(got), sorted(ids)); self.assertEqual(len(set(got)), len(got))
            Q.finish(ids[0]); Q.finish(ids[1], failed=True, note="teste"); Q.release(ids[2])
            st = {i["id"]: i["status"] for i in Q.list_items()}
            self.assertEqual((st[ids[0]], st[ids[1]], st[ids[2]]), ("done", "failed", "pending"))
            self.assertFalse(os.path.exists(os.path.join(tmp, ".lock")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            os.environ.pop("TSF_QUEUE_DIR", None)
            if saved_no_dotenv is None: os.environ.pop("TSF_NO_DOTENV", None)
            else: os.environ["TSF_NO_DOTENV"] = saved_no_dotenv
            if saved_token is not None: os.environ["FACTORY_QUEUE_TOKEN"] = saved_token


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.env = {"TSF_WORK_DIR": os.path.join(self.tmp, "work")}

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def test_doctor_runs(self):
        p = _factory("doctor", "--fast", "--json")
        rows = json.loads(p.stdout[:p.stdout.rindex("]") + 1])
        self.assertTrue(any(r["name"] == "ffmpeg" for r in rows))

    def test_dry_run_on_existing_analysis(self):
        src = "/workspace/ref-3d/ref4" if os.path.isdir("/workspace/ref-3d/ref4") else os.path.join(REPO, "examples", "ref-analyses", "ref4")
        p = _factory("run", "--from-analysis", src, "--dry-run", env=self.env)
        self.assertEqual(p.returncode, 0, p.stdout[-3000:] + p.stderr[-2000:])
        self.assertIn("dry-run completo", p.stdout)
        slug = [d for d in os.listdir(self.env["TSF_WORK_DIR"]) if not d.startswith("_")][0]
        root = os.path.join(self.env["TSF_WORK_DIR"], slug)
        for f in ("analysis/analysis.json", "analysis/metadata.json", "contracts/research.json", "contracts/script.json", "state.json"):
            self.assertTrue(os.path.isfile(os.path.join(root, f)), f)
        meta = json.load(open(os.path.join(root, "analysis", "metadata.json"), encoding="utf-8"))
        self.assertIn("shop_anchor", meta)

    def test_original_project_without_reference(self):
        p = _factory("3d", "--original", "--slug", "produto-original-3d-v1", "--dry-run", env=self.env)
        self.assertEqual(p.returncode, 0, p.stdout[-3000:] + p.stderr[-2000:])
        root = os.path.join(self.env["TSF_WORK_DIR"], "produto-original-3d-v1")
        meta = json.load(open(os.path.join(root, "analysis", "metadata.json"), encoding="utf-8"))
        analysis = json.load(open(os.path.join(root, "analysis", "analysis.json"), encoding="utf-8"))
        self.assertTrue(meta.get("original"))
        self.assertTrue(analysis.get("original"))
        self.assertTrue(os.path.isfile(os.path.join(root, "contracts", "research.json")))

    def test_timeline_reproduces_approved_video(self):
        """Contratos do vídeo aprovado + transcrição real -> timeline/overlay iguais ao feito à mão (regressão da generalização)."""
        os.environ["TSF_WORK_DIR"] = self.env["TSF_WORK_DIR"]
        from tsf import config as C; C.load(reload=True)
        from tsf.util import Project, write_json
        from tsf import produce, post
        P = Project("extratora-teste-3d-v1").ensure()
        for f in ("script.json", "research.json"): shutil.copy2(os.path.join(FIX, f), P.contract(f))
        shutil.copy2(os.path.join(EX, "audio", "tx", "transcript.json"), P.p("audio", "tx", "transcript.json"))
        write_json(P.p("audio", "voice.json"), dict(name="Will", voiceId="CstacWqMhJQlnfLPxRG4", model="eleven_v4"))
        produce.research(P); produce.script(P)
        produce.blender(P, dry=True)
        tl = json.load(open(P.p("timeline.json"), encoding="utf-8")); ref = json.load(open(os.path.join(EX, "timeline.json"), encoding="utf-8"))
        self.assertEqual([s["id"] for s in tl["shots"]], [s["id"] for s in ref["shots"]])
        diffs = [abs(a - b) for a, b in zip(tl["cuts"], ref["cuts"])]
        self.assertLessEqual(max(diffs), 0.6, diffs)
        self.assertLessEqual(abs(tl["duration"] - ref["duration"]), 1.5)
        ov = json.load(open(P.p("overlay.json"), encoding="utf-8"))
        self.assertTrue(0.65 <= ov["productRevealPct"] <= 0.85, ov["productRevealPct"])
        self.assertEqual(len(ov["pills"]), 39)
        self.assertTrue(os.path.isfile(P.script_py()))
        from tsf.config import detect_tool
        if detect_tool("ffmpeg"):
            subprocess.run([detect_tool("ffmpeg"), "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "57", P.p("audio", "vo.wav")], check=True)
            t = post.make_sfx_timeline(P)
            self.assertGreaterEqual(len(t["visualEvents"]), 40)
            gaps = [b["t"] - a["t"] for a, b in zip(t["visualEvents"], t["visualEvents"][1:])]
            self.assertLessEqual(max(gaps), 3.5)
        os.environ.pop("TSF_WORK_DIR")

    def test_scene_scaffold_runs_in_blender(self):
        from tsf import config as C; C.load(reload=True)
        bl = C.detect_blender()
        if not bl: self.skipTest("Blender ausente")
        os.environ["TSF_WORK_DIR"] = self.env["TSF_WORK_DIR"]; C.load(reload=True)
        from tsf.util import Project, write_json
        from tsf import produce
        P = Project("mini-3d-v1").ensure()
        tl = dict(fps=30, voOffset=0.15, duration=2.0, cuts=[1.0], innerCuts=[], shots=[dict(id="s01", start=0, end=1.0, frames=30, desc="a"), dict(id="s02", start=1.0, end=2.0, frames=30, desc="b")])
        write_json(P.p("timeline.json"), tl)
        path, created = produce.scaffold_scenes(P, tl)
        r = subprocess.run([bl, "-b", "--factory-startup", "-P", path, "--", "s01", "--events-only"], capture_output=True, text=True, timeout=300, env=C.tool_env())
        self.assertTrue(os.path.isfile(P.p("blender", "events", "s01.json")), r.stdout[-2000:] + r.stderr[-2000:])
        os.environ.pop("TSF_WORK_DIR")


if __name__ == "__main__":
    unittest.main()


class RenderBackendPadrao(unittest.TestCase):
    """Desde 18/12/2026: RunPod é o padrão do render 3D; local-cpu só fallback (sem chave ou falha do RunPod)."""

    def setUp(self):
        from unittest import mock
        from tsf import produce
        self.produce, self.mock, self.calls = produce, mock, []
        self.old_key = os.environ.get("RUNPOD_API_KEY")

    def tearDown(self):
        if self.old_key is None: os.environ.pop("RUNPOD_API_KEY", None)
        else: os.environ["RUNPOD_API_KEY"] = self.old_key

    def _fake(self, fail_runpod=False):
        def f(P, dry=False, test=None, backend=None, only=None):
            b = backend or self.produce.C.get("render.backend")
            if b == "auto": b = "runpod" if os.environ.get("RUNPOD_API_KEY") else "local-cpu"
            if test: b = "local-cpu"
            self.calls.append(b)
            if b == "runpod" and fail_runpod:
                raise self.produce.StageError("falha simulada do RunPod")
        return f

    def _run(self, key=True, fail_runpod=False, **kw):
        if key: os.environ["RUNPOD_API_KEY"] = "test-key"
        else: os.environ.pop("RUNPOD_API_KEY", None)
        self.calls.clear()
        with self.mock.patch.object(self.produce, "_render", self._fake(fail_runpod)):
            self.produce.render(None, **kw)
        return list(self.calls)

    def test_padrao_e_runpod_com_chave(self):
        self.assertEqual(self._run(), ["runpod"])
        self.assertEqual(self._run(backend="auto"), ["runpod"])

    def test_sem_chave_cai_para_local_cpu(self):
        self.assertEqual(self._run(key=False), ["local-cpu"])

    def test_falha_do_runpod_cai_para_local_cpu(self):
        self.assertEqual(self._run(fail_runpod=True), ["runpod", "local-cpu"])

    def test_local_cpu_explicito_nunca_vai_ao_runpod(self):
        self.assertEqual(self._run(backend="local-cpu"), ["local-cpu"])
        self.assertEqual(self._run(test="s01:1"), ["local-cpu"])
