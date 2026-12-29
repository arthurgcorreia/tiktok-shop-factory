import copy
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from tsf import aura_rules as R  # noqa: E402


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


EDIT = load("aura_drop_edit_test", "tools/aura-drop-edit.py")
DELIVERY = load("validate_delivery_aura_test", "tools/validate-delivery.py")
GOOD = "Se seu pai gosta de churrasco, você tem que fazer isso"


def run(cmd):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, cwd=REPO)


class TestAuraMusicOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import soundfile as sf
        from PIL import Image

        cls.tmp = tempfile.TemporaryDirectory(prefix="aura-test-")
        cls.root = pathlib.Path(cls.tmp.name)
        sr = 22050
        t = np.arange(sr * 8) / sr
        y = np.zeros_like(t)
        for b in np.arange(0.0, 8.0, 0.5):
            n = int(b * sr)
            length = min(int(0.45 * sr), len(y) - n)
            tt = np.arange(length) / sr
            amp = 0.12 if b < 3.5 else 0.5
            y[n:n + length] += amp * np.sin(2 * np.pi * 90 * tt) * np.exp(-tt * 7)
        y += 0.04 * np.sin(2 * np.pi * 220 * t)
        sf.write(cls.root / "musica.wav", np.stack([y, y], axis=1), sr)
        p = run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=120x214:rate=30:duration=2",
                 "-f", "lavfi", "-i", "sine=frequency=1200:duration=2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", cls.root / "heroi.mp4"])
        if p.returncode:
            raise RuntimeError(p.stderr)
        Image.new("RGB", (120, 214), (180, 60, 40)).save(cls.root / "produto.jpg")
        cls.spec = {
            "trackId": "metamorphosis", "music": "musica.wav", "duration": 8, "text": GOOD,
            "width": 120, "height": 214, "preset": "ultrafast",
            "heroClips": ["heroi.mp4"],
            "productClips": [{"file": "produto.jpg", "source": "A"}, {"file": "heroi.mp4", "source": "B"}],
        }
        cls.rendered = cls.root / "render"
        cls.meta = EDIT.render(copy.deepcopy(cls.spec), cls.rendered, cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.case = tempfile.TemporaryDirectory(prefix="aura-caso-")
        self.dir = pathlib.Path(self.case.name) / "teste-aura-novo"
        self.dir.mkdir()
        self.d = json.loads((REPO / "deliveries" / "facas-laminas-caos-aura-v1" / "deliverable.json").read_text(encoding="utf-8"))
        # Parte apenas dos campos comuns e monta metadados de uma entrega nova.
        base = json.loads((REPO / "deliveries" / "capacete-peels-urb2-mandaloriano-aura-v2" / "deliverable.json").read_text(encoding="utf-8"))
        for k in ("sfxProfile", "sfxTimelinePlaced", "sfxPlan"):
            base.pop(k, None)
        base["prerenderChecks"].pop("sfxLayerStandard", None)
        base["prerenderChecks"].pop("sfxTimelinePlaced", None)
        base["prerenderChecks"]["musicOnlyBeatSync"] = True
        base["slug"] = "teste-aura-novo"
        base["referenceReplication"]["sound"] = "Somente a música METAMORPHOSIS."
        # Linha do tempo de metadados, sem depender do arquivo de vídeo nos testes unitários.
        beats = [round(0.1 + i * 0.5, 4) for i in range(40)]
        base["beatMap"] = {"fps": 30, "bpm": 120, "duration": 20.0, "beats": beats,
                           "onsets": list(beats), "dropTime": 8.1}
        base["auraTimeline"] = {
            "cuts": [2.1, 4.1, 8.1, 10.1],
            "effects": [
                {"type": "flash", "t": 8.1},
                {"type": "shake", "t": 8.1},
                {"type": "zoom", "t": 10.1},
                {"type": "speed-ramp", "t": 7.6, "end": 8.1},
            ],
        }
        base["productRevealPct"] = 8.1 / 20.0
        base["audio"] = {
            "mode": "music-only", "trackId": "metamorphosis",
            "layers": [{"type": "music", "file": "musica.wav"}],
            "processing": ["normalization", "fade-in", "fade-out"],
        }
        base["auraOverlay"]["centeredText"] = GOOD
        self.d = base
        (self.dir / "qa" / "audio").mkdir(parents=True)
        (self.dir / "qa" / "audio" / "report.json").write_text(json.dumps({"passed": True, "profile": "music-only"}), encoding="utf-8")

    def tearDown(self):
        self.case.cleanup()

    def save(self, d=None):
        (self.dir / "deliverable.json").write_text(json.dumps(self.d if d is None else d, ensure_ascii=False), encoding="utf-8")

    def node(self):
        self.save()
        return run(["node", REPO / "tools" / "validate-deliverable.mjs", self.dir])

    def assert_blocked(self, fragment):
        self.save()
        errs = R.check_deliverable(self.dir)
        self.assertTrue(any(fragment in e for e in errs), errs)
        out = self.node()
        self.assertEqual(out.returncode, 1)
        self.assertTrue(any(line.startswith("FALHA") and fragment in line for line in out.stdout.splitlines()), out.stdout + out.stderr)

    def test_valid_music_only_metadata(self):
        self.save()
        self.assertEqual(R.check_deliverable(self.dir), [])
        out = self.node()
        self.assertIn("ok    Aura Drop somente música", out.stdout, out.stdout + out.stderr)
        self.assertNotIn("FALHA sfx", out.stdout)
        self.assertNotIn("FALHA prerenderChecks.musicOnlyBeatSync", out.stdout)

    def test_blocks_sfx_and_voice_metadata(self):
        variants = [
            ("sfx", [{"file": "transicao.wav", "t": 2.1}]),
            ("soundEffects", ["whoosh.mp3"]),
            ("sfxPlan", "plano.json"),
            ("sfxProfile", "padrao-v3"),
            ("narration", "fala.wav"),
        ]
        original = copy.deepcopy(self.d)
        for key, value in variants:
            with self.subTest(key=key):
                self.d = copy.deepcopy(original)
                self.d[key] = value
                self.assert_blocked("somente música: efeito sonoro ou voz proibido")

    def test_blocks_extra_audio_layer_and_sidecar(self):
        self.d["audio"]["layers"].append({"type": "whoosh", "file": "arquivo.wav"})
        self.assert_blocked("audio.layers")
        self.d["audio"]["layers"].pop()
        (self.dir / "timeline.json").write_text(json.dumps({"tracks": [{"type": "sfx", "file": "x.wav"}]}), encoding="utf-8")
        self.assert_blocked("timeline.json")

    def test_blocks_sfx_file_in_folder(self):
        (self.dir / "sfx").mkdir()
        (self.dir / "sfx" / "cue-00.wav").write_bytes(b"RIFF")
        self.assert_blocked("arquivo sfx/cue-00.wav")
        errs = DELIVERY.check_delivery(str(self.dir))
        self.assertTrue(any("arquivo sfx/cue-00.wav" in e for e in errs), errs)

    def test_requires_beat_map_and_cuts(self):
        saved = self.d.pop("beatMap")
        self.assert_blocked("exige beatMap")
        self.d["beatMap"] = saved
        self.d.pop("auraTimeline")
        self.assert_blocked("exige os cortes")

    def test_cut_tolerance_one_frame(self):
        self.d["auraTimeline"]["cuts"][0] = 2.1 + 1 / 30
        self.save()
        self.assertEqual(R.check_deliverable(self.dir), [])
        self.d["auraTimeline"]["cuts"][0] = 2.1 + 2 / 30
        self.assert_blocked("fora da batida")

    def test_all_effects_must_start_on_beats(self):
        original = copy.deepcopy(self.d)
        for typ in ("flash", "shake", "zoom", "speed-ramp"):
            with self.subTest(tipo=typ):
                self.d = copy.deepcopy(original)
                self.d["auraTimeline"]["effects"].append({"type": typ, "t": 3.35})
                self.assert_blocked("fora da batida")

    def test_requires_cut_on_drop(self):
        self.d["auraTimeline"]["cuts"].remove(8.1)
        self.assert_blocked("falta corte no drop")

    def test_blocks_unknown_music(self):
        self.d["audioUrl"] = "https://www.tiktok.com/music/desconhecida-123456789"
        self.assert_blocked("phonk famoso")

    def test_adapted_texts_pass_and_generic_texts_fail(self):
        for text in (
            GOOD,
            "Se você anda de moto todo dia, você tem que fazer isso",
            "Se seu cachorro derrete no calor, você tem que ver isso",
            "Se sua mãe adora cuidar da pele, olha esse presente",
        ):
            with self.subTest(text=text):
                self.assertEqual(R.text_errors(text), [])
        for text in (
            "NÃO CLICA NO CARRINHO LARANJA SE NÃO AGUENTA",
            "nao clica no carrinho",
            "SE VOCÊ NÃO AGUENTA, PULA",
            "O QUE TEM NO CARRINHO LARANJA NÃO É PRA QUALQUER UM",
            "CLIQUE AQUI",
            "Esta faca é feita de aço inoxidável",
        ):
            with self.subTest(text=text):
                self.assertTrue(R.text_errors(text))
        self.d["auraOverlay"]["centeredText"] = "NÃO CLICA NO CARRINHO LARANJA SE NÃO AGUENTA"
        self.assert_blocked("texto central proibido")
        with self.assertRaises(ValueError):
            EDIT.render_tiktok_classic_overlay(self.d["auraOverlay"]["centeredText"], str(self.dir / "x.png"))

    def test_other_formats_keep_dense_sfx(self):
        for fmt in ("reference", "surprise-reveal"):
            with self.subTest(fmt=fmt):
                self.d["editFormat"] = fmt
                self.assertFalse(R.applies(self.d, self.dir))
                out = self.node()
                self.assertIn("FALHA prerenderChecks.sfxLayerStandard = true", out.stdout)
                self.assertIn("FALHA sfxTimelinePlaced", out.stdout)
                self.assertNotIn("Aura Drop somente música", out.stdout)

    def test_previous_deliveries_are_exempt(self):
        for slug in R.LEGACY_AURA_SLUGS:
            folder = REPO / "deliveries" / slug
            if folder.is_dir():
                self.assertEqual(R.check_deliverable(folder), [])

    def test_default_timeline_is_driven_by_beats(self):
        bm = self.meta["beatMap"]
        tl = self.meta["auraTimeline"]
        self.assertAlmostEqual(bm["dropTime"], 3.5, delta=0.08)
        self.assertTrue(bm["onsets"])
        self.assertTrue(any(b < 1 for b in bm["beats"]), bm["beats"])
        self.assertTrue(tl["cuts"])
        self.assertEqual({e["type"] for e in tl["effects"]} >= {"flash", "shake", "zoom", "speed-ramp"}, True)
        for t in tl["cuts"] + [e["t"] for e in tl["effects"]]:
            self.assertLessEqual(min(abs(t - b) for b in bm["beats"]), 1 / 30 + 1e-6)
        drop_shot = next(s for s in tl["shots"] if s["role"] == "product")
        self.assertLessEqual(abs(drop_shot["start"] - bm["dropTime"]), 1 / 30 + 1e-6)

    def test_manual_events_snap_to_beats(self):
        spec = copy.deepcopy(self.spec)
        spec["cuts"] = [1.32, 2.2]
        spec["effects"] = [{"type": "zoom", "t": 4.63}, {"type": "speed-ramp", "t": 5.4, "end": 6.1}]
        bm = self.meta["beatMap"]
        meta = EDIT.build_timeline(spec, self.root, beat_map=bm)
        for t in meta["auraTimeline"]["cuts"] + [e["t"] for e in meta["auraTimeline"]["effects"]]:
            self.assertLessEqual(min(abs(t - b) for b in bm["beats"]), 1 / 30 + 1e-6)
        spec["sfx"] = ["whoosh.wav"]
        with self.assertRaises(ValueError):
            EDIT.build_timeline(spec, self.root, beat_map=bm)

    def test_default_cli_plan(self):
        inp = self.root / "entrada.json"
        inp.write_text(json.dumps(self.spec, ensure_ascii=False), encoding="utf-8")
        out = self.dir / "plano"
        p = run([sys.executable, REPO / "tools" / "aura-drop-edit.py", inp, "--out", out])
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        d = json.loads((out / "deliverable.json").read_text(encoding="utf-8"))
        self.assertEqual(d["audio"]["mode"], "music-only")
        self.assertEqual(json.loads((out / "beat-map.json").read_text(encoding="utf-8"))["beats"], d["beatMap"]["beats"])

    def test_rendered_audio_is_pure_music_and_qa_detects_added_sound(self):
        folder = self.dir / "audio"
        shutil.copytree(self.rendered, folder)
        qa = [sys.executable, REPO / "tools" / "audio-qa.py", "critique", folder / "video.mp4",
              "--deliverable", folder / "deliverable.json", "--out", folder / "qa" / "audio"]
        p = run(qa)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        report = json.loads((folder / "qa" / "audio" / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["profile"], "music-only")
        self.assertGreater(report["musicCorrelation"], 0.97)
        self.assertTrue((folder / "video-web.mp4").is_file())

        # Adiciona um som por cima da música sem registrá-lo: o áudio ainda tem que reprovar.
        mixed = folder / "alterado.mp4"
        p = run(["ffmpeg", "-v", "error", "-y", "-i", folder / "video.mp4",
                 "-f", "lavfi", "-i", "sine=frequency=1500:duration=8:sample_rate=48000",
                 "-filter_complex", "[1:a]volume=0.8[b];[0:a][b]amix=inputs=2:duration=first:normalize=0[a]",
                 "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", mixed])
        self.assertEqual(p.returncode, 0, p.stderr)
        qa[3] = mixed
        p = run(qa)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("difere da música pura", p.stdout)


if __name__ == "__main__":
    unittest.main()
