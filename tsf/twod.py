"""Modo 2D: só quando pedido ou quando a referência é 2D. Replica a construção da referência.

Peças validadas de library/ continuam disponíveis, mas não há família visual obrigatória.
Cena `custom` usa HTML próprio em work/<slug>/scenes/<shot>.html para copiar o original.
O padrão de produção é o 3D. Este módulo roda com --format 2d, /2d, ou blueprint 2D.
"""
import hashlib, html, json, os, re, shutil, subprocess, time

from tsf import config as C
from tsf.util import StageError, StageWaiting, log, read_json, write_json

LIB = os.path.join(C.REPO, "library")
PIECES = os.path.join(LIB, "pieces")
INDEX = os.path.join(LIB, "index.json")
HF_VERSION = "0.10.46"
FONT = os.path.join(C.REPO, "assets", "fonts", "Baloo2-VariableFont_wght.ttf")
GSAP = os.path.join(LIB, "shared", "gsap.min.js")
AUTO_TYPES = {"talk", "captions"}
KIND_TO_PIECE = {"hook": "hook-closeup", "character": "character", "problem": "character", "mechanism": "mechanism-cutaway",
                 "satisfying": "mechanism-cutaway", "myth": "myth-wrong", "wrong": "myth-wrong", "tip": "myth-wrong", "howto": "myth-wrong",
                 "product": "product-reveal", "proof": "product-reveal", "cta": "cart-cta", "other": "character"}


# ------------------------------------------------------------------ biblioteca
def piece_ids():
    return sorted(d for d in os.listdir(PIECES) if os.path.isfile(os.path.join(PIECES, d, "manifest.json")))


def manifest(pid):
    m = read_json(os.path.join(PIECES, pid, "manifest.json"))
    if not m: raise StageError("peça inexistente na library: %s" % pid)
    return m


def piece_hash(pid):
    h = hashlib.sha256()
    for f in ("piece.html", "manifest.json"):
        with open(os.path.join(PIECES, pid, f), "rb") as fh: h.update(fh.read())
    for f in sorted(os.listdir(os.path.join(LIB, "shared"))):
        with open(os.path.join(LIB, "shared", f), "rb") as fh: h.update(fh.read())
    return h.hexdigest()[:16]


def is_validated(pid):
    """Só entra em vídeo a peça com status 'validated' no manifest E aprovada pelo validador na versão atual (hash)."""
    m = manifest(pid); idx = (read_json(INDEX, {}) or {}).get("pieces", {}).get(pid) or {}
    if m.get("status") != "validated": return False, "manifest.status = %s" % m.get("status")
    if not idx.get("passed"): return False, "validador ainda não aprovou (rode python tools/validate-pieces.py %s)" % pid
    if idx.get("hash") != piece_hash(pid): return False, "a peça mudou depois da validação (rode python tools/validate-pieces.py %s)" % pid
    return True, "ok"


# ------------------------------------------------------------------ parâmetros e expressões
def _get(params, path):
    cur = params
    for part in str(path).split("."):
        if isinstance(cur, dict): cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit(): cur = cur[int(part)] if int(part) < len(cur) else None
        else: return None
    return cur


def truthy(v):
    return not (v is None or v is False or v == "" or v == "none" or v == "false" or v == 0 or v == [] or v == {})


def cond(expr, params):
    if not expr: return True
    if isinstance(expr, list): return all(cond(e, params) for e in expr)  # lista = todas as condições
    if "=" in expr:
        k, v = expr.split("=", 1); return str(_get(params, k)) == v
    return truthy(_get(params, expr))


def evalt(expr, params):
    if isinstance(expr, (int, float)): return float(expr)
    m = re.match(r"^\s*([A-Za-z_][\w.]*)\s*(?:([+-])\s*([\d.]+))?\s*$", str(expr))
    if not m: raise StageError("expressão de tempo inválida: %r" % expr)
    base = float(_get(params, m.group(1)) or 0)
    if m.group(2): base += float(m.group(3)) * (1 if m.group(2) == "+" else -1)
    return base


