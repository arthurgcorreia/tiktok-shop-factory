"""Estágios research, script, voice, blender e render."""
import base64, glob, json, math, os, re, shutil, subprocess, sys, time, unicodedata, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

from tsf import config as C, contracts as K
from tsf.util import Project, StageError, StageWaiting, ffmpeg, log, read_json, run, write_json, has_placeholder

TEMPLATES = os.path.join(C.REPO, "templates")


def _copy_brief(P, name):
    src = os.path.join(TEMPLATES, "contracts", name)
    dst = P.contract(name)
    if os.path.isfile(src) and not os.path.isfile(dst): shutil.copy2(src, dst)
    from tools.tiktok_insights.gate import inject_brief
    inject_brief(dst)
    return dst


def _flat_words(transcript):
    if not transcript:
        return []
    if isinstance(transcript, list):
        return transcript
    words = []
    for seg in transcript.get("segments") or transcript.get("words") or []:
        if isinstance(seg, dict) and "text" in seg and "start" in seg:
            words.append(seg)
        elif isinstance(seg, dict):
            words.extend(seg.get("words") or [])
    return words


# ------------------------------------------------------------------ blueprint (agente)
def blueprint(P, dry=False):
    from tsf import blueprint as B
    path = P.contract("reference-blueprint.json")
    analysis = read_json(P.p("analysis", "analysis.json"), {}) or {}
    cuts = read_json(P.p("analysis", "cuts.json"), []) or []
    words = _flat_words(read_json(P.p("analysis", "transcript.json"), []) or [])
    _copy_brief(P, "BRIEF_blueprint.md")
    if not os.path.isfile(path):
        write_json(path, B.blueprint_template(analysis, cuts, words, original=bool(analysis.get("original"))))
        _copy_brief(P, "BRIEF_blueprint.md")
    data = read_json(path)
    errs = B.validate_blueprint(data)
    if errs:
        raise StageWaiting("preencha %s (brief: contracts/BRIEF_blueprint.md): %s" % (os.path.relpath(path, C.REPO), "; ".join(errs[:8])))
    write_json(P.p("analysis", "reference-blueprint.json"), data)
    return data


# ------------------------------------------------------------------ research (agente)
def research(P, dry=False):
    path = P.contract("research.json")
    meta = read_json(P.p("analysis", "metadata.json"), {})
    _copy_brief(P, "BRIEF_research.md")
    if not os.path.isfile(path):
        write_json(path, K.research_template(meta)); _copy_brief(P, "BRIEF_research.md")
    r = read_json(path)
    from tsf.blueprint import validate_blueprint, RULE_FROM
    bp = read_json(P.contract("reference-blueprint.json"), {}) or {}
    created = str((r or {}).get("createdAt") or bp.get("createdAt") or "")
    if created >= RULE_FROM or (bp and bp.get("status") != "ready" and os.path.isfile(P.contract("reference-blueprint.json"))):
        berrs = validate_blueprint(bp)
        if berrs:
            raise StageWaiting("preencha contracts/reference-blueprint.json antes da pesquisa: %s" % "; ".join(berrs[:6]))
    errs = K.validate_research(r)
    if errs:
        raise StageWaiting("preencha %s (brief: contracts/BRIEF_research.md): %s" % (os.path.relpath(path, C.REPO), "; ".join(errs[:6])))
    for f in ("photos", "cutouts"):
        for x in r.get(f) or []:
            rel = x["file"] if isinstance(x, dict) else x
            if not os.path.isfile(P.p(*rel.split("/"))): log("aviso: arquivo listado em research.%s não existe: %s" % (f, rel), kind="warn")
    write_json(P.p("research", "research.json"), r)
    return r


# ------------------------------------------------------------------ script (agente)
def script(P, dry=False):
    path = P.contract("script.json")
    r = read_json(P.contract("research.json"), {})
    _copy_brief(P, "BRIEF_script.md")
    if not os.path.isfile(path):
        write_json(path, K.script_template(r, read_json(P.p("analysis", "analysis.json"))))
        _copy_brief(P, "BRIEF_script.md")
    s = read_json(path)
    bp = read_json(P.contract("reference-blueprint.json"), {}) or {}
    from tsf.blueprint import replication_errors, RULE_FROM
    errs, warns = K.validate_script(s, r)
    if str(s.get("createdAt") or "") >= RULE_FROM:
        from tsf.blueprint import validate_blueprint
        berrs = validate_blueprint(bp, s.get("createdAt"))
        if berrs:
            raise StageWaiting("preencha contracts/reference-blueprint.json antes do roteiro: %s" % "; ".join(berrs[:6]))
        errs.extend(replication_errors(s, bp))
    for w in warns: log(w, kind="warn")
    if errs:
        raise StageWaiting("preencha %s (brief: contracts/BRIEF_script.md): %s" % (os.path.relpath(path, C.REPO), "; ".join(errs[:8])))
    with open(P.p("audio", "vo_prompt.txt"), "w", encoding="utf-8") as f: f.write(s["voiceText"])
    if s.get("voiceSegments"):
        from tsf import voices as V
        guide_txt = V.format_manual_tts_guide(s, model=C.get("voice.model_id") or "eleven_v4", language=C.get("voice.language_code") or "pt")
        with open(P.p("audio", "vo_manual_guide.md"), "w", encoding="utf-8", newline="\n") as f: f.write(guide_txt + "\n")
    return s


