#!/usr/bin/env python3
"""sfx-place.py — encaixe de efeitos guiado pela timeline (equivalente local do "Real SFX" da Clipwing, com as regras do SFX_STANDARD v2).

Lê uma timeline JSON (cortes, pop-ups, revelação, preço, CTA... com tempo e/ou palavra) + as palavras com tempo da voz,
encaixa cada efeito da sound-library NO FRAME exato, aplica as regras de espaçamento/densidade e o ducking por sidechain
(o efeito abaixa sozinho quando a voz está falando), e entrega:
  <out>/plan.json        cues resolvidas (frame, início em amostras, ganho, se cai sobre fala, o que foi descartado e por quê)
  <out>/stems/voice.wav  voz a -16 LUFS          <out>/stems/sfx.wav   camada de efeitos já duckada
  <out>/stems/music.wav  trilha ~23 dB sob a voz, duckada pela voz
  <out>/mix.wav          mix final -14 LUFS / pico <= -1,5 dBTP (48 kHz estéreo)
  <out>/mux.sh           comando ffmpeg para casar o mix com o vídeo (copia o vídeo, AAC 192k, faststart)

Uso:
  audio-venv/bin/python tools/sfx-place.py timeline.json --out <pasta> [--video render.mp4] [--plan-only]
  audio-venv/bin/python tools/sfx-place.py --from-hyperframes <projeto> --out <pasta>   (importa a timeline de um projeto HyperFrames pronto)

Formato da timeline:
{ "fps": 30, "duration": 43.2,
  "voice": "assets/audio/vo.mp3", "music": "music/lofi-bed-v1.mp3", "words": "assets/audio/transcript.json" | [ {text,start,end} ],
  "events": [ {"type":"hook","t":0.05}, {"type":"cut","t":5.88}, {"type":"popup","t":7.2}, {"type":"price","word":"menos","after":30},
              {"type":"cta","word":"toca"}, {"type":"suction","t":12.0,"file":"satisfying/suction-slurp-ov1.wav","levelDb":-11} ] }
Tipos: hook, cut, reveal, price, proof, cta, popup, suction, squish, click, whir (ver RULES abaixo).

SFX v3 — densidade (perfil "padrao-v3", padrão desde 14/12/2026; SFX_STANDARD.md): TODO evento visual de movimento ou aparição
(zoom_in, zoom_out, grow, shrink, appear, disappear, text_pop, slide_in, slide_out, rotate, counter, stroke, impact, camera_move,
particles, transition/cut, loop...) recebe o PRÓPRIO efeito no frame exato. A timeline traz "visualEvents" (lista de tudo que se mexe/aparece,
exportada do projeto de render OU detectada no vídeo por tools/motion-scan.py via --motion-events); cada um vira um cue automático
(se você não colocou um efeito explícito na janela) e o plano FALHA (exit 1) se algum ficar sem efeito. Limites v3: 0,10 s entre efeitos
diferentes (camadas permitidas), 0,07 s entre ticks de um mesmo trem, até 24 efeitos distintos por 10 s (trem de ticks conta 1), nenhum
trecho > 3,5 s sem efeito. Perfil "padrao-v2" (legado: 0,25 s, máx. 6/10 s) só com "sfxProfile":"padrao-v2" na timeline.
Eventos v3 aceitam: {"type":"counter","t":8.3,"count":8,"every":0.1}  (trem de ticks)  e  {"type":"loop","t":39.4,"dur":3.3}  (textura contínua).
"""
import argparse, json, os, re, subprocess, sys, unicodedata
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.environ.get("TSF_SOUND_LIBRARY") or os.path.join(ROOT, "assets", "sound-library")
SR = 48000