def resolve_params(m, given, where=""):
    out, errs = {}, []
    spec = m.get("params", {})
    for k in given or {}:
        if k not in spec: errs.append("%s: parâmetro desconhecido %s" % (where, k))
    for k, s in spec.items():
        v = (given or {}).get(k, s.get("default"))
        t = s.get("type")
        if s.get("required") and not truthy(v): errs.append("%s: %s é obrigatório" % (where, k))
        if t == "color" and truthy(v) and not re.match(r"^#[0-9a-fA-F]{3,8}$", str(v)): errs.append("%s: %s não é cor #rrggbb (%s)" % (where, k, v))
        if t == "number":
            try: v = float(v)
            except (TypeError, ValueError): errs.append("%s: %s precisa ser número" % (where, k)); continue
            if "min" in s and v < s["min"]: errs.append("%s: %s=%s abaixo do mínimo %s" % (where, k, v, s["min"]))
            if "max" in s and v > s["max"]: errs.append("%s: %s=%s acima do máximo %s" % (where, k, v, s["max"]))
        if t == "enum" and v not in s.get("values", []): errs.append("%s: %s=%s fora de %s" % (where, k, v, s.get("values")))
        if t == "text" and s.get("maxLen") and len(str(v or "")) > s["maxLen"]: errs.append("%s: %s com mais de %d caracteres" % (where, k, s["maxLen"]))
        out[k] = v
    return out, errs


# ------------------------------------------------------------------ montagem
def _asset(value, proj, base_dir):
    """prop:<nome> -> library/props/<nome>.svg; preview:<arquivo> -> library/previews; senão caminho relativo ao projeto/repo."""
    if not truthy(value): return ""
    v = str(value)
    if v.startswith("prop:"): src = os.path.join(LIB, "props", v[5:] + ".svg")
    elif v.startswith("preview:"): src = os.path.join(LIB, "previews", v[8:])
    else:
        src = v if os.path.isabs(v) else next((p for p in (os.path.join(base_dir, v), os.path.join(C.REPO, v)) if os.path.isfile(p)), os.path.join(base_dir, v))
    if not os.path.isfile(src): raise StageError("arquivo não encontrado: %s" % v)
    os.makedirs(os.path.join(proj, "assets", "img"), exist_ok=True)
    name = re.sub(r"[^\w.-]", "_", os.path.basename(src))
    shutil.copy2(src, os.path.join(proj, "assets", "img", name))
    return "assets/img/" + name, src


def render_piece(pid, inst, dur, params, proj, base_dir):
    m = manifest(pid); spec = m.get("params", {})
    tpl = open(os.path.join(PIECES, pid, "piece.html"), encoding="utf-8").read()
    shared = lambda f: open(os.path.join(LIB, "shared", f), encoding="utf-8").read()
    # includes genéricos de library/shared: /*@include x.css*/, <!--@include x.html-->, //@include x.js
    tpl = re.sub(r"/\*@include ([\w.-]+\.css)\*/", lambda mm: shared(mm.group(1)), tpl)
    tpl = re.sub(r"<!--@include ([\w.-]+\.html)-->", lambda mm: shared(mm.group(1)), tpl)
    tpl = re.sub(r"//@include ([\w.-]+\.js)", lambda mm: shared(mm.group(1)), tpl)
    tpl = re.sub(r"<!--@char (\w+)-->", lambda mm: shared("character.svg").replace("PFX", "{{ID}}-" + mm.group(1)), tpl)
    vals, svgs = dict(params), {}
    for k, s in spec.items():
        if s.get("type") == "image": vals[k] = _asset(vals.get(k), proj, base_dir)[0] if truthy(vals.get(k)) else ""
        if s.get("type") == "svg" and truthy(vals.get(k)):
            src = _asset(vals.get(k), proj, base_dir)[1]
            svgs[k] = re.sub(r"<\?xml[^>]*>", "", open(src, encoding="utf-8").read()); vals[k] = ""
    js = json.dumps(vals, ensure_ascii=False).replace("</", "<\\/")

    def sub(mm):
        k, mod = mm.group(1), mm.group(2)
        if k == "ID": return inst
        if k == "DUR": return "%.3f" % dur
        if k == "PARAMS": return js
        if k not in vals: raise StageError("%s: placeholder {{%s}} sem parâmetro no manifest" % (pid, k))
        if mod == "svg": return svgs.get(k, "")
        v = vals[k]
        if isinstance(v, float) and v.is_integer(): v = int(v)
        return str(v) if mod == "raw" else html.escape(str(v), quote=True)
    out = re.sub(r"\{\{(\w+)(?:\|(\w+))?\}\}", sub, tpl)
    os.makedirs(os.path.join(proj, "compositions"), exist_ok=True)
    with open(os.path.join(proj, "compositions", inst + ".html"), "w", encoding="utf-8", newline="\n") as f: f.write(out)


