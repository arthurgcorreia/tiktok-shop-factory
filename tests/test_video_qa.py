"""Testes do portão bloqueante tools/video-qa.py (QA técnico e visual, 26/12/2026)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.join(REPO, "tools", "video-qa.py")
FFMPEG = shutil.which("ffmpeg")


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *args], check=True, capture_output=True)


@unittest.skipUnless(FFMPEG, "ffmpeg ausente")
class VideoQATest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="video-qa-")
        t = cls.tmp
        cls.clean = os.path.join(t, "clean.mp4")
        # vídeo limpo: padrão animado 1080x1920 30 fps, 26 s, com áudio
        ff("-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=26",
           "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100:duration=26",
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", cls.clean)
        cls.frozen = os.path.join(t, "frozen.mp4")
        # imagem detalhada parada o vídeo inteiro = congelado
        ff("-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30", "-frames:v", "1", os.path.join(t, "still.png"))
        ff("-loop", "1", "-framerate", "30", "-i", os.path.join(t, "still.png"),
           "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100:duration=26",
           "-t", "26", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", cls.frozen)
        cls.black = os.path.join(t, "black.mp4")
        # animado, mas com 2 s de tela preta no meio (10–12 s)
        ff("-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=26",
           "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100:duration=26",
           "-vf", "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,10,12)'",
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", cls.black)
        cls.lowres = os.path.join(t, "lowres.mp4")
        ff("-f", "lavfi", "-i", "testsrc2=size=720x1280:rate=30:duration=26",
           "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100:duration=26",
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", cls.lowres)
        cls.cover_ok = os.path.join(t, "cover.jpg")
        ff("-i", os.path.join(t, "still.png"), "-q:v", "4", cls.cover_ok)
        cls.cover_big = os.path.join(t, "cover-big.jpg")
        ff("-f", "lavfi", "-i", "nullsrc=size=1080x1920,geq=random(1)*255:128:128", "-frames:v", "1", "-q:v", "1", cls.cover_big)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_qa(self, *args):
        out = os.path.join(self.tmp, "report-%d.json" % len(os.listdir(self.tmp)))
        proc = subprocess.run([sys.executable, QA, *args, "--out", out], capture_output=True, text=True, cwd=REPO)
        with open(out, encoding="utf8") as fh:
            report = json.load(fh)
        return proc.returncode, proc.stdout + proc.stderr, report

    def falhas(self, report):
        return [f for r in report["resultados"] for f in r["falhas"]]

    def test_video_limpo_passa(self):
        code, txt, rep = self.run_qa(self.clean, "--cover", self.cover_ok)
        self.assertEqual(code, 0, txt)
        self.assertEqual(rep["totalFalhas"], 0, txt)
        self.assertTrue(rep["passou"])

    def test_video_congelado_reprova(self):
        code, txt, rep = self.run_qa(self.frozen)
        self.assertEqual(code, 1, txt)
        self.assertTrue(any("congelado" in f for f in self.falhas(rep)), txt)

    def test_tela_preta_reprova_com_timestamp(self):
        code, txt, rep = self.run_qa(self.black)
        self.assertEqual(code, 1, txt)
        pretas = [f for f in self.falhas(rep) if "preto" in f]
        self.assertTrue(pretas, txt)
        self.assertIn("00:10", pretas[0])

    def test_resolucao_errada_reprova(self):
        code, txt, rep = self.run_qa(self.lowres)
        self.assertEqual(code, 1, txt)
        self.assertTrue(any("resolução 720x1280" in f for f in self.falhas(rep)), txt)

    def test_limite_de_tamanho_reprova(self):
        code, txt, rep = self.run_qa(self.clean, "--max-mb", "0.01")
        self.assertEqual(code, 1, txt)
        self.assertTrue(any("acima do limite" in f for f in self.falhas(rep)), txt)

    def test_capa_acima_de_300kb_reprova(self):
        self.assertGreater(os.path.getsize(self.cover_big), 300 * 1024)
        code, txt, rep = self.run_qa(self.clean, "--cover", self.cover_big)
        self.assertEqual(code, 1, txt)
        self.assertTrue(any("acima de 300 KB" in f for f in self.falhas(rep)), txt)

    def test_capa_corrompida_reprova(self):
        bad = os.path.join(self.tmp, "cover-bad.jpg")
        with open(bad, "wb") as fh:
            fh.write(b"nao e uma imagem")
        code, txt, rep = self.run_qa(self.clean, "--cover", bad)
        self.assertEqual(code, 1, txt)
        self.assertTrue(any("corrompida" in f for f in self.falhas(rep)), txt)


if __name__ == "__main__":
    unittest.main()