# ---- REGRAS TRAVADAS (SFX_STANDARD.md v2) ----
RULES = {
    #  tipo        arquivo padrão                                      dB sob a voz  âncora  pré-roll  prioridade  máx/vídeo
    "hook":    dict(file="hook/hook-lampada-padrao-v1.wav",              level=-10, anchor="start", preroll=0.0,  prio=10, max=1),
    "cta":     dict(file="cta/cta-pop-click-padrao-v1.wav",              level=-10, anchor="start", preroll=0.0,  prio=10, max=1),
    "reveal":  dict(file="reveal/reveal-sparkle-padrao-v1.wav",          level=-10, anchor="start", preroll=0.0,  prio=9,  max=2),
    "price":   dict(file="notification/notification-chime-padrao-v1.wav",level=-12, anchor="start", preroll=0.0,  prio=8,  max=1),
    "proof":   dict(file="cash/cash-register-ov1.wav",                   level=-12, anchor="peak",  preroll=0.0,  prio=8,  max=1),
    "cut":     dict(file="transition/transition-swoosh-padrao-v1.wav",   level=-14, anchor="start", preroll=0.12, prio=7,  max=99),
    "popup":   dict(file="popup/popup-bubble-pop-ov1.wav",               level=-14, anchor="peak",  preroll=0.0,  prio=5,  max=99),
    "suction": dict(file="satisfying/suction-teleport-slurp-ov4.wav",    level=-12, anchor="start", preroll=0.0,  prio=6,  max=99),
    "squish":  dict(file="satisfying/squish-squeak-plop-ov3.wav",        level=-12, anchor="peak",  preroll=0.0,  prio=6,  max=99),
    "click":   dict(file="mechanical/click-switch-flip-ov2.wav",         level=-12, anchor="peak",  preroll=0.0,  prio=6,  max=99),
    "whir":    dict(file="mechanical/whir-clipper-on-ov1.wav",           level=-14, anchor="start", preroll=0.0,  prio=6,  max=99),
    # ---- SFX v3: um tipo para cada evento visual de movimento/aparição (níveis medidos na referência @curiio.lab: longos ~-10 dB, ticks ~-18/-20 dB sob a voz) ----
    "zoom_in":     dict(file="transition/zoomin-electronic-whoosh-ov5.wav",  level=-11, anchor="start", preroll=0.03, prio=7, max=99),
    "zoom_out":    dict(file="transition/zoomout-backwards-whoosh-ov7.wav",  level=-11, anchor="start", preroll=0.03, prio=7, max=99),
    "camera_move": dict(file="transition/camera-energy-riser-ov8.wav",       level=-12, anchor="start", preroll=0.03, prio=6, max=99),
    "transition":  dict(file="transition/transition-swoosh-padrao-v1.wav",   level=-12, anchor="start", preroll=0.12, prio=7, max=99),
    "slide_in":    dict(file="transition/slide-swipe-whoosh-ov9.wav",        level=-12, anchor="start", preroll=0.03, prio=6, max=99),
    "slide_out":   dict(file="transition/slide-swoop-ov10.wav",              level=-12, anchor="start", preroll=0.03, prio=6, max=99),
    "rotate":      dict(file="transition/rotate-up-swish-ov11.wav",          level=-12, anchor="start", preroll=0.0,  prio=5, max=99),
    "grow":        dict(file="grow/grow-boing-ov1.wav",                      level=-11, anchor="start", preroll=0.0,  prio=6, max=99),
    "shrink":      dict(file="grow/shrink-boing-down-ov3.wav",               level=-12, anchor="start", preroll=0.0,  prio=6, max=99),
    "appear":      dict(file="popup/popup-bubble-pop-ov1.wav",               level=-15, anchor="peak",  preroll=0.0,  prio=5, max=99),
    "disappear":   dict(file="popup/disappear-bubble-pop-out-ov4.wav",       level=-15, anchor="peak",  preroll=0.0,  prio=5, max=99),
    "text_pop":    dict(file="mechanical/click-soft-ui-ov1.wav",             level=-17, anchor="peak",  preroll=0.0,  prio=4, max=99),
    "counter":     dict(file="tick/tick-click-ov1.wav",                      level=-18, anchor="peak",  preroll=0.0,  prio=3, max=999, train=True),
    "stroke":      dict(file="tick/tick-clock-ov2.wav",                      level=-17, anchor="peak",  preroll=0.0,  prio=3, max=999, train=True),
    "impact":      dict(file="impact/impact-low-hit-ov1.wav",                level=-11, anchor="peak",  preroll=0.0,  prio=8, max=99),
    "particles":   dict(file="reveal/reveal-sparkle-ov1.wav",                level=-14, anchor="start", preroll=0.0,  prio=4, max=99),
    "loop":        dict(file="texture/texture-scrape-ov1.wav",               level=-14, anchor="start", preroll=0.0,  prio=3, max=99),
}
ALIASES = {"scale_up": "grow", "scale_down": "shrink", "pop": "popup", "pop_up": "popup", "swipe": "slide_in", "spin": "rotate", "tick": "counter", "scrub": "stroke",
           "burst": "particles", "push": "camera_move", "pan": "camera_move", "zoom": None, "land": "impact", "text": "text_pop", "caption": "text_pop", "fade_out": "disappear", "fade_in": "appear"}
