"""Estágios compose, sfx, mix, qa e deliver (automáticos)."""
import glob, json, os, re, shutil, sys
from collections import Counter

from tsf import config as C
from tsf.audio_link import audio_fields_from
from tsf.edit_format import edit_format_of
from tsf.reference import extract_tiktok_reference
from tsf.util import Project, StageError, StageWaiting, ffmpeg, log, node, read_json, run, write_json

TOOLS = os.path.join(C.REPO, "tools")


def _py(): return C.python_audio()


# ------------------------------------------------------------------ compose
def compose(P, dry=False):
    for need in ("timeline.json", "overlay.json"):
        if not os.path.isfile(P.p(need)): raise StageError("%s ausente: rode 'factory blender %s'" % (need, P.slug))
    tl = read_json(P.p("timeline.json"))
    missing = [s["id"] for s in tl["shots"] if not glob.glob(P.p("frames", s["id"], "f_*.png"))]
    if missing and not dry: raise StageError("sem frames para: %s (rode 'factory render %s')" % (", ".join(missing), P.slug))
    run([_py(), os.path.join(C.REPO, "lib", "compose", "compose.py"), P.root, "video"], dry=dry or bool(missing))


def _new_aura_project(P):
    """Projeto Aura Drop novo; entregas anteriores mantêm o comportamento antigo."""
    from tsf import aura_rules
    old = read_json(P.p("deliverable.json"), {}) or {}
    s = read_json(P.contract("script.json"), {}) or {}
    r = read_json(P.contract("research.json"), {}) or {}
    fmt = edit_format_of(s, r, old)
    return fmt == "drop-aura" and P.slug not in aura_rules.LEGACY_AURA_SLUGS


