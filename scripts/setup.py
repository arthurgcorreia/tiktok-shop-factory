#!/usr/bin/env python3
"""Instalação multiplataforma (macOS Intel/Apple Silicon, Windows, Linux), sem admin.

  python scripts/setup.py              # .venv + pacotes Python
  python scripts/setup.py --all        # + Blender 4.5 portátil em .tools/ + fonte Noto Color Emoji + ffmpeg/node (quando possível)
  python scripts/setup.py --blender    # só o Blender      --fonts  só as fontes      --system  tenta ffmpeg/node pelo gerenciador do sistema
Depois: copie .env.example para .env e rode 'factory doctor'."""
import argparse, hashlib, os, platform, shutil, subprocess, sys, tarfile, tempfile, urllib.request, zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(REPO, ".tools")
IS_WIN, IS_MAC = os.name == "nt", sys.platform == "darwin"
BLENDER_VER = "4.5.17"
MIRRORS = ["https://download.blender.org/release/Blender4.5/", "https://mirror.clarkson.edu/blender/release/Blender4.5/",
           "https://ftp.halifax.rwth-aachen.de/blender/release/Blender4.5/"]
KNOWN_SHA = {"blender-4.5.17-linux-x64.tar.xz": "b7d09d1aa7c346fed1e56390e815dbf1589d47324734fbad9e2007fe75ca0b8d"}
NOTO_URLS = [
    "https://github.com/googlefonts/noto-emoji/raw/v2.047/fonts/NotoColorEmoji.ttf",
    "https://cdn.jsdelivr.net/gh/googlefonts/noto-emoji@v2.047/fonts/NotoColorEmoji.ttf",
]
UA = {"User-Agent": "Mozilla/5.0 tiktok-shop-factory-setup"}


def say(m): print("[setup]", m, flush=True)


def venv_python():
    return os.path.join(REPO, ".venv", "Scripts" if IS_WIN else "bin", "python.exe" if IS_WIN else "python")


def step_venv(dev=False):
    if not os.path.isfile(venv_python()):
        say("criando .venv"); subprocess.check_call([sys.executable, "-m", "venv", os.path.join(REPO, ".venv")])
    py = venv_python()
    subprocess.check_call([py, "-m", "pip", "install", "--upgrade", "pip", "wheel"])
    subprocess.check_call([py, "-m", "pip", "install", "-r", os.path.join(REPO, "requirements-dev.txt" if dev else "requirements.txt")])
    say("pacotes Python ok (.venv)")


def download(urls, dest):
    last = None
    for u in urls:
        try:
            say("baixando " + u)
            req = urllib.request.Request(u, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r, open(dest + ".part", "wb") as f:
                total = int(r.headers.get("Content-Length") or 0); done = 0
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b); done += len(b)
                    if total: print("\r  %.0f%% de %.0f MB" % (100 * done / total, total / 1e6), end="", flush=True)
            print(); os.replace(dest + ".part", dest); return u
        except Exception as e:
            last = e; say("falhou (%s), tentando outro espelho" % e)
    raise SystemExit("não consegui baixar %s: %s" % (os.path.basename(dest), last))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def blender_asset():
    m = platform.machine().lower()
    if IS_MAC: return "blender-%s-macos-%s.dmg" % (BLENDER_VER, "arm64" if m in ("arm64", "aarch64") else "x64")
    if IS_WIN: return "blender-%s-windows-x64.zip" % BLENDER_VER
    if m in ("aarch64", "arm64"): raise SystemExit("Linux ARM não tem build oficial do Blender: instale pelo gerenciador do sistema e defina BLENDER_BIN")
    return "blender-%s-linux-x64.tar.xz" % BLENDER_VER