# Perfis: padrao-v3 é o padrão (SFX v3 — densidade); padrao-v2 só para timelines legadas marcadas explicitamente.
PROFILES = {
    "padrao-v2": dict(minGap=0.25, tickGap=0.25, maxPer10s=6, strict=False),
    "padrao-v3": dict(minGap=0.10, tickGap=0.07, maxPer10s=24, strict=True, coverEarly=0.20, coverLate=0.10, maxNoSfxGap=3.5, minPer10s=4.0),
}
DEFAULT_PROFILE = "padrao-v3"
V3_MOTION_TYPES = [k for k in RULES if k not in ("hook", "cta", "reveal", "price", "proof")]
MIN_GAP = 0.25          # (perfil padrao-v2) s entre inícios de dois efeitos (o de menor prioridade sai)
MAX_PER_10S = 6         # (perfil padrao-v2) densidade máxima em qualquer janela de 10 s; o v3 usa PROFILES["padrao-v3"]
HOOK_MAX_T = 0.30       # gancho precisa começar até 0,30 s
VOICE_LUFS = -16.0      # referência da voz
SFX_FILE_LUFS = -18.0   # biblioteca normalizada a -18 LUFS
MUSIC_UNDER_VOICE = -23.0
OVERLAP_TRIM = -2.0     # efeito que cai em cima de fala: -2 dB extra (além do sidechain)
DUCK_SFX_DB = 4.0       # sidechain: até 4 dB de redução nos efeitos quando a voz fala
DUCK_MUSIC_DB = 3.0     # sidechain: até 3 dB na música quando a voz fala
FINAL_LUFS, FINAL_TP = -14.0, -2.5  # -2,5 no wav: o AAC do mp4 sobe ~1 dB e o QA mede o arquivo final (teto -1,0)

def decode(path, sr=SR, ch=2):
    out = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(ch), "-ar", str(sr), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).reshape(-1, ch).copy()

def write_wav(path, x, sr=SR):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import soundfile as sf
    sf.write(path, np.clip(x, -1, 1), sr, subtype="PCM_24")

def lufs(x, sr=SR):
    import pyloudnorm as pyln
    m = pyln.Meter(sr)
    if len(x) < sr * 0.5:
        x = np.concatenate([x, np.zeros((int(sr * 0.5) - len(x) + 1, x.shape[1]), dtype=x.dtype)])
    v = m.integrated_loudness(x.astype(np.float64))
    return float(v)

def db(v): return 20 * np.log10(np.maximum(v, 1e-9))

def envelope(mono, sr=SR, win=0.05):
    n = max(1, int(sr * win)); k = np.ones(n) / n
    return np.sqrt(np.convolve(mono ** 2, k, mode="same"))

def smooth_gain(g, sr=SR, attack=0.005, release=0.15):
    a = np.exp(-1 / (sr * attack)); r = np.exp(-1 / (sr * release)); out = np.empty_like(g); s = 1.0
    for i, v in enumerate(g):  # one-pole (desce rápido, sobe devagar)
        c = a if v < s else r; s = c * s + (1 - c) * v; out[i] = s
    return out

def sidechain(target, voice_env_db, active_db, depth_db, sr=SR):
    # redução proporcional ao quanto a voz está acima do limiar de fala (até depth_db), suavizada (attack 5 ms / release 150 ms)
    step = 240  # calcula em blocos de 5 ms e interpola (rápido em Python puro)
    v = voice_env_db[::step]
    red = np.clip((v - active_db) / 12.0, 0, 1) * depth_db
    g = 10 ** (-red / 20)
    g = smooth_gain(g, sr / step, 0.005, 0.15)
    g = np.interp(np.arange(len(target)), np.arange(len(g)) * step, g)
    return target * g[:, None], g

def true_peak_limit(x, tp_db=FINAL_TP, sr=SR):
    from scipy.signal import resample_poly
    from scipy.ndimage import minimum_filter1d
    thr = 10 ** (tp_db / 20)
    for _ in range(3):
        os4 = resample_poly(x, 4, 1, axis=0)
        pk = np.abs(os4).max(axis=1).reshape(-1, 4).max(axis=1)[: len(x)]
        if pk.max() <= thr: break
        need = np.minimum(1.0, thr / np.maximum(pk, 1e-9)) * 0.995
        need = minimum_filter1d(need, size=int(sr * 0.005) * 2 + 1)
        g = smooth_gain(need[::48], sr / 48, 0.0005, 0.08)
        g = np.minimum(np.interp(np.arange(len(x)), np.arange(len(g)) * 48, g), need)
        x = x * g[:, None]
    return x

def norm_word(w):
    w = unicodedata.normalize("NFD", w.lower()); w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9$]", "", w)

def load_words(spec, base):
    if spec is None: return []
    if isinstance(spec, str):
        spec = json.load(open(spec if os.path.isabs(spec) else os.path.join(base, spec)))
        if isinstance(spec, dict): spec = spec.get("words", [])
    return [w for w in spec if "start" in w]

def peak_offset(x):
    m = np.abs(x).max(axis=1); return float(np.argmax(m)) / SR

def resolve_file(f):
    p = f if os.path.isabs(f) else os.path.join(LIB, f)
    if not os.path.exists(p): raise SystemExit("FALHA: arquivo de efeito não existe: " + p)
    return p