def piece_events(pid, params, start, dur):
    ev = []
    for e in manifest(pid).get("sfx", []):
        if not cond(e.get("if"), params): continue
        t = evalt(e["t"], params)
        if t < 0.12 or t > dur - 0.05: continue  # t≈0 é coberto pelo som do corte
        x = dict(t=round(start + t, 3), type=e["type"], label="%s: %s" % (pid, e.get("label", e["type"])))
        for k in ("count", "every", "dur"):  # trem declarado na peça: {"count": "PARAM", "every": 0.45}
            if k in e: x[k] = round(evalt(e[k], params), 3)
        if "count" in x:
            x["count"] = int(x["count"])
            if x["count"] <= 1: x.pop("count", None); x.pop("every", None)
        if e.get("train"):
            n = int(float(_get(params, e["train"]) or 1))
            if n > 1: x.update(type="stroke", count=n, every=0.45)
        ev.append(x)
    return ev


def assemble(spec, proj, base_dir, check_validated=True):
    """spec: {fps,width,height,duration,scenes:[{id,piece,start,end,params}],overlays:[{id,piece,start,duration,params}]}"""
    errs, events, sem = [], [], {}
    items = [dict(s, duration=round(s["end"] - s["start"], 3), track=1) for s in spec["scenes"]] + [dict(o, track=2) for o in spec.get("overlays", [])]
    resolved = []
    for it in items:
        if it["piece"] == "custom":
            html_rel = (it.get("params") or {}).get("html") or os.path.join("scenes", it["id"] + ".html")
            html_path = html_rel if os.path.isabs(html_rel) else os.path.join(base_dir, html_rel)
            if not os.path.isfile(html_path):
                errs.append("%s: cena custom sem HTML em %s (replique a referência; não use família visual fixa)" % (it["id"], html_rel))
            resolved.append((it, {"custom": True, "html": html_path, "semantic": {}, "events": (it.get("params") or {}).get("events") or []}, dict(it.get("params") or {})))
            continue
        m = manifest(it["piece"])
        if check_validated:
            ok, why = is_validated(it["piece"])
            if not ok: errs.append("%s usa a peça %s, que não está validada: %s" % (it["id"], it["piece"], why))
        p, e = resolve_params(m, it.get("params"), it["id"]); errs += e
        d = m.get("duration", {})
        if it["track"] == 1 and not (d.get("min", 0) - 0.01 <= it["duration"] <= d.get("max", 999) + 0.01):
            errs.append("%s: duração %.2f s fora de %s–%s s da peça %s" % (it["id"], it["duration"], d.get("min"), d.get("max"), it["piece"]))
        resolved.append((it, m, p))
    if errs: raise StageWaiting("scenes2d inválido:\n  - " + "\n  - ".join(errs))
    if os.path.isdir(os.path.join(proj, "compositions")): shutil.rmtree(os.path.join(proj, "compositions"))
    os.makedirs(os.path.join(proj, "assets", "vendor"), exist_ok=True); os.makedirs(os.path.join(proj, "assets", "fonts"), exist_ok=True)
    shutil.copy2(GSAP, os.path.join(proj, "assets", "vendor", "gsap.min.js")); shutil.copy2(FONT, os.path.join(proj, "assets", "fonts", "Baloo2.ttf"))
    W, H, fps = spec.get("width", 1080), spec.get("height", 1920), spec.get("fps", 30)
    hosts = []
    for z, (it, m, p) in enumerate(resolved):
        if m.get("custom"):
            os.makedirs(os.path.join(proj, "compositions"), exist_ok=True)
            shutil.copy2(m["html"], os.path.join(proj, "compositions", it["id"] + ".html"))
            for e in m.get("events") or []:
                ev = dict(e); ev.setdefault("t", it["start"]); events.append(ev)
            hosts.append('<div id="h-%s" data-composition-id="%s" data-composition-src="compositions/%s.html" data-start="%.3f" data-duration="%.3f" '
                         'data-track-index="%d" data-track-kind="graphics" data-width="%d" data-height="%d" style="z-index:%d"></div>'
                         % (it["id"], it["id"], it["id"], it["start"], it["duration"], it["track"], W, H, (100 if it["track"] == 2 else 1) + z))
            continue
        render_piece(it["piece"], it["id"], it["duration"], p, proj, base_dir)
        events += piece_events(it["piece"], p, it["start"], it["duration"])
        for k, v in (m.get("semantic") or {}).items():
            if isinstance(v, dict):
                if cond(v.get("if"), p): sem.setdefault(k, dict(t=round(it["start"] + evalt(v["t"], p), 3), text=_get(p, v.get("text")) if v.get("text") else None, scene=it["id"]))
            else: sem.setdefault(k, dict(t=round(it["start"] + evalt(v, p), 3), scene=it["id"]))
        hosts.append('<div id="h-%s" data-composition-id="%s" data-composition-src="compositions/%s.html" data-start="%.3f" data-duration="%.3f" '
                     'data-track-index="%d" data-track-kind="graphics" data-width="%d" data-height="%d" style="z-index:%d"></div>'
                     % (it["id"], it["id"], it["id"], it["start"], it["duration"], it["track"], W, H, (100 if it["track"] == 2 else 1) + z))
    page = ('<!doctype html>\n<html lang="pt-BR" data-resolution="portrait"><head><meta charset="UTF-8"/>'
            '<meta name="viewport" content="width=%d, height=%d"/>\n<script src="assets/vendor/gsap.min.js"></script>\n'
            '<style>*{margin:0;padding:0;box-sizing:border-box}html,body{width:%dpx;height:%dpx;overflow:hidden;background:#000}'
            '#root{position:relative;width:%dpx;height:%dpx}</style>\n</head><body>\n'
            '<div id="root" data-composition-id="main" data-start="0" data-duration="%.3f" data-width="%d" data-height="%d" data-fps="%d">\n%s\n</div>\n'
            '<script>window.__timelines=window.__timelines||{};const tl=gsap.timeline({paused:true});window.__timelines["main"]=tl;</script>\n</body></html>\n'
            % (W, H, W, H, W, H, spec["duration"], W, H, fps, "\n".join(hosts)))
    with open(os.path.join(proj, "index.html"), "w", encoding="utf-8", newline="\n") as f: f.write(page)
    write_json(os.path.join(proj, "hyperframes.json"), {"name": os.path.basename(os.path.dirname(proj)) or "tsf-2d"})
    write_json(os.path.join(proj, "meta.json"), {"id": "tsf-2d", "name": "tsf-2d"})
    return dict(events=sorted(events, key=lambda e: e["t"]), semantic=sem, pieces=sorted({it["piece"] for it, _, _ in resolved}))


