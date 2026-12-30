#!/usr/bin/env python3
"""clean-narration-audio.py — Análise espectral + energia para limpeza de narração sem cortar palavras.

Substitui o ffmpeg silenceremove bruto (que cortava consoantes/finais de frase e colava falas) por:
  1. Análise quadro a quadro (25 ms, passo 10 ms) de energia RMS + estrutura espectral
     (banda de fala 150-4500 Hz, flatness e fluxo espectral) para distinguir silêncio real
     de consoantes fricativas/oclusivas suaves (s, f, p, t, k, ch).
  2. Padding antes (+80 ms) e depois (+120 ms) de cada bloco de fala.
  3. Preservação de pausas curtas naturais (<= 0.38 s) e compressão suave de silêncios longos
     para pausa natural (0.24 s) com crossfade cosseno (25 ms) — zero cortes secos.
  4. Proibição estrita de risadas ElevenLabs (tags [laughs]/[chuckles], riso escrito haha/kkk,
     ou direções de entonação pedindo risada/risinho).
  5. Verificação por transcrição (faster-whisper) para garantir que nenhuma palavra foi cortada
     e exportar timestamps por palavra para lip-sync por fonemas/visemas.

Uso:
  python3 tools/clean-narration-audio.py --in seg_01.mp3 --out clean/seg_01.wav \
    --expected-text "Vem cá, gato..." --timestamps-out clean/seg_01.words.json

  python3 tools/clean-narration-audio.py --check-script work/<slug>/contracts/script.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

SR = 48000

# Proibição de risadas ElevenLabs (regra Arthur 30/12/2026 09:01 BRT)
LAUGH_TAG_RE = re.compile(
    r"\[(?:[^\]]*(?:laugh|chuckl|giggl|snicker|cackle|riso|risada|risinho|gargalhad|\bri\b|rindo)[^\]]*)\]",
    re.IGNORECASE,
)
LAUGH_WRITTEN_RE = re.compile(
    r"(?<!\w)(?:(?:ha){2,}h?|(?:he){2,}h?|(?:hi){2,}h?|(?:ho){2,}h?|(?:hu){2,}h?|"
    r"a+h+a+h*|k{3,}|(?:rs){2,}|(?:hue){2,}|(?:ks){2,}|(?:ja){2,})(?!\w)",
    re.IGNORECASE,
)
LAUGH_DIRECTION_RE = re.compile(
    r"\b(rindo|risinho|risada|risadas|gargalhada|gargalhando|dando risada|"
    r"laugh|laughs|laughing|chuckle|chuckles|chuckling|giggle|giggles|giggling)\b",
    re.IGNORECASE,
)

PT_SYNONYMS = {
    "ce": "voce",
    "vc": "voce",
    "ta": "esta",
    "to": "estou",
    "pra": "para",
    "pro": "para",
    "ne": "nao",
    "num": "nao",
    "perai": "espera",
    "pera": "espera",
    "po": "poxa",
    "q": "que",
    "eh": "e",
}


def find_laughter_violations(text: str, field_name: str = "text", check_directions: bool = False) -> List[str]:
    errs: List[str] = []
    if not text:
        return errs
    if LAUGH_TAG_RE.search(text):
        errs.append(f"{field_name}: contém tag de risada proibida no ElevenLabs ({LAUGH_TAG_RE.search(text).group(0)})")
    if LAUGH_WRITTEN_RE.search(text):
        errs.append(f"{field_name}: contém riso escrito proibido no TTS ({LAUGH_WRITTEN_RE.search(text).group(0)})")
    if check_directions and LAUGH_DIRECTION_RE.search(text):
        errs.append(f"{field_name}: pede risada/risinho ao ElevenLabs ({LAUGH_DIRECTION_RE.search(text).group(0)}) — proibido")
    return errs


def validate_script_no_laughter(script_data: Dict[str, Any]) -> List[str]:
    errs: List[str] = []
    segs = script_data.get("voiceSegments") or []
    for idx, seg in enumerate(segs):
        sid = seg.get("id") or f"voiceSegments[{idx}]"
        errs.extend(find_laughter_violations(str(seg.get("text") or ""), f"{sid}.text", check_directions=False))
        errs.extend(find_laughter_violations(str(seg.get("intonation") or ""), f"{sid}.intonation", check_directions=True))
        errs.extend(find_laughter_violations(str(seg.get("emotion") or ""), f"{sid}.emotion", check_directions=True))
        errs.extend(find_laughter_violations(str(seg.get("style") or ""), f"{sid}.style", check_directions=True))
    return errs


def _decode_mono(path: str, sr: int = SR) -> np.ndarray:
    out = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(out, dtype=np.float32).copy()


def _write_wav_and_loudnorm(samples: np.ndarray, out_path: str, sr: int = SR, normalize: bool = True) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    pcm = np.clip(samples, -1.0, 1.0).astype(np.float32).tobytes()
    if not normalize:
        subprocess.run(
            ["ffmpeg", "-y", "-nostdin", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", out_path],
            input=pcm,
            check=True,
        )
        return
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = tf.name
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-nostdin", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", tmp_wav],
            input=pcm,
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-nostdin", "-v", "error", "-i", tmp_wav,
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=9",
                "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", out_path,
            ],
            check=True,
        )
    finally:
        if os.path.exists(tmp_wav):
            os.unlink(tmp_wav)


def detect_speech_islands(
    x: np.ndarray,
    sr: int = SR,
    frame_ms: float = 25.0,
    hop_ms: float = 10.0,
    min_silence_to_cut: float = 0.38,
    pad_before: float = 0.08,
    pad_after: float = 0.12,
) -> Tuple[List[Tuple[int, int]], Dict[str, float]]:
    """Detect speech intervals using combined RMS energy + spectral flatness + speech-band ratio + spectral flux."""
    n = len(x)
    if n == 0:
        return [], {"noiseFloorDb": -90.0, "speechRatio": 0.0}

    win_len = max(256, int(round(sr * frame_ms / 1000.0)))
    hop_len = max(128, int(round(sr * hop_ms / 1000.0)))
    n_fft = 1
    while n_fft < win_len:
        n_fft *= 2

    n_frames = max(1, 1 + (max(0, n - win_len)) // hop_len)
    window = np.hanning(win_len).astype(np.float32)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
    speech_band = (freqs >= 150.0) & (freqs <= 4500.0)
    fric_band = (freqs >= 2000.0) & (freqs <= 8000.0)

    rms_db = np.empty(n_frames, dtype=np.float32)
    flatness = np.empty(n_frames, dtype=np.float32)
    speech_ratio = np.empty(n_frames, dtype=np.float32)
    flux = np.zeros(n_frames, dtype=np.float32)

    prev_mag = None
    for i in range(n_frames):
        s0 = i * hop_len
        seg = x[s0:s0 + win_len]
        if len(seg) < win_len:
            seg = np.pad(seg, (0, win_len - len(seg)))
        rms_val = float(np.sqrt(np.mean(seg * seg) + 1e-12))
        rms_db[i] = 20.0 * math.log10(max(rms_val, 1e-7))

        spec = np.abs(np.fft.rfft(seg * window, n=n_fft)) + 1e-9
        pwr = spec * spec
        gmean = float(np.exp(np.mean(np.log(pwr))))
        amean = float(np.mean(pwr))
        flatness[i] = gmean / max(amean, 1e-12)
        total_p = float(np.sum(pwr)) + 1e-12
        speech_ratio[i] = float(np.sum(pwr[speech_band]) + 0.5 * np.sum(pwr[fric_band])) / total_p

        norm_mag = spec / (float(np.linalg.norm(spec)) + 1e-9)
        if prev_mag is not None:
            diff = norm_mag - prev_mag
            flux[i] = float(np.sqrt(np.mean(np.maximum(diff, 0.0) ** 2)))
        prev_mag = norm_mag

    # Adaptive noise floor from quietest 10% of frames
    p10 = float(np.percentile(rms_db, 10))
    p90 = float(np.percentile(rms_db, 90))
    noise_floor = max(-50.0, min(-34.0, p10 + 12.0))
    # If the entire clip is very loud (no leading/trailing silence), keep floor low
    if p90 - p10 < 12.0:
        noise_floor = min(noise_floor, p90 - 24.0)

    flux_thresh = float(np.percentile(flux, 65)) * 1.15
    is_speech = (
        (rms_db > noise_floor + 5.0)
        | (
            (rms_db > noise_floor - 3.0)
            & (flatness < 0.55)
            & ((speech_ratio > 0.42) | (flux > flux_thresh))
        )
    )

    # Remove tiny isolated 1-frame noise spikes
    if n_frames >= 3:
        cleaned = is_speech.copy()
        for i in range(1, n_frames - 1):
            if is_speech[i] and not is_speech[i - 1] and not is_speech[i + 1]:
                cleaned[i] = False
        is_speech = cleaned

    # Extract raw speech islands in samples
    raw_islands: List[Tuple[int, int]] = []
    in_seg = False
    seg_s = 0
    for i, flag in enumerate(is_speech):
        if flag and not in_seg:
            seg_s = i
            in_seg = True
        elif not flag and in_seg:
            raw_islands.append((seg_s * hop_len, min(n, (i - 1) * hop_len + win_len)))
            in_seg = False
    if in_seg:
        raw_islands.append((seg_s * hop_len, n))

    if not raw_islands:
        return [(0, n)], {"noiseFloorDb": round(noise_floor, 2), "speechRatio": 1.0}

    # Merge islands separated by gaps shorter than min_silence_to_cut (preserve natural short pauses!)
    min_gap_samples = int(round(min_silence_to_cut * sr))
    merged: List[Tuple[int, int]] = [raw_islands[0]]
    for s0, e0 in raw_islands[1:]:
        ps, pe = merged[-1]
        if s0 - pe < min_gap_samples:
            merged[-1] = (ps, e0)
        else:
            merged.append((s0, e0))

    # Apply generous before/after padding so onsets and trailing consonants are NEVER clipped
    pb = int(round(pad_before * sr))
    pa = int(round(pad_after * sr))
    padded: List[Tuple[int, int]] = []
    for s0, e0 in merged:
        ns = max(0, s0 - pb)
        ne = min(n, e0 + pa)
        if padded and ns <= padded[-1][1]:
            padded[-1] = (padded[-1][0], max(padded[-1][1], ne))
        else:
            padded.append((ns, ne))

    stats = {
        "noiseFloorDb": round(noise_floor, 2),
        "p10Db": round(p10, 2),
        "p90Db": round(p90, 2),
        "speechRatio": round(float(np.mean(is_speech)), 3),
        "islands": len(padded),
    }
    return padded, stats


def assemble_with_smooth_pauses(
    x: np.ndarray,
    islands: List[Tuple[int, int]],
    sr: int = SR,
    keep_pause_sec: float = 0.24,
    fade_ms: float = 25.0,
) -> np.ndarray:
    """Stitch speech islands with natural short pauses and smooth raised-cosine fades (zero hard cuts)."""
    if not islands:
        return x.copy()
    fade_n = max(16, int(round(sr * fade_ms / 1000.0)))
    pause_n = max(0, int(round(sr * keep_pause_sec)))

    def _apply_edge_fades(seg: np.ndarray, fn: int) -> np.ndarray:
        out = seg.copy()
        f = min(fn, len(out) // 3)
        if f > 1:
            t = np.linspace(0.0, math.pi, f, dtype=np.float32)
            ramp_in = 0.5 * (1.0 - np.cos(t))
            ramp_out = 0.5 * (1.0 + np.cos(t))
            out[:f] *= ramp_in
            out[-f:] *= ramp_out
        return out

    chunks: List[np.ndarray] = []
    for idx, (s0, e0) in enumerate(islands):
        seg = _apply_edge_fades(x[s0:e0], fade_n)
        chunks.append(seg)
        if idx < len(islands) - 1 and pause_n > 0:
            chunks.append(np.zeros(pause_n, dtype=np.float32))
    return np.concatenate(chunks) if chunks else x.copy()


def _norm_words(text: str) -> List[str]:
    s = unicodedata.normalize("NFKD", text.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    toks = re.findall(r"[a-z0-9]+", s)
    return [PT_SYNONYMS.get(t, t) for t in toks if t]


def transcribe_and_verify(
    wav_path: str,
    expected_text: Optional[str] = None,
    language: str = "pt",
    model_size: str = "base",
    min_recall: float = 0.78,
) -> Dict[str, Any]:
    """Transcribe cleaned WAV with faster-whisper, extract word timestamps, and verify no words were lost."""
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    audio_16k = _decode_mono(wav_path, 16000)
    segments, info = model.transcribe(
        audio_16k,
        language=language,
        word_timestamps=True,
        vad_filter=False,
        beam_size=3,
    )
    words: List[Dict[str, Any]] = []
    full_text_parts: List[str] = []
    for seg in segments:
        full_text_parts.append(seg.text.strip())
        for w in (seg.words or []):
            wt = (w.word or "").strip()
            if wt:
                words.append({
                    "word": wt,
                    "start": round(float(w.start), 4),
                    "end": round(float(w.end), 4),
                    "prob": round(float(getattr(w, "probability", 1.0)), 3),
                })

    transcript = " ".join(full_text_parts).strip()
    result: Dict[str, Any] = {
        "transcript": transcript,
        "words": words,
        "ok": True,
        "errors": [],
    }

    if expected_text:
        exp = _norm_words(expected_text)
        got = _norm_words(transcript)
        if exp:
            got_set = set(got)
            matched = 0
            for w in exp:
                if w in got_set or any((len(w) >= 4 and (w[:4] == g[:4])) for g in got):
                    matched += 1
            recall = matched / len(exp)
            result["expectedWords"] = len(exp)
            result["transcribedWords"] = len(got)
            result["wordRecall"] = round(recall, 3)

            # Check first and last word weren't clipped
            first_ok = bool(got) and (exp[0] in got[:3] or any(len(exp[0]) >= 2 and (g.startswith(exp[0][:min(3, len(exp[0]))]) or exp[0].startswith(g[:min(3, len(g))])) for g in got[:3]))
            last_ok = bool(got) and (exp[-1] in got[-3:] or any(len(exp[-1]) >= 2 and (g.startswith(exp[-1][:min(3, len(exp[-1]))]) or exp[-1].startswith(g[:min(3, len(g))])) for g in got[-3:]))
            result["firstWordOk"] = first_ok
            result["lastWordOk"] = last_ok

            if recall < min_recall:
                result["ok"] = False
                result["errors"].append(
                    f"Transcrição perdeu palavras após limpeza (recall={recall:.2f} < {min_recall:.2f}; "
                    f"esperado='{expected_text}', obtido='{transcript}')"
                )
            if not first_ok and len(exp) >= 2:
                result["ok"] = False
                result["errors"].append(
                    f"Início da fala possivelmente cortado (primeira palavra esperada='{exp[0]}', obtido='{transcript}')"
                )
            if not last_ok and len(exp) >= 2:
                result["ok"] = False
                result["errors"].append(
                    f"Final da fala possivelmente cortado (última palavra esperada='{exp[-1]}', obtido='{transcript}')"
                )
    return result


def clean_audio_file(
    in_path: str,
    out_path: str,
    expected_text: Optional[str] = None,
    timestamps_out: Optional[str] = None,
    min_silence_to_cut: float = 0.38,
    keep_pause: float = 0.24,
    pad_before: float = 0.08,
    pad_after: float = 0.12,
    fade_ms: float = 25.0,
    verify_whisper: bool = True,
    whisper_model: str = "base",
) -> Dict[str, Any]:
    x = _decode_mono(in_path, SR)
    orig_dur = len(x) / SR
    islands, stats = detect_speech_islands(
        x,
        sr=SR,
        min_silence_to_cut=min_silence_to_cut,
        pad_before=pad_before,
        pad_after=pad_after,
    )
    cleaned = assemble_with_smooth_pauses(x, islands, sr=SR, keep_pause_sec=keep_pause, fade_ms=fade_ms)
    _write_wav_and_loudnorm(cleaned, out_path, sr=SR, normalize=True)
    clean_dur = len(cleaned) / SR

    report: Dict[str, Any] = {
        "in": in_path,
        "out": out_path,
        "origDuration": round(orig_dur, 3),
        "cleanDuration": round(clean_dur, 3),
        "trimmedSec": round(orig_dur - clean_dur, 3),
        "analysis": stats,
        "ok": True,
        "errors": [],
    }

    if verify_whisper:
        vr = transcribe_and_verify(out_path, expected_text=expected_text, model_size=whisper_model)
        report["verification"] = vr
        if not vr["ok"]:
            report["ok"] = False
            report["errors"].extend(vr["errors"])
        if timestamps_out:
            os.makedirs(os.path.dirname(os.path.abspath(timestamps_out)), exist_ok=True)
            with open(timestamps_out, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "audio": out_path,
                        "duration": round(clean_dur, 3),
                        "expectedText": expected_text or "",
                        "transcript": vr["transcript"],
                        "words": vr["words"],
                    },
                    fh,
                    ensure_ascii=False,
                    indent=2,
                )
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Limpa silêncios reais de narração por análise espectral + energia e verifica com Whisper.")
    ap.add_argument("--in", dest="in_path", help="Arquivo de áudio bruto (MP3/WAV)")
    ap.add_argument("--out", dest="out_path", help="WAV limpo de saída")
    ap.add_argument("--expected-text", help="Texto esperado da fala para checar perda de palavras")
    ap.add_argument("--timestamps-out", help="JSON de saída com timestamps por palavra (para lip-sync)")
    ap.add_argument("--min-silence", type=float, default=0.38, help="Silêncio mínimo interno para encurtar (s)")
    ap.add_argument("--keep-pause", type=float, default=0.24, help="Pausa natural preservada onde havia silêncio longo (s)")
    ap.add_argument("--pad-before", type=float, default=0.08, help="Padding antes da fala (s)")
    ap.add_argument("--pad-after", type=float, default=0.12, help="Padding depois da fala (s)")
    ap.add_argument("--fade-ms", type=float, default=25.0, help="Duração do fade cosseno (ms)")
    ap.add_argument("--no-verify", action="store_true", help="Pula verificação Whisper (não recomendado)")
    ap.add_argument("--whisper-model", default="base", help="Modelo faster-whisper (default: base)")
    ap.add_argument("--check-script", help="Valida script.json contra risadas proibidas do ElevenLabs")
    args = ap.parse_args()

    if args.check_script:
        data = json.load(open(args.check_script, encoding="utf-8"))
        errs = validate_script_no_laughter(data)
        if errs:
            for e in errs:
                print("FALHA:", e)
            return 1
        print(f"OK: {args.check_script} sem risadas proibidas ({len(data.get('voiceSegments') or [])} falas)")
        return 0

    if not args.in_path or not args.out_path:
        ap.error("--in e --out são obrigatórios (ou use --check-script)")

    if args.expected_text:
        l_errs = find_laughter_violations(args.expected_text, "expected_text")
        if l_errs:
            for e in l_errs:
                print("FALHA:", e)
            return 1

    rep = clean_audio_file(
        args.in_path,
        args.out_path,
        expected_text=args.expected_text,
        timestamps_out=args.timestamps_out,
        min_silence_to_cut=args.min_silence,
        keep_pause=args.keep_pause,
        pad_before=args.pad_before,
        pad_after=args.pad_after,
        fade_ms=args.fade_ms,
        verify_whisper=not args.no_verify,
        whisper_model=args.whisper_model,
    )
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