def from_hyperframes(proj):
    html = open(os.path.join(proj, "index.html"), encoding="utf8").read()
    tl = {"fps": 30, "events": [], "imported_from": proj, "sfxProfile": "padrao-v2"}
    m = re.search(r'data-fps="(\d+)"', html); tl["fps"] = int(m.group(1)) if m else 30
    for a in re.finditer(r"<audio[^>]*>", html):
        tag = a.group(0); src = re.search(r'src="([^"]+)"', tag).group(1); st = float(re.search(r'data-start="([\d.]+)"', tag).group(1))
        vol = re.search(r'data-volume="([\d.]+)"', tag); vol = float(vol.group(1)) if vol else 1.0
        name = os.path.basename(src)
        if re.search(r"\bvo\b|vo-|voice|voz", tag) and "sfx" not in src: tl["voice"] = os.path.join(proj, src); tl["voiceVolume"] = vol
        elif "music" in src: tl["music"] = os.path.join(proj, src); tl["musicVolume"] = vol
        elif "/sfx/" in src:
            typ = {"hook": "hook", "transition": "cut", "reveal": "reveal", "notification": "price", "cta": "cta", "popup": "popup", "cash": "proof"}.get(name.split("-")[0], "popup")
            # no HyperFrames o data-start é o INÍCIO do arquivo: para cortes o momento do corte = início + pré-roll
            ev = {"type": typ, "t": round(st + RULES[typ]["preroll"], 3), "file": os.path.join(proj, src),
                  "levelDb": round(20 * np.log10(max(vol, 1e-6)) - 2, 1), "exactStart": st, "source": "hyperframes data-start=%s data-volume=%s" % (st, vol)}
            tl["events"].append(ev)
    for c in re.finditer(r'<div[^>]*data-composition-src="([^"]+)"[^>]*>', html):
        tag = c.group(0); st = re.search(r'data-start="([\d.]+)"', tag)
        if st and float(st.group(1)) > 0: tl.setdefault("cuts", []).append(float(st.group(1)))
    tr = os.path.join(proj, "assets/audio/transcript.json")
    if os.path.exists(tr): tl["words"] = tr
    return tl

def canon(typ):
    if typ in ALIASES:
        if ALIASES[typ] is None: raise SystemExit("FALHA: tipo '%s' é ambíguo: use zoom_in ou zoom_out" % typ)
        return ALIASES[typ]
    return typ

def resolve_t(ev, words, i, what="evento"):
    t = ev.get("t")
    if ev.get("word"):
        target = norm_word(ev["word"]); after = float(ev.get("after", 0))
        cands = [w for w in words if norm_word(w["text"]).startswith(target) and w["start"] >= after]
        if not cands: raise SystemExit("FALHA: palavra '%s' não achada nas palavras da voz (%s %d)" % (ev["word"], what, i))
        w = min(cands, key=lambda w: abs(w["start"] - t)) if t is not None else cands[0]
        t = w["start"]
    if t is None: raise SystemExit("FALHA: %s %d sem 't' nem 'word'" % (what, i))
    return float(t)

def plan(tl, base):
    prof = tl.get("sfxProfile") or DEFAULT_PROFILE
    if str(tl.get("editFormat") or "").strip().lower().replace("_", "-") in ("drop-aura", "aura", "drop", "phonk"):
        raise SystemExit("FALHA: Aura Drop é somente música; não adicione efeitos sonoros (use tools/aura-drop-edit.py)")
    if prof not in PROFILES: raise SystemExit("FALHA: sfxProfile desconhecido: %s (use %s)" % (prof, ", ".join(PROFILES)))
    return plan_v3(tl, base) if prof == "padrao-v3" else plan_v2(tl, base)

def match_cues(vis, cues, early, late):
    """Casamento 1 para 1: cada efeito cobre NO MÁXIMO um evento visual (o mais próximo livre na janela); seguidores de trem de ticks não cobrem nada."""
    used, out = set(), {}
    for v in sorted(vis, key=lambda v: v["t"]):
        cand = [(abs(c["t"] - v["t"]), id(c), c) for c in cues if id(c) not in used and not (c.get("train") and c.get("trainIdx", 0) > 0) and -early <= c["t"] - v["t"] <= late]
        if cand: _, _, c = min(cand, key=lambda z: (z[0], z[1])); used.add(id(c)); out[v["i"]] = c
        else: out[v["i"]] = None
    return out

