"""anim_facial_acting_v1 — Audio/phoneme-driven viseme lip-sync, world eye look-at with saccades, and brow/expression acting for Snow v4.2 & Rain v3.2."""

from __future__ import annotations

import json
import math
import subprocess
import unicodedata
from typing import Any, Dict, List, Optional, Sequence, Tuple

COMPONENT_ID = "anim_facial_acting_v1"

FACIAL_BONES = {
    "snow": {
        "jaw": "Jaw",
        "lip_top": "MSTR-Lip_Top",
        "lip_bot": "MSTR-Lip_Bottom",
        "corner_l": "ACT-Lips_Corner.L",
        "corner_r": "ACT-Lips_Corner.R",
        "brow_l": "MSTR-Eyebrow.L",
        "brow_r": "MSTR-Eyebrow.R",
        "lid_upper_l": "MSTR-Eyelid_Upper.L",
        "lid_upper_r": "MSTR-Eyelid_Upper.R",
        "eye_target": "TGT-Eyes",
    },
    "rain": {
        "jaw": "MSTR-Jaw",
        "lip_top": "MSTR-UpperLip",
        "lip_bot": "MSTR-LowerLip",
        "corner_l": "ACT-Lips_Corner.L",
        "corner_r": "ACT-Lips_Corner.R",
        "brow_l": "MSTR-Eyebrow.L",
        "brow_r": "MSTR-Eyebrow.R",
        "lid_upper_l": "ACT-Eyelid_Upper.L",
        "lid_upper_r": "ACT-Eyelid_Upper.R",
        "eye_target": "TGT-Eyes",
    },
}

# Viseme table: (jaw_rx, lip_top_y, lip_bot_y, corner_x_spread, corner_y_lift)
# Positive jaw_rx opens jaw; positive corner_x widens/smiles; negative corner_x puckers/rounds O/U.
VISEMES: Dict[str, Tuple[float, float, float, float, float]] = {
    "REST": (0.000,  0.000,  0.000,  0.000,  0.000),  # closed mouth when silent
    "BMP":  (0.005, -0.004,  0.004, -0.002,  0.000),  # M/B/P bilabial closure
    "FV":   (0.045,  0.002,  0.005,  0.002,  0.001),  # F/V lower lip tuck
    "OU":   (0.145,  0.003, -0.003, -0.011, -0.002),  # O/U rounded puckered lips
    "AA":   (0.240,  0.004, -0.005,  0.003, -0.001),  # A/Á/Ã open jaw
    "EE":   (0.115,  0.002, -0.002,  0.010,  0.004),  # E/É/I wide spread
    "MID":  (0.095,  0.001, -0.002,  0.002,  0.000),  # L/T/D/N/R/S/Z/K/G
}

# Clean expressive presets with OPEN, ALERT eyelids (no droopy negative lid_upper!)
# (brow_l_y, brow_r_y, lid_l_y, lid_r_y, smile_l_y, smile_r_y)
EXPRESSION_PRESETS: Dict[str, Tuple[float, float, float, float, float, float]] = {
    "neutral":         ( 0.000,  0.000,  0.002,  0.002,  0.002,  0.002),
    "warm_flirty":     ( 0.007,  0.004,  0.001,  0.001,  0.011,  0.009),
    "happy":           ( 0.008,  0.008,  0.002,  0.002,  0.014,  0.014),
    "smug_proud":      ( 0.010, -0.002,  0.001,  0.002,  0.012,  0.005),
    "shocked":         ( 0.015,  0.015,  0.007,  0.007, -0.003, -0.003),
    "indignant_roast": (-0.008, -0.006,  0.003,  0.003, -0.008, -0.007),
    "awkward_plead":   ( 0.009,  0.003,  0.003,  0.003,  0.004, -0.003),
    "listening":       ( 0.004,  0.004,  0.002,  0.002,  0.005,  0.005),
}