# ------------------------------------------------------------------ voice (ElevenLabs Will V4 + elenco multi-voz)
def _words_from_alignment(al, tempo):
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, t0, t1, depth = [], "", None, None, 0
    for ch, a, b in zip(chars, st, en):
        if ch == "[": depth += 1; continue
        if ch == "]": depth = max(0, depth - 1); continue
        if depth: continue
        if ch.isspace():
            if cur.strip(): words.append(dict(text=cur.strip(), start=t0, end=t1))
            cur, t0 = "", None; continue
        if t0 is None: t0 = a
        cur += ch; t1 = b
    if cur.strip(): words.append(dict(text=cur.strip(), start=t0, end=t1))
    return [dict(text=w["text"], start=round(w["start"] / tempo, 3), end=round(w["end"] / tempo, 3)) for w in words]


def _safe_speaker_slug(name):
    s = unicodedata.normalize("NFD", str(name or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_") or "voz"


def _read_pcm16_mono(path):
    import array, wave
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        if ch != 1 or sw != 2:
            raise StageError("WAV de segmento inesperado (%s: %dch, %d bytes/amostra)" % (path, ch, sw))
        samples = array.array("h")
        samples.frombytes(w.readframes(w.getnframes()))
    return sr, samples


def _write_pcm16_mono(path, sr, samples):
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(samples.tobytes())


def _active_rms(samples, sr, gate_db=-40.0):
    if not samples:
        return 0.0
    win = max(1, int(sr * 0.02))
    thr = 32767.0 * (10.0 ** (gate_db / 20.0))
    thr_sq = thr * thr
    active_sq = 0.0
    active_n = 0
    total = len(samples)
    for i in range(0, total, win):
        chunk = samples[i:i + win]
        if not chunk:
            continue
        ms = sum(x * x for x in chunk) / len(chunk)
        if ms >= thr_sq:
            active_sq += ms * len(chunk)
            active_n += len(chunk)
    return math.sqrt(active_sq / active_n) if active_n else 0.0


def _apply_gain_pcm16(samples, gain):
    import array
    if abs(gain - 1.0) < 1e-4:
        return samples
    out = array.array("h", [max(-32768, min(32767, int(round(x * gain)))) for x in samples])
    return out


def tts_request(text, voice_id, model_id, fmt, lang):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key: raise StageError("ELEVENLABS_API_KEY não definida (.env ou ambiente)")
    url = "https://api.elevenlabs.io/v1/text-to-speech/%s/with-timestamps?output_format=%s" % (voice_id, fmt)
    body = {"text": text, "model_id": model_id}
    if lang: body["language_code"] = lang
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=300).read().decode())
    except urllib.error.HTTPError as e:
        raise StageError("ElevenLabs %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:500]))


def _tts_with_fallback(text, vid, model, fmt, lang):
    try:
        return tts_request(text, vid, model, fmt, lang), model, False
    except StageError as e:
        if C.get("voice.allow_v3_fallback") and "model" in str(e).lower():
            log("V4 indisponível; usando eleven_v3 (registrado como v4Unavailable)", kind="warn")
            return tts_request(text, vid, "eleven_v3", fmt, lang), "eleven_v3", True
        raise


def voice(P, dry=False, guide=False):
    import array
    s = read_json(P.contract("script.json"))
    if not s: raise StageError("script.json ausente: rode 'factory script %s'" % P.slug)
    from tsf.narration import validate_narration
    nerrs = validate_narration(s)
    if nerrs:
        raise StageError("roteiro de narração incompleto (não gero áudio): %s" % "; ".join(nerrs[:8]))
    vid, model = C.get("voice.voice_id"), C.get("voice.model_id")
    lang, fmt = C.get("voice.language_code"), C.get("voice.output_format")
    if vid != "CstacWqMhJQlnfLPxRG4": log("ATENÇÃO: voice_id diferente do Will (padrão permanente)", kind="warn")
    tempo = float(C.get("voice.atempo") or 1.0)
    lufs = C.get("voice.loudnorm_lufs") or -16
    raw, wav, tx = P.p("audio", "vo_raw.mp3"), P.p("audio", "vo.wav"), P.p("audio", "tx", "transcript.json")
    meta = dict(name=C.get("voice.voice_name"), voiceId=vid, model=model, atempo=tempo, loudnorm=lufs)

    if guide:
        from tsf import voices as V
        guide_txt = V.format_manual_tts_guide(s, model=model or "eleven_v4", language=lang or "pt")
        guide_path = P.p("audio", "vo_manual_guide.md")
        os.makedirs(os.path.dirname(guide_path), exist_ok=True)
        with open(guide_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(guide_txt + "\n")
        print(guide_txt)
        log("guia manual salvo em %s" % os.path.relpath(guide_path, C.REPO), kind="ok")
        return {"guide": guide_path}

    raw_segs = s.get("voiceSegments")
    if isinstance(raw_segs, list) and raw_segs:
        from tsf import voices as V
        try:
            allow_alt = str(s.get("createdAt") or "") >= "2026-12-27"
            resolved = [V.resolve_segment_voice(seg, allow_alt_narrator=allow_alt) for seg in raw_segs]
        except ValueError as exc:
            raise StageError("voiceSegments inválido: %s" % exc)
        cast, seen_cast = [], set()
        for seg in resolved:
            if not seg["isNarrator"]:
                ck = (seg["speaker"], seg["voiceId"])
                if ck not in seen_cast:
                    seen_cast.add(ck)
                    cast.append(dict(speaker=seg["speaker"], role=seg["role"], voiceName=seg["voiceName"], voiceId=seg["voiceId"], model=model))
        meta.update(multiVoice=True, cast=cast)
        if dry:
            words, t = [], 0.3
            for seg in resolved:
                for w in K.speech_text(seg["text"]).split():
                    words.append(dict(text=w, start=round(t, 3), end=round(t + 0.28, 3), speaker=seg["speaker"], voiceId=seg["voiceId"]))
                    t += 0.345
                t += 0.12
            log("dry-run: multi-voz com %d segmentos (%d vozes secundárias)" % (len(resolved), len(cast)), kind="warn")
            write_json(tx, words); meta["dryRun"] = True
            write_json(P.p("audio", "voice.json"), meta); return meta

        seg_dir = P.p("audio", "segments")
        os.makedirs(seg_dir, exist_ok=True)
        default_switch_pause = int(C.get("voice.cast_pause_ms") if C.get("voice.cast_pause_ms") is not None else 120)
        seg_data = []
        used_model = model
        any_v4_unavail = False
        for idx, seg in enumerate(resolved, 1):
            safe_spk = _safe_speaker_slug(seg["speaker"])
            res, m_used, unavail = _tts_with_fallback(seg["text"], seg["voiceId"], model, fmt, lang)
            if unavail:
                any_v4_unavail = True
                used_model = m_used
            seg_mp3 = os.path.join(seg_dir, "seg_%02d_%s.mp3" % (idx, safe_spk))
            seg_wav = os.path.join(seg_dir, "seg_%02d_%s.wav" % (idx, safe_spk))
            with open(seg_mp3, "wb") as f:
                f.write(base64.b64decode(res["audio_base64"]))
            run([ffmpeg(), "-v", "error", "-y", "-i", seg_mp3, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", seg_wav])
            sr, samples = _read_pcm16_mono(seg_wav)
            al = res.get("alignment") or res.get("normalized_alignment")
            nxt = resolved[idx] if idx < len(resolved) else None
            if seg.get("pauseAfterMs") is not None:
                pause_ms = int(seg["pauseAfterMs"])
            elif nxt is None:
                pause_ms = 0
            elif nxt["voiceId"] != seg["voiceId"]:
                pause_ms = default_switch_pause
            else:
                pause_ms = 40
            seg_data.append(dict(index=idx, seg=seg, sr=sr, samples=samples, rms=_active_rms(samples, sr),
                                 al=al, pauseMs=pause_ms, mp3=os.path.relpath(seg_mp3, P.root), wav=os.path.relpath(seg_wav, P.root)))

        narr_rms_vals = [x["rms"] for x in seg_data if x["seg"]["isNarrator"] and x["rms"] > 0]
        target_rms = sum(narr_rms_vals) / len(narr_rms_vals) if narr_rms_vals else 0.0
        min_gain, max_gain = 10.0 ** (-8.0 / 20.0), 10.0 ** (8.0 / 20.0)
        peak_ceil = 32767.0 * (10.0 ** (-1.0 / 20.0))

        stitched = array.array("h")
        sr_out = seg_data[0]["sr"]
        all_words = []
        offset_s = 0.0
        seg_meta = []
        for item in seg_data:
            samples = item["samples"]
            if not item["seg"]["isNarrator"] and target_rms > 0 and item["rms"] > 0:
                gain = max(min_gain, min(max_gain, target_rms / item["rms"]))
                peak = max((abs(x) for x in samples), default=0)
                if peak > 0 and peak * gain > peak_ceil:
                    gain = peak_ceil / peak
                samples = _apply_gain_pcm16(samples, gain)
            dur_s = len(samples) / float(sr_out)
            words = _words_from_alignment(item["al"], 1.0)
            for w in words:
                all_words.append(dict(
                    text=w["text"],
                    start=round((offset_s + w["start"]) / tempo, 3),
                    end=round((offset_s + w["end"]) / tempo, 3),
                    speaker=item["seg"]["speaker"],
                    voiceId=item["seg"]["voiceId"],
                ))
            stitched.extend(samples)
            pause_frames = int(round(sr_out * (item["pauseMs"] / 1000.0)))
            if pause_frames > 0:
                stitched.extend(array.array("h", [0] * pause_frames))
            seg_meta.append(dict(
                index=item["index"], speaker=item["seg"]["speaker"], role=item["seg"]["role"],
                voiceId=item["seg"]["voiceId"], voiceName=item["seg"]["voiceName"],
                durationS=round(dur_s, 3), pauseAfterMs=item["pauseMs"], file=item["mp3"],
            ))
            offset_s += dur_s + (pause_frames / float(sr_out))

        stitched_wav = P.p("audio", "vo_stitched.wav")
        _write_pcm16_mono(stitched_wav, sr_out, stitched)
        run([ffmpeg(), "-v", "error", "-y", "-i", stitched_wav, "-af", "atempo=%g,loudnorm=I=%s:TP=-1.5:LRA=11" % (tempo, lufs), "-ar", "48000", wav])
        for c_item in cast:
            c_item["model"] = used_model
        meta.update(model=used_model, v4Unavailable=any_v4_unavail, cast=cast, segments=seg_meta)
        write_json(tx, all_words)
        write_json(P.p("audio", "voice.json"), meta)
        log("voz multi-voz pronta: %s (%d segmentos, %d vozes secundárias, %d palavras alinhadas)" % (os.path.relpath(wav, C.REPO), len(seg_meta), len(cast), len(all_words)), kind="ok")
        return meta

    if dry:
        n = len(K.speech_text(s["voiceText"]).split()); dur = n / 2.9
        log("dry-run: chamaria ElevenLabs %s/%s (%d palavras ≈ %.1f s); gerando voz-placeholder silenciosa" % (vid, model, n, dur), kind="warn")
        words, t = [], 0.3
        for w in K.speech_text(s["voiceText"]).split():
            words.append(dict(text=w, start=round(t, 3), end=round(t + 0.28, 3))); t += 0.345
        write_json(tx, words); meta["dryRun"] = True
        write_json(P.p("audio", "voice.json"), meta); return meta
    res, used_model, unavail = _tts_with_fallback(s["voiceText"], vid, model, fmt, lang)
    if unavail:
        meta.update(model=used_model, v4Unavailable=True)
    with open(raw, "wb") as f: f.write(base64.b64decode(res["audio_base64"]))
    al = res.get("alignment") or res.get("normalized_alignment")
    run([ffmpeg(), "-v", "error", "-y", "-i", raw, "-af", "atempo=%g,loudnorm=I=%s:TP=-1.5:LRA=11" % (tempo, lufs), "-ar", "48000", wav])
    write_json(tx, _words_from_alignment(al, tempo))
    write_json(P.p("audio", "voice.json"), meta)
    log("voz pronta: %s (%d palavras alinhadas)" % (os.path.relpath(wav, C.REPO), len(read_json(tx))), kind="ok")
    return meta


# ------------------------------------------------------------------ blender: timeline + overlay + cenas (agente)
def _n(s):
    s = unicodedata.normalize("NFD", str(s).lower()); s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)


def find_word(words, phrase, start_idx=0):
    toks = [_n(t) for t in str(phrase).split() if _n(t)]
    if not toks: return None
    ws = [_n(w["text"]) for w in words]
    for i in range(start_idx, len(ws) - len(toks) + 1):
        if all(ws[i + k] == toks[k] or (k == len(toks) - 1 and ws[i + k].startswith(toks[k])) for k in range(len(toks))): return i
    return None


def build_timeline(P, s, words):
    fps = int(C.get("video.fps") or 30); off = float(C.get("video.vo_offset") or 0.15)
    dur = round(words[-1]["end"] + off + float(C.get("video.tail_seconds") or 1.6), 2)
    from tsf.edit_format import faithful_timing
    faithful = faithful_timing(s)
    if faithful:
        if words[-1]["end"] + off > faithful[0]:
            raise StageWaiting("a narração ultrapassa a duração da referência (%.2f s)" % faithful[0])
        dur = round(round(faithful[0] * fps) / fps, 4)
    starts, idx, errs = [0.0], 0, []
    for sh in s["shots"][1:]:
        i = find_word(words, sh["startWord"], idx)
        if i is None: i = find_word(words, sh["startWord"], 0)
        if i is None: errs.append("startWord '%s' (shot %s) não aparece na fala" % (sh["startWord"], sh["id"])); starts.append(None); continue
        idx = i; starts.append(round(words[i]["start"] + off - 0.05, 2))
    if errs: raise StageWaiting("ajuste os startWord no script.json: " + "; ".join(errs))
    shots, cuts = [], []
    for k, sh in enumerate(s["shots"]):
        a = starts[k]; b = starts[k + 1] if k + 1 < len(starts) else dur
        if b <= a: raise StageWaiting("shots fora de ordem em %s (startWord repetido?)" % sh["id"])
        shots.append(dict(id=sh["id"], start=a, end=b, frames=int(round(b * fps)) - int(round(a * fps)), kind=sh.get("kind"), desc=sh.get("desc", "")))
        if k: cuts.append(a)
    inner = []
    for sh in s["shots"]:
        for w in sh.get("innerCuts") or []:
            i = find_word(words, w)
            if i is not None: inner.append(round(words[i]["start"] + off - 0.05, 2))
    long_ = [x["id"] for x in shots if x["end"] - x["start"] > 3.5]
    if long_: log("shots com mais de 3,5 s (use innerCuts ou divida): " + ", ".join(long_), kind="warn")
    final = s.get("finalSilentShot")
    if final:
        cut = round(round(float(final["start"]) * fps) / fps, 4)
        if words[-1]["end"] + off <= cut < dur and cut > shots[-1]["start"]:
            last = shots[-1]
            last["end"] = cut
            last["frames"] = int(round(cut * fps)) - int(round(last["start"] * fps))
            shots.append(dict(id=final["id"], start=cut, end=dur, frames=int(round(dur * fps)) - int(round(cut * fps)), kind=final.get("kind", "cta"), desc=final.get("desc", "")))
            cuts.append(cut)
        else:
            raise StageWaiting("finalSilentShot precisa começar depois da última fala")
    tl = dict(fps=fps, voOffset=off, duration=dur, cuts=cuts, innerCuts=sorted(inner), shots=shots)
    return tl


def build_overlay(P, s, words, tl):
    off = tl["voOffset"]; shots = tl["shots"]
    def at(phrase, default=None):
        i = find_word(words, phrase) if phrase else None
        return round(words[i]["start"] + off, 2) if i is not None else default
    def shot_end(t):
        for x in shots:
            if x["start"] <= t < x["end"]: return x["end"]
        return tl["duration"]
    slots = {"S1": [540, 330], "S2": [540, 448]}
    pills, missing = [], []
    for p in s.get("pills") or []:
        t0 = p.get("t0") if p.get("t0") is not None else at(p.get("at"))
        if t0 is None: missing.append(p.get("at")); continue
        pills.append(dict(t0=t0, text=p["text"], style=p.get("style", "white"), emoji=p.get("emoji"), slot=p.get("slot", "S1"), dur=p.get("dur")))
    pills.sort(key=lambda x: x["t0"])
    out = []
    for k, p in enumerate(pills):
        nxt = next((q["t0"] for q in pills[k + 1:] if q["slot"] == p["slot"]), tl["duration"])
        t1 = p["t0"] + p["dur"] if p.get("dur") else min(nxt, shot_end(p["t0"]) if p["text"] != s["cartCta"] else tl["duration"])
        if p["text"] == s["cartCta"]: t1 = tl["duration"]
        pos = slots.get(p["slot"], p["slot"])
        out.append([round(p["t0"], 2), round(max(t1, p["t0"] + 0.4), 2), p["text"], p["style"], p.get("emoji"), pos])
    icons = []
    for ic in s.get("icons") or []:
        t0 = ic.get("t0") if ic.get("t0") is not None else at(ic.get("at"))
        if t0 is None: missing.append(ic.get("at")); continue
        kw = {k: True for k in ("cross", "check") if ic.get(k)}
        icons.append([t0, round(t0 + float(ic.get("dur") or 1.3), 2), ic["emoji"], kw, ic.get("pos", [540, 690])])
    if missing: raise StageWaiting("palavras de 'at' que não aparecem na fala: %s" % ", ".join(map(str, missing)))
    title_end = round(tl["cuts"][0] - 0.05, 2) if tl["cuts"] else 2.75
    prod = next(x for x in shots if x["id"] == s["productShotId"])
    cov = s.get("cover") or {}
    cshot = next((x for x in shots if x["id"] == cov.get("atShot")), None)
    return dict(
        title=dict(t0=0.0, t1=title_end, lines=s["title"]), pills=out, icons=icons,
        arrowT0=at(s.get("arrowAt") or "toca", tl["duration"] - 4.0), captionFixes=s.get("captionFixes") or {},
        captionSkip=s.get("captionSkip") or [], captionStart=0.0, captionStyle="karaoke", captionY=1365,
        productRevealT=prod["start"], productRevealPct=round(prod["start"] / tl["duration"], 3),
        cover=dict(t=round(cov.get("t") or ((cshot["start"] + cshot["end"]) / 2 if cshot else tl["duration"] * 0.4), 2),
                   titleLines=cov.get("titleLines") or s["title"], pill=cov.get("pill")),
        cartCta=s["cartCta"], socialProofText=s.get("socialProofText"),
    )


SCAFFOLD_MARK = "TODO_AGENT"


def scaffold_scenes(P, tl):
    dst = P.script_py()
    if os.path.isfile(dst): return dst, False
    src = open(os.path.join(TEMPLATES, "blender-3d-explainer", "scenes_template.py"), encoding="utf-8").read()
    stubs = []
    for sh in tl["shots"]:
        stubs.append('def %s():  # %s | %.2f–%.2f s | %s\n    # %s: diorama clay + personagem + foto real do produto; registre TODO evento com EV/EVF\n'
                     '    studio_shot("studio")\n    diorama("studio")\n    actor(loc=(-0.1, 0.0, 0.0), pose="sit")\n'
                     '    cam, tgt = cam_look((0.0, -2.4, 0.8), (0.0, 0.0, 0.35), lens=38.0, dof=2.3, label="câmera avança")\n'
                     '    CS.move_camera(cam, tgt, [(1, (0.0, -2.45, 0.82), (0.0, 0.0, 0.35)), (NF(), (0.08, -2.15, 0.70), (0.02, 0.0, 0.32))])\n'
                     % (sh["id"], sh.get("kind"), sh["start"], sh["end"], sh.get("desc", "").replace("\n", " ")[:120], SCAFFOLD_MARK))
    src = src.replace("# @@SHOTS@@", "\n".join(stubs))
    with open(dst, "w", encoding="utf-8") as f: f.write(src)
    return dst, True


def write_jobs(P, tl):
    chunk = int(C.get("render.chunk_frames") or 30)
    jobs = []
    for sh in tl["shots"]:
        for a in range(1, sh["frames"] + 1, chunk):
            jobs.append([sh["id"], a, min(sh["frames"], a + chunk - 1)])
    write_json(P.p("blender", "jobs.json"), jobs)
    with open(P.p("blender", "jobs.txt"), "w", encoding="utf-8") as f:
        for j in jobs: f.write("%s --range %d %d\n" % tuple(j))
    return jobs


def blender(P, dry=False):
    s = read_json(P.contract("script.json"))
    words = read_json(P.p("audio", "tx", "transcript.json"))
    if not s or not words: raise StageError("precisa de script.json e da voz (factory voice %s)" % P.slug)
    tl = build_timeline(P, s, words)
    from tsf.edit_format import duration_window, edit_format_of, reveal_error, reveal_ok
    fmt = edit_format_of(s)
    mn, mx = duration_window(fmt, C.get("video.min_seconds") or 45, C.get("video.max_seconds") or 60)
    from tsf.edit_format import faithful_timing
    faithful = faithful_timing(s)
    if faithful:
        bp = read_json(P.contract("reference-blueprint.json"), {}) or {}
        if s["followReferenceTiming"].get("referenceUrl") != bp.get("referenceUrl") or abs(float(bp.get("durationS") or 0) - faithful[0]) > 0.5 or abs(float(bp.get("productRevealPct") or 0) - faithful[1]) > 0.02:
            raise StageWaiting("followReferenceTiming diverge da decupagem da referência")
        mn, mx = faithful[0] - 1.0, min(90.0, faithful[0] + 1.0)
    if not (mn <= tl["duration"] <= mx):
        msg = "duração %.1f s fora de %s–%s s: ajuste o voiceText" % (tl["duration"], mn, mx)
        if dry: log(msg + " (dry-run segue)", kind="warn")
        else: raise StageWaiting(msg)
    write_json(P.p("timeline.json"), tl)
    ov = build_overlay(P, s, words, tl)
    if s.get("composition"):
        comp = dict(s["composition"])
        clips = []
        by_id = {x["id"]: x for x in tl["shots"]}
        for c in comp.pop("realClips", []):
            c = dict(c)
            if "shot" in c:
                sh = by_id[c["shot"]]
                length = sh["end"] - sh["start"]
                c["t0"] = round(sh["start"] + length * c["from"], 3)
                c["t1"] = round(sh["start"] + length * c["to"], 3)
            clips.append(c)
        ov.update(comp)
        if clips:
            ov["realClips"] = clips
    if s.get("endTitle"):
        ov["endTitle"] = dict(s["endTitle"], t0=tl["shots"][-1]["start"])
    reveal_matches = bool(faithful) and abs(ov["productRevealPct"] - faithful[1]) <= 0.10
    if not (reveal_matches if faithful else reveal_ok(ov["productRevealPct"], fmt)):
        msg = reveal_error(ov["productRevealPct"], fmt)
        if dry: log(msg + " (dry-run segue)", kind="warn")
        else: raise StageWaiting(msg)
    write_json(P.p("overlay.json"), ov)
    from tools.tiktok_insights.timeline import write_scene_plan
    write_scene_plan(P.root, tl, ov)
    jobs = write_jobs(P, tl)
    path, created = scaffold_scenes(P, tl)
    _copy_brief(P, "BRIEF_blender.md")
    log("timeline: %d shots, %.1f s, produto em %.0f%%, %d jobs de render" % (len(tl["shots"]), tl["duration"], ov["productRevealPct"] * 100, len(jobs)), kind="ok")
    src = open(path, encoding="utf-8").read()
    missing = [sh["id"] for sh in tl["shots"] if not re.search(r"^def %s\(" % sh["id"], src, re.M)]
    if missing: raise StageWaiting("o script de cenas %s não define: %s" % (os.path.relpath(path, C.REPO), ", ".join(missing)))
    if SCAFFOLD_MARK in src:
        if dry:
            log("dry-run: cenas ainda são o esqueleto (%s) — o agente modela cada shot (contracts/BRIEF_blender.md)" % os.path.relpath(path, C.REPO), kind="wait")
            return tl
        raise StageWaiting("modele as cenas em %s (remova todos os %s; brief: contracts/BRIEF_blender.md). "
                           "Teste um frame: factory render %s --test s01:20" % (os.path.relpath(path, C.REPO), SCAFFOLD_MARK, P.slug))
    audit = os.path.join(C.REPO, "tools", "audit-3d-scene.py")
    rc = run([sys.executable, audit, path], dry=dry, check=False).returncode
    if rc != 0:
        if dry:
            log("dry-run: audit-3d-scene.py reprovou o script de cenas", kind="warn")
        else:
            raise StageWaiting("corrija o script de cenas: python tools/audit-3d-scene.py %s" % os.path.relpath(path, C.REPO))
    return tl


def _render_runpod(P, dry=False, only=None):
    """Roda runpod/render_on_runpod.py e devolve o código de saída (0 = ok)."""
    rp = C.get("render.runpod") or {}
    # mesmas amostras/resolução do render local aprovado (6 amostras + OIDN, 720x1280), para os frames ficarem idênticos
    cmd = [sys.executable, os.path.join(C.REPO, "runpod", "render_on_runpod.py"), P.root,
           "--samples", str(rp.get("samples") or C.get("render.samples") or 6),
           "--res", str(rp.get("resolution") or C.get("render.resolution") or "720x1280"),
           "--denoiser", str(rp.get("denoiser") or "oidn"), "--existing", "skip",
           "--max-usd", str(rp.get("max_usd", 2)), "--max-hours", str(rp.get("max_hours", 3)),
           "--cloud", str(rp.get("cloud") or "any"), "--gpu-wait-min", str(rp.get("gpu_wait_min", 15))]
    if rp.get("gpus"): cmd += ["--gpus", str(rp.get("gpus"))]
    if only: cmd += ["--shots", only]
    if dry: cmd.append("--dry-run")
    if dry and not os.environ.get("RUNPOD_API_KEY"):
        log("dry-run RunPod: " + " ".join(cmd) + " (precisa de RUNPOD_API_KEY)", kind="warn")
    try:
        return run(cmd, dry=False, check=False).returncode
    except Exception as e:  # noqa: BLE001
        log("não consegui executar o render no RunPod: %s" % e, kind="warn"); return 1


# ------------------------------------------------------------------ render
def _job_done(P, shot, a, b):
    d = P.p("frames", shot)
    return all(os.path.isfile(os.path.join(d, "f_%04d.png" % f)) for f in range(a, b + 1))


def render(P, dry=False, test=None, backend=None, only=None):
    """Ordem do render 3D (18/12/2026): 1º RunPod GPU econômica (desde 23/12/2026: RTX 3070, A5000, A4000 e outras baratas;
    Community Cloud primeiro pelo menor preço, depois Secure Cloud; fallback só 3090/3090 Ti) como padrão do Grok Bot; 2º Blender local-cpu (nuvem do Grok Bot) só como fallback: quando a
    RUNPOD_API_KEY está ausente ou quando o RunPod falha (render.runpod.fallback_local). Frames de teste (--test) são
    sempre locais. O Antigravity pede --backend local-cpu e nunca vai ao RunPod."""
    requested = backend or C.get("render.backend") or "runpod"
    if test or requested in ("local-cpu", "local-gpu"):
        return _render(P, dry=dry, test=test, backend=backend, only=only)
    rp = C.get("render.runpod") or {}
    if not os.environ.get("RUNPOD_API_KEY"):
        log("RUNPOD_API_KEY ausente: backend runpod cai para o Blender local-cpu (fallback)", kind="warn")
        return _render(P, dry=dry, test=test, backend="local-cpu", only=only)
    try:
        return _render(P, dry=dry, test=test, backend="runpod", only=only)
    except StageError as e:
        if dry or not rp.get("fallback_local", True):
            raise
        log("render no RunPod falhou (%s): fallback automático para o Blender local-cpu (pula frames prontos)" % str(e)[:300], kind="warn")
        return _render(P, dry=dry, test=test, backend="local-cpu", only=only)


def _render(P, dry=False, test=None, backend=None, only=None):
    tl = read_json(P.p("timeline.json"))
    if not tl: raise StageError("timeline.json ausente: rode 'factory blender %s'" % P.slug)
    backend = backend or C.get("render.backend") or "runpod"
    if backend == "auto":
        # padrão desde 18/12/2026: RunPod GPU quando há RUNPOD_API_KEY; sem a chave, Blender local-cpu.
        backend = "runpod" if os.environ.get("RUNPOD_API_KEY") else "local-cpu"
    if not test: log("backend de render: %s" % (backend if backend != "runpod" else "runpod (padrão; GPU econômica mais barata primeiro)"))
    if test and backend == "runpod": backend = "local-cpu"   # 1 frame de teste é sempre local (vai para qa/test/)
    script = P.script_py()
    if not os.path.isfile(script): raise StageError("script de cenas ausente: " + script)
    if SCAFFOLD_MARK in open(script, encoding="utf-8").read() and not test and not dry:
        raise StageWaiting("as cenas ainda são esqueleto (%s)" % SCAFFOLD_MARK)
    if backend == "runpod":
        rc = _render_runpod(P, dry, only)
        if rc == 0: return
        raise StageError("render no RunPod terminou com código %s" % rc)
    bl = C.detect_blender()
    if not bl and not dry: raise StageError("Blender não encontrado: rode scripts/setup.py ou configure tools.blender / BLENDER_BIN")
    bl = bl or "blender"
    samples, res, threads = C.get("render.samples") or 6, C.get("render.resolution") or "720x1280", int(C.get("render.threads") or 4)
    base = [bl, "-b", "--factory-startup", "-P", script, "--"]
    extra = ["--samples", str(samples), "--threads", str(threads), "--res", str(res)]
    if backend == "local-gpu": extra += ["--device", "GPU", "--gpu-type", str(C.get("render.gpu_device") or "auto")]
    if test:
        shot, _, fr = test.partition(":")
        run(base + [shot, "--test", fr or "1"] + extra, cwd=os.path.dirname(script), dry=dry)
        log("frame de teste em " + os.path.relpath(P.p("qa", "test"), C.REPO), kind="ok"); return
    jobs = [tuple(j) for j in read_json(P.p("blender", "jobs.json"), [])]
    if only: jobs = [j for j in jobs if j[0] in only.split(",")]
    todo = [j for j in jobs if not _job_done(P, *j)]
    log("render %s: %d/%d blocos pendentes (%s, %s amostras, %d proc x %d threads)" % (backend, len(todo), len(jobs), res, samples,
        int(C.get("render.processes") or 2), threads))
    if dry:
        for j in todo[:3]: log("  " + " ".join(base + [j[0], "--range", str(j[1]), str(j[2]), "--nopersist"] + extra), kind="run")
        if len(todo) > 3: log("  … +%d blocos" % (len(todo) - 3))
        return
    os.makedirs(P.p("blender", "logs"), exist_ok=True)
    low = bool(C.get("render.low_priority"))
    def one(j):
        t0 = time.time()
        logf = P.p("blender", "logs", "%s_%04d.log" % (j[0], j[1]))
        cmd = base + [j[0], "--range", str(j[1]), str(j[2]), "--nopersist"] + extra
        kw = {}
        if low:
            if os.name == "nt": kw["creationflags"] = 0x00004000
            elif shutil.which("nice"): cmd = ["nice", "-n", "5"] + cmd
        with open(logf, "w", encoding="utf-8") as lf:
            rc = subprocess.run(cmd, cwd=os.path.dirname(script), stdout=lf, stderr=subprocess.STDOUT, env=C.tool_env(), **kw).returncode
        ok = rc == 0 and _job_done(P, *j)
        log("%s %d-%d %s em %ds" % (j[0], j[1], j[2], "ok" if ok else "FALHOU (ver %s)" % logf, time.time() - t0), kind="ok" if ok else "err")
        return ok
    with ThreadPoolExecutor(max_workers=int(C.get("render.processes") or 2)) as ex:
        results = list(ex.map(one, todo))
    if not all(results): raise StageError("%d blocos falharam; rode de novo (retoma do que falta)" % results.count(False))