def plan_v3(tl, base):
    """SFX v3 — densidade: todo evento visual de movimento/aparição tem o seu efeito no frame exato; sem cobertura = erro."""
    P = PROFILES["padrao-v3"]; fps = float(tl.get("fps", 30)); words = load_words(tl.get("words"), base); dur_total = float(tl.get("duration") or 0)
    snap = lambda t: round(t * fps) / fps
    errors, dropped, cues = [], [], []
    def expand(ev, typ, t):
        R = RULES[typ]; every = float(ev.get("every", 0) or 0); n = int(ev.get("count", 0) or 0)
        if not n and ev.get("dur") and every: n = int(float(ev["dur"]) / every + 1e-6) + 1
        if typ in ("counter", "stroke") or n > 1:
            if n < 1: n = 1
            if n > 1 and every < P["tickGap"] - 1e-9: errors.append("evento '%s' em %.2f s: 'every' %.3f s < %.2f s (mínimo entre ticks)" % (typ, t, every, P["tickGap"]))
            return [t + k * every for k in range(n)]
        return [t]
    def make(i, typ, t, ev, auto, train, k):
        R = RULES[typ]; frame = int(round(t * fps)); t_snap = frame / fps
        f = resolve_file(ev.get("file", R["file"])); x = decode(f)
        po = peak_offset(x) if ev.get("anchor", R["anchor"]) == "peak" else 0.0
        start = max(0.0, t_snap - R["preroll"] - po)
        c = dict(i=i, type=typ, t=round(t_snap, 4), frame=frame, start=round(start, 4), startSample=int(round(start * SR)),
                 file=os.path.relpath(f, ROOT) if f.startswith(ROOT) else f, levelDb=float(ev.get("levelDb", R["level"])),
                 anchor=ev.get("anchor", R["anchor"]), peakOffset=round(po, 4), durationSec=round(len(x) / SR, 3), prio=R["prio"],
                 word=ev.get("word"), source=ev.get("source"), auto=auto, train=train, trainIdx=k)
        if typ == "loop" or ev.get("dur") and typ not in ("counter", "stroke") and ev.get("loop"):
            c["loopSec"] = float(ev.get("dur", len(x) / SR))
        return c
    vis = []
    for j, ve in enumerate(tl.get("visualEvents", [])):
        typ = canon(ve["type"])
        if typ not in RULES: raise SystemExit("FALHA: tipo de visualEvent desconhecido: %s (use %s)" % (ve["type"], ", ".join(RULES)))
        t = snap(resolve_t(ve, words, j, "visualEvent")); vis.append(dict(i=j, type=typ, t=round(t, 4), label=ve.get("label"), ev=ve))
    if not vis: errors.append("timeline sem 'visualEvents': liste TODO movimento/aparição (ou use --motion-events <motion-events.json>); sem isso não há como provar a cobertura")
    gid = 0
    for i, ev in enumerate(tl.get("events", [])):
        typ = canon(ev["type"])
        if typ not in RULES: raise SystemExit("FALHA: tipo de evento desconhecido: %s (use %s)" % (ev["type"], ", ".join(RULES)))
        t = resolve_t(ev, words, i); ts = expand(ev, typ, t); gid += 1
        for k, tk in enumerate(ts): cues.append(make(i, typ, tk, ev, False, gid if len(ts) > 1 else None, k))
    # cue automático para cada evento visual sem efeito (qualquer tipo) na janela de cobertura
    pre = match_cues(vis, cues, P["coverEarly"], P["coverLate"])
    for v in sorted(vis, key=lambda v: v["t"]):
        if pre[v["i"]] is not None: continue
        ts = expand(v["ev"], v["type"], v["t"]); gid += 1
        for k, tk in enumerate(ts): cues.append(make(1000 + v["i"], v["type"], snap(tk), v["ev"], True, gid if len(ts) > 1 else None, k))
    cues.sort(key=lambda c: (c["t"], -c["prio"]))
    # espaçamento: só o MESMO tipo (ou o mesmo arquivo) a menos de minGap é duplicata; tipos diferentes viram camadas
    keep = []
    for c in cues:
        gap = P["tickGap"] if RULES[c["type"]].get("train") else P["minGap"]
        clash = [k for k in keep if abs(k["t"] - c["t"]) < gap - 1e-9 and (k["type"] == c["type"] or k["file"] == c["file"])]
        if not clash: keep.append(c); continue
        k = clash[0]; loser, winner = (c, k) if c["prio"] <= k["prio"] else (k, c)
        dropped.append(dict(loser, reason="duplicata: '%s' a menos de %.2f s de '%s' (%.2f s)" % (loser["type"], gap, winner["type"], winner["t"])))
        if loser is k: keep.remove(k); keep.append(c)
    keep.sort(key=lambda c: c["t"])
    # cobertura
    cover, missing = [], []
    post = match_cues(vis, keep, P["coverEarly"], P["coverLate"])
    for v in vis:
        near = [post[v["i"]]] if post[v["i"]] is not None else []
        row = dict(t=v["t"], type=v["type"], label=v.get("label"), cue=None if not near else dict(type=near[0]["type"], t=near[0]["t"], frame=near[0]["frame"]))
        cover.append(row)
        if not near: missing.append(row); errors.append("evento visual sem efeito: %.2f s '%s'%s" % (v["t"], v["type"], " (%s)" % v["label"] if v.get("label") else ""))
    # densidade: tickGap/minGap por tipo + trem de ticks conta 1
    distinct = [c for c in keep if not (c.get("train") and c.get("trainIdx", 0) > 0)]
    worst = max([sum(1 for k in distinct if c["t"] <= k["t"] < c["t"] + 10) for c in distinct] or [0])
    if worst > P["maxPer10s"]: errors.append("densidade: %d efeitos distintos numa janela de 10 s (máx. %d no v3): junte eventos simultâneos em camadas ou reduza o que se mexe" % (worst, P["maxPer10s"]))
    # trecho sem efeito
    marks = sorted([0.0] + [c["t"] for c in keep] + [c["t"] + c.get("loopSec", 0.0) for c in keep if c.get("loopSec")])
    end = dur_total - 1.0 if dur_total else (marks[-1] if marks else 0)
    gaps = [(a, b) for a, b in zip(marks, marks[1:] + [dur_total or marks[-1]]) if b - a > P["maxNoSfxGap"] and a < end]
    for a, b in gaps: errors.append("trecho sem nenhum efeito: %.1f–%.1f s (%.1f s; máx. %.1f s): algo se mexe aí — liste o evento em visualEvents" % (a, b, b - a, P["maxNoSfxGap"]))
    if dur_total and len(distinct) / dur_total * 10 < P["minPer10s"]: errors.append("densidade média %.1f efeitos/10 s (mín. %.1f)" % (len(distinct) / dur_total * 10, P["minPer10s"]))
    hooks = [c for c in keep if c["type"] == "hook"]
    if hooks and hooks[0]["start"] > HOOK_MAX_T: errors.append("gancho começa em %.2f s (máx. %.2f s)" % (hooks[0]["start"], HOOK_MAX_T))
    plan_v3.last = dict(profile="padrao-v3", visualEvents=len(vis), covered=len(vis) - len(missing), missing=missing, coverage=cover, worstPer10s=worst, maxPer10s=P["maxPer10s"],
                        distinct=len(distinct), total=len(keep), autoCues=sum(1 for c in keep if c.get("auto")), coverWindow=[-P["coverEarly"], P["coverLate"]], maxNoSfxGap=P["maxNoSfxGap"])
    return keep, dropped, errors

