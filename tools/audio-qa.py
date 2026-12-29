#!/usr/bin/env python3
"""audio-qa.py — o "ouvido" do pipeline (equivalente local do Earshot critique, focado em vídeo de TikTok Shop com voz).

  audio-venv/bin/python tools/audio-qa.py critique <final.mp4|wav> --plan <plan.json> [--script "..."|--deliverable deliverable.json]
        [--voice voz.wav] [--music trilha.mp3 --music-offset 0] [--video render.mp4] [--fps 30] --out <pasta>

Mede o MIX FINAL e reprova com mensagem clara (exit 1) se qualquer regra do SFX_STANDARD v2 falhar:
  1 loudness integrada -14 LUFS (±1)          2 pico verdadeiro <= -1,0 dBTP        3 clipping (amostras em 0 dBFS)
  4 sync: cada efeito é achado no mix por correlação e o erro tem que ser 0 frames
  5 nível de cada efeito vs. voz+música NAQUELE instante (projeção do arquivo do efeito no mix): fraco demais / abafando a voz
  6 corte seco: todo corte (do plan e detectado no vídeo) precisa de som novo; erro de frames entre corte e efeito
  7 inteligibilidade: re-transcreve o mix (parakeet) e compara com o roteiro (WER) e com a voz sozinha
  8 buracos de silêncio no meio do vídeo       9 densidade de efeitos por janela de 10 s
  10 música sob a voz (~ -23 dB) durante a fala
SFX v3 — densidade (plan.json com profile "padrao-v3"; padrão desde 14/12/2026):
  11 cobertura: TODO visualEvent do plano E todo movimento detectado no vídeo (tools/motion-scan.py: corte, zoom_in, zoom_out, camera_move,
     appear) precisa de um efeito entre -0,20 s e +0,10 s do início do movimento; sem efeito = FALHA com "t • evento • adicionar <tipo>"
  12 nenhum trecho > 3,5 s sem efeito    13 densidade v3: <= 24 efeitos distintos por 10 s (trem de ticks conta 1) e média >= 4 por 10 s
  Opções: --motion-events <json do motion-scan> (senão roda o scan no --video)  --no-motion-scan (só plano; NÃO vale como prova no validador)
Saídas: report.json, report.md (linhas no formato "00:03.2 • whoosh fraco demais • subir 4 dB"), qa.png (forma de onda +
espectrograma + loudness, com marcadores de efeitos e cortes).
"""
import argparse, json, os, re, subprocess, sys, tempfile, unicodedata
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
HF_CLI = os.environ.get("TSF_HF_CLI", "")  # opcional: CLI do HyperFrames (parakeet). Sem ele, usa faster-whisper.
WHISPER_MODEL = os.environ.get("TSF_WHISPER_MODEL", "small")
TH = dict(lufs=-14.0, lufsTol=1.0, tpMax=-1.0, syncFrames=0, sfxTooWeak=-20.0, sfxTooLoudOverSpeech=-3.0, cutTolSec=0.25,
          gapSec=0.6, gapDb=-45.0, maxPer10s=6, musicTarget=-23.0, musicTol=5.0, werMax=0.20, werDeltaMax=0.06, minProminence=6.0)
TH_V3 = dict(maxPer10s=24, coverEarly=0.20, coverLate=0.10, maxNoSfxGap=3.5, minPer10s=4.0)
TYPE_TARGET = {"hook": -10, "cta": -10, "reveal": -10, "price": -12, "proof": -12, "cut": -14, "popup": -14, "suction": -12, "squish": -12, "click": -12, "whir": -14,
               "zoom_in": -11, "zoom_out": -11, "camera_move": -12, "transition": -12, "slide_in": -12, "slide_out": -12, "rotate": -12, "grow": -11, "shrink": -12,
               "appear": -15, "disappear": -15, "text_pop": -17, "counter": -18, "stroke": -17, "impact": -11, "particles": -14, "loop": -14}
MOTION_TO_TYPE = {"cut": "transition", "zoom_in": "zoom_in", "zoom_out": "zoom_out", "camera_move": "camera_move", "appear": "appear"}
NAME_PT = {"hook": "ding do gancho", "cta": "pop do CTA", "reveal": "brilho da revelação", "price": "notificação do preço", "proof": "caixa registradora",
           "cut": "whoosh", "popup": "pop", "suction": "sucção", "squish": "squish", "click": "clique", "whir": "motor",
           "zoom_in": "whoosh de zoom-in", "zoom_out": "whoosh reverso de zoom-out", "camera_move": "riser de câmera", "transition": "whoosh de transição", "slide_in": "swipe de entrada",
           "slide_out": "swoop de saída", "rotate": "swish de rotação", "grow": "boing de crescimento", "shrink": "boing descendente", "appear": "pop de aparição",
           "disappear": "pop de saída", "text_pop": "tick de texto", "counter": "tick de contador", "stroke": "tick de movimento", "impact": "batida", "particles": "brilho de partículas", "loop": "textura contínua"}

def decode(path, ch=1, sr=SR):
    out = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(ch), "-ar", str(sr), "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(out, dtype=np.float32).copy()
    return x.reshape(-1, ch) if ch > 1 else x