def hf_cmd():
    cli = os.environ.get("TSF_HF_CLI") or C.get("tools.hyperframes") or ""
    if cli and os.path.isfile(cli): return [C.detect_tool("node") or "node", cli]
    return ["npx", "--yes", "hyperframes@" + HF_VERSION]


def render(proj, out, fps=30, quality="delivery"):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t0 = time.time()
    p = subprocess.run(hf_cmd() + ["render", "--fps", str(fps), "--quality", quality, "-o", os.path.abspath(out)], cwd=proj,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=C.tool_env())
    if p.returncode != 0 or not os.path.isfile(out):
        raise StageError("render HyperFrames falhou (%s):\n%s" % (p.returncode, (p.stdout + p.stderr)[-3000:]))
    return round(time.time() - t0, 1)


# ------------------------------------------------------------------ legendas
def _plain(t):
    import unicodedata
    t = unicodedata.normalize("NFD", str(t).lower()); t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", t)


def caption_groups(words, start, skip=(), fixes=None, max_words=2, max_chars=14, highlights=None):
    """Legendas de 1–2 palavras. Quebra em pontuação (. ! ? … : , ;) para não juntar o fim de uma frase com o começo da outra.
    highlights: palavras-chave (script.json › captionHighlights) que deixam o grupo em amarelo (HL)."""
    groups, cur = [], []
    hl = {_plain(h) for h in (highlights or [])}
    def flush():
        if cur:
            txt = " ".join(w["text"] for w in cur)
            txt = re.sub(r"[.,:;!?…]+$", "", txt).strip().upper()
            g = dict(t0=round(cur[0]["start"], 3), t1=round(cur[-1]["end"], 3), text=txt)
            if hl and any(_plain(w["text"]) in hl for w in cur): g["hl"] = True
            groups.append(g)
        cur.clear()
    for w in words:
        if w["start"] < start or any(a <= w["start"] < b for a, b in skip): flush(); continue
        t = (fixes or {}).get(w["text"], w["text"])
        if t == "": continue  # captionFixes {"grip": ""} junta "hand grip" na palavra anterior
        if cur and (len(cur) >= max_words or len(" ".join(x["text"] for x in cur) + " " + t) > max_chars or w["start"] - cur[-1]["end"] > 0.35): flush()
        cur.append(dict(w, text=t))
        if re.search(r"[.!?…:,;]$", t): flush()
    flush()
    for a, b in zip(groups, groups[1:]): a["t1"] = round(max(a["t1"], min(b["t0"], a["t1"] + 0.3)), 3)
    if groups and groups[-1]["t1"] - groups[-1]["t0"] < 0.5: groups[-1]["t1"] = groups[-1]["t0"] + 0.5
    return groups


