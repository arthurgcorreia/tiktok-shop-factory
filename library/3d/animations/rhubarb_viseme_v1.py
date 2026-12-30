"""anim_rhubarb_viseme_v1 — Audio-driven Rhubarb Lip Sync -> Oculus viseme blendshapes
plus ARKit facial acting (blinks, brows, smiles, frowns, disgust, eye gaze) for Rocketbox rigs.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

COMPONENT_ID = "anim_rhubarb_viseme_v1"
RHUBARB_BIN = Path(os.environ.get("RHUBARB_BIN", "/var/tmp/tools/rhubarb/rhubarb"))

# Map Rhubarb 9 mouth shapes -> Rocketbox Oculus viseme shape keys + weights
RHUBARB_TO_OCULUS: Dict[str, List[Tuple[str, float]]] = {
    "X": [],  # silence: mouth cleanly closed
    "A": [("AA_VI_01_PP", 0.85)],  # closed P/B/M
    "B": [("AA_VI_07_SS", 0.55), ("AA_VI_04_DD", 0.35)],  # K/S/T/N
    "C": [("AA_VI_11_E", 0.78)],  # open E/EH
    "D": [("AA_VI_10_aa", 0.88), ("AK_25_JawOpen", 0.18)],  # wide AA/AH
    "E": [("AA_VI_13_O", 0.80)],  # rounded O
    "F": [("AA_VI_14_U", 0.82), ("AK_38_MouthPucker", 0.25)],  # U/OO/W
    "G": [("AA_VI_02_FF", 0.82)],  # F/V
    "H": [("AA_VI_09_RR", 0.65), ("AA_VI_08_nn", 0.30)],  # L/R
}

ALL_VISEME_KEYS = sorted({k for pairs in RHUBARB_TO_OCULUS.values() for k, _ in pairs})


def run_rhubarb(wav_path: Path, t_start: float = 0.0, t_end: Optional[float] = None) -> List[Dict[str, Any]]:
    """Run Rhubarb Lip Sync on a WAV slice and return timed mouth cues [{start, end, value}]."""
    if not RHUBARB_BIN.exists():
        raise FileNotFoundError(f"Rhubarb binary not found at {RHUBARB_BIN}")

    with tempfile.TemporaryDirectory(prefix="rhubarb_") as td:
        slice_wav = Path(td) / "slice.wav"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(wav_path)]
        if t_start > 0.0:
            cmd += ["-ss", f"{t_start:.3f}"]
        if t_end is not None and t_end > t_start:
            cmd += ["-t", f"{t_end - t_start:.3f}"]
        cmd += ["-ac", "1", "-ar", "16000", str(slice_wav)]
        subprocess.run(cmd, check=True)

        out_json = Path(td) / "cues.json"
        subprocess.run(
            [str(RHUBARB_BIN), "-r", "phonetic", "-f", "json", "-o", str(out_json), str(slice_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        data = json.loads(out_json.read_text(encoding="utf-8"))
        cues = []
        for c in data.get("mouthCues", []):
            cues.append({
                "start": round(t_start + float(c["start"]), 4),
                "end": round(t_start + float(c["end"]), 4),
                "value": str(c["value"]),
            })
        return cues


def apply_rhubarb_visemes(
    face_mesh: Any,
    cues: List[Dict[str, Any]],
    fps: float = 24.0,
    t_start: float = 0.0,
    t_end: Optional[float] = None,
    intensity: float = 1.0,
) -> int:
    """Keyframe Oculus viseme shape keys smoothly from Rhubarb mouth cues."""
    if not face_mesh or not face_mesh.data.shape_keys:
        return 0
    kbs = face_mesh.data.shape_keys.key_blocks
    active_keys = [k for k in ALL_VISEME_KEYS if k in kbs]

    def set_pose(frame: float, weights: Dict[str, float]) -> None:
        for k in active_keys:
            kbs[k].value = weights.get(k, 0.0)
            kbs[k].keyframe_insert(data_path="value", frame=frame)

    # Zero at start & end of beat so mouth is cleanly closed during silence
    f_init = max(1.0, t_start * fps + 1.0)
    set_pose(f_init, {})

    kf_count = 0
    for c in cues:
        cs = float(c["start"])
        ce = float(c["end"])
        val = c["value"]
        weights = {k: min(1.0, w * intensity) for k, w in RHUBARB_TO_OCULUS.get(val, [])}
        f_mid = ((cs + ce) * 0.5) * fps + 1.0
        f_in = cs * fps + 1.0
        # Insert smooth peak near cue midpoint
        if (ce - cs) >= 0.08:
            set_pose(f_in + 0.5, weights)
            set_pose(ce * fps + 0.5, weights)
            kf_count += 2
        else:
            set_pose(f_mid, weights)
            kf_count += 1

    if t_end is not None:
        set_pose(t_end * fps + 2.0, {})
    return kf_count


def apply_arkit_expressions_and_blinks(
    face_mesh: Any,
    acting_map: Dict[str, Any],
    char_name: str,
    total_duration_sec: float,
    fps: float = 24.0,
    blink_phase_sec: float = 0.8,
) -> None:
    """Apply natural periodic eye blinks and emotion-driven ARKit brow/mouth/gaze expressions."""
    if not face_mesh or not face_mesh.data.shape_keys:
        return
    kbs = face_mesh.data.shape_keys.key_blocks

    def kf(key_name: str, frame: float, val: float) -> None:
        if key_name in kbs:
            kbs[key_name].value = val
            kbs[key_name].keyframe_insert(data_path="value", frame=frame)

    # 1. Natural blinks every ~3.1 seconds (140 ms duration)
    t = blink_phase_sec
    while t < total_duration_sec - 0.3:
        f0 = t * fps + 1.0
        for ek in ("AK_09_EyeBlinkLeft", "AK_10_EyeBlinkRight"):
            kf(ek, f0 - 2.0, 0.0)
            kf(ek, f0, 0.95)
            kf(ek, f0 + 2.5, 0.0)
        t += 3.1

    # 2. Emotion-driven brow, smile/frown, squint, and gaze from acting-map beats
    for beat in acting_map.get("beats", []):
        entry = (beat.get("acting") or {}).get(char_name) or {}
        if not entry:
            continue
        t0 = float(beat.get("tStart", 0.0))
        t1 = float(beat.get("tEnd", total_duration_sec))
        f0 = t0 * fps + 1.0
        f_in = (t0 + 0.35) * fps + 1.0
        f_out = max(f_in + 2.0, (t1 - 0.3) * fps + 1.0)
        f1 = t1 * fps + 1.0

        emo = (entry.get("emotion") or "").lower()
        role = entry.get("role", "listener")

        # Map Portuguese emotion keywords to natural restrained ARKit weights
        expr: Dict[str, float] = {}
        if any(w in emo for w in ("nojo", "incredul", "choque", "revolt", "indign")):
            expr = {
                "AK_01_BrowDownLeft": 0.45,
                "AK_02_BrowDownRight": 0.45,
                "AK_03_BrowInnerUp": 0.35,
                "AK_50_NoseSneerLeft": 0.32,
                "AK_51_NoseSneerRight": 0.32,
                "AK_30_MouthFrownLeft": 0.25 if role == "listener" else 0.12,
                "AK_31_MouthFrownRight": 0.25 if role == "listener" else 0.12,
            }
        elif any(w in emo for w in ("desconcert", "sem graça", "leve", "flert", "malic", "sorr")):
            expr = {
                "AK_03_BrowInnerUp": 0.28,
                "AK_44_MouthSmileLeft": 0.35 if role == "listener" else 0.22,
                "AK_45_MouthSmileRight": 0.35 if role == "listener" else 0.22,
                "AK_07_CheekSquintLeft": 0.20,
                "AK_08_CheekSquintRight": 0.20,
            }
        elif any(w in emo for w in ("irôn", "iron", "impaci", "cetic", "desconf")):
            expr = {
                "AK_01_BrowDownLeft": 0.35,
                "AK_05_BrowOuterUpRight": 0.35,
                "AK_19_EyeSquintLeft": 0.25,
                "AK_20_EyeSquintRight": 0.25,
            }
        else:
            expr = {"AK_03_BrowInnerUp": 0.18}

        for k, v in expr.items():
            kf(k, max(1.0, f0 - 3.0), 0.0)
            kf(k, f_in, v)
            kf(k, f_out, v)
            kf(k, f1 + 3.0, 0.0)
