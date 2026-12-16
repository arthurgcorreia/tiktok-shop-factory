#!/usr/bin/env python3
"""validate-pieces.py — renderiza e confere cada peça 2D da library (modo 2D opcional).

  python tools/validate-pieces.py [peça ...] [--keep]

Para cada peça: manifest completo; todo {{PARAM}} do piece.html existe no manifest; parâmetros do preview válidos;
monta um projeto HyperFrames só com a peça, renderiza 1080x1920 30 fps e confere: duração certa, quadro não vazio,
cor viva (não pálido, saturação média), movimento real (diferença entre quadros) e, se houver Python com OpenCV,
que todo movimento detectado pelo tools/motion-scan.py tem um evento de SFX declarado na janela -0,20…+0,10 s
(ou cai no início da peça, coberto pelo som do corte). Grava library/pieces/<peça>/preview.mp4 (360x640) e
library/index.json (hash da peça, checagens, tempo de render). O montador só aceita peça aprovada aqui na versão atual.
"""
import json, os, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tsf import twod, config as C  # noqa: E402

REQ = ("id", "version", "status", "roles", "description", "duration", "params", "sfx", "preview")


def ff(): return C.detect_tool("ffmpeg") or "ffmpeg"
def ffprobe(): return C.detect_tool("ffprobe") or "ffprobe"