# ------------------------------------------------------------------ estágios do factory (só com --format 2d)
def _draft(P, tl, s):
    scenes = []
    for sh in tl["shots"]:
        scenes.append(dict(id=sh["id"], piece="custom", desc=sh.get("desc"),
                           params={"html": "scenes/%s.html" % sh["id"], "events": []}))
    return {"status": "draft", "format": "2d", "_instrucoes": "Modo 2D. Replique a referência cena a cena (contracts/reference-blueprint.json). "
            "Use piece=custom com HTML próprio em scenes/<shot>.html, ou uma peça validada só se ela coincidir com o original. "
            "Não monte o vídeo com a família fixa 2d-v2-infografico. Produto só em foto original real. Nunca imagem gerada por IA. "
            "Troque status para 'ready' e rode factory scenes2d <slug>.",
            "transitions": [], "captions": {"start": None, "skip": []}, "scenes": scenes}


def scenes2d(P, dry=False):
    from tsf import produce
    s = read_json(P.contract("script.json")); words = read_json(P.p("audio", "tx", "transcript.json"))
    if not s or not words: raise StageError("precisa de script.json e da voz (factory voice %s)" % P.slug)
    tl = produce.build_timeline(P, s, words); ov = produce.build_overlay(P, s, words, tl)
    c = read_json(P.contract("scenes2d.json"))
    if not c:
        write_json(P.contract("scenes2d.json"), _draft(P, tl, s))
        raise StageWaiting("preencha contracts/scenes2d.json (peça + parâmetros por shot) e rode factory scenes2d %s" % P.slug)
    if c.get("status") != "ready": raise StageWaiting("contracts/scenes2d.json ainda em draft")
    by = {x["id"]: x for x in c["scenes"]}
    missing = [sh["id"] for sh in tl["shots"] if sh["id"] not in by]
    if missing: raise StageWaiting("scenes2d.json sem os shots: %s" % ", ".join(missing))
    off = tl["voOffset"]; ws = [dict(w, start=w["start"] + off, end=w["end"] + off) for w in words]
    scenes = []
    for sh in tl["shots"]:
        x = by[sh["id"]]; prm = dict(x.get("params") or {})
        spec = {} if x["piece"] == "custom" else manifest(x["piece"]).get("params", {})
        if "TALK" in spec and "TALK" not in prm:
            prm["TALK"] = [[round(max(0, w["start"] - sh["start"]), 3), round(min(sh["end"], w["end"]) - sh["start"], 3)] for w in ws if w["end"] > sh["start"] and w["start"] < sh["end"]]
        scenes.append(dict(id=sh["id"], piece=x["piece"], start=sh["start"], end=sh["end"], params=prm))
    cap = c.get("captions") or {}
    cstart = cap.get("start") if cap.get("start") is not None else (tl["cuts"][0] if tl["cuts"] else 2.75)
    overlays = [dict(id="captions", piece="captions", start=0, duration=tl["duration"],
                     params=dict(cap.get("params") or {}, GROUPS=caption_groups(ws, cstart, cap.get("skip") or [], s.get("captionFixes"), highlights=s.get("captionHighlights"))))]
    for k, t in enumerate(c.get("transitions") or []):
        overlays.append(dict(id="tr%02d" % k, piece="transition-swipe", start=round(t - 0.25, 3), duration=0.5, params=c.get("transitionParams") or {}))
    spec = dict(fps=tl["fps"], width=1080, height=1920, duration=tl["duration"], scenes=scenes, overlays=overlays)
    res = assemble(spec, P.p("hf"), P.root)
    for sh in tl["shots"]: sh["piece"] = by[sh["id"]]["piece"]
    sem = res["semantic"]
    if "productReveal" in sem:
        ov["productRevealT"] = sem["productReveal"]["t"]; ov["productRevealPct"] = round(sem["productReveal"]["t"] / tl["duration"], 3)
    elif c.get("productRevealT") is not None:
        ov["productRevealT"] = float(c["productRevealT"]); ov["productRevealPct"] = round(ov["productRevealT"] / tl["duration"], 3)
    pills = []
    if "proof" in sem: pills.append([sem["proof"]["t"], round(sem["proof"]["t"] + 1.5, 2), sem["proof"]["text"], "yellow", None, "S1"])
    if "cta" in sem: pills.append([sem["cta"]["t"], tl["duration"], s["cartCta"], "red", None, "S1"])
    if "arrow" in sem: ov["arrowT0"] = sem["arrow"]["t"]
    ov.update(pills=pills, icons=[], captionStart=cstart, socialProofText=sem.get("proof", {}).get("text") or s.get("socialProofText"),
              format="2d", pieces=res["pieces"], titleT=sem.get("title", {}).get("t"))
    from tsf.edit_format import edit_format_of, reveal_error, reveal_ok
    fmt = edit_format_of(s, c)
    if not reveal_ok(ov.get("productRevealPct"), fmt):
        raise StageWaiting(reveal_error(ov.get("productRevealPct"), fmt))
    write_json(P.p("timeline.json"), tl); write_json(P.p("overlay.json"), ov); write_json(P.p("scene-spec-2d.json"), spec)
    os.makedirs(P.p("events"), exist_ok=True); write_json(P.p("events", "pieces2d.json"), res["events"])
    from tools.tiktok_insights.timeline import write_scene_plan
    write_scene_plan(P.root, tl, ov)
    st = P.state(); st["format"] = "2d"; write_json(P.state_path, st)
    log("2D: %d cenas, %d peças (%s), %d eventos de SFX das peças, produto em %.0f%%" % (len(scenes), len(res["pieces"]), ", ".join(res["pieces"]),
        len(res["events"]), ov["productRevealPct"] * 100), kind="ok")
    return res


