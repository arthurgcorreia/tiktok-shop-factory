"""Estágio 'analyze': baixa e destrincha o vídeo de referência (copiar o que converte).

Saídas em work/<slug>/analysis/ (só JSON/JPG pequenos; o vídeo fica em work/_refs/<id>/, fora do git):
  metadata.json   link, autor, views/likes/shares, legenda, música, âncora do TikTok Shop (produto)
  transcript.json palavras com tempo (faster-whisper)            cuts.json  cortes (ffmpeg scene)
  sfx.json        onsets de efeitos e densidade por 10 s (librosa) motion-events.json  zooms/cortes/aparições (tools/motion-scan.py)
  contact_N.jpg   folhas de contato (1 frame/s)                     analysis.json  resumo com números para o roteiro
"""
import glob, html, json, os, re, shutil, subprocess, sys, urllib.request

from tsf import config as C
from tsf.util import StageError, log, read_json, run, write_json, ffmpeg, slugify

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "pt-BR,pt;q=0.9"}


def _ytdlp_cmd():
    p = C.get("tools.yt_dlp")
    if p: return [C.repo_path(p) if os.path.isfile(C.repo_path(p)) else p]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        w = shutil.which("yt-dlp")
        if w: return [w]
    raise StageError("yt-dlp não encontrado (pip install yt-dlp, ou rode scripts/setup.py)")


def fetch_info(link):
    out = run(_ytdlp_cmd() + ["-J", "--no-warnings", link], capture=True).stdout
    return json.loads(out)


def download(link, dest_dir):
    os.makedirs(dest_dir, exist_ok=True)
    mp4 = os.path.join(dest_dir, "ref.mp4")
    if os.path.isfile(mp4) and os.path.getsize(mp4) > 10000: return mp4
    run(_ytdlp_cmd() + ["--no-warnings", "-f", "bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/b[ext=mp4]/b", "--merge-output-format", "mp4",
                        "-o", os.path.join(dest_dir, "ref.%(ext)s"), link])
    if not os.path.isfile(mp4):
        c = glob.glob(os.path.join(dest_dir, "ref.*"))
        if not c: raise StageError("download falhou: " + link)
        run([ffmpeg(), "-v", "error", "-y", "-i", c[0], "-c", "copy", mp4])
    return mp4


def shop_anchor_from_page(url):
    """Âncora do produto (TikTok Shop) na página pública do vídeo. Melhor esforço: None se a página não expõe."""
    try:
        req = urllib.request.Request(url, headers=UA)
        page = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
    except Exception as e:
        return None, "página não abriu: %s" % e
    ids = re.findall(r'\\?"product_id\\?"\s*:\s*\\?"(\d{12,22})', page)
    if not ids:
        ids = re.findall(r'shop\.tiktok\.com/[^"\s]*?/(\d{15,22})', page)
    if not ids: return None, "sem âncora de produto na página (pode exigir app/login)"
    pid = ids[0]
    near = page[max(0, page.find(pid) - 3000): page.find(pid) + 3000]
    def grab(key):
        m = re.search(r'\\?"%s\\?"\s*:\s*\\?"([^"\\]{3,300})' % key, near)
        return html.unescape(m.group(1)) if m else None
    return dict(product_id=pid, title=grab("title") or grab("product_name"), keyword=grab("keyword") or grab("anchor_keyword"),
                url="https://shop.tiktok.com/br/pdp/" + pid), None


def metadata_from_info(link, info):
    fmt = (info.get("width"), info.get("height"))
    return dict(
        source_short=link, resolved=info.get("webpage_url") or info.get("original_url"), id=str(info.get("id")),
        author="%s (@%s)" % (info.get("uploader") or info.get("channel") or "", info.get("uploader_id") or info.get("channel_id") or ""),
        author_followers=info.get("channel_follower_count"), posted=info.get("upload_date"),
        duration_s=info.get("duration"), resolution="%sx%s" % fmt if all(fmt) else None, fps=info.get("fps"),
        caption=info.get("description") or info.get("title"), views=info.get("view_count"), likes=info.get("like_count"),
        comments=info.get("comment_count"), shares=info.get("repost_count"), saves=info.get("save_count"),
        music=" - ".join(x for x in (info.get("track"), info.get("artist")) if x) or None,
        hashtags=re.findall(r"#[\w\u00C0-\u017F]+", info.get("description") or ""),
    )


