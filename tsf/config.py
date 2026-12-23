"""Configuração: factory.config.yaml + .env + variáveis de ambiente, e detecção de ferramentas (multiplataforma)."""
import glob, json, os, platform, re, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"

DEFAULTS = {
    "paths": {"work_dir": "work", "refs_cache": "work/_refs", "queue_dir": "queue", "app_export_dir": ""},
    "tools": {"blender": "", "ffmpeg": "", "ffprobe": "", "node": "", "python_audio": "", "yt_dlp": ""},
    "voice": {"provider": "elevenlabs", "voice_name": "Will", "voice_id": "CstacWqMhJQlnfLPxRG4", "model_id": "eleven_v4",
              "output_format": "mp3_44100_128", "language_code": "pt", "atempo": 1.05, "loudnorm_lufs": -16, "allow_v3_fallback": False,
              "cast_pause_ms": 120,
              "cast": {
                  "colega_zoeiro": "tS45q0QcrDHqHoaWdCDR",
                  "jovem_masculino": "2CECaLAGTS5NRGxgbcxr",
                  "jovem_descontraido": "E9a8LlXPNWtyvvSoZzrb",
                  "animacao_energetico": "FOhTvAmqIK234DPck9zT",
                  "jovem_feminina": "GDzHdQOi6jjf8zaXhCYD",
                  "feminina_vendas": "ohZOfA9iwlZ5nOsoY7LB",
                  "feminina_suave": "RGymW84CSmfVugnA5tvA",
                  "feminina_vibrante": "r2fkFV8WAqXq2AqBpgJT",
                  "especialista_masc": "czvzJwIVS2asEKnthV40",
                  "senior_masc": "rnJZLKxtlBZt77uIED10",
                  "humor_idoso": "RGbeQtiShYRDVCrd9b9w",
                  "senior_fem": "fs3nd19KF2GO2hLTzkBm",
              }},
    "video": {"fps": 30, "width": 1080, "height": 1920, "vo_offset": 0.15, "tail_seconds": 1.6, "min_seconds": 45, "max_seconds": 60, "final_lufs": -14},
    "render": {"backend": "runpod", "samples": 6, "resolution": "720x1280", "processes": 2, "threads": 4, "chunk_frames": 30,
               "low_priority": True, "gpu_device": "auto",
               "runpod": {"fallback_on_local_failure": False, "samples": 6, "resolution": "720x1280", "denoiser": "oidn", "max_usd": 2, "max_hours": 3,
                          "cloud": "any", "gpu_wait_min": 15, "fallback_local": True,
                          "gpus": "NVIDIA GeForce RTX 3070,NVIDIA RTX A5000,NVIDIA RTX A4000,NVIDIA GeForce RTX 3080,NVIDIA GeForce RTX 3080 Ti,NVIDIA RTX A4500,NVIDIA GeForce RTX 4070 Ti,NVIDIA RTX 4000 Ada Generation"}},
    "analysis": {"frames_every_s": 1.0, "scene_threshold": 0.3, "whisper_model": "small", "whisper_device": "cpu", "demucs": False},
    "queue": {"lock_stale_minutes": 15, "git_sync": False, "worker_name": ""},
}

# variável de ambiente -> chave da config
ENV_MAP = {
    "BLENDER_BIN": "tools.blender", "FFMPEG_BIN": "tools.ffmpeg", "FFPROBE_BIN": "tools.ffprobe", "NODE_BIN": "tools.node",
    "TSF_PYTHON_AUDIO": "tools.python_audio", "TSF_WORK_DIR": "paths.work_dir", "TSF_QUEUE_DIR": "paths.queue_dir",
    "TSF_APP_EXPORT_DIR": "paths.app_export_dir", "TSF_RENDER_BACKEND": "render.backend", "TSF_RENDER_SAMPLES": "render.samples",
    "TSF_RENDER_RESOLUTION": "render.resolution", "TSF_RENDER_PROCESSES": "render.processes", "TSF_RENDER_THREADS": "render.threads",
    "TSF_VOICE_ID": "voice.voice_id", "TSF_VOICE_MODEL": "voice.model_id", "TSF_WHISPER_MODEL": "analysis.whisper_model",
    "TSF_WORKER": "queue.worker_name", "TSF_QUEUE_GIT_SYNC": "queue.git_sync",
}


def _scalar(v):
    v = v.strip()
    if v == "" or v in ('""', "''"): return ""
    if (v[0] == v[-1]) and v[0] in "\"'": return v[1:-1]
    low = v.lower()
    if low in ("true", "yes", "on"): return True
    if low in ("false", "no", "off"): return False
    if low in ("null", "~"): return None
    try: return int(v)
    except ValueError: pass
    try: return float(v)
    except ValueError: return v


def mini_yaml(text):
    """Parser mínimo (mapas aninhados por indentação + escalares) para rodar sem PyYAML."""
    root = {}; stack = [(-1, root)]
    for raw in text.splitlines():
        line = re.sub(r"\s+#.*$", "", raw) if not raw.lstrip().startswith("#") else ""
        if not line.strip(): continue
        ind = len(line) - len(line.lstrip(" "))
        k, _, v = line.strip().partition(":")
        while stack and stack[-1][0] >= ind: stack.pop()
        parent = stack[-1][1]
        if v.strip() == "":
            parent[k.strip()] = {}; stack.append((ind, parent[k.strip()]))
        else:
            parent[k.strip()] = _scalar(v)
    return root


def _merge(a, b):
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(a.get(k), dict): _merge(a[k], v)
        else: a[k] = v
    return a