def render2d(P, dry=False):
    proj = P.p("hf")
    if not os.path.isfile(os.path.join(proj, "index.html")): raise StageError("projeto 2D ausente: rode factory scenes2d %s" % P.slug)
    emap = P.contract("element-map.json")
    if not os.path.isfile(emap):
        raise StageError("contracts/element-map.json obrigatório antes do render 2D (use templates/contracts/element-map.schema.json)")
    vcmd = [C.detect_tool("python3") or "python3", os.path.join(C.REPO, "tools", "validate-element-map.py"), emap, "--project", proj]
    vproc = subprocess.run(vcmd, capture_output=True, text=True, encoding="utf-8")
    if vproc.returncode != 0:
        raise StageError("element-map.json reprovado antes do render 2D:\n" + (vproc.stdout + vproc.stderr).strip())
    out = P.p("build-tmp", "video_noaudio.mp4")
    if dry: log("dry-run: " + " ".join(hf_cmd() + ["render", "--fps", "30", "-o", out]), kind="run"); return
    secs = render(proj, out)
    write_json(P.p("build-tmp", "render2d.json"), dict(seconds=secs, engine="hyperframes@" + HF_VERSION, at=time.strftime("%Y-%m-%dT%H:%M:%S")))
    log("render 2D local em %.1f s -> %s" % (secs, os.path.relpath(out, C.REPO)), kind="ok")