# ------------------------------------------------------------------ sfx (SFX v3: todo evento visual com efeito)
def make_sfx_timeline(P):
    """Generalização de examples/*/scripts/make_sfx_timeline.py. Ajustes finos por vídeo: contracts/sfx_adjust.json."""
    tl, ov = read_json(P.p("timeline.json")), read_json(P.p("overlay.json"))
    off, dur = tl["voOffset"], tl["duration"]
    A = P.p("audio")
    run([ffmpeg(), "-loglevel", "error", "-y", "-i", os.path.join(A, "vo.wav"), "-af",
         "adelay=%d|%d,apad=whole_dur=%.2f" % (off * 1000, off * 1000, dur), "-ar", "48000", os.path.join(A, "vo_offset.wav")])
    words = [dict(text=w["text"], start=round(w["start"] + off, 3), end=round(w["end"] + off, 3)) for w in read_json(P.p("audio", "tx", "transcript.json"))]
    kinds = {s["id"]: s.get("kind") for s in tl["shots"]}
    sat = next((s["start"] for s in tl["shots"] if s.get("kind") == "satisfying"), None)
    ev = [dict(type="hook", t=0.05, levelDb=-3, source="ding no gancho")]
    if sat: ev.append(dict(type="reveal", t=round(sat, 2), levelDb=-4, source="momento satisfatório"))
    ev.append(dict(type="reveal", t=round(ov["productRevealT"] + 0.03, 2), levelDb=-4, source="produto real entra"))
    proof = next((p for p in ov["pills"] if ov.get("socialProofText") and p[2] == ov["socialProofText"]), None)
    if proof: ev.append(dict(type="proof", t=proof[0], source=proof[2]))
    if any(re.sub(r"\W", "", w["text"].lower()) == "preço" for w in words): ev.append(dict(type="price", word="preço", source="preço"))
    cta = next((p for p in ov["pills"] if p[2] == ov["cartCta"]), None)
    ev.append(dict(type="cta", t=cta[0] if cta else ov["arrowT0"], source=ov["cartCta"] + " + seta"))
    vis = [dict(type="transition", t=c, label="corte de cena") for c in tl["cuts"]]
    vis += [dict(type="transition", t=c, label="corte interno") for c in tl.get("innerCuts", [])]
    for f in sorted(glob.glob(P.p("blender", "events", "*.json")) + glob.glob(P.p("events", "*.json"))):  # events/ = peças 2D (modo opcional)
        for e in read_json(f, []):
            e = dict(e); e["label"] = "%s: %s" % (e.pop("shot", "?"), e.get("label"))
            if e["type"] == "cut": e["type"] = "transition"
            if e["type"] == "transition" and any(abs(e["t"] - v["t"]) < 0.05 and v["type"] == "transition" for v in vis): continue
            vis.append(e)
    vis.append(dict(type="text_pop", t=ov.get("titleT") or 0.10, label="título"))
    skip = {ov["cartCta"], ov.get("socialProofText")}
    for (t0, t1, txt, st, em, pos) in ov["pills"]:
        if txt not in skip: vis.append(dict(type="appear", t=t0, label="pílula: " + txt))
    for (t0, t1, e, kw, pos) in ov["icons"]: vis.append(dict(type="appear", t=t0, label="ícone " + e))
    vis.append(dict(type="slide_in", t=ov["arrowT0"], label="seta pro canto inferior esquerdo"))
    strokes = [v for v in vis if v["type"] == "stroke"]; vis = [v for v in vis if v["type"] != "stroke"]
    by = {}
    for v in strokes: by.setdefault(v["label"].split(":")[0], []).append(v["t"])
    for sh, ts in by.items():
        ts = sorted(ts); every = round((ts[-1] - ts[0]) / max(1, len(ts) - 1), 3) if len(ts) > 1 else 0.3
        vis.append(dict(type="stroke", t=ts[0], count=len(ts), every=max(0.07, every), label="%s: golpes repetidos (%d)" % (sh, len(ts))))
    vis.sort(key=lambda v: v["t"]); merged = []
    for v in vis:
        m = next((u for u in merged if u["type"] == v["type"] and abs(u["t"] - v["t"]) < 0.12), None)
        if m: m["label"] += " + " + v["label"]
        else: merged.append(v)
    vis = merged
    tr = [v["t"] for v in vis if v["type"] == "transition"]
    near_cut = lambda v: any(abs(v["t"] - c) < 0.12 for c in tr)
    vis = [v for v in vis if not (v["type"] in ("zoom_in", "zoom_out", "camera_move") and near_cut(v))]
    vis = [v for v in vis if not (v["type"] == "appear" and v["label"].startswith("pílula") and any(0 <= v["t"] - c < 0.12 for c in tr))]
    def same_moment(v, types):
        return any(u is not v and u["type"] in types and abs(u["t"] - v["t"]) < 0.12 and u["label"].split(":")[0] == v["label"].split(":")[0] for u in vis)
    vis = [v for v in vis if not (v["type"] == "loop" and same_moment(v, ("particles", "shrink"))) and not (v["type"] == "rotate" and same_moment(v, ("grow",)))]
    vis = [v for v in vis if not (v["type"] in ("slide_in", "rotate", "grow", "appear", "particles", "impact") and near_cut(v) and v["label"].split(":")[0] != "pílula")]
    caps = [w for w in words if w["start"] >= ov.get("captionStart", 2.75)]
    for w in caps:
        if all(abs(w["start"] - v["t"]) > 1.0 for v in vis): vis.append(dict(type="text_pop", t=w["start"], label="legenda: " + w["text"]))
    SEMANTIC = {"hook", "cta", "reveal", "price", "proof"}
    adj = read_json(P.contract("sfx_adjust.json"), []) or []
    for a in adj:  # [{"t":6.17,"type":"transition","levelDb":-1,"shift":0,"file":null,"add":false,"label":"..."}]
        if a.get("afterMotion"): continue  # aplicado em sfx-place, depois do motion-scan
        pool = ev if a.get("type") in SEMANTIC else vis
        m = [v for v in pool if v["type"] == a["type"] and v.get("t") is not None and abs(v["t"] - a["t"]) < 0.15]
        m.sort(key=lambda v: abs(v["t"] - a["t"]))
        if a.get("drop"):
            for x in m[:1]: pool.remove(x)
            continue
        if m and not a.get("add"):
            m = m[:1]
            if "levelDb" in a: m[0]["levelDb"] = a["levelDb"]
            m[0]["t"] = round(m[0]["t"] + a.get("shift", 0), 3)
            if a.get("file"): m[0]["file"] = a["file"]
        else:
            pool.append({k: v for k, v in dict(type=a["type"], t=a["t"] + a.get("shift", 0), label=a.get("label", "ajuste audio-qa"),
                                                levelDb=a.get("levelDb"), file=a.get("file")).items() if v is not None})
    vis.sort(key=lambda v: v["t"])
    music = os.path.join(C.REPO, "assets", "music", "lofi-bed-v1.mp3")
    out = dict(fps=tl["fps"], duration=dur, sfxProfile="padrao-v3", voice=os.path.join(A, "vo_offset.wav"), words=words, cuts=tl["cuts"],
               events=sorted(ev, key=lambda e: e.get("t", dur - 6)), visualEvents=vis)
    if os.path.isfile(music):
        out["music"] = music
    write_json(os.path.join(A, "sfx_timeline.json"), out)
    log("SFX: %d eventos semânticos, %d eventos visuais %s" % (len(ev), len(vis), dict(Counter(v["type"] for v in vis))), kind="ok")
    return out