def frame_stats(video, t):
    import numpy as np
    raw = subprocess.run([ff(), "-loglevel", "error", "-ss", "%.3f" % t, "-i", video, "-frames:v", "1", "-vf", "scale=108:192", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(192, 108, 3).astype(float) / 255
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return a, float(a.std()), float(sat.mean())


def motion_python():
    for p in (os.environ.get("TSF_PYTHON_AUDIO"), C.python_audio()):
        if p and os.path.isfile(p) and subprocess.run([p, "-c", "import cv2, scipy"], capture_output=True).returncode == 0: return p
    return None


def validate(pid, keep=False):
    m = twod.manifest(pid); errs, checks = [], {}
    for k in REQ:
        if k not in m: errs.append("manifest sem '%s'" % k)
    if m.get("id") != pid: errs.append("manifest.id (%s) diferente da pasta" % m.get("id"))
    tpl = open(os.path.join(twod.PIECES, pid, "piece.html"), encoding="utf-8").read()
    import re
    used = set(re.findall(r"\{\{(\w+)(?:\|\w+)?\}\}", tpl)) - {"ID", "DUR", "PARAMS"}
    miss = sorted(used - set(m.get("params", {})))
    if miss: errs.append("placeholders sem parâmetro: %s" % ", ".join(miss))
    for e in m.get("sfx", []):
        if "t" not in e or "type" not in e: errs.append("evento de SFX sem t/type: %s" % e)
    if "window.__timelines[I]" not in tpl and 'window.__timelines["' not in tpl: errs.append("a peça não registra a timeline")
    for bad in ("Math.random", "Date.now", "setTimeout", "setInterval", "fetch(", "repeat:-1", "repeat: -1", "http://", "https://"):
        if bad in tpl: errs.append("proibido no piece.html (render determinístico/offline): %s" % bad)
    if errs: return dict(passed=False, errors=errs)
    pv = m["preview"]; dur = float(pv.get("duration") or m["duration"]["default"])
    overlay = m.get("layer") == "overlay"
    tmp = tempfile.mkdtemp(prefix="piece-%s-" % pid); proj = os.path.join(tmp, "hf")
    scen = [] if overlay else [dict(id="p", piece=pid, start=0, end=dur, params=pv.get("params") or {})]
    ovl = [dict(id="p", piece=pid, start=0, duration=dur, params=pv.get("params") or {})] if overlay else []
    if overlay:  # fundo vivo atrás da camada transparente para medir
        scen = [dict(id="fundo", piece="myth-wrong", start=0, end=dur if dur >= 1.8 else 1.8, params={"PROP": "prop:rubber-ball"})]
    spec = dict(fps=30, width=1080, height=1920, duration=max(dur, scen[0]["end"]) if scen else dur, scenes=scen, overlays=ovl)
    try:
        res = twod.assemble(spec, proj, ROOT, check_validated=False)
    except Exception as e:  # noqa: BLE001
        return dict(passed=False, errors=["montagem falhou: %s" % e])
    out = os.path.join(tmp, "preview.mp4")
    try:
        secs = twod.render(proj, out, quality="draft" if os.environ.get("TSF_PIECES_DRAFT") else "standard")
    except Exception as e:  # noqa: BLE001
        return dict(passed=False, errors=[str(e)[:1500]])
    checks["renderSeconds"] = secs
    got = float(subprocess.run([ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout or 0)
    wh = subprocess.run([ffprobe(), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    checks["probe"] = wh; checks["duration"] = round(got, 3)
    if not wh.startswith("1080,1920,30"): errs.append("render não saiu 1080x1920 30 fps (%s)" % wh)
    if abs(got - spec["duration"]) > 0.1: errs.append("duração %.2f s (esperado %.2f)" % (got, spec["duration"]))
    samples = [max(0.05, spec["duration"] * f) for f in (0.15, 0.5, 0.85)]
    stats = [frame_stats(out, t) for t in samples]
    checks["std"] = [round(s[1], 3) for s in stats]; checks["saturation"] = [round(s[2], 3) for s in stats]
    if min(checks["std"]) < 0.06: errs.append("quadro quase vazio/liso (desvio %.3f)" % min(checks["std"]))
    if sum(checks["saturation"]) / 3 < 0.22: errs.append("cor pálida demais (saturação média %.2f < 0,22)" % (sum(checks["saturation"]) / 3))
    import numpy as np
    moved = max(float(np.abs(stats[i][0] - stats[i + 1][0]).mean()) for i in range(2))
    checks["motion"] = round(moved, 4)
    if moved < 0.004: errs.append("sem movimento entre o início, o meio e o fim (diferença %.4f)" % moved)
    checks["sfxEvents"] = res["events"]
    py = motion_python()
    if py:
        mj = os.path.join(tmp, "motion.json")
        subprocess.run([py, os.path.join(ROOT, "tools", "motion-scan.py"), out, "--out", mj], capture_output=True)
        mev = (json.load(open(mj)) if os.path.isfile(mj) else {}).get("events", [])
        evs = res["events"] + [dict(t=x["t"]) for x in res["semantic"].values()]
        unc = [e for e in mev if e["t"] > 0.25 and not any(-0.2 - 1e-6 <= x["t"] - e["t"] <= 0.1 + 1e-6 for x in evs)]
        checks["motionScan"] = dict(events=len(mev), uncovered=[dict(t=e["t"], type=e["type"]) for e in unc])
        if unc: errs.append("movimento sem SFX declarado no manifest: " + ", ".join("%.2fs %s" % (e["t"], e["type"]) for e in unc[:6]))
    else:
        checks["motionScan"] = "pulado (sem Python com OpenCV; defina TSF_PYTHON_AUDIO)"
    dst = os.path.join(twod.PIECES, pid, "preview.mp4")
    subprocess.run([ff(), "-loglevel", "error", "-y", "-i", out, "-vf", "scale=360:640", "-c:v", "libx264", "-crf", "30", "-preset", "slow", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", dst], check=True)
    if keep: print("  projeto mantido em", tmp)
    return dict(passed=not errs, errors=errs, checks=checks)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; keep = "--keep" in sys.argv
    ids = args or twod.piece_ids()
    idx = json.load(open(twod.INDEX, encoding="utf-8")) if os.path.isfile(twod.INDEX) else {"pieces": {}}
    bad = 0
    for pid in ids:
        r = validate(pid, keep)
        m = twod.manifest(pid)
        idx["pieces"][pid] = dict(version=m.get("version"), status=m.get("status"), roles=m.get("roles"), hash=twod.piece_hash(pid), passed=r["passed"],
                                  errors=r["errors"], checks=r.get("checks", {}), validatedAt=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
        print(("ok    " if r["passed"] else "FALHA ") + pid + ("" if r["passed"] else ": " + " | ".join(r["errors"])) +
              ("  (render %.1f s)" % r["checks"]["renderSeconds"] if r.get("checks", {}).get("renderSeconds") else ""))
        bad += 0 if r["passed"] else 1
    idx["updatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with open(twod.INDEX, "w", encoding="utf-8", newline="\n") as f: json.dump(idx, f, ensure_ascii=False, indent=1); f.write("\n")
    print("%d peça(s), %d falha(s)" % (len(ids), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