def cover2d(P, t=None):
    ov = read_json(P.p("overlay.json"), {}) or {}
    t = float(t if t is not None else (ov.get("cover") or {}).get("t") or 1.5)
    # Capa dedicada: parte do vídeo SEM legendas queimadas. docs/CAPA_PADRAO.md
    src = P.p("build-tmp", "video_noaudio.mp4") if os.path.isfile(P.p("build-tmp", "video_noaudio.mp4")) else P.p("video.mp4")
    for q in (3, 5, 8, 12):
        subprocess.run([C.detect_tool("ffmpeg") or "ffmpeg", "-loglevel", "error", "-y", "-ss", "%.3f" % t, "-i", src, "-frames:v", "1", "-q:v", str(q), P.p("cover.jpg")], check=True)
        if os.path.getsize(P.p("cover.jpg")) <= 300 * 1024: break
    cover_meta = ov.get("cover") or {}
    lines = cover_meta.get("titleLines") or []
    if lines:
        try:
            from PIL import Image, ImageDraw, ImageFont
            im = Image.open(P.p("cover.jpg")).convert("RGB")
            draw = ImageDraw.Draw(im)
            font_path = os.path.join(C.REPO, "assets", "fonts", "Baloo2-VariableFont_wght.ttf")
            try:
                font = ImageFont.truetype(font_path, 72)
            except OSError:
                font = ImageFont.load_default()
            y = 220
            for line in lines[:2]:
                text = str(line).strip()
                if not text:
                    continue
                bbox = draw.textbbox((0, 0), text, font=font)
                tw = bbox[2] - bbox[0]
                x = max(80, (1080 - tw) // 2)
                for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2)):
                    draw.text((x + dx, y + dy), text, font=font, fill=(12, 18, 40))
                draw.text((x, y), text, font=font, fill=(255, 255, 255))
                y += 90
            for q in (86, 80, 72, 64):
                im.save(P.p("cover.jpg"), quality=q, optimize=True, progressive=True)
                if os.path.getsize(P.p("cover.jpg")) <= 300 * 1024:
                    break
        except Exception:
            pass
