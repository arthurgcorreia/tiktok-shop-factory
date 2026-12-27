"""Utilitários comuns: execução de comandos, JSON, estado por vídeo, slug."""
import datetime as _dt, json, os, re, shutil, subprocess, sys, unicodedata

from tsf import config as C

STAGES = ["analyze", "blueprint", "research", "script", "voice", "blender", "render", "compose", "sfx", "mix", "qa", "deliver"]
AGENT_STAGES = {"blueprint", "research", "script", "blender"}   # exigem julgamento criativo do agente (contrato a preencher)
WAITING = 3   # exit code: aguardando o agente preencher um contrato


class StageWaiting(Exception):
    """O estágio escreveu um brief/contrato e precisa do agente antes de seguir."""


class StageError(Exception):
    pass


def now_iso():
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def log(msg, *, kind="info"):
    pre = {"info": "•", "ok": "✓", "warn": "!", "err": "✗", "wait": "⏸", "run": "$"}.get(kind, "•")
    try: print(pre, msg, flush=True)
    except UnicodeEncodeError: print(msg.encode("ascii", "replace").decode(), flush=True)


def read_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except FileNotFoundError:
        return default


def write_json(p, data):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def slugify(s, maxlen=40):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:maxlen].strip("-") or "video"


def run(cmd, *, cwd=None, check=True, capture=False, dry=False, env=None, timeout=None, low_priority=False):
    cmd = [str(c) for c in cmd]
    shown = " ".join(('"%s"' % c) if " " in c else c for c in cmd)
    log(shown if len(shown) < 400 else shown[:400] + " …", kind="run")
    if dry: return subprocess.CompletedProcess(cmd, 0, "", "")
    kw = {}
    if low_priority:
        if os.name == "nt": kw["creationflags"] = 0x00004000  # BELOW_NORMAL_PRIORITY_CLASS
        elif shutil.which("nice"): cmd = ["nice", "-n", "10"] + cmd
    p = subprocess.run(cmd, cwd=cwd, env=env or C.tool_env(), capture_output=capture, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, **kw)
    if check and p.returncode != 0:
        tail = ((p.stderr or "") + (p.stdout or ""))[-1500:] if capture else ""
        raise StageError("comando falhou (%d): %s\n%s" % (p.returncode, shown[:300], tail))
    return p


def ffmpeg():
    p = C.detect_tool("ffmpeg")
    if not p: raise StageError("ffmpeg não encontrado. Rode 'factory doctor' e scripts/setup.py, ou configure tools.ffmpeg.")
    return p


def ffprobe():
    p = C.detect_tool("ffprobe")
    if not p: raise StageError("ffprobe não encontrado (vem junto com o ffmpeg).")
    return p


def node():
    p = C.detect_tool("node")
    if not p: raise StageError("Node.js não encontrado (precisa do Node 18+).")
    return p


def probe_duration(path):
    out = run([ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture=True).stdout.strip()
    return float(out or 0)


# ------------------------------------------------------------------ projeto (pasta do vídeo)
class Project:
    """work/<slug>/ — mesma estrutura dos projetos aprovados (timeline.json, blender/, frames/, audio/, qa/...)."""

    def __init__(self, slug):
        self.slug = slug
        self.root = os.path.join(C.work_dir(), slug)

    def p(self, *parts): return os.path.join(self.root, *parts)

    @property
    def exists(self): return os.path.isdir(self.root)

    def ensure(self):
        for d in ("analysis", "contracts", "research", "assets/cutout", "assets/product/raw", "audio/tx", "blender/events", "frames", "qa", "build-tmp", "app"):
            os.makedirs(self.p(*d.split("/")), exist_ok=True)
        return self

    # estado
    @property
    def state_path(self): return self.p("state.json")

    def state(self):
        return read_json(self.state_path, {"slug": self.slug, "stages": {}})

    def set_stage(self, stage, status, **extra):
        st = self.state(); st.setdefault("stages", {})
        st["stages"][stage] = dict(status=status, at=now_iso(), **extra)
        st["updatedAt"] = now_iso()
        write_json(self.state_path, st)

    def stage_status(self, stage):
        return self.state().get("stages", {}).get(stage, {}).get("status", "pending")

    def contract(self, name): return self.p("contracts", name)

    def script_py(self):
        return self.p("blender", self.slug.replace("-", "_") + "_3d.py")


def list_projects():
    w = C.work_dir()
    if not os.path.isdir(w): return []
    return sorted(d for d in os.listdir(w) if not d.startswith("_") and os.path.isfile(os.path.join(w, d, "state.json")))


def has_placeholder(obj):
    """True se ainda há marcadores de preenchimento (o agente não terminou o contrato)."""
    s = json.dumps(obj, ensure_ascii=False) if not isinstance(obj, str) else obj
    return any(m in s for m in ("<PREENCHER", "TODO_AGENT", "<preencher"))