def contact_sheets(video, outdir, every=1.0):
    fr = os.path.join(outdir, "frames"); os.makedirs(fr, exist_ok=True)
    run([ffmpeg(), "-v", "error", "-y", "-i", video, "-vf", "fps=1/%g,scale=270:-1" % every, os.path.join(fr, "f_%03d.jpg")])
    run([ffmpeg(), "-v", "error", "-y", "-i", video, "-vf", "fps=1/%g,scale=180:-1,tile=6x5" % every, os.path.join(outdir, "contact_%d.jpg")])


def detect_cuts(video, outdir, thr=0.3):
    # caminho relativo + cwd evita escapar ":" de caminhos do Windows dentro do filtro
    run([ffmpeg(), "-v", "error", "-y", "-i", video, "-vf", "select='gt(scene,%g)',metadata=print:file=scenes.txt" % thr, "-an", "-f", "null", "-"], cwd=outdir)
    txt = open(os.path.join(outdir, "scenes.txt"), encoding="utf-8").read() if os.path.isfile(os.path.join(outdir, "scenes.txt")) else ""
    return parse_scenes(txt)


def parse_scenes(txt):
    ts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", txt)]
    sc = [float(x) for x in re.findall(r"scene_score=([\d.]+)", txt)]
    return [dict(t=round(t, 3), score=round(s, 3)) for t, s in zip(ts, sc + [None] * len(ts))]


def loudness(video):
    p = run([ffmpeg(), "-hide_banner", "-nostats", "-i", video, "-af", "ebur128", "-f", "null", "-"], capture=True, check=False)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr or "")
    return float(m[-1]) if m else None


def transcribe(video, outdir):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        log("faster-whisper ausente: transcrição pulada (pip install faster-whisper)", kind="warn"); return None
    wav = os.path.join(outdir, "audio16k.wav")
    run([ffmpeg(), "-v", "error", "-y", "-i", video, "-ac", "1", "-ar", "16000", wav])
    dev = C.get("analysis.whisper_device") or "cpu"
    model = WhisperModel(str(C.get("analysis.whisper_model") or "small"), device=dev, compute_type="int8" if dev == "cpu" else "auto")
    audio = wav
    try:  # PyAV novo removeu 'metadata_errors' do decode_audio do faster-whisper: passa o áudio já decodificado
        import soundfile as sf
        audio, _ = sf.read(wav, dtype="float32", always_2d=False)
    except Exception as e:  # noqa: BLE001
        log(f"wav direto falhou ({e}); usando o caminho do arquivo", kind="warn")
    segs, info = model.transcribe(audio, language="pt", word_timestamps=True, vad_filter=False)
    out = []
    for s in segs:
        out.append(dict(start=round(s.start, 2), end=round(s.end, 2), text=s.text,
                        words=[dict(w=w.word, s=round(w.start, 2), e=round(w.end, 2)) for w in (s.words or [])]))
    try: os.remove(wav)
    except OSError: pass
    return out


def flat_words(tr):
    """Aceita os formatos usados no projeto: segmentos com words{w,s,e} (faster-whisper) ou lista {text,start,end} (parakeet/ElevenLabs)."""
    if tr is None: return []
    if isinstance(tr, dict): tr = tr.get("words", tr.get("segments", []))
    words = []
    for x in tr:
        if "words" in x:
            words += [dict(text=w.get("w", w.get("text", "")).strip(), start=w.get("s", w.get("start")), end=w.get("e", w.get("end"))) for w in x["words"]]
        elif "text" in x and "start" in x:
            words.append(dict(text=x["text"].strip(), start=x["start"], end=x["end"]))
    return [w for w in words if w["text"]]


