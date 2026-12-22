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


class MultiVoiceTests(unittest.TestCase):
    def setUp(self):
        self.s = json.load(open(os.path.join(FIX, "script.json"), encoding="utf-8"))
        self.r = json.load(open(os.path.join(FIX, "research.json"), encoding="utf-8"))

    def _make_split_segments(self, script):
        from tsf import contracts as K
        words = K.speech_text(script["voiceText"]).split()
        # Divide em 3 trechos mantendo exatamente as mesmas palavras faladas
        p1 = " ".join(words[:10])
        p2 = " ".join(words[10:16])
        p3 = " ".join(words[16:])
        return [
            {"speaker": "Narrador", "role": "narrator", "text": "[curious] " + p1, "pauseAfterMs": 120},
            {"speaker": "Colega zoeiro", "role": "colega_zoeiro", "text": "[chuckles] " + p2, "pauseAfterMs": 140},
            {"speaker": "Narrador", "role": "narrator", "text": "[excited] " + p3, "pauseAfterMs": 0},
        ]

    def test_catalog_clean_and_rejected_regex_no_false_positive(self):
        from tsf import voices as V
        self.assertEqual(V.NARRATOR["voiceId"], "CstacWqMhJQlnfLPxRG4")
        for role, entry in V.SECONDARY_CAST.items():
            rej, reason = V.is_rejected_voice(entry["voiceId"], entry["voiceName"])
            self.assertFalse(rej, (role, entry, reason))
        # Luciano e Lucinda não podem ser confundidos com Lucas
        self.assertFalse(V.is_rejected_voice(voice_name="Luciano - Energetic & Dynamic (Gudi)")[0])
        self.assertFalse(V.is_rejected_voice(voice_name="Lucinda - Earthy and Wise")[0])
        # Vozes rejeitadas devem ser bloqueadas
        self.assertTrue(V.is_rejected_voice(voice_id="33B4UnXyTNbgLmdEDh5P")[0])
        self.assertTrue(V.is_rejected_voice(voice_name="Keren - Young Brazilian Female")[0])
        self.assertTrue(V.is_rejected_voice(voice_name="Matheus - Friendly")[0])
        self.assertTrue(V.is_rejected_voice(voice_name="Lendário")[0])
        self.assertTrue(V.is_rejected_voice(voice_name="Lucas")[0])
        # resolve_segment_voice
        r_narr = V.resolve_segment_voice({"speaker": "Narrador", "role": "narrator", "text": "Oi"})
        self.assertEqual(r_narr["voiceId"], V.NARRATOR["voiceId"])
        r_lax = V.resolve_segment_voice({"speaker": "Colega", "role": "colega_zoeiro", "text": "Eita!"})
        self.assertEqual(r_lax["voiceId"], "tS45q0QcrDHqHoaWdCDR")
        with self.assertRaises(ValueError):
            V.resolve_segment_voice({"speaker": "Colega", "role": "colega_zoeiro", "voiceId": "33B4UnXyTNbgLmdEDh5P", "voiceName": "Keren", "text": "Eita!"})
        # guia manual agrupado por voz
        g = V.format_manual_tts_guide({"voiceText": "Oi", "voiceSegments": [
            {"speaker": "Narrador", "role": "narrator", "text": "Parte um."},
            {"speaker": "Colega", "role": "colega_zoeiro", "text": "Parte dois!"},
            {"speaker": "Narrador", "role": "narrator", "text": "Parte três."},
        ]})
        self.assertIn("Eleven v4", g)
        self.assertIn("Portuguese", g)
        self.assertIn("tS45q0QcrDHqHoaWdCDR", g)
        self.assertIn("Parte 01, Parte 03", g)

    def test_validate_script_voice_segments(self):
        from tsf import contracts as K
        segs = self._make_split_segments(self.s)
        ok_s = dict(self.s, voiceSegments=segs)
        errs, _ = K.validate_script(ok_s, self.r)
        self.assertEqual(errs, [])

        # Voz rejeitada deve falhar
        bad_rej = json.loads(json.dumps(ok_s))
        bad_rej["voiceSegments"][1] = {"speaker": "Colega", "voiceId": "33B4UnXyTNbgLmdEDh5P", "voiceName": "Keren", "text": segs[1]["text"]}
        errs, _ = K.validate_script(bad_rej, self.r)
        self.assertTrue(any("voz proibida" in e for e in errs), errs)

        # Narrador trocado deve falhar
        bad_narr = json.loads(json.dumps(ok_s))
        bad_narr["voiceSegments"][0]["voiceId"] = "tS45q0QcrDHqHoaWdCDR"
        errs, _ = K.validate_script(bad_narr, self.r)
        self.assertTrue(any("Will" in e for e in errs), errs)

        # Texto divergente de voiceText deve falhar
        bad_txt = json.loads(json.dumps(ok_s))
        bad_txt["voiceSegments"][1]["text"] = "texto completamente diferente"
        errs, _ = K.validate_script(bad_txt, self.r)
        self.assertTrue(any("diverge" in e for e in errs), errs)

    def test_cli_voices_and_guide(self):
        p = _factory("voices", "--json")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(data["narrator"]["voiceId"], "CstacWqMhJQlnfLPxRG4")
        self.assertTrue(any(c["role"] == "colega_zoeiro" and c["voiceId"] == "tS45q0QcrDHqHoaWdCDR" for c in data["cast"]))

        tmp = tempfile.mkdtemp()
        try:
            env = {"TSF_WORK_DIR": os.path.join(tmp, "work")}
            s_multi = dict(self.s, voiceSegments=self._make_split_segments(self.s))
            sdir = os.path.join(env["TSF_WORK_DIR"], "teste-guia-v1")
            os.makedirs(os.path.join(sdir, "contracts"), exist_ok=True)
            json.dump(s_multi, open(os.path.join(sdir, "contracts", "script.json"), "w", encoding="utf-8"), ensure_ascii=False)
            g = _factory("voice", "teste-guia-v1", "--guide", env=env)
            self.assertEqual(g.returncode, 0, g.stdout + g.stderr)
            self.assertIn("Lax", g.stdout)
            self.assertIn("tS45q0QcrDHqHoaWdCDR", g.stdout)
            self.assertTrue(os.path.isfile(os.path.join(sdir, "audio", "vo_manual_guide.md")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_produce_voice_multivoice_dry_and_stitch(self):
        import array, base64, io, math, wave
        from unittest import mock
        from tsf.config import detect_tool
        if not detect_tool("ffmpeg"):
            self.skipTest("ffmpeg ausente")
        tmp = tempfile.mkdtemp()
        old_wd = os.environ.get("TSF_WORK_DIR")
        os.environ["TSF_WORK_DIR"] = os.path.join(tmp, "work")
        try:
            from tsf import config as C; C.load(reload=True)
            from tsf.util import Project, write_json
            from tsf import produce
            P = Project("multi-voz-teste-v1").ensure()
            segs = [
                {"speaker": "Narrador", "role": "narrator", "text": "Olha isso.", "pauseAfterMs": 120},
                {"speaker": "Colega zoeiro", "role": "colega_zoeiro", "text": "Eita Beto!", "pauseAfterMs": 140},
                {"speaker": "Narrador", "role": "narrator", "text": "Bora lá.", "pauseAfterMs": 0},
            ]
            write_json(P.contract("script.json"), dict(self.s, voiceText="Olha isso. Eita Beto! Bora lá.", voiceSegments=segs))

            # dry-run
            meta_dry = produce.voice(P, dry=True)
            self.assertTrue(meta_dry["multiVoice"])
            self.assertEqual(len(meta_dry["cast"]), 1)
            self.assertEqual(meta_dry["cast"][0]["voiceId"], "tS45q0QcrDHqHoaWdCDR")

            # modo real com mock de tts_request devolvendo WAVs curtos codificados em MP3/PCM via ffmpeg
            def fake_mp3_b64(amp, dur_s=0.4, sr=48000):
                n = int(sr * dur_s)
                pcm = array.array("h", [int(amp * math.sin(2 * math.pi * 440.0 * i / sr)) for i in range(n)])
                wav_p = os.path.join(tmp, "t_%d.wav" % amp)
                mp3_p = os.path.join(tmp, "t_%d.mp3" % amp)
                with wave.open(wav_p, "wb") as wf:
                    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())
                subprocess.run([detect_tool("ffmpeg"), "-v", "error", "-y", "-i", wav_p, "-c:a", "libmp3lame", "-b:a", "128k", mp3_p], check=True)
                return base64.b64encode(open(mp3_p, "rb").read()).decode()

            def fake_align(txt):
                chars = list(txt)
                t = 0.0
                st, en = [], []
                for _ in chars:
                    st.append(round(t, 3)); en.append(round(t + 0.02, 3)); t += 0.025
                return {"characters": chars, "character_start_times_seconds": st, "character_end_times_seconds": en}

            calls = []
            def fake_tts(text, vid, model_id, fmt, lang):
                calls.append((vid, text))
                amp = 10000 if vid == "CstacWqMhJQlnfLPxRG4" else 3500
                return {"audio_base64": fake_mp3_b64(amp), "alignment": fake_align(text)}

            with mock.patch.object(produce, "tts_request", side_effect=fake_tts):
                meta = produce.voice(P)
            self.assertEqual([c[0] for c in calls], ["CstacWqMhJQlnfLPxRG4", "tS45q0QcrDHqHoaWdCDR", "CstacWqMhJQlnfLPxRG4"])
            self.assertTrue(meta["multiVoice"])
            self.assertEqual(len(meta["segments"]), 3)
            self.assertTrue(os.path.isfile(P.p("audio", "vo.wav")))
            tx = json.load(open(P.p("audio", "tx", "transcript.json"), encoding="utf-8"))
            speakers = [w["speaker"] for w in tx]
            self.assertIn("Colega zoeiro", speakers)
            starts = [w["start"] for w in tx]
            self.assertEqual(starts, sorted(starts))
            # Checa que o segmento 2 (colega) começa depois do segmento 1 + pausa (~0.4 + 0.12) / 1.05
            first_colega = next(w for w in tx if w["speaker"] == "Colega zoeiro")
            self.assertGreater(first_colega["start"], 0.45)
        finally:
            if old_wd is None: os.environ.pop("TSF_WORK_DIR", None)
            else: os.environ["TSF_WORK_DIR"] = old_wd
            shutil.rmtree(tmp, ignore_errors=True)

    def test_validate_deliverable_mjs_voice_cast(self):
        from tsf.config import detect_tool
        node = detect_tool("node")
        if not node:
            self.skipTest("node ausente")
        tmp = tempfile.mkdtemp()
        try:
            src = os.path.join(REPO, "deliveries", "corda-pular-100dias-3d-v1")
            shutil.copy2(os.path.join(src, "cover.jpg"), os.path.join(tmp, "cover.jpg"))
            shutil.copy2(os.path.join(src, "video-web.mp4"), os.path.join(tmp, "video-web.mp4"))
            shutil.copy2(os.path.join(src, "video-web.mp4"), os.path.join(tmp, "video.mp4"))
            base_deliv = {
                "slug": "teste-cast-3d-v1",
                "createdAt": "2026-12-22",
                "format": "3d-explainer",
                "productName": "Produto Teste",
                "caption": "Teste #tiktokshopbrasil #dicasdecasa",
                "hashtagCounts": {"#tiktokshopbrasil": 3000000, "#dicasdecasa": 4000000},
                "cartCta": "PRODUTO AQUI",
                "spokenCta": "toca em produto aqui embaixo",
                "commentQuestion": "Curtiu?",
                "socialProofUnavailable": True,
                "productRevealPct": 0.75,
                "coverNotes": "Capa dedicada 1080x1920 com alto contraste e produto em destaque sem cobrir o rosto.",
                "voice": {
                    "name": "Will",
                    "voiceId": "CstacWqMhJQlnfLPxRG4",
                    "model": "eleven_v4",
                    "cast": [{"speaker": "Colega zoeiro", "role": "colega_zoeiro", "voiceName": "Lax", "voiceId": "tS45q0QcrDHqHoaWdCDR", "model": "eleven_v4"}],
                },
                "prerenderChecks": {},
            }
            json.dump(base_deliv, open(os.path.join(tmp, "deliverable.json"), "w", encoding="utf-8"))
            p_ok = subprocess.run([node, os.path.join(REPO, "tools", "validate-deliverable.mjs"), tmp], capture_output=True, text=True, encoding="utf-8")
            self.assertIn("ok    voice.cast[0] tem speaker, voiceId e voiceName", p_ok.stdout)
            self.assertIn("ok    voice.cast[0] (Lax) não usa voz rejeitada", p_ok.stdout)
            self.assertIn("ok    voice.cast[0] usa modelo eleven_v4", p_ok.stdout)

            bad = json.loads(json.dumps(base_deliv))
            bad["voice"]["cast"] = [{"speaker": "Colega", "role": "colega_zoeiro", "voiceName": "Keren", "voiceId": "33B4UnXyTNbgLmdEDh5P", "model": "eleven_v3"}]
            json.dump(bad, open(os.path.join(tmp, "deliverable.json"), "w", encoding="utf-8"))
            p_bad = subprocess.run([node, os.path.join(REPO, "tools", "validate-deliverable.mjs"), tmp], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p_bad.returncode, 1)
            self.assertIn("não usa voz rejeitada", p_bad.stdout)
            self.assertIn("usa modelo eleven_v4", p_bad.stdout)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_build_deliveries_index_and_ignore_index_json(self):
        from importlib.machinery import SourceFileLoader
        idx_mod = SourceFileLoader(
            "build_deliveries_index",
            os.path.join(REPO, "scripts", "build_deliveries_index.py"),
        ).load_module()
        data = idx_mod.build_index(REPO)
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["repo"], "arthurgcorreia/tiktok-shop-factory")
        self.assertEqual(data["branch"], "main")
        items = data["deliverables"]
        ids = [item["id"] for item in items]
        self.assertIn("pasta-roxa-2d-v1", ids)
        self.assertNotIn("LEGACY_SLUGS.txt", ids)
        self.assertNotIn("index.json", ids)
        self.assertEqual(items[0]["createdAt"], max(x["createdAt"] for x in items))
        self.assertEqual(items, sorted(sorted(items, key=lambda x: x["id"]), key=lambda x: x["createdAt"], reverse=True))
        for slug in (
            "barbeador-3em1-3d-v1",
            "desodorante-cristal-2d-v1",
            "desodorante-cristal-2d-v2",
            "desodorante-cristal-2d-v3",
            "fronha-cetim-3d-v1",
            "pasta-roxa-2d-v1",
            "projetor-hy320-3d-v2",
        ):
            self.assertIn(slug, ids)
        required_checks = (
            "hookRealPain2s",
            "beforeAfterInUse",
            "friendStoryVoice",
            "sfxLayerStandard",
            "maxFiveHashtags",
            "cartCtaFormat",
            "coverDeliverable",
            "noAiImageVideo",
        )
        pasta = next(item for item in items if item["id"] == "pasta-roxa-2d-v1")
        self.assertGreater(pasta["videoBytes"], 0)
        self.assertGreater(pasta["coverBytes"], 0)
        self.assertEqual(len(pasta["videoSha1"]), 40)
        self.assertEqual(len(pasta["coverSha1"]), 40)
        self.assertEqual(len(pasta["commitSha"]), 40)
        for key in required_checks:
            self.assertIsInstance(pasta["prerenderChecks"][key], bool)

        # Determinismo: duas execuções seguidas geram exatamente o mesmo JSON.
        self.assertEqual(idx_mod.serialize_index(data), idx_mod.serialize_index(idx_mod.build_index(REPO)))

        # validate-delivery.py --changed deve ignorar deliveries/index.json e LEGACY_SLUGS.txt.
        val_mod = SourceFileLoader(
            "validate_delivery",
            os.path.join(REPO, "tools", "validate-delivery.py"),
        ).load_module()
        orig_run = val_mod.subprocess.run

        class _FakeProc:
            returncode = 0
            stdout = "deliveries/index.json\ndeliveries/LEGACY_SLUGS.txt\ndeliveries/pasta-roxa-2d-v1/card.json\n"

        val_mod.subprocess.run = lambda *a, **kw: _FakeProc()
        try:
            changed = val_mod._changed_delivery_dirs()
        finally:
            val_mod.subprocess.run = orig_run
        self.assertEqual(changed, [os.path.join(val_mod.REPO, "deliveries", "pasta-roxa-2d-v1")])


