#!/usr/bin/env python3
"""Local Linux /watch runner adapted from bradautomates/claude-video (MIT).

Extracts timestamped frames with ffmpeg + transcribes audio locally with faster-whisper
(no API key required) and aligns frames + transcript on a single timeline for critical QA.

Usage:
  python3 skills/watch/scripts/watch_local.py <video.mp4> --out-dir <dir> [--fps 0.5] [--lang pt]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def ffprobe_duration(video_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", video_path,
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def fmt_ts(sec: float) -> str:
    m = int(sec // 60)
    s = sec - m * 60
    return f"{m:02d}:{s:05.2f}"


def extract_frames(video_path: str, frames_dir: Path, fps: float, max_frames: int) -> list[tuple[float, Path]]:
    frames_dir.mkdir(parents=True, exist_ok=True)
    dur = ffprobe_duration(video_path)
    eff_fps = min(fps, max_frames / max(dur, 1.0)) if dur > 0 else fps
    eff_fps = max(eff_fps, 0.2)
    pattern = str(frames_dir / "frame_%04d.jpg")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", video_path,
            "-vf", f"fps={eff_fps:.4f},scale=540:-2",
            "-q:v", "3", pattern,
        ],
        check=True,
    )
    files = sorted(frames_dir.glob("frame_*.jpg"))
    out = []
    for idx, p in enumerate(files):
        t = idx / eff_fps
        out.append((min(t, dur), p))
    return out


def make_contact_sheet(frames: list[tuple[float, Path]], out_path: Path, cols: int = 5) -> None:
    if not frames:
        return
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return
    imgs = []
    for t, p in frames:
        im = Image.open(p).convert("RGB")
        im.thumbnail((270, 480))
        draw = ImageDraw.Draw(im)
        label = fmt_ts(t)
        draw.rectangle([4, 4, 88, 28], fill=(0, 0, 0))
        draw.text((10, 8), label, fill=(255, 255, 255))
        imgs.append(im)
    w, h = imgs[0].size
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (16, 16, 16))
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        sheet.paste(im, (c * w, r * h))
    sheet.save(out_path, quality=90)


def transcribe_local(video_path: str, lang: str = "pt", model_size: str = "base") -> list[dict]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return [{"start": 0.0, "end": 0.0, "text": "[faster-whisper não instalado]"}]
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    # Decodifica pelo ffmpeg para evitar incompatibilidade entre faster-whisper e PyAV.
    import numpy as np
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", video_path,
        "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-",
    ])
    audio = np.frombuffer(raw, dtype=np.float32).copy()
    segments, _ = model.transcribe(audio, language=lang, beam_size=3, vad_filter=True)
    return [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segments]


def main() -> int:
    ap = argparse.ArgumentParser(description="Local Linux /watch (frames + faster-whisper timeline)")
    ap.add_argument("video", help="Path to local video file (.mp4)")
    ap.add_argument("--out-dir", required=True, help="Output directory for frames, transcript, timeline")
    ap.add_argument("--fps", type=float, default=0.5, help="Frames per second to sample (default: 0.5)")
    ap.add_argument("--max-frames", type=int, default=40, help="Max frames to extract (default: 40)")
    ap.add_argument("--lang", default="pt", help="Whisper language code (default: pt)")
    ap.add_argument("--model", default="base", help="faster-whisper model size (default: base)")
    ap.add_argument("--no-transcribe", action="store_true", help="Skip Whisper transcription")
    args = ap.parse_args()

    video = Path(args.video).resolve()
    if not video.is_file():
        print(f"ERROR: video not found: {video}", file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    dur = ffprobe_duration(str(video))
    frames = extract_frames(str(video), out_dir / "frames", args.fps, args.max_frames)
    sheet_path = out_dir / "watch-contact-sheet.jpg"
    make_contact_sheet(frames, sheet_path)

    transcript = [] if args.no_transcribe else transcribe_local(str(video), lang=args.lang, model_size=args.model)
    (out_dir / "transcript.json").write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# /watch Timeline — {video.name}",
        "",
        f"- **Arquivo:** `{video}`",
        f"- **Duração:** {dur:.2f} s",
        f"- **Frames extraídos:** {len(frames)}",
        f"- **Contact sheet:** `{sheet_path}`",
        "",
        "## Linha do tempo (Frames + Transcrição)",
        "",
    ]
    for t, p in frames:
        nearby = [s["text"] for s in transcript if s["start"] - 0.8 <= t <= s["end"] + 0.8]
        spoken = " | ".join(nearby) if nearby else "(sem fala neste instante)"
        lines.append(f"- **{fmt_ts(t)}** — `{p}` — _{spoken}_")

    lines.extend(["", "## Transcrição completa", ""])
    for s in transcript:
        lines.append(f"- [{fmt_ts(s['start'])} → {fmt_ts(s['end'])}] {s['text']}")

    timeline_md = out_dir / "watch-timeline.md"
    timeline_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: {len(frames)} frames, {len(transcript)} transcript segments -> {timeline_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