def sfx_density(video, outdir, demucs=False):
    """Onsets de efeitos sonoros (librosa). Sem demucs mede o mix inteiro (voz entra como onsets também: é uma estimativa)."""
    try:
        import numpy as np, librosa, soundfile as sf
    except ImportError:
        log("librosa/soundfile ausentes: densidade de SFX pulada", kind="warn"); return None
    wav = os.path.join(outdir, "audio22k.wav")
    run([ffmpeg(), "-v", "error", "-y", "-i", video, "-ac", "1", "-ar", "22050", wav])
    y, sr = sf.read(wav); y = y.astype("float32")
    hop = 256
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, aggregate=np.median)
    env = env / (np.percentile(env, 99) + 1e-9)
    fr = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=hop, delta=0.15, wait=int(0.08 * sr / hop))
    ts = [round(float(t), 3) for t in fr * hop / sr]
    dur = len(y) / sr
    per10 = [sum(1 for t in ts if i * 10 <= t < (i + 1) * 10) for i in range(int(dur // 10) + 1)]
    flat = librosa.feature.spectral_flatness(y=y)[0]
    try: os.remove(wav)
    except OSError: pass
    return dict(method="librosa onset (mix inteiro)" + (" + demucs" if demucs else ""), duration=round(dur, 2), onsets=ts,
                onsetsPer10s=per10, onsetsPerSecond=round(len(ts) / max(dur, 1e-6), 2), meanFlatness=round(float(np.mean(flat)), 4))


def motion(video, outdir):
    tool = os.path.join(C.REPO, "tools", "motion-scan.py")
    out = os.path.join(outdir, "motion-events.json")
    p = run([C.python_audio(), tool, video, "--out", out], check=False, capture=True)
    return read_json(out) if p.returncode == 0 else None


def summarize(meta, words, cuts, sfx, mot, lufs, dur):
    dur = dur or meta.get("duration_s") or (words[-1]["end"] if words else None)
    ct = [c["t"] for c in cuts]
    shots = [b - a for a, b in zip([0.0] + ct, ct + [dur])] if dur else []
    hook = " ".join(w["text"] for w in words if w["start"] is not None and w["start"] < 2.5)
    kw = ((meta.get("shop_anchor") or {}).get("keyword") or "").lower().split()
    first_kw = None
    if kw:
        for w in words:
            if any(k[:5] in w["text"].lower() for k in kw if len(k) > 3): first_kw = w["start"]; break
    cta = next((w["start"] for w in words if re.search(r"carrinho|toca|link|aqui embaixo", w["text"].lower())), None)
    return dict(
        durationS=dur, cutCount=len(ct), avgShotS=round(sum(shots) / len(shots), 2) if shots else None,
        maxShotS=round(max(shots), 2) if shots else None, wordCount=len(words),
        wordsPerMinute=round(len(words) / (dur / 60), 1) if words and dur else None, hookText2s=hook,
        productFirstMentionS=first_kw, productFirstMentionPct=round(first_kw / dur, 3) if first_kw and dur else None,
        ctaFirstS=cta, sfxOnsetsPerSecond=(sfx or {}).get("onsetsPerSecond"), sfxOnsetsPer10s=(sfx or {}).get("onsetsPer10s"),
        motionEvents=len((mot or {}).get("events", [])) if isinstance(mot, dict) else (len(mot) if isinstance(mot, list) else None),
        loudnessLUFS=lufs,
        engagement=dict(views=meta.get("views"), likes=meta.get("likes"), shares=meta.get("shares"), saves=meta.get("saves"),
                        likeRate=round(meta["likes"] / meta["views"], 4) if meta.get("likes") and meta.get("views") else None),
    )


def import_existing(src_dir, adir):
    """Importa uma análise feita antes (ex.: examples/ref-analyses/ref4) sem baixar nada."""
    meta = read_json(os.path.join(src_dir, "metadata.json"), {}) or {}
    tr = read_json(os.path.join(src_dir, "transcript.json"))
    if tr is None: tr = read_json(os.path.join(src_dir, "tx", "transcript.json"))
    scenes = os.path.join(src_dir, "scenes.txt")
    cuts = parse_scenes(open(scenes, encoding="utf-8").read()) if os.path.isfile(scenes) else []
    for name in ("sfx_stats.json", "visual_events.json", "motion_events.json", "ANALISE.md"):
        if os.path.isfile(os.path.join(src_dir, name)): shutil.copy2(os.path.join(src_dir, name), os.path.join(adir, name))
    for j in sorted(glob.glob(os.path.join(src_dir, "contact_*.jpg")))[:4]: shutil.copy2(j, adir)
    return meta, tr, cuts


def analyze_original(slug=None, dry=False):
    """Abre um projeto 3D original, sem vídeo de referência. Cria work/<slug>/analysis/."""
    from tsf.util import Project
    if not slug:
        raise StageError("vídeo original pede --slug")
    P = Project(slug).ensure()
    meta = dict(
        original=True,
        source_short=None,
        caption=None,
        shop_anchor=None,
        note="vídeo original sem referência (pedido do Arthur em 19/12/2026)",
    )
    summary = summarize(meta, [], [], None, None, None, None)
    summary.update(link=None, slug=slug, fromDir=None, dryRun=dry, original=True)
    write_json(P.p("analysis", "metadata.json"), meta)
    write_json(P.p("analysis", "cuts.json"), [])
    write_json(P.p("analysis", "analysis.json"), summary)
    from tsf.blueprint import blueprint_template
    bp_path = P.contract("reference-blueprint.json")
    if not os.path.isfile(bp_path):
        write_json(bp_path, blueprint_template(summary, [], [], original=True))
    log("projeto original sem referência: %s" % slug, kind="ok")
    return slug, summary


def analyze(link=None, from_dir=None, dry=False, slug=None):
    """Retorna (slug, analysis dict). Cria work/<slug>/analysis/."""
    from tsf.util import Project
    tmp = os.path.join(C.refs_cache(), "_incoming"); os.makedirs(tmp, exist_ok=True)
    if from_dir:
        adir = tmp
        meta, tr, cuts = import_existing(from_dir, adir)
        video = next(iter(glob.glob(os.path.join(from_dir, "*.mp4"))), None)
        sfx = mot = None; lufs = meta.get("loudness_LUFS")
        link = link or meta.get("source_short") or meta.get("short_url") or meta.get("resolved")
        if video and not cuts:
            cuts = detect_cuts(video, adir, C.get("analysis.scene_threshold") or 0.3)  # barato, sem rede: roda até no dry-run
        if video and not dry:
            log("vídeo local encontrado: " + video)
            sfx = sfx_density(video, adir); mot = motion(video, adir)
            if not cuts: cuts = detect_cuts(video, adir, C.get("analysis.scene_threshold") or 0.3)
            if lufs is None: lufs = loudness(video)
    else:
        if not link: raise StageError("informe o link do TikTok")
        if dry:
            log("dry-run: baixaria " + link + " com yt-dlp e rodaria frames/cortes/transcrição/SFX", kind="warn")
            meta, tr, cuts, sfx, mot, lufs, video = dict(source_short=link), None, [], None, None, None, None
        else:
            info = fetch_info(link)
            meta = metadata_from_info(link, info)
            rdir = os.path.join(C.refs_cache(), meta["id"])
            video = download(link, rdir)
            anchor, why = shop_anchor_from_page(meta["resolved"] or link)
            meta["shop_anchor"] = anchor
            if why: meta["shop_anchor_note"] = why
            adir = tmp
            contact_sheets(video, adir, C.get("analysis.frames_every_s") or 1.0)
            cuts = detect_cuts(video, adir, C.get("analysis.scene_threshold") or 0.3)
            lufs = loudness(video); meta["loudness_LUFS"] = lufs
            tr = transcribe(video, adir)
            sfx = sfx_density(video, adir, bool(C.get("analysis.demucs")))
            mot = motion(video, adir)
            meta["ref_video_local"] = os.path.relpath(video, C.REPO)
    words = flat_words(tr)
    anchor = meta.get("shop_anchor") or {}
    if not slug:
        base = anchor.get("anchor_keyword") or anchor.get("keyword") or anchor.get("suggested_search") or ("ref-" + str(meta.get("id") or "video"))
        stem = slugify(base, 32) + "-3d-v"
        n = 1
        while os.path.exists(os.path.join(C.work_dir(), stem + str(n))): n += 1
        slug = stem + str(n)
    P = Project(slug).ensure()
    adir_final = P.p("analysis")
    if os.path.isdir(tmp):
        for f in os.listdir(tmp):
            src = os.path.join(tmp, f); dst = os.path.join(adir_final, f)
            if os.path.isdir(dst): shutil.rmtree(dst)
            shutil.move(src, dst)
    write_json(os.path.join(adir_final, "metadata.json"), meta)
    if tr is not None: write_json(os.path.join(adir_final, "transcript.json"), tr)
    write_json(os.path.join(adir_final, "cuts.json"), cuts)
    if sfx: write_json(os.path.join(adir_final, "sfx.json"), sfx)
    summary = summarize(meta, words, cuts, sfx, mot, lufs, meta.get("duration_s"))
    summary.update(link=link, slug=slug, fromDir=from_dir, dryRun=dry)
    write_json(os.path.join(adir_final, "analysis.json"), summary)
    from tsf.blueprint import blueprint_template
    bp_path = P.contract("reference-blueprint.json")
    if not os.path.isfile(bp_path):
        write_json(bp_path, blueprint_template(summary, cuts, words, original=False))
    log("análise: %s s, %s cortes (média %s s), %s palavras, produto citado em %s" % (
        summary["durationS"], summary["cutCount"], summary["avgShotS"], summary["wordCount"], summary["productFirstMentionPct"]), kind="ok")
    return slug, summary