def word_to_visemes_pt(word: str) -> List[str]:
    """Map a Brazilian Portuguese word to a sequence of articulatory visemes."""
    s = unicodedata.normalize("NFKD", word.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    out: List[str] = []
    i = 0
    while i < len(s):
        ch = s[i]
        nxt = s[i + 1] if i + 1 < len(s) else ""
        if ch in "mbp":
            v = "BMP"
        elif ch in "fv":
            v = "FV"
        elif ch in "ou":
            v = "OU"
        elif ch == "a":
            v = "AA"
        elif ch in "ei":
            v = "EE"
        elif ch in "tdnlrszcjgqkx":
            if ch == "c" and nxt == "h":
                i += 1
            v = "MID"
        else:
            i += 1
            continue
        if not out or out[-1] != v:
            out.append(v)
        i += 1
    return out or ["MID"]

def _audio_frame_rms(wav_path: str, fps: int = 30) -> List[float]:
    """Compute normalized [0..1] per-frame speech RMS envelope from a WAV/MP3 file."""
    import numpy as np
    sr = 16000
    raw = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", wav_path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
        capture_output=True, check=True,
    ).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    if len(x) == 0:
        return []
    hop = max(1, int(round(sr / float(fps))))
    n_frames = max(1, int(math.ceil(len(x) / float(hop))))
    vals = []
    for i in range(n_frames):
        seg = x[i * hop : (i + 1) * hop]
        vals.append(float(np.sqrt(np.mean(seg * seg) + 1e-12)) if len(seg) else 0.0)
    p95 = float(np.percentile(vals, 95)) if vals else 1.0
    scale = max(p95, 1e-4)
    return [min(1.15, v / scale) for v in vals]

def _key_loc(arm, bname: str, loc: Tuple[float, float, float], frame: int) -> None:
    pb = arm.pose.bones.get(bname)
    if not pb:
        return
    pb.location = loc
    pb.keyframe_insert(data_path="location", frame=frame)

def _key_rot(arm, bname: str, rot: Tuple[float, float, float], frame: int) -> None:
    pb = arm.pose.bones.get(bname)
    if not pb:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = rot
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)

def setup_eye_look_at(char: Dict[str, Any], initial_world_target: Tuple[float, float, float]) -> Any:
    """Attach a world-space Empty to TGT-Eyes via COPY_LOCATION so Snow & Rain both aim accurately without autoexec."""
    import bpy
    arm = char["armature"]
    rig_key = char["rig_key"]
    # Fix Rain eye_target_parents back to 1 (Head) instead of broken 0 (Root)
    face_pb = arm.pose.bones.get("Properties_Face")
    if face_pb and "eye_target_parents" in face_pb:
        face_pb["eye_target_parents"] = 1
    tgt_pb = arm.pose.bones.get(FACIAL_BONES[rig_key]["eye_target"])
    empty = bpy.data.objects.new(f"{char['name']}_EyeLookTarget", None)
    empty.empty_display_size = 0.05
    empty.location = initial_world_target
    char["collection"].objects.link(empty)
    if tgt_pb:
        # Remove conflicting Armature constraint on Rain TGT-Eyes if present so COPY_LOCATION is clean
        for c in list(tgt_pb.constraints):
            if c.type == "ARMATURE":
                tgt_pb.constraints.remove(c)
        con = tgt_pb.constraints.new("COPY_LOCATION")
        con.name = "TSF_EyeLookAt"
        con.target = empty
        con.use_x = True
        con.use_y = True
        con.use_z = True
        con.influence = 1.0
    char["eye_look_target"] = empty
    return empty