def sfx(P, dry=False):
    if _new_aura_project(P):
        raise StageError("Aura Drop é somente música: não use factory sfx; renderize com tools/aura-drop-edit.py")
    if dry:
        if os.path.isfile(P.p("audio", "vo.wav")): make_sfx_timeline(P)
        log("dry-run: rodaria motion-scan no vídeo sem áudio e sfx-place --motion-events (mix -14 LUFS)", kind="warn"); return
    make_sfx_timeline(P)
    v = P.p("build-tmp", "video_noaudio.mp4")
    if not os.path.isfile(v): raise StageError("vídeo sem áudio ausente: rode 'factory compose %s'" % P.slug)
    run([_py(), os.path.join(TOOLS, "motion-scan.py"), v, "--out", P.p("audio", "motion-events.json")])
    run([_py(), os.path.join(TOOLS, "sfx-place.py"), P.p("audio", "sfx_timeline.json"), "--out", P.p("audio", "out"),
         "--motion-events", P.p("audio", "motion-events.json"), "--video", v])
    shutil.copy2(P.p("timeline.json"), P.p("audio", "out", "timeline.json")) if not os.path.isfile(P.p("audio", "out", "timeline.json")) else None


# ------------------------------------------------------------------ mix: mux + web + capa
def mix(P, dry=False):
    if _new_aura_project(P):
        raise StageError("Aura Drop é somente música: o áudio já é montado por tools/aura-drop-edit.py render; não misture outras camadas")
    v, m = P.p("build-tmp", "video_noaudio.mp4"), P.p("audio", "out", "mix.wav")
    if not dry:
        for f in (v, m):
            if not os.path.isfile(f): raise StageError("ausente: %s" % os.path.relpath(f, C.REPO))
    run([ffmpeg(), "-loglevel", "error", "-y", "-i", v, "-i", m, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-shortest", "-movflags", "+faststart", P.p("video.mp4")], dry=dry)
    video_dur = float((read_json(P.p("timeline.json"), {}) or {}).get("duration") or 0)
    rate = min(950, int(61000 / video_dur) - 112) if video_dur > 60 else 950
    web_rate, web_buf = f"{rate}k", f"{rate * 2}k"
    run([ffmpeg(), "-loglevel", "error", "-y", "-i", P.p("video.mp4"), "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-maxrate", web_rate,
         "-bufsize", web_buf, "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "112k", "-movflags", "+faststart", P.p("video-web.mp4")], dry=dry)
    if (read_json(P.p("overlay.json"), {}) or {}).get("format") == "2d":
        if not dry:
            from tsf.twod import cover2d
            cover2d(P)
    else:
        run([_py(), os.path.join(C.REPO, "lib", "compose", "compose.py"), P.root, "cover"], dry=dry)
    if not dry:
        os.makedirs(P.p("qa"), exist_ok=True)
        run([ffmpeg(), "-loglevel", "error", "-y", "-i", P.p("video.mp4"), "-vf", "fps=1/2,scale=180:-1,tile=6x5", "-frames:v", "1", P.p("qa", "our_sheet.png")])


# ------------------------------------------------------------------ qa: deliverable + audio-qa + validador
def build_deliverable(P, qa_passed=None, dry=False):
    s, r = read_json(P.contract("script.json"), {}), read_json(P.contract("research.json"), {})
    ov, vo = read_json(P.p("overlay.json"), {}), read_json(P.p("audio", "voice.json"), {})
    old = read_json(P.p("deliverable.json"), {}) or {}
    checks = {k: bool(v.get("ok")) for k, v in (s.get("checks") or {}).items()}
    checks.update(sfxTimelinePlaced=os.path.isfile(P.p("audio", "out", "plan.json")) and not (read_json(P.p("audio", "out", "plan.json"), {}) or {}).get("errors"),
                  audioQaPassed=bool(qa_passed if qa_passed is not None else old.get("audioQaPassed")), fps30AllScenes=True, singleEngine=True)
    d = dict(
        slug=P.slug, createdAt=(old.get("createdAt") or __import__("datetime").date.today().isoformat()), format="2d-hyperframes" if ov.get("format") == "2d" else "3d-explainer",
        productName=s.get("productName") or r.get("productName"),
        caption=s.get("caption"), cartCta=s.get("cartCta"), spokenCta=s.get("spokenCta"),
        commentQuestion=s.get("commentQuestion"), socialProofText=s.get("socialProofText"), socialProofUnavailable=bool(s.get("socialProofUnavailable")),
        productRevealPct=ov.get("productRevealPct"), files=dict(video="video.mp4", videoWeb="video-web.mp4", cover="cover.jpg"),
        voice=dict(name=vo.get("name", "Will"), voiceId=vo.get("voiceId"), model=vo.get("model"), v4Unavailable=vo.get("v4Unavailable", False),
                   settings="audio tags V4, pontuação para ritmo, números por extenso; atempo %s, loudnorm %s" % (vo.get("atempo"), vo.get("loudnorm"))),
        prerenderChecks=checks, prerenderNotes={k: v.get("note") for k, v in (s.get("checks") or {}).items()},
        sfxProfile="padrao-v3", sfxPlan="audio/out/plan.json", script=re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", " ", s.get("voiceText") or "")).strip(),
        research=dict(whyProduct=r.get("whyProduct"), priceRange=r.get("priceRange"), soldCount=r.get("soldCount"), sources="contracts/research.json"),
        reference=read_json(P.p("analysis", "analysis.json"), {}).get("link"),
        referenceReplication=s.get("referenceReplication"),
        narrationPlan=s.get("narrationPlan"),
        referenceBlueprint=read_json(P.contract("reference-blueprint.json"), {}) or None,
        referenceUrl=extract_tiktok_reference(
            r.get("referenceUrl"),
            old.get("referenceUrl"),
            old.get("reference"),
            read_json(P.p("analysis", "analysis.json"), {}).get("link"),
            read_json(P.p("analysis", "metadata.json"), {}),
        ),
        editFormat=edit_format_of(s, r, old),
        audio=dict(voice="ElevenLabs %s %s, %s" % (vo.get("name"), vo.get("voiceId"), vo.get("model")), finalLufs=C.get("video.final_lufs") or -14),
        render=(dict(backend="hyperframes-local", resolution="1080x1920", fps=30, pieces=ov.get("pieces")) if ov.get("format") == "2d"
                else dict(backend=C.get("render.backend"), samples=C.get("render.samples"), resolution=C.get("render.resolution"))),
        sfxTimelinePlaced=checks["sfxTimelinePlaced"], audioQaPassed=checks["audioQaPassed"], audioQaReport="qa/audio/report.json",
        coverNotes=((s.get("cover") or {}).get("notes") or old.get("coverNotes") or ""),
    )
    if s.get("followReferenceTiming"):
        d["followReferenceTiming"] = s["followReferenceTiming"]
    if vo.get("cast"):
        d["voice"]["cast"] = vo["cast"]
        d["audio"]["cast"] = vo["cast"]
    hc = s.get("hashtagCounts") if s.get("hashtagCounts") is not None else old.get("hashtagCounts")
    if hc is not None:
        d["hashtagCounts"] = hc
    audio_url, audio_label = audio_fields_from(s, r, old, d)
    if audio_url:
        d["audioUrl"] = audio_url
        if audio_label:
            d["audioLabel"] = audio_label
    # searchTerm só entra se já existia (retrocompatibilidade de card antigo). Entrega nova não exige.
    legacy_term = s.get("searchTerm") or r.get("searchTerm") or old.get("searchTerm")
    if legacy_term:
        d["searchTerm"] = legacy_term
        if r.get("searchTermEvidence") or old.get("searchTermEvidence"):
            d["searchTermEvidence"] = r.get("searchTermEvidence") or old.get("searchTermEvidence")
    from tools.tiktok_insights.gate import section_markdown
    d["retentionReport"] = section_markdown().strip()
    os.makedirs(P.p("qa"), exist_ok=True)
    with open(P.p("qa", "retencao.md"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(d["retentionReport"] + "\n")
    if dry: d["dryRun"] = True
    write_json(P.p("deliverable.json"), d)
    return d


def qa_manual_clay(P, old, dry=False):
    """QA de montagem própria com bonequinhos: preserva os metadados escritos à mão."""
    if dry:
        log("dry-run: rodaria QA preservando o deliverable.json existente", kind="warn")
        return
    plan_rel = old.get("sfxPlan") or "audio/out/plan.json"
    voice = P.p("audio", "vo_offset.wav")
    if not os.path.isfile(voice):
        voice = P.p("audio", "out", "stems", "voice.wav")
    script = " ".join(x.get("text", "") for x in (old.get("narrationPlan") or {}).get("lines", [])).strip()
    args = [_py(), os.path.join(TOOLS, "audio-qa.py"), "critique", P.p("video.mp4"),
            "--plan", P.p(*plan_rel.split("/")), "--voice", voice, "--video", P.p("video.mp4"),
            "--fps", str(C.get("video.fps") or 30), "--out", P.p("qa", "audio")]
    if script:
        args += ["--script", script]
    music = P.p("audio", "out", "stems", "music.wav")
    if os.path.isfile(music):
        args += ["--music", music]
    run(args, check=False)
    rep = read_json(P.p("qa", "audio", "report.json"), {}) or {}
    old["audioQaPassed"] = rep.get("passed") is True
    old["audioQaReport"] = "qa/audio/report.json"
    old["sfxPlan"] = plan_rel
    if isinstance(old.get("prerenderChecks"), dict):
        old["prerenderChecks"]["audioQaPassed"] = old["audioQaPassed"]
    write_json(P.p("deliverable.json"), old)
    if rep.get("passed") is not True:
        raise StageError("audio-qa reprovou: veja work/%s/qa/audio/report.md" % P.slug)
    p = run([node(), os.path.join(TOOLS, "validate-deliverable.mjs"), P.root], check=False, capture=True)
    print(p.stdout[-4000:])
    if p.returncode != 0:
        raise StageError("validate-deliverable reprovou (veja acima)")
    vis = run([sys.executable, os.path.join(TOOLS, "visual-reference-qa.py"), P.root], check=False, capture=True)
    print((vis.stdout or "")[-2000:])
    if vis.returncode != 0:
        raise StageError("visual-reference-qa reprovou (veja acima)")
    log("QA PASSOU", kind="ok")


def qa(P, dry=False):
    if _new_aura_project(P):
        old = read_json(P.p("deliverable.json"), {}) or {}
        if old.get("editFormat") != "drop-aura" or not old.get("beatMap"):
            raise StageError("Aura Drop: gere o vídeo e os metadados com tools/aura-drop-edit.py render")
        if dry:
            log("dry-run: rodaria audio-qa music-only e validate-deliverable em %s" % P.slug, kind="warn")
            return
        run([_py(), os.path.join(TOOLS, "audio-qa.py"), "critique", P.p("video.mp4"),
             "--deliverable", P.p("deliverable.json"), "--out", P.p("qa", "audio")], check=False)
        rep = read_json(P.p("qa", "audio", "report.json"), {}) or {}
        old["audioQaPassed"] = rep.get("passed") is True
        old["audioQaReport"] = "qa/audio/report.json"
        if isinstance(old.get("prerenderChecks"), dict) and "audioQaPassed" in old["prerenderChecks"]:
            old["prerenderChecks"]["audioQaPassed"] = old["audioQaPassed"]
        write_json(P.p("deliverable.json"), old)
        if not old["audioQaPassed"]:
            raise StageError("audio-qa reprovou o Aura Drop: veja %s" % os.path.relpath(P.p("qa", "audio", "report.md"), C.REPO))
        p = run([node(), os.path.join(TOOLS, "validate-deliverable.mjs"), P.root], check=False, capture=True)
        print(p.stdout[-4000:])
        if p.returncode != 0:
            raise StageError("validate-deliverable reprovou (veja acima)")
        vis = run([sys.executable, os.path.join(TOOLS, "visual-reference-qa.py"), P.root], check=False, capture=True)
        print(vis.stdout[-4000:])
        if vis.returncode != 0:
            raise StageError("visual-reference-qa reprovou (veja acima)")
        log("QA PASSOU", kind="ok")
        return
    old_manual = read_json(P.p("deliverable.json"), {}) or {}
    if (old_manual.get("castFormat") in ("clay_bonequinhos", "mixed_bonequinhos")
            and old_manual.get("narrationPlan")
            and not os.path.isfile(P.p("audio", "vo_offset.wav"))
            and os.path.isfile(P.p("audio", "out", "stems", "voice.wav"))):
        return qa_manual_clay(P, old_manual, dry=dry)
    build_deliverable(P, dry=dry)
    if dry:
        log("dry-run: rodaria audio-qa critique e validate-deliverable em %s" % os.path.relpath(P.root, C.REPO), kind="warn"); return
    args = [_py(), os.path.join(TOOLS, "audio-qa.py"), "critique", P.p("video.mp4"), "--plan", P.p("audio", "out", "plan.json"),
            "--deliverable", P.p("deliverable.json"), "--voice", P.p("audio", "vo_offset.wav"), "--video", P.p("build-tmp", "video_noaudio.mp4"),
            "--fps", str(C.get("video.fps") or 30), "--out", P.p("qa", "audio")]
    if os.path.isfile(P.p("audio", "motion-events.json")): args += ["--motion-events", P.p("audio", "motion-events.json")]
    music_stem = P.p("audio", "out", "stems", "music.wav")
    if os.path.isfile(music_stem): args += ["--music", music_stem]
    run(args, check=False)
    rep = read_json(P.p("qa", "audio", "report.json"), {}) or {}
    build_deliverable(P, qa_passed=rep.get("passed") is True)
    if rep.get("passed") is not True:
        raise StageError("audio-qa reprovou: veja %s (ajuste em contracts/sfx_adjust.json e rode 'factory sfx/mix/qa')" % os.path.relpath(P.p("qa", "audio", "report.md"), C.REPO))
    p = run([node(), os.path.join(TOOLS, "validate-deliverable.mjs"), P.root], check=False, capture=True)
    print(p.stdout[-4000:])
    if p.returncode != 0: raise StageError("validate-deliverable reprovou (veja acima)")
    vis = run([sys.executable, os.path.join(TOOLS, "visual-reference-qa.py"), P.root], check=False, capture=True)
    print((vis.stdout or "")[-2000:])
    if vis.returncode != 0: raise StageError("visual-reference-qa reprovou (veja acima)")
    log("QA PASSOU", kind="ok")


# ------------------------------------------------------------------ deliver: pacote do app (só o que o app mostra)
# Desde 26/12/2026 o Arthur posta com: vídeo, capa, legenda e o link do vídeo de referência.
# productName/cartCta ficam no card por retrocompatibilidade do app atual e do QA interno.
APP_FIELDS = ("caption", "referenceUrl", "audioUrl", "audioLabel")


def deliver(P, dry=False, to=None):
    d = read_json(P.p("deliverable.json"))
    if not d: raise StageError("deliverable.json ausente: rode 'factory qa %s'" % P.slug)
    if not dry and not d.get("audioQaPassed"): raise StageError("QA não passou; não entrego")
    reference_url = extract_tiktok_reference(d.get("referenceUrl"), d.get("reference"))
    if not dry and not reference_url:
        raise StageError("referenceUrl do TikTok ausente: o Arthur abre esse vídeo para achar o produto na cesta amarela")
    card = dict(id=P.slug, video="video-web.mp4", cover="cover.jpg", caption=d["caption"],
                productName=d["productName"], cartCta=d["cartCta"])
    if reference_url:
        card["referenceUrl"] = reference_url
    audio_url, audio_label = audio_fields_from(d)
    if audio_url:
        card["audioUrl"] = audio_url
        if audio_label:
            card["audioLabel"] = audio_label
    if d.get("searchTerm"):
        card["searchTerm"] = d["searchTerm"]
    app = P.p("app"); os.makedirs(app, exist_ok=True)
    write_json(os.path.join(app, "card.json"), card)
    for f in ("video-web.mp4", "cover.jpg", "video.mp4"):
        if os.path.isfile(P.p(f)): shutil.copy2(P.p(f), os.path.join(app, f))
    dest = to or C.get("paths.app_export_dir")
    if dest:
        dest = os.path.join(C.repo_path(dest), P.slug); os.makedirs(dest, exist_ok=True)
        for f in os.listdir(app): shutil.copy2(os.path.join(app, f), os.path.join(dest, f))
        log("card copiado para " + dest, kind="ok")
    if not dry:
        from tools.tiktok_insights.timeline import archive_for_delivery
        copied = archive_for_delivery(P.root, P.slug, C.REPO)
        if copied:
            log("timeline para a retenção em deliveries/%s/: %s" % (P.slug, ", ".join(copied)), kind="ok")
    extra = " e link do áudio do TikTok" if card.get("audioUrl") else ""
    log("entrega: %s (card.json com vídeo, capa, legenda, link do vídeo de referência%s)" % (os.path.relpath(app, C.REPO), extra), kind="ok")
    return card
