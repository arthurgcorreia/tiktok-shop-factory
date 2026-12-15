"""'factory doctor': confere dependências, chaves e configuração (sem gastar nada)."""
import importlib, json, os, re, shutil, subprocess, sys

from tsf import config as C


def _ver(cmd, pat=r"(\d+\.\d+(?:\.\d+)?)"):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        m = re.search(pat, (out.stdout or "") + (out.stderr or ""))
        return m.group(1) if m else "?"
    except Exception:
        return None


def checks(skip_blender_version=False):
    rows = []
    def add(name, ok, detail, required=True, hint=""):
        rows.append(dict(name=name, ok=bool(ok), detail=detail, required=required, hint=hint))
    add("python", sys.version_info >= (3, 10), "%s (%s)" % (sys.version.split()[0], sys.executable), hint="Python 3.10+ (testado em 3.13)")
    add("plataforma", True, C.platform_label(), required=False)
    for mod, req, hint in (("numpy", True, ""), ("PIL", True, "pillow"), ("cv2", True, "opencv-python-headless"), ("scipy", True, ""),
                           ("librosa", True, ""), ("soundfile", True, ""), ("pyloudnorm", True, ""), ("matplotlib", True, ""),
                           ("jiwer", False, "ASR do audio-qa"), ("yaml", False, "pyyaml (sem ele usa parser interno)"),
                           ("yt_dlp", True, "yt-dlp"), ("faster_whisper", True, "transcrição da referência e ASR")):
        try:
            m = importlib.import_module(mod); add("py:" + mod, True, getattr(m, "__version__", "ok"), required=req)
        except Exception as e:
            add("py:" + mod, False, "ausente", required=req, hint="pip install -r requirements.txt (%s)" % (hint or mod))
    ff = C.detect_tool("ffmpeg"); fp = C.detect_tool("ffprobe"); nd = C.detect_tool("node")
    add("ffmpeg", ff, "%s (%s)" % (_ver([ff, "-version"]) if ff else "-", ff), hint="scripts/setup.py instala/indica (brew/winget/apt)")
    add("ffprobe", fp, fp or "-", hint="vem com o ffmpeg")
    nv = _ver([nd, "-v"]) if nd else None
    add("node", nd and nv and int(nv.split(".")[0]) >= 18, "%s (%s)" % (nv, nd), hint="Node 18+ (validador e sfx-search)")
    bl = C.detect_blender()
    bv = None if (not bl or skip_blender_version) else C.blender_version(bl)
    add("blender", bl and (skip_blender_version or (bv or "").startswith("4.5")), "%s (%s)" % (bv or ("não checado" if bl else "-"), bl),
        hint="Blender 4.5.x LTS: python scripts/setup.py --blender (ou BLENDER_BIN)")
    add("ELEVENLABS_API_KEY", os.environ.get("ELEVENLABS_API_KEY"), "definida" if os.environ.get("ELEVENLABS_API_KEY") else "ausente",
        hint="coloque no .env (voz Will V4)")
    add("RUNPOD_API_KEY", os.environ.get("RUNPOD_API_KEY"), "definida" if os.environ.get("RUNPOD_API_KEY") else "ausente (só p/ render na nuvem)", required=False)
    fonts = os.path.join(C.REPO, "assets", "fonts")
    add("fonte Baloo 2", os.path.isfile(os.path.join(fonts, "Baloo2-VariableFont_wght.ttf")), fonts)
    emo = os.path.isfile(os.path.join(fonts, "NotoColorEmoji.ttf")) or os.environ.get("TSF_EMOJI_FONT")
    add("fonte Noto Color Emoji", emo, "assets/fonts/NotoColorEmoji.ttf", hint="python scripts/setup.py --fonts")
    man = os.path.join(C.REPO, "assets", "sound-library", "manifest.json")
    try: n = len(json.load(open(man, encoding="utf-8")).get("sounds", json.load(open(man, encoding="utf-8")))) if os.path.isfile(man) else 0
    except Exception: n = "?"
    add("biblioteca de SFX", os.path.isfile(man), "%s efeitos (%s)" % (n, man))
    add("config", True, os.environ.get("TSF_CONFIG") or os.path.join(C.REPO, "factory.config.yaml"), required=False)
    add("backend de render", C.get("render.backend") in ("auto", "local-cpu", "local-gpu", "runpod"), str(C.get("render.backend")))
    add("git", shutil.which("git"), shutil.which("git") or "-", required=False)
    return rows


def main(as_json=False, skip_blender_version=False):
    rows = checks(skip_blender_version)
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            mark = "ok  " if r["ok"] else ("FALTA" if r["required"] else "opc ")
            print("%-5s %-24s %s%s" % (mark, r["name"], r["detail"], ("   -> " + r["hint"]) if (not r["ok"] and r["hint"]) else ""))
    bad = [r for r in rows if r["required"] and not r["ok"]]
    print("\n%s" % ("TUDO PRONTO" if not bad else "%d item(ns) obrigatório(s) faltando" % len(bad)))
    return 0 if not bad else 1