def animate_eye_look_at(
    char: Dict[str, Any],
    gaze_keyframes: Sequence[Tuple[int, Tuple[float, float, float]]],
    f_start: int,
    f_end: int,
    fps: int = 30,
    saccade_amp: float = 0.028,
) -> None:
    """Key world-space eye look target with subtle natural saccades so eyes never freeze dead-eyed."""
    empty = char.get("eye_look_target")
    if empty is None:
        empty = setup_eye_look_at(char, gaze_keyframes[0][1])
    ordered = sorted(gaze_keyframes, key=lambda x: x[0])
    for f, pos in ordered:
        empty.location = pos
        empty.keyframe_insert(data_path="location", frame=f)
    # Add gentle saccade micro-shifts every ~45 frames between main gaze targets
    step = max(30, int(round(fps * 1.4)))
    seed = sum(ord(c) for c in char["name"])
    for f in range(f_start + 18, f_end - 8, step):
        # Find current base target
        base = ordered[0][1]
        for kf, pos in ordered:
            if f >= kf:
                base = pos
        dx = saccade_amp * math.sin(f * 0.13 + seed)
        dz = saccade_amp * 0.7 * math.cos(f * 0.17 + seed * 1.3)
        empty.location = (base[0] + dx, base[1], base[2] + dz)
        empty.keyframe_insert(data_path="location", frame=f)

def apply_phoneme_lipsync(
    char: Dict[str, Any],
    seg_start_frame: int,
    wav_path: str,
    words_json_path: Optional[str] = None,
    fallback_text: str = "",
    fps: int = 30,
    smile_bias: Tuple[float, float] = (0.0, 0.0),
) -> Dict[str, Any]:
    """Drive jaw, upper/lower lips, and mouth corners from actual audio RMS + Portuguese word timestamps."""
    arm = char["armature"]
    fb = FACIAL_BONES[char["rig_key"]]
    rms_env = _audio_frame_rms(wav_path, fps=fps)
    n_frames = len(rms_env)
    if n_frames == 0:
        return {"frames": 0, "visemesKeyed": 0}

    words: List[Dict[str, Any]] = []
    if words_json_path:
        wdata = json.load(open(words_json_path, encoding="utf-8"))
        words = wdata.get("words") or []
    if not words and fallback_text:
        # Evenly distribute fallback text across active RMS span
        toks = fallback_text.split()
        dur = n_frames / float(fps)
        for i, tok in enumerate(toks):
            words.append({"word": tok, "start": i * dur / max(1, len(toks)), "end": (i + 1) * dur / max(1, len(toks))})

    # Build per-frame target viseme across the segment
    frame_visemes: List[str] = ["REST"] * n_frames
    for w in words:
        ws = max(0, int(round(float(w["start"]) * fps)))
        we = min(n_frames, max(ws + 1, int(round(float(w["end"]) * fps))))
        vis = word_to_visemes_pt(str(w.get("word") or ""))
        span = we - ws
        for k, v in enumerate(vis):
            a = ws + int(round(k * span / len(vis)))
            b = ws + int(round((k + 1) * span / len(vis)))
            for fi in range(a, min(n_frames, max(a + 1, b))):
                frame_visemes[fi] = v

    # Close mouth cleanly 1 frame before speech
    f0 = max(1, seg_start_frame - 1)
    _key_rot(arm, fb["jaw"], (0.0, 0.0, 0.0), f0)
    _key_loc(arm, fb["lip_top"], (0.0, 0.0, 0.0), f0)
    _key_loc(arm, fb["lip_bot"], (0.0, 0.0, 0.0), f0)

    keyed = 0
    # Key every 2 frames (15 Hz viseme resolution = crisp cinema lip-sync without jitter)
    for fi in range(0, n_frames, 2):
        f = seg_start_frame + fi
        e = rms_env[fi]
        v = frame_visemes[fi]
        # Silence gate: if RMS is below 0.07, mouth closes to REST!
        if e < 0.07:
            v = "REST"
            gain = 0.0
        else:
            gain = min(1.15, 0.45 + 0.70 * e)
        jaw_rx, lt_y, lb_y, cx, cy = VISEMES[v]
        # On BMP bilabial closure, keep lips firmly pressed even with vocal energy
        if v == "BMP":
            _key_rot(arm, fb["jaw"], (0.005, 0.0, 0.0), f)
            _key_loc(arm, fb["lip_top"], (0.0, lt_y, 0.0), f)
            _key_loc(arm, fb["lip_bot"], (0.0, lb_y, 0.0), f)
        else:
            _key_rot(arm, fb["jaw"], (jaw_rx * gain, 0.0, 0.0), f)
            _key_loc(arm, fb["lip_top"], (0.0, lt_y * gain, 0.0), f)
            _key_loc(arm, fb["lip_bot"], (0.0, lb_y * gain, 0.0), f)
        # Corner spread/rounding + expression smile bias
        _key_loc(arm, fb["corner_l"], (cx * gain, smile_bias[0] + cy * gain, 0.0), f)
        _key_loc(arm, fb["corner_r"], (-cx * gain, smile_bias[1] + cy * gain, 0.0), f)
        keyed += 1

    # Guaranteed closed mouth at end of segment
    f_end = seg_start_frame + n_frames + 1
    _key_rot(arm, fb["jaw"], (0.0, 0.0, 0.0), f_end)
    _key_loc(arm, fb["lip_top"], (0.0, 0.0, 0.0), f_end)
    _key_loc(arm, fb["lip_bot"], (0.0, 0.0, 0.0), f_end)
    _key_loc(arm, fb["corner_l"], (0.0, smile_bias[0], 0.0), f_end)
    _key_loc(arm, fb["corner_r"], (0.0, smile_bias[1], 0.0), f_end)
    return {"frames": n_frames, "visemesKeyed": keyed, "words": len(words)}

