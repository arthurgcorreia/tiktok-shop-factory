#!/usr/bin/env python3
"""Construtor padrão de edits Aura Drop Phonk (AGENTS.md › 2.5).

A música conduz a edição: gera o mapa de batidas, ataques e drop e coloca cortes,
flashes, tremores, zooms e speed ramps nas batidas. O áudio final é somente a música.
UM único texto fixo centralizado: TikTok Sans Bold, branco com contorno preto.

Uso:
  python tools/aura-drop-edit.py plan entrada.json --out work/<slug>
  python tools/aura-drop-edit.py render entrada.json --out work/<slug>
  python tools/aura-drop-edit.py beats musica.mp3 --out beat-map.json
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import subprocess
import sys
import tempfile

import numpy as np

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from tsf import aura_rules as R  # noqa: E402

DEFAULT_FONT = REPO / "assets" / "fonts" / "TikTokSans" / "TikTokSans-Bold.ttf"
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, **kw)
    if p.returncode:
        err = p.stderr.decode("utf-8", "replace") if isinstance(p.stderr, bytes) else p.stderr
        raise RuntimeError(f"comando falhou ({cmd[0]}): {err[-3000:]}")
    return p


def _beat_skill():
    path = REPO / "skills" / "video-editing" / "beat-synced-edit" / "beat_map.py"
    spec = importlib.util.spec_from_file_location("aura_beat_synced_edit", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def media_duration(path):
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)], text=True)
    return float(p.stdout.strip())


def nearest(t, beats):
    if not len(beats):
        raise ValueError("nenhuma batida detectada na música")
    i = int(np.searchsorted(beats, t))
    candidates = [j for j in (i - 1, i) if 0 <= j < len(beats)]
    return float(beats[min(candidates, key=lambda j: abs(beats[j] - t))])


def analyze_beats(audio_path: str, duration: float | None = None, offset: float = 0.0, fps: float = 30):
    """Mapa de batidas da skill beat-synced-edit + ataques e drop com librosa.

    Todos os tempos são relativos ao início do trecho usado, isto é, ao início do vídeo.
    """
    import librosa

    if offset < 0:
        raise ValueError("musicOffset não pode ser negativo")
    y, sr = librosa.load(str(audio_path), sr=22050, mono=True, offset=offset, duration=duration)
    if len(y) == 0 or float(np.max(np.abs(y))) < 1e-5:
        raise ValueError("música vazia ou silenciosa: não foi possível detectar batidas")
    actual = float(len(y) / sr)
    with tempfile.TemporaryDirectory(prefix="aura-beats-") as tmp:
        source = str(audio_path)
        if offset or duration is not None:
            import soundfile as sf
            source = os.path.join(tmp, "trecho.wav")
            sf.write(source, y, sr)
        with contextlib.redirect_stdout(__import__("io").StringIO()):
            mapped = _beat_skill().analyze_audio(source, hop_length=512, segment_duration=min(15.0, actual))

    hop = 256
    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    onset_times = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, hop_length=hop, units="time", backtrack=False)
    onsets = [float(t) for t in np.atleast_1d(onset_times)]

    # Refina cada batida pelo ataque real mais próximo, sem trocar a grade por subdivisões.
    beats = []
    period = 60.0 / mapped["tempo"] if mapped.get("tempo") else 0.5
    window = min(0.06, period * 0.2)
    for b in mapped["beats"]:
        b = float(b)
        if onsets:
            o = min(onsets, key=lambda x: abs(x - b))
            if abs(o - b) <= window:
                b = o
        if 0 <= b < actual and (not beats or b - beats[-1] > 0.05):
            beats.append(round(b, 4))
    if len(beats) < 2:
        raise ValueError("a música não tem batidas suficientes para montar o edit")

    # Introduções mais baixas podem ficar sem batidas detectadas. Completa a grade
    # seguindo o andamento real e alinha cada ponto a um ataque quando existir.
    tempo_bpm = float(mapped.get("tempo") or 0)
    period = float(np.median(np.diff(beats)))
    extended = list(beats)

    def grid_point(t):
        if onsets:
            o = min(onsets, key=lambda z: abs(z - t))
            if abs(o - t) <= min(0.06, period * 0.2):
                return o
        return t

    def audible(t):
        a = int(max(0, t - 0.1) * sr)
        b = int(min(actual, t + 0.25) * sr)
        return b > a and float(np.sqrt(np.mean(y[a:b] ** 2))) > 1e-4

    first = beats[0]
    t = first - period
    prefix = []
    while t >= -0.015:
        tt = max(0.0, grid_point(t))
        if audible(tt):
            prefix.append(round(tt, 4))
        t -= period
    suffix = []
    t = beats[-1] + period
    while t < actual:
        tt = grid_point(t)
        if tt < actual and audible(tt):
            suffix.append(round(tt, 4))
        t += period
    middle = []
    for a, b in zip(beats, beats[1:]):
        gap = b - a
        n = int(round(gap / period))
        if n >= 2 and gap > period * 1.6:
            for j in range(1, n):
                tt = grid_point(a + gap * j / n)
                if audible(tt):
                    middle.append(round(tt, 4))
    beats = []
    for b in sorted(prefix + extended + middle + suffix):
        if not beats or b - beats[-1] > max(0.05, period * 0.35):
            beats.append(b)

    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop)) ** 2
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    bass = np.sqrt(np.mean(S[(freqs >= 30) & (freqs <= 180)], axis=0))
    total = np.sqrt(np.mean(S, axis=0))
    times = librosa.times_like(bass, sr=sr, hop_length=hop)
    bass = bass / (float(np.max(bass)) + 1e-9)
    total = total / (float(np.max(total)) + 1e-9)

    def avg(arr, a, b):
        sel = arr[(times >= a) & (times < b)]
        return float(np.mean(sel)) if len(sel) else 0.0

    candidates = [i for i, b in enumerate(beats) if 0.28 * actual <= b <= 0.88 * actual]
    if not candidates:
        candidates = list(range(1, len(beats)))
    best, best_score = None, -1e18
    look = min(2.0, max(0.5, actual * 0.1))
    for i in candidates:
        b = beats[i]
        before_b, after_b = avg(bass, max(0, b - look), b), avg(bass, b, min(actual, b + look))
        before_t, after_t = avg(total, max(0, b - look), b), avg(total, b, min(actual, b + look))
        idx = min(len(onset_env) - 1, int(round(b * sr / hop)))
        attack = float(onset_env[idx] / (np.max(onset_env) + 1e-9))
        score = 0.65 * (after_b - before_b) + 0.35 * (after_t - before_t) + 0.08 * attack
        if score > best_score:
            best, best_score = i, score
    if best is None:
        raise ValueError("não foi possível detectar o drop da música")

    return {
        "bpm": round(float(mapped["tempo"]), 2),
        "fps": fps,
        "duration": round(actual, 4),
        "musicOffset": round(float(offset), 4),
        "dropTime": beats[best],
        "beats": beats,
        "onsets": [round(o, 4) for o in onsets if 0 <= o < actual],
        "source": "skills/video-editing/beat-synced-edit/beat_map.py + librosa",
    }


def render_tiktok_classic_overlay(text: str, out_png: str, font_path: str = str(DEFAULT_FONT),
                                  width: int = 1080, height: int = 1920,
                                  font_size: int = 70, stroke_width: int = 9,
                                  max_line_chars: int = 22):
    """Renderiza o texto fixo centralizado no estilo Classic do TikTok (branco + contorno preto)."""
    from PIL import Image, ImageDraw, ImageFont
    import textwrap

    errs = R.text_errors(text)
    if errs:
        raise ValueError("; ".join(errs))
    if not os.path.isfile(font_path):
        raise FileNotFoundError(f"Fonte TikTok Sans não encontrada: {font_path}")

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(font_path, font_size)

    raw_lines = []
    for part in text.strip().split("\n"):
        wrapped = textwrap.wrap(part.strip(), width=max_line_chars) or [part.strip()]
        raw_lines.extend(wrapped)

    line_heights = []
    line_widths = []
    for line in raw_lines:
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width)
        line_widths.append(bbox[2] - bbox[0])
        line_heights.append(bbox[3] - bbox[1])

    gap = int(font_size * 0.24)
    total_h = sum(line_heights) + gap * max(0, len(raw_lines) - 1)
    y = (height - total_h) // 2

    for line, lw, lh in zip(raw_lines, line_widths, line_heights):
        x = (width - lw) // 2
        # Slight crisp dark shadow for extra legibility + TikTok Classic black outline
        draw.text((x, y + 3), line, font=font, fill=(0, 0, 0, 140),
                  stroke_width=stroke_width + 2, stroke_fill=(0, 0, 0, 140))
        draw.text((x, y), line, font=font, fill=(255, 255, 255, 255),
                  stroke_width=stroke_width, stroke_fill=(0, 0, 0, 255))
        y += lh + gap

    img.save(out_png)
    return {
        "centeredText": text.strip(),
        "fontFamily": "TikTok Sans Bold",
        "fontFile": os.path.relpath(font_path, REPO) if os.path.abspath(font_path).startswith(str(REPO)) else font_path,
        "textColor": "#FFFFFF",
        "strokeColor": "#000000",
        "strokeWidth": stroke_width,
        "fixedCenter": True,
        "singleOverlay": True,
        "noProductExplanation": True,
    }


def cc_filter_chain(preset: str = "aura-dark") -> str:
    """Filtro CC forte padrão Aura Drop (referência visual facas-laminas-caos-aura-v1)."""
    if preset == "aura-dark":
        return (
            "eq=contrast=1.24:brightness=-0.045:saturation=0.72:gamma=0.92,"
            "colorbalance=rs=-0.06:gs=0.01:bs=0.09:rm=-0.04:gm=0.0:bm=0.05:rh=0.02:gh=0.01:bh=-0.02,"
            "unsharp=5:5:0.85:5:5:0.0,"
            "vignette=PI/3.4"
        )
    if preset == "product-crisp":
        return (
            "eq=contrast=1.18:brightness=-0.02:saturation=1.08:gamma=0.96,"
            "colorbalance=rs=-0.03:gs=0.0:bs=0.04:rh=0.03:gh=0.02:bh=-0.01,"
            "unsharp=5:5:0.95:5:5:0.0,"
            "vignette=PI/4.2"
        )
    raise ValueError(f"preset desconhecido: {preset}")


def _resolve(value, base):
    p = pathlib.Path(str(value))
    if p.is_absolute():
        return p
    local = pathlib.Path(base) / p
    if local.exists():
        return local
    return REPO / p if (REPO / p).exists() else local


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _clip(c):
    if isinstance(c, str):
        return {"file": c}
    if not isinstance(c, dict) or not c.get("file"):
        raise ValueError("cada clipe precisa indicar o arquivo em 'file'")
    return dict(c)


def _default_cuts(bm):
    beats, drop, dur = bm["beats"], bm["dropTime"], bm["duration"]
    di = min(range(len(beats)), key=lambda i: abs(beats[i] - drop))
    period = 60.0 / bm["bpm"] if bm.get("bpm") else float(np.median(np.diff(beats)))

    def stride(target):
        # Escolhe 1, 2, 4... batidas conforme o andamento da faixa.
        n = 1
        while n * period < target * 0.75 and n < 8:
            n *= 2
        return n

    cuts = {di}
    # Antes do drop, constrói a contagem a partir do próprio drop.
    pre = stride(1.4)
    i = di - pre
    while i >= 0 and beats[i] >= 0.45:
        cuts.add(i)
        i -= pre
    post = stride(0.7)
    i = di + post
    step_no = 0
    while i < len(beats) and beats[i] <= dur - 0.35:
        cuts.add(i)
        step_no += 1
        # Alterna momentos mais rápidos e mais longos seguindo a música.
        nxt = post if (step_no // 4) % 2 == 0 else min(8, post * 2)
        i += nxt
    return sorted(cuts)


def _speed_or_default_effects(bm, cuts, shots_starts):
    beats, drop, fps = bm["beats"], bm["dropTime"], bm["fps"]
    idx = {round(b, 4): i for i, b in enumerate(beats)}
    effects = []

    def add(kind, t, end=None):
        e = {"type": kind, "t": round(float(t), 6)}
        if end is not None:
            e["end"] = round(float(end), 6)
        frame = int(round(t * fps))
        e["frame"] = frame
        effects.append(e)

    di = min(range(len(beats)), key=lambda i: abs(beats[i] - drop))
    add("flash", drop)
    add("shake", drop)
    add("zoom", drop)
    add("chromatic-aberration", drop)

    ordered = sorted(shots_starts)
    for n, start in enumerate(ordered):
        end = ordered[n + 1] if n + 1 < len(ordered) else bm["duration"]
        inside = [b for b in beats if start - 1e-6 <= b < end - 1e-6]
        if n > 0 and abs(start - drop) > 1e-6:
            nearest_b = nearest(start, beats)
            bi = idx.get(round(nearest_b, 4), 0)
            kind_cycle = bi % 3
            if start > drop and (bi - di) % 8 == 0:
                add("flash", nearest_b)
            if kind_cycle == 0:
                add("zoom", nearest_b)
            elif kind_cycle == 1:
                add("shake", nearest_b)
            else:
                add("zoom", nearest_b)
        # Speed ramp dentro das cenas de vídeo, começando e terminando em batidas.
        shot = bm.get("_shots", [])
        is_video = shot[n].get("media") == "video" if n < len(shot) else True
        if is_video:
            for j, b in enumerate(inside):
                following = next((x for x in beats if x > b + 1e-6), None)
                if following is not None and following <= end + 1e-6 and (j == 0 or abs(b - drop) < 1e-6):
                    if b == 0 and abs(nearest(0, beats)) > 1.0 / fps:
                        continue
                    if n % 2 == 0 or abs(b - drop) < 1e-6:
                        add("speed-ramp", b, following)
                    break
    effects.sort(key=lambda e: (e["t"], e["type"]))
    unique = []
    for e in effects:
        if e not in unique:
            unique.append(e)
    return unique


def build_timeline(spec, base=".", beat_map=None):
    """Gera por padrão uma timeline inteiramente alinhada à música."""
    forbidden = R.scan_audio_metadata(spec, "entrada")
    if forbidden:
        raise ValueError("Aura Drop é somente música; remova efeitos sonoros/voz: " + ", ".join(forbidden))
    track = R.find_track(track_id=spec.get("trackId"), audio_url=spec.get("audioUrl"))
    if not track:
        raise ValueError("escolha trackId de config/aura_phonk_tracks.json")
    if spec.get("audioUrl") and spec["audioUrl"] != track["audioUrl"]:
        raise ValueError("audioUrl não corresponde ao trackId escolhido")
    errs = R.text_errors(spec.get("text"))
    if errs:
        raise ValueError("; ".join(errs))
    if not spec.get("music"):
        raise ValueError("informe o arquivo da música em 'music'")
    music = _resolve(spec["music"], base)
    fps = int(spec.get("fps", 30))
    if fps not in (24, 25, 30, 50, 60):
        raise ValueError("fps deve ser 24, 25, 30, 50 ou 60")
    offset = float(spec.get("musicOffset", 0) or 0)
    available = media_duration(music) - offset
    requested = float(spec.get("duration") or min(available, 20.0))
    if requested <= 0 or requested > available + 0.02:
        raise ValueError(f"duração inválida: pedido {requested:.2f} s, música disponível {available:.2f} s")
    frames_total = int(math.floor(min(requested, available) * fps + 1e-6))
    duration = frames_total / fps
    bm = dict(beat_map or analyze_beats(str(music), duration=duration, offset=offset, fps=fps))
    bm["duration"] = round(duration, 6)
    bm["fps"] = fps
    # Remove batidas cujo frame cairia depois do último frame do vídeo.
    bm["beats"] = [b for b in bm["beats"] if int(round(b * fps)) < frames_total]
    bm["musicSha256"] = _sha256(music)
    beats = bm["beats"]

    if spec.get("dropTime") is not None:
        bm["dropTime"] = nearest(float(spec["dropTime"]), beats)
    drop = float(bm["dropTime"])
    if not 0.28 <= drop / duration <= 0.88:
        raise ValueError("o drop precisa ficar entre 28% e 88% do vídeo; ajuste musicOffset ou duration")

    def frame_time(t):
        b = nearest(float(t), beats)
        return round(round(b * fps) / fps, 6)

    clips = [_clip(c) for c in spec.get("clips") or []]
    hero = [_clip(c) for c in spec.get("heroClips") or []] + [c for c in clips if c.get("role", "hero") == "hero"]
    product = [_clip(c) for c in spec.get("productClips") or []] + [c for c in clips if c.get("role") == "product"]
    if not hero or not product:
        raise ValueError("informe heroClips (cena de aura) e productClips (mídia real do produto)")
    for c in hero + product:
        c["file"] = str(_resolve(c["file"], base).resolve())

    if "cuts" in spec:
        if not isinstance(spec["cuts"], list):
            raise ValueError("cuts precisa ser uma lista de tempos em segundos")
        requested_cuts = [R.event_time(c) for c in spec["cuts"]]
        if any(t is None for t in requested_cuts):
            raise ValueError("cuts contém tempo inválido")
        cut_values = [float(t) for t in requested_cuts if float(t) > 0]
    else:
        cut_values = [beats[i] for i in _default_cuts(bm)]
    cut_values.append(drop)
    cuts = sorted(set(frame_time(t) for t in cut_values))
    cuts = [c for c in cuts if 0 < c < duration]
    drop_frame_time = frame_time(drop)

    starts = [0.0] + cuts
    shots = []
    hi = pi = 0
    use_count = {}
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else duration
        is_product = start >= drop_frame_time - 1e-6
        if is_product:
            c = product[pi % len(product)]
            pi += 1
        else:
            c = hero[hi % len(hero)]
            hi += 1
        shot = {
            "start": round(start, 6),
            "end": round(end, 6),
            "startFrame": int(round(start * fps)),
            "endFrame": int(round(end * fps)),
            "file": c["file"],
            "role": "product" if is_product else "hero",
            "media": "image" if pathlib.Path(c["file"]).suffix.lower() in IMAGE_EXT else "video",
            "sourceStart": float(c.get("start", 0) or 0),
        }
        if c.get("source"):
            shot["source"] = c["source"]
        repeat = use_count.get(c["file"], 0)
        use_count[c["file"]] = repeat + 1
        shot["repeat"] = repeat
        shots.append(shot)

    if "effects" in spec:
        effects = []
        for e in spec["effects"]:
            t = R.event_time(e)
            kind = R.effect_type(e)
            if t is None or kind not in R.EFFECT_TYPES:
                raise ValueError(f"efeito visual inválido: {e}")
            out = {"type": kind, "t": frame_time(t), "frame": int(round(frame_time(t) * fps))}
            if kind == "speed-ramp":
                later = [b for b in beats if frame_time(b) > out["t"] + 1e-6]
                end_t = e.get("end")
                if end_t is not None:
                    snapped = frame_time(end_t)
                    if snapped <= out["t"] and later:
                        snapped = frame_time(later[0])
                    out["end"] = snapped
                elif later:
                    out["end"] = frame_time(later[0])
            effects.append(out)
        effects.sort(key=lambda e: e["t"])
    else:
        temp = dict(bm)
        temp["_shots"] = shots
        effects = _speed_or_default_effects(temp, cuts, starts)
        for e in effects:
            e["t"] = frame_time(e["t"])
            e["frame"] = int(round(e["t"] * fps))
            if "end" in e:
                e["end"] = frame_time(e["end"])

    timeline = {"fps": fps, "duration": round(duration, 6), "cuts": cuts, "effects": effects, "shots": shots}
    audio = {
        "mode": "music-only",
        "trackId": track["id"],
        "track": track["title"],
        "artist": track["artist"],
        "layers": [{"type": "music", "file": str(music.resolve()), "sha256": bm["musicSha256"]}],
        "processing": ["normalization", "fade-in", "fade-out"],
    }
    meta = {
        "editFormat": "drop-aura",
        "audioUrl": track["audioUrl"],
        "audioLabel": track["audioLabel"],
        "voice": {"narration": False, "voiceId": None, "model": None},
        "audio": audio,
        "beatMap": bm,
        "auraTimeline": timeline,
        "productRevealPct": round(drop_frame_time / duration, 6),
    }
    errors = R.check_beats(bm, timeline)
    if errors:
        raise ValueError("; ".join(errors))
    return meta


def prepare_audio(meta, out_wav):
    """Somente a música: recorte, ganho constante para normalizar o volume e fades."""
    import soundfile as sf
    import pyloudnorm as pyln

    bm = meta["beatMap"]
    src = meta["audio"]["layers"][0]["file"]
    dur = float(bm["duration"])
    sr = 48000
    p = run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{bm.get('musicOffset', 0):.6f}", "-i", src,
             "-t", f"{dur:.6f}", "-map", "0:a:0", "-vn", "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"])
    x = np.frombuffer(p.stdout, dtype=np.float32).reshape(-1, 2).copy()
    target = int(round(dur * sr))
    if len(x) < target:
        x = np.pad(x, ((0, target - len(x)), (0, 0)))
    x = x[:target]
    fin = min(int(0.03 * sr), target // 4)
    fout = min(int(0.35 * sr), target // 4)
    if fin:
        x[:fin] *= np.linspace(0, 1, fin, dtype=np.float32)[:, None]
    if fout:
        x[-fout:] *= np.linspace(1, 0, fout, dtype=np.float32)[:, None]
    measured = float(pyln.Meter(sr).integrated_loudness(x))
    if not math.isfinite(measured):
        raise ValueError("não foi possível medir o volume da música")
    x *= float(10 ** ((-14.0 - measured) / 20.0))
    peak = float(np.max(np.abs(x))) if len(x) else 0
    sf.write(out_wav, x, sr, subtype="FLOAT")
    # Limita apenas picos acima do teto, preservando o restante da música.
    if peak > 10 ** (-1.8 / 20):
        tmp = str(out_wav) + ".limit.wav"
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(out_wav),
             "-af", "alimiter=limit=0.79:attack=5:release=50:level=false:latency=true",
             "-c:a", "pcm_f32le", tmp])
        os.replace(tmp, out_wav)
        y, _ = sf.read(out_wav, dtype="float32", always_2d=True)
        loud = float(pyln.Meter(sr).integrated_loudness(y))
        if math.isfinite(loud):
            y *= float(10 ** ((-14.0 - loud) / 20.0))
            pk = float(np.max(np.abs(y)))
            ceiling = 10 ** (-1.5 / 20)
            if pk > ceiling:
                y *= ceiling / pk
            sf.write(out_wav, y, sr, subtype="FLOAT")


class ClipReader:
    def __init__(self, shot, width, height):
        import cv2
        self.cv2 = cv2
        self.shot = shot
        self.w, self.h = width, height
        self.cap = None
        self.current = None
        self.index = -1
        if shot["media"] == "image":
            from PIL import Image, ImageOps
            im = ImageOps.exif_transpose(Image.open(shot["file"])).convert("RGB")
            self.still = self._cover(cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR))
        else:
            self.cap = cv2.VideoCapture(shot["file"])
            if not self.cap.isOpened():
                raise ValueError(f"não foi possível abrir o clipe: {shot['file']}")
            self.fps = float(self.cap.get(cv2.CAP_PROP_FPS) or 30)
            count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            self.total = count
            self.start = float(shot.get("sourceStart", 0))
            if count > 0:
                self.start_idx = min(max(0, int(round(self.start * self.fps))), count - 1)
                if shot.get("repeat"):
                    # Ao repetir um clipe, tenta avançar para outro trecho da mesma fonte.
                    shift = int(round(shot["repeat"] * 1.5 * self.fps))
                    self.start_idx = (self.start_idx + shift) % count
            else:
                self.start_idx = 0

    def _cover(self, frame):
        cv2 = self.cv2
        h, w = frame.shape[:2]
        scale = max(self.w / w, self.h / h)
        nw, nh = max(self.w, int(round(w * scale))), max(self.h, int(round(h * scale)))
        resized = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
        x, y = (nw - self.w) // 2, (nh - self.h) // 2
        return resized[y:y + self.h, x:x + self.w]

    def get(self, t):
        if self.cap is None:
            return self.still
        cv2 = self.cv2
        idx = self.start_idx + int(math.floor(max(0, t) * self.fps + 1e-6))
        if self.total > 0:
            idx %= self.total
        if idx == self.index and self.current is not None:
            return self.current
        if self.index < 0 or idx < self.index or idx - self.index > 30:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            self.index = idx - 1
        while self.index < idx:
            ok, frame = self.cap.read()
            if not ok:
                if self.current is not None:
                    return self.current
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = self.cap.read()
                if not ok:
                    raise ValueError(f"clipe sem frames legíveis: {self.shot['file']}")
                self.current = self._cover(frame)
                self.index = idx
                return self.current
            self.index += 1
            if self.index == idx:
                self.current = self._cover(frame)
        return self.current

    def close(self):
        if self.cap is not None:
            self.cap.release()


def grade(frame, role, vignette):
    """Filtro CC forte; o produto recebe um ajuste um pouco mais fiel à cor original."""
    import cv2
    x = frame.astype(np.float32) / 255.0
    gray = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)[:, :, None]
    if role == "hero":
        x = gray + (x - gray) * 0.72
        x = (x - 0.5) * 1.24 + 0.455
        x[:, :, 0] *= 1.06   # azul
        x[:, :, 2] *= 0.95   # vermelho
    else:
        x = gray + (x - gray) * 1.08
        x = (x - 0.5) * 1.18 + 0.48
        x[:, :, 2] *= 1.02
    x *= vignette[:, :, None]
    return np.clip(x, 0, 1)


def render(spec, out_dir, base="."):
    import cv2
    from PIL import Image

    out = pathlib.Path(out_dir).resolve()
    # Não reaproveita uma pasta com efeitos sonoros antigos.
    meta = build_timeline(spec, base)
    if out.exists():
        dirty = []
        for p in out.rglob("*"):
            if p.is_file() and p.suffix.lower() in R.AUDIO_EXT and R._sfx_path(p.relative_to(out).as_posix()):
                dirty.append(p.relative_to(out).as_posix())
        if dirty:
            raise ValueError("pasta de saída contém efeitos sonoros antigos; use outra pasta: " + ", ".join(dirty[:5]))
    out.mkdir(parents=True, exist_ok=True)
    width, height = int(spec.get("width", 1080)), int(spec.get("height", 1920))
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValueError("width e height precisam ser pares e positivos")
    bm, tl = meta["beatMap"], meta["auraTimeline"]
    fps = bm["fps"]
    shots = tl["shots"]

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    radius = ((xx - width / 2) / (width / 2)) ** 2 + ((yy - height / 2) / (height / 2)) ** 2
    vignette = (1.0 - 0.28 * np.clip(radius / 2.0, 0, 1)).astype(np.float32)

    with tempfile.TemporaryDirectory(prefix="aura-render-", dir=str(out)) as tmp:
        tmp = pathlib.Path(tmp)
        overlay_png = tmp / "overlay.png"
        scale = width / 1080.0
        size = max(12, int(round(70 * scale)))
        overlay = render_tiktok_classic_overlay(
            spec["text"], str(overlay_png), width=width, height=height,
            font_size=size, stroke_width=max(2, int(round(9 * scale))), max_line_chars=22,
        )
        # Reduz a fonte se alguma linha ultrapassar a área útil.
        while size > 12:
            im = Image.open(overlay_png)
            box = im.getbbox()
            if box and box[0] >= width * 0.06 and box[2] <= width * 0.94:
                break
            size -= 2
            overlay = render_tiktok_classic_overlay(
                spec["text"], str(overlay_png), width=width, height=height,
                font_size=size, stroke_width=max(2, int(round(9 * scale * size / max(1, 70 * scale)))),
                max_line_chars=22,
            )
        ov = np.asarray(Image.open(overlay_png).convert("RGBA")).astype(np.float32) / 255.0
        ov_bgr = ov[:, :, [2, 1, 0]]
        alpha = ov[:, :, 3:4]
        meta["auraOverlay"] = overlay

        wav = tmp / "music.wav"
        prepare_audio(meta, wav)
        silent = tmp / "video.mp4"
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
               "-s", f"{width}x{height}", "-r", str(fps), "-i", "-", "-an",
               "-c:v", "libx264", "-preset", str(spec.get("preset", "medium")), "-crf", "18",
               "-profile:v", "high", "-pix_fmt", "yuv420p", str(silent)]
        errlog = open(tmp / "ffmpeg.log", "wb")
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=errlog)
        try:
            for shot in shots:
                reader = ClipReader(shot, width, height)
                src_t = 0.0
                try:
                    for f in range(shot["startFrame"], shot["endFrame"]):
                        t = f / fps
                        frame = reader.get(src_t)
                        x = grade(frame, shot["role"], vignette)
                        zoom = 1.0
                        dx = dy = 0.0
                        flash = 0.0
                        chroma = 0.0
                        speed = 1.0
                        for e in tl["effects"]:
                            ef = e["frame"]
                            if f < ef:
                                continue
                            age = (f - ef) / fps
                            kind = e["type"]
                            if kind == "speed-ramp":
                                end = float(e.get("end", e["t"]))
                                if e["t"] - 1e-6 <= t < end - 1e-6:
                                    progress = (t - e["t"]) / max(1e-6, end - e["t"])
                                    speed = 1.8 - 1.35 * progress
                                continue
                            if age >= 0.3:
                                continue
                            decay = math.exp(-age / 0.085)
                            if kind in ("flash", "exposure-flash", "white-flash"):
                                flash = max(flash, 0.55 * decay if age < 4.0 / fps else 0.0)
                            elif kind in ("zoom", "punch-in", "zoom-in", "zoom-out"):
                                zoom = max(zoom, 1.0 + 0.10 * decay)
                            elif kind in ("shake", "camera-shake"):
                                dx = math.sin(2 * math.pi * 17 * age + math.pi / 2) * 0.012 * width * decay
                                dy = math.cos(2 * math.pi * 13 * age) * 0.008 * height * decay
                                zoom = max(zoom, 1.035)
                            elif kind == "chromatic-aberration":
                                chroma = max(chroma, decay)
                        if zoom != 1.0 or dx or dy:
                            m = cv2.getRotationMatrix2D((width / 2, height / 2), 0, zoom)
                            m[0, 2] += dx
                            m[1, 2] += dy
                            # Garante margem para o tremor não mostrar bordas.
                            mshift = m
                            x = cv2.warpAffine(x, mshift, (width, height), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
                        if chroma > 0.05:
                            shift = int(round(chroma * width * 0.008))
                            if shift:
                                x = x.copy()
                                x[:, :, 0] = np.roll(x[:, :, 0], shift, axis=1)
                                x[:, :, 2] = np.roll(x[:, :, 2], -shift, axis=1)
                        if flash:
                            x = x * (1 - flash) + flash
                        # Texto fixo por cima de tudo: não treme, não muda de cor e não troca.
                        x = x * (1 - alpha) + ov_bgr * alpha
                        proc.stdin.write(np.clip(x * 255.0 + 0.5, 0, 255).astype(np.uint8).tobytes())
                        src_t += speed / fps
                finally:
                    reader.close()
            proc.stdin.close()
            code = proc.wait()
            if code:
                errlog.flush()
                raise RuntimeError("ffmpeg falhou: " + (tmp / "ffmpeg.log").read_text(errors="replace")[-3000:])
        except BaseException:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            raise
        finally:
            errlog.close()

        master = out / "video.mp4"
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(silent), "-i", str(wav),
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-ar", "48000", "-t", f"{bm['duration']:.6f}", "-movflags", "+faststart", str(master)])
        dur = float(bm["duration"])
        rate = min(1800, int(60000 / dur))
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(master),
             "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx264", "-preset", str(spec.get("preset", "medium")),
             "-crf", "24", "-maxrate", f"{rate}k", "-bufsize", f"{rate * 2}k", "-profile:v", "high",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out / "video-web.mp4")])
    write_metadata(out, meta)
    return meta


def write_metadata(out_dir, meta):
    """Grava os campos gerados no deliverable.json, preservando os demais dados da entrega."""
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "deliverable.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    from datetime import datetime
    from zoneinfo import ZoneInfo
    d.setdefault("createdAt", datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(timespec="seconds"))
    d.setdefault("slug", out.resolve().name)
    stale = R.scan_audio_metadata(d)
    if stale:
        raise ValueError("deliverable.json existente contém efeitos sonoros/voz; remova antes: " + ", ".join(stale))
    d.update(meta)
    (out / "beat-map.json").write_text(json.dumps(meta["beatMap"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_spec(path):
    p = pathlib.Path(path).resolve()
    return json.loads(p.read_text(encoding="utf-8")), p.parent


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # Sem subcomando, o arquivo de entrada gera a timeline sincronizada por padrão.
    if argv and not argv[0].startswith("-") and argv[0] not in {"beats", "overlay", "plan", "render"}:
        argv.insert(0, "plan")
    p = argparse.ArgumentParser(description="Aura Drop Phonk: somente música, cortes e efeitos sincronizados à batida.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pb = sub.add_parser("beats", help="Analisa BPM, batidas, ataques e instante do drop em uma música")
    pb.add_argument("audio")
    pb.add_argument("--duration", type=float, default=None)
    pb.add_argument("--offset", type=float, default=0.0)
    pb.add_argument("--fps", type=int, default=30)
    pb.add_argument("--out", default=None)

    for name, help_text in (("plan", "Gera o mapa de batidas e a timeline sincronizada"),
                            ("render", "Renderiza o edit somente com a música")):
        pp = sub.add_parser(name, help=help_text)
        pp.add_argument("input")
        pp.add_argument("--out", required=True, help="pasta de trabalho do vídeo")

    po = sub.add_parser("overlay", help="Gera PNG 1080x1920 com texto fixo centralizado estilo TikTok Classic")
    po.add_argument("text")
    po.add_argument("--out", required=True)
    po.add_argument("--font", default=str(DEFAULT_FONT))
    po.add_argument("--size", type=int, default=70)
    po.add_argument("--stroke", type=int, default=9)
    po.add_argument("--max-chars", type=int, default=22)

    args = p.parse_args(argv)
    try:
        if args.cmd == "beats":
            res = analyze_beats(args.audio, args.duration, args.offset, args.fps)
            txt = json.dumps(res, indent=2, ensure_ascii=False)
            if args.out:
                pathlib.Path(args.out).write_text(txt + "\n", encoding="utf-8")
            print(txt)
        elif args.cmd in ("plan", "render"):
            spec, base = load_spec(args.input)
            if args.cmd == "plan":
                meta = build_timeline(spec, base)
                meta["auraOverlay"] = {
                    "centeredText": spec["text"].strip(), "fontFamily": "TikTok Sans Bold",
                    "fontFile": "assets/fonts/TikTokSans/TikTokSans-Bold.ttf",
                    "textColor": "#FFFFFF", "strokeColor": "#000000", "strokeWidth": 9,
                    "fixedCenter": True, "singleOverlay": True, "noProductExplanation": True,
                }
                write_metadata(args.out, meta)
            else:
                meta = render(spec, args.out, base)
            print(json.dumps({
                "saida": str(args.out), "bpm": meta["beatMap"]["bpm"],
                "dropTime": meta["beatMap"]["dropTime"],
                "cortes": len(meta["auraTimeline"]["cuts"]),
                "efeitosVisuais": len(meta["auraTimeline"]["effects"]),
                "audio": "somente música",
            }, indent=2, ensure_ascii=False))
        elif args.cmd == "overlay":
            meta = render_tiktok_classic_overlay(
                args.text, args.out, font_path=args.font,
                font_size=args.size, stroke_width=args.stroke, max_line_chars=args.max_chars
            )
            print(json.dumps(meta, indent=2, ensure_ascii=False))
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"FALHA: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