def plan_v2(tl, base):
    fps = float(tl.get("fps", 30)); words = load_words(tl.get("words"), base)
    cues, dropped = [], []
    for i, ev in enumerate(tl.get("events", [])):
        typ = canon(ev["type"])
        if typ not in RULES: raise SystemExit("FALHA: tipo de evento desconhecido: %s (use %s)" % (typ, ", ".join(RULES)))
        R = RULES[typ]; t = ev.get("t")
        if ev.get("word"):
            target = norm_word(ev["word"]); after = float(ev.get("after", 0))
            cands = [w for w in words if norm_word(w["text"]).startswith(target) and w["start"] >= after]
            if not cands: raise SystemExit("FALHA: palavra '%s' não achada nas palavras da voz (evento %d)" % (ev["word"], i))
            w = min(cands, key=lambda w: abs(w["start"] - t)) if t is not None else cands[0]
            t = w["start"]
        if t is None: raise SystemExit("FALHA: evento %d sem 't' nem 'word'" % i)
        frame = int(round(t * fps)); t_snap = frame / fps        # ancora no frame exato
        f = resolve_file(ev.get("file", R["file"])); x = decode(f)
        po = peak_offset(x) if ev.get("anchor", R["anchor"]) == "peak" else 0.0
        start = max(0.0, t_snap - R["preroll"] - po)
        if ev.get("exactStart") is not None:   # importado de projeto pronto: usa o início exato do arquivo (não re-encaixa)
            start = float(ev["exactStart"]); t_snap = start + R["preroll"] + po; frame = int(round(t_snap * fps))
        cues.append(dict(i=i, type=typ, t=round(t_snap, 4), frame=frame, start=round(start, 4), startSample=int(round(start * SR)),
                         file=os.path.relpath(f, ROOT) if f.startswith(ROOT) else f, levelDb=float(ev.get("levelDb", R["level"])),
                         anchor=ev.get("anchor", R["anchor"]), peakOffset=round(po, 4), durationSec=round(len(x) / SR, 3), prio=R["prio"],
                         word=ev.get("word"), source=ev.get("source")))
    cues.sort(key=lambda c: c["t"])
    # máximos por vídeo
    for typ, R in RULES.items():
        same = [c for c in cues if c["type"] == typ]
        for c in same[R["max"]:]: dropped.append(dict(c, reason="máx. %d por vídeo para '%s'" % (R["max"], typ))); cues.remove(c)
    # espaçamento mínimo
    keep = []
    for c in cues:
        clash = [k for k in keep if abs(k["t"] - c["t"]) < MIN_GAP]
        if not clash: keep.append(c); continue
        k = clash[0]
        loser, winner = (c, k) if c["prio"] <= k["prio"] else (k, c)
        dropped.append(dict(loser, reason="a menos de %.2f s de '%s' (%.2f s), prioridade menor" % (MIN_GAP, winner["type"], winner["t"])))
        if loser is k: keep.remove(k); keep.append(c)
    keep.sort(key=lambda c: c["t"])
    # densidade
    changed = True
    while changed:
        changed = False
        for c in keep:
            win = [k for k in keep if c["t"] <= k["t"] < c["t"] + 10]
            if len(win) > MAX_PER_10S:
                loser = min(win, key=lambda k: (k["prio"], -k["t"]))
                dropped.append(dict(loser, reason="densidade > %d efeitos em 10 s (janela %.1f–%.1f s)" % (MAX_PER_10S, c["t"], c["t"] + 10)))
                keep.remove(loser); changed = True; break
    errors = []
    hooks = [c for c in keep if c["type"] == "hook"]
    if hooks and hooks[0]["start"] > HOOK_MAX_T: errors.append("gancho começa em %.2f s (máx. %.2f s)" % (hooks[0]["start"], HOOK_MAX_T))
    return keep, dropped, errors