def load_dotenv(path=None):
    if path is None and (os.environ.get("TSF_NO_DOTENV") or "").strip().lower() in ("1", "true", "yes"):
        return
    path = path or os.path.join(REPO, ".env")
    if not os.path.isfile(path): return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line: continue
            k, v = line.split("=", 1); k = k.strip().removeprefix("export ").strip(); v = v.strip().strip('"').strip("'")
            if k and k not in os.environ: os.environ[k] = v


_CFG = None
def load(path=None, reload=False):
    global _CFG
    if _CFG is not None and not reload and path is None: return _CFG
    load_dotenv()
    cfg = json.loads(json.dumps(DEFAULTS))
    path = path or os.environ.get("TSF_CONFIG") or os.path.join(REPO, "factory.config.yaml")
    if os.path.isfile(path):
        txt = open(path, encoding="utf-8").read()
        try:
            import yaml  # type: ignore
            data = yaml.safe_load(txt) or {}
        except ImportError:
            data = mini_yaml(txt)
        _merge(cfg, data)
    for env, key in ENV_MAP.items():
        if os.environ.get(env):
            sec, k = key.split("."); cfg[sec][k] = _scalar(os.environ[env])
    _CFG = cfg
    return cfg


def get(key, default=None):
    cur = load()
    for p in key.split("."):
        if not isinstance(cur, dict) or p not in cur: return default
        cur = cur[p]
    return cur


def repo_path(p):
    if not p: return p
    p = os.path.expanduser(str(p))
    return p if os.path.isabs(p) else os.path.join(REPO, p)


def work_dir(): return repo_path(get("paths.work_dir") or "work")
def queue_dir(): return repo_path(get("paths.queue_dir") or "queue")
def refs_cache(): return repo_path(get("paths.refs_cache") or "work/_refs")


# ------------------------------------------------------------------ detecção de ferramentas
def _exe(name): return name + (".exe" if IS_WIN else "")


def _first_file(cands):
    for c in cands:
        if c and os.path.isfile(c): return c
    return None


def detect_blender():
    c = get("tools.blender") or os.environ.get("BLENDER_BIN")
    if c and os.path.isfile(repo_path(c)): return repo_path(c)
    tools = os.path.join(REPO, ".tools")
    cands = []
    cands += glob.glob(os.path.join(tools, "blender*", _exe("blender")))
    cands += glob.glob(os.path.join(tools, "Blender.app", "Contents", "MacOS", "Blender"))
    w = shutil.which("blender")
    if w: cands.append(w)
    if IS_MAC:
        cands += ["/Applications/Blender.app/Contents/MacOS/Blender", os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    elif IS_WIN:
        pf = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", "")]
        for base in pf:
            if base: cands += sorted(glob.glob(os.path.join(base, "Blender Foundation", "Blender 4.5*", "blender.exe")), reverse=True)
        cands += glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender Foundation\Blender 4.5*\blender.exe"))
    else:
        cands += sorted(glob.glob("/opt/blender*/blender"), reverse=True) + ["/snap/bin/blender", "/usr/bin/blender"]
    return _first_file(cands)


def detect_tool(name):
    """ffmpeg, ffprobe, node: config > env > .tools > PATH > locais comuns."""
    key = {"ffmpeg": "FFMPEG_BIN", "ffprobe": "FFPROBE_BIN", "node": "NODE_BIN"}.get(name)
    c = get("tools." + name) or (os.environ.get(key) if key else None)
    if c:
        p = repo_path(c)
        if os.path.isfile(p): return p
        w = shutil.which(c)
        if w: return w
    tools = os.path.join(REPO, ".tools")
    cands = glob.glob(os.path.join(tools, "ffmpeg*", "bin", _exe(name))) + glob.glob(os.path.join(tools, "ffmpeg*", _exe(name)))
    w = shutil.which(name)
    if w: cands.append(w)
    if IS_MAC: cands += ["/opt/homebrew/bin/" + name, "/usr/local/bin/" + name]
    if IS_WIN: cands += glob.glob(os.path.expandvars(r"%%LOCALAPPDATA%%\Microsoft\WinGet\Packages\*\*\bin\%s.exe" % name))
    return _first_file(cands)


def python_audio():
    p = get("tools.python_audio")
    if p: return repo_path(p)
    venv = os.path.join(REPO, ".venv", "Scripts" if IS_WIN else "bin", _exe("python"))
    return venv if os.path.isfile(venv) else sys.executable


def tool_env():
    """Ambiente para subprocessos: ffmpeg/ffprobe/node detectados entram no PATH; fontes e biblioteca de sons apontadas."""
    env = dict(os.environ)
    extra = []
    for n in ("ffmpeg", "ffprobe", "node"):
        p = detect_tool(n)
        if p: extra.append(os.path.dirname(p))
    if extra:
        env["PATH"] = os.pathsep.join(dict.fromkeys(extra + [env.get("PATH", "")]))
    env.setdefault("TSF_BLENDER_LIB", os.path.join(REPO, "lib", "blender"))
    env.setdefault("TSF_SOUND_LIBRARY", os.path.join(REPO, "assets", "sound-library"))
    env.setdefault("TSF_WHISPER_MODEL", str(get("analysis.whisper_model") or "small"))
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = os.pathsep.join([REPO, env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    return env


def blender_version(path=None):
    path = path or detect_blender()
    if not path: return None
    try:
        out = subprocess.run([path, "-b", "--version"], capture_output=True, text=True, timeout=120).stdout
        m = re.search(r"Blender\s+(\d+\.\d+(?:\.\d+)?)", out)
        return m.group(1) if m else None
    except Exception:
        return None


def platform_label():
    return "%s %s (%s)" % (platform.system(), platform.release(), platform.machine())
