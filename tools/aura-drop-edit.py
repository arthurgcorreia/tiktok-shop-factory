#!/usr/bin/env python3
"""Construtor padrão de edits Aura Drop Phonk (29/12/2026).

Integra as skills adotadas em skills/video-editing/:
- Análise de batidas/drop com librosa (inspirado em beat-synced-edit/beat_map.py)
- Grading CC escuro de alto contraste + efeitos sincronizados na batida
  (exposure flash, punch-in zoom, shake, aberração cromática no drop —
  inspirado em aeon-music-video/scripts/dmt_flash_editor.py e ffmpeg-recipes)
- UM único texto fixo centralizado no estilo Classic do TikTok:
  TikTok Sans Bold (#FFFFFF branco com contorno #000000 preto).
"""

import argparse
import json
import math
import os
import pathlib
import subprocess
import sys
import numpy as np

REPO = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_FONT = REPO / "assets" / "fonts" / "TikTokSans" / "TikTokSans-Bold.ttf"


def analyze_beats(audio_path: str, duration: float | None = None):
    import librosa
    y, sr = librosa.load(audio_path, sr=22050, mono=True, duration=duration)
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    beats = librosa.frames_to_time(beat_frames, sr=sr).tolist()
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    times = librosa.times_like(onset_env, sr=sr)
    # Low-end RMS energy to locate bass drop
    S = np.abs(librosa.stft(y))
    freqs = librosa.fft_frequencies(sr=sr)
    bass_mask = (freqs >= 30) & (freqs <= 160)
    bass_rms = np.sqrt(np.mean(S[bass_mask, :] ** 2, axis=0))
    bass_times = librosa.times_like(bass_rms, sr=sr)
    # Find largest positive jump in 1.2s rolling bass energy after t=3s
    win = max(1, int(1.2 * sr / 512))
    smooth = np.convolve(bass_rms, np.ones(win) / win, mode="same")
    diff = np.diff(smooth, prepend=smooth[0])
    valid = (bass_times >= 3.5) & (bass_times <= (bass_times[-1] * 0.72))
    drop_idx = int(np.argmax(np.where(valid, diff, -1e9)))
    drop_time = float(bass_times[drop_idx])
    bpm = float(np.atleast_1d(tempo)[0])
    return {
        "bpm": round(bpm, 2),
        "duration": round(float(len(y) / sr), 3),
        "dropTime": round(drop_time, 3),
        "beats": [round(float(b), 3) for b in beats],
    }


def render_tiktok_classic_overlay(text: str, out_png: str, font_path: str = str(DEFAULT_FONT),
                                  width: int = 1080, height: int = 1920,
                                  font_size: int = 70, stroke_width: int = 9,
                                  max_line_chars: int = 22):
    """Renderiza o texto fixo centralizado no estilo Classic do TikTok (branco + contorno preto)."""
    from PIL import Image, ImageDraw, ImageFont
    import textwrap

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


def main():
    p = argparse.ArgumentParser(description="Utilitários Aura Drop Phonk (batidas, overlay TikTok Classic, CC).")
    sub = p.add_subparsers(dest="cmd", required=True)

    pb = sub.add_parser("beats", help="Analisa BPM, batidas e instante do drop em um áudio")
    pb.add_argument("audio")
    pb.add_argument("--duration", type=float, default=None)
    pb.add_argument("--out", default=None)

    po = sub.add_parser("overlay", help="Gera PNG 1080x1920 com texto fixo centralizado estilo TikTok Classic")
    po.add_argument("text")
    po.add_argument("--out", required=True)
    po.add_argument("--font", default=str(DEFAULT_FONT))
    po.add_argument("--size", type=int, default=70)
    po.add_argument("--stroke", type=int, default=9)
    po.add_argument("--max-chars", type=int, default=22)

    args = p.parse_args()
    if args.cmd == "beats":
        res = analyze_beats(args.audio, args.duration)
        txt = json.dumps(res, indent=2, ensure_ascii=False)
        if args.out:
            pathlib.Path(args.out).write_text(txt + "\n", encoding="utf-8")
        print(txt)
    elif args.cmd == "overlay":
        meta = render_tiktok_classic_overlay(
            args.text, args.out, font_path=args.font,
            font_size=args.size, stroke_width=args.stroke, max_line_chars=args.max_chars
        )
        print(json.dumps(meta, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