def _apply_after_motion(ve, base):
    """Ajustes com afterMotion no contracts/sfx_adjust.json: o motion-scan ainda não existia quando o pós montou a timeline."""
    path = os.path.join(os.path.dirname(base), "contracts", "sfx_adjust.json")
    if not os.path.isfile(path): return
    try: adj = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError): return
    for a in adj or []:
        if not a.get("afterMotion"): continue
        m = [v for v in ve if str(v.get("label", "")).startswith("motion-scan") and canon(v.get("type", "")) == canon(a["type"]) and v.get("t") is not None and abs(float(v["t"]) - float(a["t"])) < 0.15]
        m.sort(key=lambda v: abs(float(v["t"]) - float(a["t"])))
        if a.get("drop"):
            for x in m[:1]: ve.remove(x)
            continue
        if m and not a.get("add"):
            hit = m[0]
            if "levelDb" in a: hit["levelDb"] = a["levelDb"]
            hit["t"] = round(float(hit["t"]) + float(a.get("shift") or 0), 3)
            if a.get("file"): hit["file"] = a["file"]
        else:
            ve.append({k: v for k, v in dict(type=a["type"], t=round(float(a["t"]) + float(a.get("shift") or 0), 3), label=a.get("label") or "ajuste motion-scan", levelDb=a.get("levelDb"), file=a.get("file")).items() if v is not None})

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline", nargs="?"); ap.add_argument("--from-hyperframes"); ap.add_argument("--out", required=True)
    ap.add_argument("--video"); ap.add_argument("--plan-only", action="store_true"); ap.add_argument("--keep-levels", action="store_true", help="importado: mantém o nível do projeto (não reaplica as regras de nível)")
    ap.add_argument("--motion-events", help="saída de tools/motion-scan.py: vira visualEvents (cada movimento detectado no vídeo ganha efeito)")
    a = ap.parse_args()
    if a.from_hyperframes: tl = from_hyperframes(a.from_hyperframes); base = a.from_hyperframes
    else: tl = json.load(open(a.timeline)); base = os.path.dirname(os.path.abspath(a.timeline))
    if a.motion_events:
        me = json.load(open(a.motion_events)); ve = tl.setdefault("visualEvents", [])
        for e in me["events"]:
            typ = {"cut": "transition"}.get(e["type"], e["type"])
            if not any(abs(float(v.get("t", -9)) - e["t"]) < 0.10 and canon(v["type"]) == typ for v in ve if v.get("t") is not None): ve.append(dict(type=typ, t=e["t"], label="motion-scan %s (força %.2f)" % (e["type"], e.get("strength", 0))))
        tl.setdefault("duration", me.get("duration"))
        _apply_after_motion(ve, base)
    os.makedirs(a.out, exist_ok=True)
    json.dump(tl, open(os.path.join(a.out, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    cues, dropped, errors = plan(tl, base)
    prof = tl.get("sfxProfile") or DEFAULT_PROFILE; PR = PROFILES[prof]
    rep = dict(fps=tl.get("fps", 30), profile=prof, coverage=getattr(plan_v3, "last", None) if prof == "padrao-v3" else None,
               rules=dict(minGap=PR["minGap"], tickGap=PR["tickGap"], maxPer10s=PR["maxPer10s"], hookMaxT=HOOK_MAX_T, overlapTrimDb=OVERLAP_TRIM, duckSfxDb=DUCK_SFX_DB, duckMusicDb=DUCK_MUSIC_DB, musicUnderVoiceDb=MUSIC_UNDER_VOICE, finalLufs=FINAL_LUFS, finalTp=FINAL_TP),
               cues=cues, dropped=dropped, errors=errors, cuts=tl.get("cuts", []))
    if a.plan_only or not tl.get("voice"):
        json.dump(rep, open(os.path.join(a.out, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2); print(json.dumps(dict(cues=len(cues), dropped=len(dropped), errors=errors, profile=prof))); sys.exit(1 if errors else 0)
    vp = tl["voice"] if os.path.isabs(tl["voice"]) else os.path.join(base, tl["voice"])
    voice = decode(vp); voice *= 10 ** ((VOICE_LUFS - lufs(voice)) / 20)
    dur = float(tl.get("duration") or 0) or len(voice) / SR + 0.8
    N = int(dur * SR); voice = np.pad(voice, ((0, max(0, N - len(voice))), (0, 0)))[:N]
    venv_db = db(envelope(voice.mean(axis=1)))
    active_db = float(np.percentile(venv_db[venv_db > -60], 50)) - 10 if (venv_db > -60).any() else -40   # limiar de "fala ativa"
    sfx = np.zeros((N, 2), dtype=np.float32)
    for c in cues:
        x = decode(resolve_file(c["file"] if os.path.isabs(c["file"]) else os.path.join(ROOT, c["file"])))
        if c.get("loopSec"):   # textura contínua: repete o arquivo até a duração pedida, com fade de 30 ms nas pontas
            n_ = int(c["loopSec"] * SR); x = np.tile(x, (n_ // len(x) + 1, 1))[:n_].copy(); fd = min(int(0.03 * SR), n_ // 2)
            x[:fd] *= np.linspace(0, 1, fd)[:, None]; x[-fd:] *= np.linspace(1, 0, fd)[:, None]
        s0 = c["startSample"]; seg = slice(s0, min(N, s0 + int(0.5 * SR)))
        over = bool((venv_db[seg] > active_db).mean() > 0.3) if seg.stop > seg.start else False
        g_db = c["levelDb"] + (VOICE_LUFS - SFX_FILE_LUFS) + (OVERLAP_TRIM if over else 0.0)
        c.update(overSpeech=over, gainDb=round(g_db, 2))
        e = min(N, s0 + len(x)); sfx[s0:e] += x[: e - s0] * 10 ** (g_db / 20)
    sfx, gs = sidechain(sfx, venv_db, active_db, DUCK_SFX_DB)
    music = np.zeros_like(voice)
    if tl.get("music"):
        mp = tl["music"] if os.path.isabs(tl["music"]) else (os.path.join(base, tl["music"]) if os.path.exists(os.path.join(base, tl["music"])) else os.path.join(ROOT, tl["music"]))
        m = decode(mp)
        if a.keep_levels and tl.get("musicVolume") is not None: m *= tl["musicVolume"]
        else: m *= 10 ** ((VOICE_LUFS + MUSIC_UNDER_VOICE - lufs(m)) / 20)
        # Repete a trilha com transição suave quando o vídeo é mais longo que a música.
        if 0 < len(m) < N:
            # Remove o final silencioso da própria faixa antes de repetir.
            end = len(m)
            rms_all = float(np.sqrt(np.mean(m ** 2)))
            while end > len(m) // 2:
                chunk = m[max(0, end - SR // 4):end]
                if float(np.sqrt(np.mean(chunk ** 2))) >= rms_all * 0.45:
                    break
                end -= SR // 4
            m = m[:end]
            repeat = m[SR:] if len(m) > 4 * SR else m
            xf = min(int(1.0 * SR), len(m) // 4)
            looped = m.copy()
            while len(looped) < N:
                if xf:
                    u = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
                    blend = looped[-xf:] * (1.0 - u) + repeat[:xf] * u
                    looped = np.concatenate([looped[:-xf], blend, repeat[xf:]], axis=0)
                else:
                    looped = np.concatenate([looped, m], axis=0)
            m = looped
        m = np.pad(m, ((0, max(0, N - len(m))), (0, 0)))[:N]
        fi, fo = int(1.2 * SR), int(1.8 * SR); m[:fi] *= np.linspace(0, 1, fi)[:, None]; m[-fo:] *= np.linspace(1, 0, fo)[:, None]
        music, gm = sidechain(m, venv_db, active_db, DUCK_MUSIC_DB)
    mix = voice + sfx + music
    g = FINAL_LUFS - lufs(mix); mix *= 10 ** (g / 20); mix = true_peak_limit(mix)
    for nm, x in (("voice", voice), ("sfx", sfx), ("music", music)): write_wav(os.path.join(a.out, "stems", nm + ".wav"), x * 10 ** (g / 20))
    write_wav(os.path.join(a.out, "mix.wav"), mix)
    rep.update(masterGainDb=round(g, 2), finalLufs=round(lufs(mix), 2), voiceActiveThresholdDb=round(active_db, 1))
    json.dump(rep, open(os.path.join(a.out, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    vid = a.video or "<video-sem-audio.mp4>"
    open(os.path.join(a.out, "mux.sh"), "w").write("#!/bin/sh\nffmpeg -y -i '%s' -i '%s' -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest '%s'\n" % (vid, os.path.join(os.path.abspath(a.out), "mix.wav"), os.path.join(os.path.abspath(a.out), "video-mix.mp4")))
    print(json.dumps(dict(cues=len(cues), dropped=[(d["type"], d["t"], d["reason"]) for d in dropped], errors=errors, finalLufs=rep["finalLufs"], out=a.out), ensure_ascii=False))
    if errors: sys.exit(1)

if __name__ == "__main__": main()