def apply_expression_and_blinks(
    char: Dict[str, Any],
    expr_keyframes: Sequence[Tuple[int, str, float]],
    f_start: int,
    f_end: int,
    fps: int = 30,
    speech_wavs: Optional[Sequence[Tuple[int, str]]] = None,
) -> None:
    """Animate expressive brows (with audio-emphasis accents), open alert eyelids, and non-conflicting blinks."""
    arm = char["armature"]
    fb = FACIAL_BONES[char["rig_key"]]
    ordered = sorted(expr_keyframes, key=lambda x: x[0])

    def _expr_at(f: int):
        cur = ordered[0]
        for item in ordered:
            if f >= item[0]:
                cur = item
        _, emo, inten = cur
        base = EXPRESSION_PRESETS.get(emo, EXPRESSION_PRESETS["neutral"])
        return tuple(v * float(inten) for v in base)

    # Precompute audio brow accents from speech RMS peaks
    brow_accent: Dict[int, float] = {}
    for sf, wpath in (speech_wavs or []):
        env = _audio_frame_rms(wpath, fps=fps)
        for i in range(0, len(env), 8):
            if env[i] > 0.65:
                brow_accent[sf + i] = 0.0045 * min(1.2, env[i])

    # Key brows & eyelids every 10 frames so transitions + accents are alive
    for f in range(f_start, f_end + 1, 10):
        bl, br, ll, lr, sl, sr = _expr_at(f)
        acc = max((v for kf, v in brow_accent.items() if abs(kf - f) <= 5), default=0.0)
        _key_loc(arm, fb["brow_l"], (0.0, bl + acc, 0.0), f)
        _key_loc(arm, fb["brow_r"], (0.0, br + acc * 0.9, 0.0), f)
        _key_loc(arm, fb["lid_upper_l"], (0.0, ll, 0.0), f)
        _key_loc(arm, fb["lid_upper_r"], (0.0, lr, 0.0), f)

    # Crisp 5-frame natural blinks returning to the CURRENT expression eyelid height (never droopy!)
    seed = sum(ord(c) for c in char["name"]) % 25
    f = f_start + 24 + seed
    while f < f_end - 8:
        _, _, ll, lr, _, _ = _expr_at(f)
        _key_loc(arm, fb["lid_upper_l"], (0.0, ll, 0.0), f - 2)
        _key_loc(arm, fb["lid_upper_r"], (0.0, lr, 0.0), f - 2)
        _key_loc(arm, fb["lid_upper_l"], (0.0, -0.017, 0.0), f)
        _key_loc(arm, fb["lid_upper_r"], (0.0, -0.017, 0.0), f)
        _key_loc(arm, fb["lid_upper_l"], (0.0, ll, 0.0), f + 3)
        _key_loc(arm, fb["lid_upper_r"], (0.0, lr, 0.0), f + 3)
        f += 72 + (f % 23)