def step_blender():
    os.makedirs(TOOLS, exist_ok=True)
    name = blender_asset()
    dest = os.path.join(TOOLS, name)
    if not os.path.isfile(dest): download([m + name for m in MIRRORS], dest)
    exp = KNOWN_SHA.get(name)
    if not exp:
        try:
            txt = urllib.request.urlopen(urllib.request.Request(MIRRORS[0] + "blender-%s.sha256" % BLENDER_VER, headers=UA), timeout=30).read().decode()
            exp = next((l.split()[0] for l in txt.splitlines() if l.strip().endswith(name)), None)
        except Exception:
            exp = None
    got = sha256(dest)
    if exp and got != exp: os.remove(dest); raise SystemExit("sha256 não confere para %s (baixe de novo)" % name)
    say("sha256 %s" % ("conferido" if exp else "não verificado (lista de hashes indisponível): " + got))
    if name.endswith(".tar.xz"):
        with tarfile.open(dest) as t: t.extractall(TOOLS)
        exe = os.path.join(TOOLS, name[:-7], "blender")
    elif name.endswith(".zip"):
        with zipfile.ZipFile(dest) as z: z.extractall(TOOLS)
        exe = os.path.join(TOOLS, name[:-4], "blender.exe")
    else:
        mnt = tempfile.mkdtemp()
        subprocess.check_call(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", mnt, dest])
        try:
            app = os.path.join(TOOLS, "Blender.app")
            if os.path.isdir(app): shutil.rmtree(app)
            subprocess.check_call(["cp", "-R", os.path.join(mnt, "Blender.app"), app])
        finally:
            subprocess.call(["hdiutil", "detach", mnt])
        exe = os.path.join(TOOLS, "Blender.app", "Contents", "MacOS", "Blender")
    os.remove(dest)
    say("Blender pronto: " + exe + "  (detectado automaticamente pelo factory)")


def step_fonts():
    d = os.path.join(REPO, "assets", "fonts"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "NotoColorEmoji.ttf")
    if not os.path.isfile(p): download(NOTO_URLS, p)
    say("fontes ok (Baloo 2 no repo + Noto Color Emoji)")


def step_system():
    need = [n for n in ("ffmpeg", "ffprobe", "node") if not shutil.which(n)]
    if not need: say("ffmpeg e node já estão no PATH"); return
    say("faltando: " + ", ".join(need))
    cmds = []
    if IS_MAC and shutil.which("brew"):
        cmds = [["brew", "install"] + (["ffmpeg"] if "ffmpeg" in need or "ffprobe" in need else []) + (["node"] if "node" in need else [])]
    elif IS_WIN and shutil.which("winget"):
        if "ffmpeg" in need or "ffprobe" in need: cmds.append(["winget", "install", "-e", "--id", "Gyan.FFmpeg", "--accept-source-agreements", "--accept-package-agreements"])
        if "node" in need: cmds.append(["winget", "install", "-e", "--id", "OpenJS.NodeJS.LTS", "--accept-source-agreements", "--accept-package-agreements"])
    elif shutil.which("apt-get"):
        pk = (["ffmpeg"] if "ffmpeg" in need or "ffprobe" in need else []) + (["nodejs"] if "node" in need else [])
        cmds = [["sudo", "apt-get", "install", "-y"] + pk]
    for c in cmds:
        if len(c) > 2:
            say("$ " + " ".join(c))
            if subprocess.call(c) != 0: say("não deu; instale à mão: " + " ".join(c))
    if not cmds:
        say("instale à mão: ffmpeg (https://ffmpeg.org/download.html) e Node 18+ (https://nodejs.org) e/ou defina FFMPEG_BIN/NODE_BIN no .env")
    if IS_WIN: say("no Windows, feche e abra o terminal para o PATH novo valer")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true"); ap.add_argument("--blender", action="store_true"); ap.add_argument("--fonts", action="store_true")
    ap.add_argument("--system", action="store_true"); ap.add_argument("--no-venv", action="store_true"); ap.add_argument("--dev", action="store_true")
    a = ap.parse_args()
    if sys.version_info < (3, 10): raise SystemExit("precisa de Python 3.10+")
    only = a.blender or a.fonts or a.system
    if not a.no_venv and not only: step_venv(a.dev)
    if a.all or a.fonts: step_fonts()
    if a.all or a.system: step_system()
    if a.all or a.blender: step_blender()
    if not os.path.isfile(os.path.join(REPO, ".env")): say("lembre: copie .env.example para .env e coloque ELEVENLABS_API_KEY e RUNPOD_API_KEY")
    try:
        subprocess.check_call([sys.executable, os.path.join(REPO, "scripts", "install-hooks.py")])
    except Exception as exc:  # noqa: BLE001
        say("não instalei os hooks automaticamente (%s). Rode: git config core.hooksPath .githooks" % exc)
    say("pronto. Rode: %s doctor" % ("factory.cmd" if IS_WIN else "./factory"))


if __name__ == "__main__":
    main()