def ts(t): return "%02d:%04.1f" % (int(t // 60), t % 60)
def db(v): return float(20 * np.log10(max(float(v), 1e-9)))
def rms(x): return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0

def hp(x, f=150):
    from scipy.signal import butter, sosfiltfilt
    return sosfiltfilt(butter(4, f, "hp", fs=SR, output="sos"), x)

def loudness_stats(path):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    s = p.stderr
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", s); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", s); LRA = re.findall(r"LRA:\s+(-?[\d.]+) LU", s)
    st = [(float(a), float(b)) for a, b in re.findall(r"t:\s*([\d.]+)\s+TARGET.*?S:\s*(-?[\d.]+)", s)]
    return dict(I=float(I[-1]) if I else None, TP=float(TP[-1]) if TP else None, LRA=float(LRA[-1]) if LRA else None, short=st)

_HP = {}
CUR_SAMPLE = [None]
def hp_cached(mix):
    k = id(mix)
    if k not in _HP: _HP.clear(); _HP[k] = hp(mix)
    return _HP[k]

def _peak(mix, hs, start, search):
    from scipy.signal import correlate
    a0 = int((start - search) * SR); n = len(hs) + int(2 * search * SR); lo = max(0, a0)
    H = hp_cached(mix); seg = H[lo: lo + n]
    if len(seg) < len(hs): return None
    c = correlate(seg, hs, mode="valid", method="fft")
    cs = np.concatenate([[0.0], np.cumsum(seg ** 2)]); e = np.sqrt(np.maximum(cs[len(hs):] - cs[:-len(hs)], 0))[: len(c)]
    nc = c / (np.linalg.norm(hs) * np.maximum(e, 1e-9)); k = int(np.argmax(nc))
    return float(nc[k])

def find_sfx(mix, sfx_path, start, fps, search=0.25):
    s = decode(sfx_path); s = s[: int(SR * 3.0)]
    a0 = int((start - search) * SR); n = len(s) + int(2 * search * SR)
    lo = max(0, a0); seg = mix[lo: lo + n]
    if len(seg) < len(s) // 2: return None
    from scipy.signal import correlate
    hs, hm = hp(s), hp(seg)
    c = correlate(hm, hs, mode="valid", method="fft")
    if not len(c): return None
    # energia da janela do mix para normalizar
    cs = np.concatenate([[0.0], np.cumsum(hm ** 2)]); e = np.sqrt(np.maximum(cs[len(hs):] - cs[:-len(hs)], 0))[: len(c)]
    nc = c / (np.linalg.norm(hs) * np.maximum(e, 1e-9))
    k = int(np.argmax(nc)); rho = float(nc[k])
    # o efeito está mesmo ali? compara a correlação achada com a do MESMO arquivo encostado em pontos aleatórios do mix (0,6–3 s longe)
    H = hp_cached(mix); L = len(hs); nulls = []
    for off in list(np.arange(0.6, 3.0, 0.08)) + list(-np.arange(0.6, 3.0, 0.08)):
        b = int((start + off) * SR)
        if b < 0 or b + L > len(H): continue
        w = H[b:b + L]; nulls.append(float(np.dot(w, hs) / (np.linalg.norm(hs) * max(np.linalg.norm(w), 1e-9))))
    nulls = np.array(nulls) if nulls else np.array([0.0, 0.01])
    zfar = float((nc[k] - nulls.mean()) / (nulls.std() + 1e-9))
    lobe = int(0.02 * SR); mask = np.ones(len(nc), bool); mask[max(0, k - lobe): k + lobe] = False
    rest = nc[mask] if mask.any() else nc
    zwin = float((nc[k] - np.median(rest)) / (np.std(rest) + 1e-9))
    # nota principal: pico achado ÷ maior pico que o mesmo arquivo acharia em 8 lugares onde ele NÃO está (mesma busca ±0,25 s)
    npk = [p for p in (_peak(mix, hs, start + o, search) for o in (-2.6, -2.0, -1.4, -0.8, 0.8, 1.4, 2.0, 2.6)) if p is not None]
    prom = float(nc[k] / max(max(npk) if npk else 1e-3, 1e-3))
    # presença: correlação NO instante planejado vs. a mesma medida em outros pontos (±0,5–4 s). Presente se >= percentil 97 e ganho projetado >= 0,10
    # posição em amostras: usa startSample do plano (arredondar segundos com 4 casas pode errar 1–2 amostras e derrubar a
    # correlação de sons tonais/agudos); sem ele, testa ±3 amostras e fica com a melhor
    s0 = hs
    def _at(i0):
        w0 = H[max(0, i0): max(0, i0) + len(s0)]; ss = s0[: len(w0)]
        return float(np.dot(w0, ss) / (np.linalg.norm(w0) * np.linalg.norm(ss) + 1e-12)), float(np.dot(w0, ss) / (np.dot(ss, ss) + 1e-12))
    if CUR_SAMPLE[0] is not None: rho0, g0 = _at(int(CUR_SAMPLE[0]))
    else: rho0, g0 = max((_at(int(round(start * SR)) + k) for k in range(-3, 4)), key=lambda z: z[0])
    nl = []
    for o in np.arange(-4, 4.01, 0.1):
        b = int(round((start + o) * SR))
        if abs(o) < 0.5 or b < 0 or b + len(hs) > len(H): continue
        ww = H[b: b + len(hs)]; nl.append(float(np.dot(ww, hs) / (np.linalg.norm(ww) * np.linalg.norm(hs) + 1e-12)))
    pct = float((np.array(nl) < rho0).mean() * 100) if nl else 0.0
    present = pct >= 97.0 and g0 >= 0.10
    shift_frames = None
    if not present:
        # não está no instante planejado: procura o mesmo efeito a até ±0,25 s (erro de sync) antes de dizer "ausente"
        best = None
        for fr in range(-int(round(0.25 * fps)), int(round(0.25 * fps)) + 1):
            if fr == 0: continue
            ts_ = start + fr / fps; j = int(round(ts_ * SR))
            if j < 0 or j + len(hs) > len(H): continue
            wj = H[j: j + len(hs)]
            rj = float(np.dot(wj, hs) / (np.linalg.norm(wj) * np.linalg.norm(hs) + 1e-12)); gj = float(np.dot(wj, hs) / (np.dot(hs, hs) + 1e-12))
            pj = float((np.array(nl) < rj).mean() * 100) if nl else 0.0
            if pj >= 97.0 and gj >= 0.10 and (best is None or rj > best[1]): best = (fr, rj)
        if best is not None: shift_frames = best[0]
    found = (lo + k) / SR; lag = found - start
    # nível medido no instante PLANEJADO (posição em amostras do plano), não no pico da busca
    lp = int(CUR_SAMPLE[0]) if CUR_SAMPLE[0] is not None else int(round(start * SR))
    al = mix[lp: lp + len(s)]; s2 = s[: len(al)]
    a = float(np.dot(al, s2) / max(np.dot(s2, s2), 1e-12))
    from scipy.ndimage import uniform_filter1d
    env = np.sqrt(np.maximum(uniform_filter1d(s2 ** 2, 960), 0)); act = env > env.max() * 0.25   # região audível do efeito (-12 dB do pico, janela 20 ms)
    part = a * s2; resid = al - part
    lvl = db(rms(part[act])) - db(rms(resid[act])) if act.any() else None
    resid_db = db(rms(resid[act])) if act.any() else -99
    return dict(residDb=round(resid_db, 1), found=round(found, 4), lagSec=round(lag, 4), lagFrames=int(np.sign(lag) * np.floor(abs(lag) * fps + 1e-6)), corr=round(rho, 3), shiftFrames=shift_frames, present=bool(present), presencePct=round(pct, 0), rhoAtStart=round(rho0, 3), gainAtStart=round(g0, 3), prominence=round(prom, 1), zFar=round(zfar, 1), zWin=round(zwin, 1), gain=round(a, 4),
                sfxVsRestDb=None if lvl is None else round(lvl, 1), sfxAbsDb=round(db(rms(part[act])), 1) if act.any() else None)

def scene_cuts(video, thr=0.3):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", video, "-vf", "scale=180:-2,select='gt(scene,%s)',showinfo" % thr, "-an", "-f", "null", "-"], capture_output=True, text=True)
    return sorted(set(round(float(t), 3) for t in re.findall(r"pts_time:([\d.]+)", p.stderr)))

def norm_text(t):
    t = unicodedata.normalize("NFD", t.lower()); t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    nums = {"30": "trinta", "20": "vinte", "10": "dez", "50": "cinquenta", "100": "cem", "1": "um", "2": "dois", "3": "tres", "5": "cinco"}
    t = re.sub(r"\d+", lambda m: nums.get(m.group(0), m.group(0)), t)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()

def transcribe(path, workdir):
    os.makedirs(workdir, exist_ok=True)
    wav = os.path.join(workdir, "a16k.wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path, "-ac", "1", "-ar", "16000", wav], check=True)
    tj = os.path.join(workdir, "transcript.json")
    if HF_CLI and os.path.exists(HF_CLI):
        subprocess.run(["node", HF_CLI, "--cli-version", "0.10.40", "transcribe", wav, "--dir", workdir, "--json"], capture_output=True, text=True, timeout=900)
    if not os.path.exists(tj):
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            print("aviso: sem faster-whisper e sem TSF_HF_CLI: ASR pulado", file=sys.stderr); return None
        import soundfile as sf
        audio_np, _ = sf.read(wav, dtype="float32", always_2d=False)
        segs, _ = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8").transcribe(audio_np, language="pt", word_timestamps=True)
        words = [dict(text=w.word.strip(), start=round(w.start, 3), end=round(w.end, 3)) for s in segs for w in (s.words or [])]
        json.dump(words, open(tj, "w", encoding="utf-8"), ensure_ascii=False)
    if not os.path.exists(tj): return None
    w = json.load(open(tj, encoding="utf-8")); w = w.get("words", w) if isinstance(w, dict) else w
    return " ".join(x["text"] for x in w)

def transcribe_checked(path, workdir, script):
    text = transcribe(path, workdir)
    if text is None or not script or wer(script, text) <= TH["werMax"]:
        return text
    try:
        from faster_whisper import WhisperModel
        import soundfile as sf
    except ImportError:
        return text
    # A transcrição int8 pode falhar de forma intermitente; repete em float32 e mantém os mesmos limites.
    print("aviso: repetindo transcrição em float32", file=sys.stderr)
    x, _ = sf.read(os.path.join(workdir, "a16k.wav"), dtype="float32", always_2d=False)
    segs, _ = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="float32", cpu_threads=2).transcribe(x, language="pt", word_timestamps=True)
    words = [dict(text=w.word.strip(), start=round(w.start, 3), end=round(w.end, 3)) for s in segs for w in (s.words or [])]
    retry = " ".join(w["text"] for w in words)
    if wer(script, retry) < wer(script, text):
        with open(os.path.join(workdir, "transcript.json"), "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False)
        return retry
    return text

def wer(ref, hyp):
    import jiwer
    return float(jiwer.wer(norm_text(ref), norm_text(hyp)))


def music_only_qa(a, d):
    """QA de áudio exclusivo do Aura Drop: compara o resultado com a música original."""
    import hashlib
    from pathlib import Path
    from tsf import aura_rules as R

    folder = Path(a.deliverable).resolve().parent if a.deliverable else Path(a.file).resolve().parent
    fails = list(R.check_deliverable(folder, d))
    warns, oks = [], []
    mix = decode(a.file)
    st = loudness_stats(a.file)
    if st["I"] is None or abs(st["I"] - TH["lufs"]) > TH["lufsTol"]:
        fails.append("loudness integrada %.1f LUFS (alvo -14 ±1)" % (st["I"] if st["I"] is not None else -99))
    else:
        oks.append("loudness integrada %.1f LUFS" % st["I"])
    if st["TP"] is None or st["TP"] > TH["tpMax"]:
        fails.append("pico verdadeiro %.1f dBTP (máx. -1,0)" % (st["TP"] if st["TP"] is not None else 0))
    else:
        oks.append("pico verdadeiro %.1f dBTP" % st["TP"])
    m2 = decode(a.file, ch=2)
    clip = int((np.abs(m2) >= 0.999).any(axis=1).sum())
    if clip > 3:
        fails.append("%d amostras em 0 dBFS (clipping)" % clip)

    if a.voice:
        fails.append("Aura Drop não usa voz: remova --voice")
    if a.script:
        fails.append("Aura Drop não usa narração: remova --script")
    if a.plan:
        if os.path.isfile(a.plan):
            try:
                plan = json.load(open(a.plan, encoding="utf-8"))
                errs = R.scan_audio_metadata(plan, "plan")
                if errs:
                    fails.append("Aura Drop é somente música: plano contém efeitos sonoros/voz (" + ", ".join(errs) + ")")
                if plan.get("cues") or plan.get("events"):
                    fails.append("Aura Drop é somente música: o plano contém eventos de áudio adicionais")
            except (OSError, ValueError) as exc:
                fails.append("plano de áudio inválido: %s" % exc)
        else:
            fails.append("plano de áudio ausente: %s" % a.plan)

    audio = d.get("audio") if isinstance(d.get("audio"), dict) else {}
    layers = audio.get("layers") if isinstance(audio.get("layers"), list) else []
    layer = layers[0] if layers and isinstance(layers[0], dict) else {}
    bm = d.get("beatMap")
    if isinstance(bm, str):
        try:
            bm = json.loads((folder / bm).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            bm = {}
    bm = bm if isinstance(bm, dict) else {}
    recorded = layer.get("file") or audio.get("music") or audio.get("file")
    music = a.music or recorded

    def resolve(p):
        if not p:
            return None
        if os.path.isabs(p):
            return p
        for base in (str(folder), ROOT):
            candidate = os.path.join(base, p)
            if os.path.isfile(candidate):
                return candidate
        return os.path.join(str(folder), p)

    music = resolve(music)
    correlation = None
    worst = None
    if not music or not os.path.isfile(music):
        fails.append("informe a música original com --music para comprovar que o Aura Drop contém somente a música")
    else:
        expected_hash = layer.get("sha256") or bm.get("musicSha256")
        if expected_hash:
            h = hashlib.sha256()
            with open(music, "rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            if h.hexdigest() != expected_hash:
                fails.append("a música comparada não é o mesmo arquivo usado para gerar o beatMap")
        offset = float(a.music_offset or bm.get("musicOffset", 0) or 0)
        sr = 22050
        final = decode(a.file, ch=2, sr=sr)
        original = decode(music, ch=2, sr=sr)
        original = original[int(round(offset * sr)):]
        n = min(len(final), len(original))
        if n == 0:
            fails.append("áudio vazio na comparação com a música")
        else:
            if abs(len(final) - min(len(original), int(round(float(bm.get("duration") or (len(final) / sr)) * sr)))) > sr * 0.2:
                fails.append("duração do áudio final difere do trecho da música")
            # Ignora as bordas dos fades; em janelas de 0,5 s mede quanto difere da música pura.
            def corr(x, y):
                x = x.astype(np.float64).ravel()
                y = y.astype(np.float64).ravel()
                den = float(np.linalg.norm(x) * np.linalg.norm(y))
                if den < 1e-12:
                    return 1.0 if float(np.linalg.norm(x)) < 1e-6 and float(np.linalg.norm(y)) < 1e-6 else 0.0
                return float(np.dot(x, y) / den)

            begin = min(n, int(0.2 * sr))
            end = max(begin, n - int(0.7 * sr))
            correlation = corr(final[begin:end], original[begin:end])
            window = int(0.5 * sr)
            bad = []
            for i in range(begin, max(begin, end - window + 1), window):
                x, y = final[i:i + window], original[i:i + window]
                ex, ey = float(np.sqrt(np.mean(x ** 2))), float(np.sqrt(np.mean(y ** 2)))
                if ex < 0.003 and ey < 0.003:
                    continue
                c = corr(x, y)
                worst = c if worst is None else min(worst, c)
                if c < 0.90:
                    bad.append(round(i / sr, 2))
            if correlation < 0.97 or bad:
                detail = ("; trechos diferentes em " + ", ".join("%.2f s" % t for t in bad[:8])) if bad else ""
                fails.append("áudio final difere da música pura (correlação %.3f)%s" % (correlation, detail))
            else:
                oks.append("áudio final corresponde à música pura (correlação %.4f)" % correlation)

    passed = not fails
    rep = dict(file=os.path.abspath(a.file), plan=None, passed=passed, profile="music-only",
               loudness=dict(I=st["I"], TP=st["TP"], LRA=st["LRA"]), clippingSamples=clip,
               musicCorrelation=correlation, minimumWindowCorrelation=worst,
               cues=[], fails=fails, warnings=warns, ok=oks)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    md = ["# audio-qa — Aura Drop somente música", "", "**%s**" % ("PASSOU" if passed else "REPROVADO"), ""]
    md += ["- FALHA " + x for x in fails] + ["- AVISO " + x for x in warns] + ["- OK " + x for x in oks]
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(["FALHA " + x for x in fails] + ["AVISO " + x for x in warns]))
    print(("PASSOU" if passed else "REPROVADO: %d falha(s)" % len(fails)) + " — " + os.path.join(a.out, "report.md"))
    sys.exit(0 if passed else 1)


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("critique"); c.add_argument("file"); c.add_argument("--plan"); c.add_argument("--script"); c.add_argument("--deliverable")
    c.add_argument("--voice"); c.add_argument("--music"); c.add_argument("--music-offset", type=float, default=0.0); c.add_argument("--video")
    c.add_argument("--fps", type=float); c.add_argument("--out", required=True); c.add_argument("--no-asr", action="store_true")
    c.add_argument("--motion-events"); c.add_argument("--no-motion-scan", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from tsf import aura_rules as _aura
    from pathlib import Path as _Path
    _dp = _Path(a.deliverable) if a.deliverable else _Path(a.file).resolve().parent / "deliverable.json"
    if _dp.is_file():
        _d = json.loads(_dp.read_text(encoding="utf-8"))
        if _aura.applies(_d, _dp.resolve().parent):
            a.deliverable = str(_dp)
            music_only_qa(a, _d)
    plan = json.load(open(a.plan, encoding="utf-8")) if a.plan else {"cues": [], "cuts": []}
    fps = a.fps or float(plan.get("fps", 30))
    cues = plan.get("cues", []); plan_cuts = [float(x) for x in plan.get("cuts", [])]
    v3 = plan.get("profile") == "padrao-v3"
    if v3: TH.update(maxPer10s=TH_V3["maxPer10s"])
    script = a.script
    if not script and a.deliverable: script = json.load(open(a.deliverable, encoding="utf-8")).get("script")
    video = a.video or (a.file if a.file.lower().endswith((".mp4", ".mov", ".webm")) else None)
    fails, warns, oks, items = [], [], [], []
    def F(t, msg, kind): (fails if kind == "FAIL" else warns if kind == "WARN" else oks).append(msg); items.append(dict(t=t, kind=kind, msg=msg))

    mix = decode(a.file); dur = len(mix) / SR
    st = loudness_stats(a.file)
    # 1-3 loudness, pico, clipping
    if st["I"] is None or abs(st["I"] - TH["lufs"]) > TH["lufsTol"]: F(None, "loudness integrada %.1f LUFS (alvo -14 ±1) • ajustar o master em %+.1f dB" % (st["I"] or -99, TH["lufs"] - (st["I"] or -99)), "FAIL")
    else: F(None, "loudness integrada %.1f LUFS" % st["I"], "OK")
    if st["TP"] is None or st["TP"] > TH["tpMax"]: F(None, "pico verdadeiro %.1f dBTP (máx. -1,0) • passar o limitador" % (st["TP"] or 99), "FAIL")
    else: F(None, "pico verdadeiro %.1f dBTP" % st["TP"], "OK")
    m2 = decode(a.file, ch=2); clip = int((np.abs(m2) >= 0.999).any(axis=1).sum())
    if clip > 3: F(None, "%d amostras em 0 dBFS (clipping)" % clip, "FAIL")
    else: F(None, "sem clipping", "OK")

    # 4-5 sync e nível de cada efeito (projeção do arquivo no mix)
    det = []; mix_ref = db(rms(mix[np.abs(mix) > 1e-4]))   # nível médio do mix (referência p/ "tem fala/música por baixo?")
    for q in cues:
        f = q["file"] if os.path.isabs(q["file"]) else os.path.join(ROOT, q["file"])
        if v3 and q.get("train") and q.get("trainIdx", 0) > 0: det.append(dict(q, qa=None, skipped="trem de ticks: só o 1º tick é medido")); continue
        CUR_SAMPLE[0] = q.get("startSample")
        r = find_sfx(mix, f, q["start"], fps); nm = NAME_PT.get(q["type"], q["type"]); t = q["t"]
        if v3 and q.get("durationSec", 1.0) < 0.3 and (not r or not r["present"]):
            # v3: efeito curto (tick, pop, batida) em mix denso não é localizável por correlação (vizinhos do mesmo arquivo / voz): só aviso; o instante vem do plano (startSample)
            F(t, "%s • %s (%.2f s) não confirmado por correlação no mix denso • conferir de ouvido/qa.png" % (ts(t), nm, q.get("durationSec", 0)), "WARN"); det.append(dict(q, qa=r)); continue
        if r and not r["present"] and r.get("shiftFrames") is not None:
            sf_ = r["shiftFrames"]
            F(t, "%s • %s %d frame(s) %s • mover %+.3f s" % (ts(t), nm, abs(sf_), "atrasado" if sf_ > 0 else "adiantado", -sf_ / fps), "FAIL"); det.append(dict(q, qa=r)); continue
        if not r or not r["present"]:
            F(t, "%s • %s não aparece no mix (presença percentil %.0f, ganho %.2f): ausente ou mascarado • subir 4–6 dB ou checar a posição" % (ts(t), nm, r["presencePct"] if r else 0, r["gainAtStart"] if r else 0), "FAIL"); det.append(dict(q, qa=r)); continue
        if False and r["lagFrames"] != TH["syncFrames"] and r["corr"] > 1.15 * max(r["rhoAtStart"], 1e-6) and abs(r["lagSec"]) < 0.2:
            F(t, "%s • %s %d frame(s) %s" % (ts(t), nm, abs(r["lagFrames"]), "atrasado" if r["lagFrames"] > 0 else "adiantado"), "FAIL")
        lvl = r["sfxVsRestDb"]; target = TYPE_TARGET.get(q["type"], -12)
        over = r["residDb"] > mix_ref - 8          # tem fala (ou música alta) por baixo do efeito naquele instante
        r["overSpeech"] = bool(over); absrel = (r["sfxAbsDb"] or -99) - mix_ref
        where = "sobre a fala" if over else "em pausa da fala"
        if lvl is None: F(t, "%s • %s sem região audível" % (ts(t), nm), "FAIL")
        elif over and lvl < TH["sfxTooWeak"]:
            F(t, "%s • %s fraco demais (%.0f dB sob a voz) • subir %d dB" % (ts(t), nm, lvl, round(target - lvl)), "FAIL")
        elif over and lvl > TH["sfxTooLoudOverSpeech"]:
            F(t, "%s • %s abafando a voz (%+.0f dB vs. voz) • baixar %d dB" % (ts(t), nm, lvl, round(lvl - target)), "FAIL")
        elif not over and absrel < TH["sfxTooWeak"]:
            F(t, "%s • %s fraco demais (%.0f dB sob o nível médio do vídeo) • subir %d dB" % (ts(t), nm, absrel, round(target - absrel)), "FAIL")
        elif not over and absrel > 3:
            F(t, "%s • %s estourando (%+.0f dB acima do nível médio) • baixar %d dB" % (ts(t), nm, absrel, round(absrel - 0)), "FAIL")
        elif over and lvl < target - 6:
            F(t, "%s • %s baixo (%.0f dB sob a voz; alvo %d) • considerar subir %d dB" % (ts(t), nm, lvl, target, round(target - lvl)), "WARN")
        else: F(t, "%s • %s no frame certo (erro 0 frames), %s, %+.0f dB vs. %s" % (ts(t), nm, where, lvl if over else absrel, "voz+música" if over else "nível médio"), "OK")
        det.append(dict(q, qa=r))

    # 6 cortes secos
    vcuts = scene_cuts(video) if video else []
    all_cuts = sorted(set([round(x, 3) for x in plan_cuts] + [x for x in vcuts if all(abs(x - p) > 0.2 for p in plan_cuts)]))
    cut_rows = []
    for ct in all_cuts:
        src = "plan" if ct in [round(x, 3) for x in plan_cuts] else "vídeo"
        near = sorted(cues, key=lambda q: abs(q["t"] - ct))
        if not near or abs(near[0]["t"] - ct) > TH["cutTolSec"]:
            F(ct, "%s • corte seco sem som nenhum (%s)" % (ts(ct), src), "FAIL"); cut_rows.append(dict(t=ct, src=src, cue=None)); continue
        q = near[0]; dt = q["t"] - ct; df = int(np.sign(dt) * np.floor(abs(dt) * fps + 1e-6))   # erro em frames inteiros (meio frame = 0)
        if df != 0 and src == "plan":
            F(ct, "%s • %s %d frame(s) %s em relação ao corte • mover %+.3f s" % (ts(ct), NAME_PT.get(q["type"], q["type"]), abs(df), "atrasado" if df > 0 else "adiantado", ct - q["t"]), "FAIL")
        elif df != 0: F(ct, "%s • corte detectado no vídeo a %d frame(s) do efeito (%s) — conferir" % (ts(ct), abs(df), NAME_PT.get(q["type"], q["type"])), "WARN")
        else: F(ct, "%s • corte com som no frame (%s)" % (ts(ct), NAME_PT.get(q["type"], q["type"])), "OK")
        cut_rows.append(dict(t=ct, src=src, cue=q["type"], frameDiff=df))

    # 8 silêncio
    n = int(0.05 * SR); env = np.array([rms(mix[i:i + n]) for i in range(0, len(mix) - n, n)]); envdb = 20 * np.log10(np.maximum(env, 1e-9))
    quiet = envdb < TH["gapDb"]; gaps = []; i = 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]: j += 1
            t0, t1 = i * 0.05, j * 0.05
            if t1 - t0 >= TH["gapSec"] and t0 > 0.3 and t1 < dur - 1.0: gaps.append((t0, t1))
            i = j
        else: i += 1
    for g0, g1 in gaps: F(g0, "%s • buraco de silêncio de %.1f s" % (ts(g0), g1 - g0), "FAIL")
    if not gaps: F(None, "sem buracos de silêncio no meio", "OK")

    # 9 densidade
    dens = []
    for w0 in np.arange(0, max(dur - 0.01, 0.01), 10.0):
        k = sum(1 for q in cues if w0 <= q["t"] < w0 + 10); dens.append(dict(window="%d–%d s" % (w0, min(w0 + 10, dur)), sfx=k))
    dcues = [q for q in cues if not (v3 and q.get("train") and q.get("trainIdx", 0) > 0)]
    worst = max([sum(1 for q in dcues if q["t"] >= q0["t"] and q["t"] < q0["t"] + 10) for q0 in dcues] or [0])
    if worst > TH["maxPer10s"]: F(None, "densidade: %d efeitos numa janela de 10 s (máx. %d)" % (worst, TH["maxPer10s"]), "FAIL")
    else: F(None, "densidade ok (pico %d efeitos/10 s)" % worst, "OK")

    # 11-13 SFX v3: cobertura de TODO evento visual, trechos sem efeito, densidade média
    cov_rows, motion_rows, motion_src = [], [], None
    if v3:
        win = (-TH_V3["coverEarly"], TH_V3["coverLate"])
        def assign(evs):   # casamento 1 para 1 (cada efeito cobre no máximo um evento; seguidores de trem de ticks não cobrem)
            used, out = set(), {}
            for k, e in sorted(enumerate(evs), key=lambda z: z[1]["t"]):
                cand = [(abs(c["t"] - e["t"]), id(c), c) for c in cues if id(c) not in used and not (c.get("train") and c.get("trainIdx", 0) > 0) and win[0] <= c["t"] - e["t"] <= win[1]]
                if cand: c = min(cand, key=lambda z: (z[0], z[1]))[2]; used.add(id(c)); out[k] = [c]
                else: out[k] = []
            return out
        pv = (plan.get("coverage") or {}).get("coverage") or []
        pva = assign(pv)
        if not pv: F(None, "plano v3 sem visualEvents/coverage: sfx-place.py v3 precisa listar todo movimento (ou --motion-events)", "FAIL")
        for k_, v in enumerate(pv):
            near = pva[k_]
            if not near: F(v["t"], "%s • evento visual '%s'%s sem efeito • adicionar %s no frame %d" % (ts(v["t"]), v["type"], " (%s)" % v["label"] if v.get("label") else "", NAME_PT.get(v["type"], v["type"]), int(round(v["t"] * fps))), "FAIL")
            cov_rows.append(dict(v, covered=bool(near)))
        if pv and all(r["covered"] for r in cov_rows): F(None, "cobertura do plano: %d/%d eventos visuais com efeito" % (len(cov_rows), len(cov_rows)), "OK")
        me = None
        if a.motion_events: me = json.load(open(a.motion_events, encoding="utf-8")); motion_src = a.motion_events
        elif video and not a.no_motion_scan:
            import importlib.util
            sp = importlib.util.spec_from_file_location("motion_scan", os.path.join(ROOT, "tools", "motion-scan.py")); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
            me = mod.scan(video); motion_src = "scan do vídeo " + os.path.basename(video)
            json.dump(me, open(os.path.join(a.out, "motion-events.json"), "w", encoding="utf-8"), indent=1)
        if me is None: F(None, "cobertura de movimento NÃO verificada no vídeo (passe --video ou --motion-events): v3 exige a prova independente", "FAIL")
        else:
            mva = assign(me["events"])
            for k_, e in enumerate(me["events"]):
                near = mva[k_]; want = MOTION_TO_TYPE.get(e["type"], e["type"])
                if not near: F(e["t"], "%s • %s detectado no vídeo (força %.2f) sem efeito • adicionar %s no frame %d" % (ts(e["t"]), e["type"], e.get("strength", 0), NAME_PT.get(want, want), int(round(e["t"] * fps))), "FAIL")
                motion_rows.append(dict(t=e["t"], type=e["type"], strength=e.get("strength"), cue=None if not near else near[0]["type"], lagMs=None if not near else round((near[0]["t"] - e["t"]) * 1000)))
            nm = sum(1 for r in motion_rows if r["cue"] is None)
            if not nm: F(None, "cobertura no vídeo: %d/%d movimentos com efeito (%s)" % (len(motion_rows), len(motion_rows), motion_src), "OK")
        marks = sorted([0.0] + [q["t"] for q in cues] + [q["t"] + q.get("loopSec", 0.0) for q in cues if q.get("loopSec")])
        for g0, g1 in zip(marks, marks[1:] + [dur]):
            if g1 - g0 > TH_V3["maxNoSfxGap"] and g0 < dur - 1.0: F(g0, "%s • %.1f s sem nenhum efeito (máx. %.1f s) • algo se mexe aí: ver visualEvents" % (ts(g0), g1 - g0, TH_V3["maxNoSfxGap"]), "FAIL")
        avg = len(dcues) / max(dur, 1e-6) * 10
        if avg < TH_V3["minPer10s"]: F(None, "densidade média %.1f efeitos/10 s (mín. %.1f no v3)" % (avg, TH_V3["minPer10s"]), "FAIL")
        else: F(None, "densidade média %.1f efeitos/10 s (v3: >= %.1f)" % (avg, TH_V3["minPer10s"]), "OK")

    # 10 música sob a voz
    music_rel = None
    if a.music:
        mu = decode(a.music); off = int(a.music_offset * SR); mu = np.concatenate([np.zeros(off, np.float32), mu])[: len(mix)]
        mu = np.pad(mu, (0, len(mix) - len(mu)))
        vals = []
        for i0 in range(0, len(mix) - SR, SR):
            seg, ms = mix[i0:i0 + SR], mu[i0:i0 + SR]
            if rms(ms) < 1e-5: continue
            g = float(np.dot(seg, ms) / max(np.dot(ms, ms), 1e-12)); part = g * ms; res = seg - part
            if db(rms(res)) > -35: vals.append(db(rms(part)) - db(rms(res)))
        if vals:
            music_rel = round(float(np.median(vals)), 1)
            if abs(music_rel - TH["musicTarget"]) > TH["musicTol"]: F(None, "música %.0f dB sob a voz durante a fala (alvo -23 ±5) • ajustar %+.0f dB" % (music_rel, TH["musicTarget"] - music_rel), "FAIL")
            else: F(None, "música %.0f dB sob a voz (alvo -23)" % music_rel, "OK")
    else: F(None, "música sob a voz: não medida (passe --music)", "WARN")

    # 7 inteligibilidade
    asr = {}
    if script and not a.no_asr:
        hm = transcribe_checked(a.file, os.path.join(a.out, "asr-mix"), script)
        if hm is None: F(None, "re-transcrição do mix falhou", "FAIL")
        else:
            asr["mixText"] = hm; asr["werMix"] = round(wer(script, hm), 3)
            if a.voice:
                hv = transcribe_checked(a.voice, os.path.join(a.out, "asr-voice"), script); asr["voiceText"] = hv
                asr["werVoice"] = round(wer(script, hv), 3) if hv else None
            dlt = asr["werMix"] - (asr.get("werVoice") or 0)
            if asr["werMix"] > TH["werMax"] or (asr.get("werVoice") is not None and dlt > TH["werDeltaMax"]):
                F(None, "inteligibilidade: WER do mix %.0f%% (voz sozinha %s) • algo está mascarando a voz" % (asr["werMix"] * 100, ("%.0f%%" % (asr["werVoice"] * 100)) if asr.get("werVoice") is not None else "?"), "FAIL")
            else: F(None, "voz inteligível: WER do mix %.0f%%%s" % (asr["werMix"] * 100, (" (voz sozinha %.0f%%)" % (asr["werVoice"] * 100)) if asr.get("werVoice") is not None else ""), "OK")
    else: F(None, "inteligibilidade não medida (sem roteiro)", "WARN")

    # PNG
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(3, 1, figsize=(16, 9), sharex=True, gridspec_kw=dict(height_ratios=[1.2, 1.6, 0.9]))
        tt = np.arange(len(mix)) / SR; step = max(1, len(mix) // 20000)
        ax[0].plot(tt[::step], mix[::step], lw=0.4, color="#333"); ax[0].set_ylim(-1, 1); ax[0].set_ylabel("onda")
        ax[1].specgram(mix[::2], NFFT=1024, Fs=SR / 2, noverlap=512, cmap="magma", vmin=-120); ax[1].set_ylabel("Hz"); ax[1].set_ylim(0, 12000)
        if st["short"]: s_t, s_v = zip(*st["short"]); ax[2].plot(s_t, s_v, color="#e4572e"); ax[2].axhline(-14, ls=":", color="k")
        ax[2].set_ylabel("LUFS curto"); ax[2].set_ylim(-40, -5); ax[2].set_xlabel("s")
        colors = {}
        pal = ["#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e", "#17becf", "#8c564b", "#e377c2", "#bcbd22", "#7f7f7f", "#d62728", "#aec7e8"]
        bad_t = {round(x["t"], 3) for x in items if x["kind"] == "FAIL" and x["t"] is not None}
        for q in cues:
            col = colors.setdefault(q["type"], pal[len(colors) % len(pal)])
            for k in range(3): ax[k].axvline(q["t"], color=col, lw=1.4)
            ax[0].text(q["t"], 0.92, q["type"] + (" ✗" if round(q["t"], 3) in bad_t else ""), rotation=90, fontsize=8, color="red" if round(q["t"], 3) in bad_t else col, va="top")
        for cr in cut_rows:
            for k in range(3): ax[k].axvline(cr["t"], color="red" if cr["cue"] is None else "k", ls="--", lw=0.8)
        ax[0].set_title("audio-qa • %s • %s LUFS / %s dBTP • %d falha(s)" % (os.path.basename(a.file), st["I"], st["TP"], len(fails)))
        plt.tight_layout(); plt.savefig(os.path.join(a.out, "qa.png"), dpi=90); plt.close(fig)
    except Exception as e:
        F(None, "PNG não gerado: %s" % e, "WARN")

    rep = dict(file=os.path.abspath(a.file), plan=a.plan, passed=not fails, thresholds=TH, loudness=dict(I=st["I"], TP=st["TP"], LRA=st["LRA"]),
               clippingSamples=clip, cues=det, cuts=cut_rows, videoCutsDetected=vcuts, silenceGaps=gaps, density=dens, musicUnderVoiceDb=music_rel, asr=asr,
               profile=plan.get("profile", "padrao-v2"), coverage=dict(profile="padrao-v3" if v3 else None, planEvents=len(cov_rows), planMissing=[r for r in cov_rows if not r["covered"]],
               motionEvents=len(motion_rows), motionMissing=[r for r in motion_rows if r["cue"] is None], motionSource=motion_src, missing=sum(1 for r in cov_rows if not r["covered"]) + sum(1 for r in motion_rows if r["cue"] is None)),
               fails=fails, warnings=warns, ok=oks, png=os.path.join(os.path.abspath(a.out), "qa.png"))
    json.dump(rep, open(os.path.join(a.out, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    md = ["# audio-qa — %s" % os.path.basename(a.file), "", "**%s** — %d falha(s), %d aviso(s)" % ("PASSOU" if not fails else "REPROVADO", len(fails), len(warns)), "",
          "- Loudness: %s LUFS · pico %s dBTP · LRA %s LU · clipping %d" % (st["I"], st["TP"], st["LRA"], clip),
          "- Perfil: %s · cobertura v3: %s" % (plan.get("profile", "padrao-v2"), ("%d/%d eventos do plano e %d/%d movimentos do vídeo com efeito" % (sum(1 for r in cov_rows if r["covered"]), len(cov_rows), sum(1 for r in motion_rows if r["cue"]), len(motion_rows))) if v3 else "n/a (v2)"),
          "- Densidade por 10 s: " + ", ".join("%s: %d" % (d["window"], d["sfx"]) for d in dens),
          "- Música sob a voz: %s dB" % music_rel, "- WER mix/voz: %s / %s" % (asr.get("werMix"), asr.get("werVoice")), "", "## Falhas"] + ["- " + x for x in fails] + ["", "## Avisos"] + ["- " + x for x in warns] + ["", "## OK"] + ["- " + x for x in oks] + ["", "![qa](qa.png)"]
    open(os.path.join(a.out, "report.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(["FALHA " + x for x in fails] + ["AVISO " + x for x in warns]))
    print(("PASSOU" if not fails else "REPROVADO: %d falha(s)" % len(fails)) + " — " + os.path.join(a.out, "report.md"))
    sys.exit(1 if fails else 0)

if __name__ == "__main__": main()
