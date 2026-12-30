"""anim_facial_acting_v1 — Distinct pt-BR viseme lip-sync, clamped eye look-at (zero eye roll),
and acting-map-driven facial expressions & blinks for Snow v4.2 & Rain v3.2.

Fixes (30/12/2026):
  - Added strict local LIMIT_ROTATION constraints on DEF-Eye.L/R (X: +-16/18 deg, Z: +-22 deg, Y: +-5 deg)
    and safe forward-cone clamping on TGT-Eyes so eyes can NEVER roll back showing whites.
  - Rebalanced VISEMES so OU (pucker), EE (wide spread), FV (lip tuck), BMP (closed press) and AA (open)
    are visibly distinct with less jaw-flap chatter, smoothed RMS envelope, and 2-frame Bezier keying.
  - Added apply_acting_map_face() to drive gaze, expressions, brows, blinks and lip-sync from contracts/acting-map.json.
"""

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
        "eye_deform": ("DEF-Eye.L", "DEF-Eye.R"),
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
        "eye_deform": ("DEF-Eye.L", "DEF-Eye.R"),
    },
}

# Visibly distinct articulatory viseme table:
# (jaw_rx, lip_top_y, lip_bot_y, corner_x_spread, corner_y_lift)
# Restrained jaw_rx + clear lip rounding (OU), wide spread (EE), lower-lip tuck (FV), and bilabial press (BMP).
VISEMES: Dict[str, Tuple[float, float, float, float, float]] = {
    "REST": (0.000,  0.000,  0.000,  0.000,  0.000),  # closed mouth when silent
    "BMP":  (0.000, -0.007,  0.007, -0.004,  0.000),  # M/B/P firm bilabial closure
    "FV":   (0.032,  0.004,  0.011,  0.004,  0.001),  # F/V clear lower-lip tuck
    "OU":   (0.110,  0.008, -0.006, -0.022, -0.003),  # O/U strong rounded pucker
    "AA":   (0.215,  0.007, -0.009,  0.005, -0.002),  # A/Á/Ã clear open vowel (no extreme jaw drop)
    "EE":   (0.078,  0.004, -0.004,  0.020,  0.008),  # E/É/I clear wide spread
    "MID":  (0.062,  0.002, -0.003,  0.003,  0.000),  # L/T/D/N/R/S/Z/K/G neutral consonant
}

# Clean expressive presets with OPEN, ALERT eyelids
# (brow_l_y, brow_r_y, lid_l_y, lid_r_y, smile_l_y, smile_r_y)
EXPRESSION_PRESETS: Dict[str, Tuple[float, float, float, float, float, float]] = {
    "neutral":         ( 0.000,  0.000,  0.002,  0.002,  0.002,  0.002),
    "warm_flirty":     ( 0.006,  0.003,  0.001,  0.001,  0.010,  0.008),
    "happy":           ( 0.007,  0.007,  0.002,  0.002,  0.012,  0.012),
    "smug_proud":      ( 0.009, -0.002,  0.001,  0.002,  0.010,  0.004),
    "shocked":         ( 0.013,  0.013,  0.006,  0.006, -0.003, -0.003),
    "indignant_roast": (-0.007, -0.005,  0.003,  0.003, -0.007, -0.006),
    "awkward_plead":   ( 0.008,  0.003,  0.003,  0.003,  0.004, -0.002),
    "listening":       ( 0.003,  0.003,  0.002,  0.002,  0.004,  0.004),
    "skeptical":       ( 0.008, -0.005,  0.001,  0.003, -0.004, -0.001),
}

# Safe local eye rotation limits (prevents sclera-only eye roll!)
EYE_LIMIT_PITCH_MIN_RAD = math.radians(-18.0)
EYE_LIMIT_PITCH_MAX_RAD = math.radians(16.0)
EYE_LIMIT_YAW_MAX_RAD = math.radians(22.0)
EYE_LIMIT_ROLL_MAX_RAD = math.radians(5.0)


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
    """Compute smoothed normalized [0..1] per-frame speech RMS envelope from a WAV/MP3 file."""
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
    norm = [min(1.10, v / scale) for v in vals]
    # 3-frame moving average removes high-frequency jaw chatter
    smooth = []
    for i in range(len(norm)):
        w0 = norm[max(0, i - 1)]
        w1 = norm[i]
        w2 = norm[min(len(norm) - 1, i + 1)]
        smooth.append(0.25 * w0 + 0.50 * w1 + 0.25 * w2)
    return smooth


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


def clamp_eye_bones(char: Dict[str, Any]) -> int:
    """Add strict local LIMIT_ROTATION constraints on eye deform bones so eyes NEVER roll back."""
    arm = char["armature"]
    rig_key = char["rig_key"]
    names = list(FACIAL_BONES[rig_key]["eye_deform"])
    # Also clamp any MCH-Eye.* or Eye.* bones if present
    for pb in arm.pose.bones:
        low = pb.name.lower()
        if low.startswith(("def-eye.", "mch-eye.")) and pb.name not in names:
            names.append(pb.name)
    count = 0
    for bname in names:
        pb = arm.pose.bones.get(bname)
        if not pb:
            continue
        for c in list(pb.constraints):
            if c.name == "TSF_EyeClamp":
                pb.constraints.remove(c)
        con = pb.constraints.new("LIMIT_ROTATION")
        con.name = "TSF_EyeClamp"
        con.owner_space = "LOCAL"
        con.use_limit_x = True
        con.min_x = EYE_LIMIT_PITCH_MIN_RAD
        con.max_x = EYE_LIMIT_PITCH_MAX_RAD
        con.use_limit_y = True
        con.min_y = -EYE_LIMIT_ROLL_MAX_RAD
        con.max_y = EYE_LIMIT_ROLL_MAX_RAD
        con.use_limit_z = True
        con.min_z = -EYE_LIMIT_YAW_MAX_RAD
        con.max_z = EYE_LIMIT_YAW_MAX_RAD
        con.use_transform_limit = True
        con.influence = 1.0
        count += 1
    return count


def _clamp_gaze_world_target(char: Dict[str, Any], target: Tuple[float, float, float]) -> Tuple[float, float, float]:
    """Keep world gaze target inside a safe forward cone in front of character's eyes."""
    from mathutils import Vector
    arm = char["armature"]
    # Estimate eye center in world space (~1.42m above root for Rain, ~1.52m for Snow, minus seated drop ~0.35m)
    eye_z_local = 1.25 if char["rig_key"] == "snow" else 1.15
    eye_pos = arm.matrix_world @ Vector((0.0, -0.10, eye_z_local))
    fwd = (arm.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()
    right = (arm.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    up = Vector((0.0, 0.0, 1.0))

    v = Vector(target) - eye_pos
    d_fwd = max(0.85, v.dot(fwd))
    d_right = max(-d_fwd * 0.42, min(d_fwd * 0.42, v.dot(right)))
    d_up = max(-d_fwd * 0.30, min(d_fwd * 0.26, v.dot(up)))
    safe = eye_pos + fwd * d_fwd + right * d_right + up * d_up
    return (float(safe.x), float(safe.y), float(safe.z))


def setup_eye_look_at(char: Dict[str, Any], initial_world_target: Tuple[float, float, float]) -> Any:
    """Attach a clamped world-space Empty to TGT-Eyes and enforce local LIMIT_ROTATION on eye bones."""
    import bpy
    arm = char["armature"]
    rig_key = char["rig_key"]
    face_pb = arm.pose.bones.get("Properties_Face")
    if face_pb and "eye_target_parents" in face_pb:
        face_pb["eye_target_parents"] = 1
    clamp_eye_bones(char)
    tgt_pb = arm.pose.bones.get(FACIAL_BONES[rig_key]["eye_target"])
    empty = bpy.data.objects.new(f"{char['name']}_EyeLookTarget", None)
    empty.empty_display_size = 0.05
    empty.location = _clamp_gaze_world_target(char, initial_world_target)
    char["collection"].objects.link(empty)
    if tgt_pb:
        for c in list(tgt_pb.constraints):
            if c.type in ("ARMATURE", "COPY_LOCATION"):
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
    saccade_amp: float = 0.004,
) -> None:
    """Key clamped world-space eye look target with calm, infrequent micro-saccades (zero eye jitter)."""
    empty = char.get("eye_look_target")
    if empty is None or not gaze_keyframes:
        return
    ordered = sorted(gaze_keyframes, key=lambda x: x[0])

    # Key smooth transitions at each planned gaze change + gentle infrequent micro-shifts every ~2.5s
    for idx, (kf, pt) in enumerate(ordered):
        safe = _clamp_gaze_world_target(char, pt)
        if idx > 0:
            prev_f, prev_pt = ordered[idx - 1]
            hold_f = max(prev_f + 1, kf - max(6, int(round(0.28 * fps))))
            if hold_f < kf:
                empty.location = _clamp_gaze_world_target(char, prev_pt)
                empty.keyframe_insert(data_path="location", frame=hold_f)
        empty.location = safe
        empty.keyframe_insert(data_path="location", frame=max(f_start, min(f_end, kf)))

    # Add tiny, calm micro-saccade only every ~75 frames (2.5s) so eyes feel alive without jitter
    if saccade_amp > 0:
        f = f_start + 55
        while f < f_end - 20:
            cur_pt = ordered[0][1]
            for kf, pt in ordered:
                if f >= kf:
                    cur_pt = pt
            sx, sy, sz = _clamp_gaze_world_target(char, cur_pt)
            dx = saccade_amp * math.sin(f * 0.13)
            dz = saccade_amp * 0.6 * math.cos(f * 0.11)
            empty.location = (sx + dx, sy, sz + dz)
            empty.keyframe_insert(data_path="location", frame=f)
            f += 75

    # Guarantee final frame hold
    last_safe = _clamp_gaze_world_target(char, ordered[-1][1])
    empty.location = last_safe
    empty.keyframe_insert(data_path="location", frame=f_end)


def apply_phoneme_lipsync(
    char: Dict[str, Any],
    seg_start_frame: int,
    wav_path: str,
    words_json_path: Optional[str] = None,
    fps: int = 30,
    smile_bias: Tuple[float, float] = (0.0, 0.0),
) -> Dict[str, Any]:
    """Drive distinct jaw + upper/lower lip + mouth corners from smoothed audio RMS + pt-BR visemes."""
    arm = char["armature"]
    fb = FACIAL_BONES[char["rig_key"]]
    env = _audio_frame_rms(wav_path, fps=fps)
    n_frames = len(env)
    if n_frames == 0:
        return {"frames": 0, "visemesKeyed": 0, "words": 0}

    words: List[Dict[str, Any]] = []
    if words_json_path:
        try:
            raw = json.loads(open(words_json_path, encoding="utf-8").read())
            words = raw.get("words", raw) if isinstance(raw, dict) else list(raw)
        except Exception:
            words = []

    frame_visemes: List[str] = ["REST"] * n_frames
    for w in words:
        wtext = str(w.get("word") or w.get("text") or "").strip()
        ws = float(w.get("start", 0.0))
        we = float(w.get("end", ws + 0.15))
        if not wtext or we <= ws:
            continue
        seq = word_to_visemes_pt(wtext)
        sf = max(0, int(round(ws * fps)))
        ef = min(n_frames - 1, int(round(we * fps)))
        span = max(1, ef - sf + 1)
        for idx_f in range(sf, ef + 1):
            vi = min(len(seq) - 1, int(((idx_f - sf) / float(span)) * len(seq)))
            frame_visemes[idx_f] = seq[vi]

    # Clean closed mouth right before segment begins
    f_pre = max(1, seg_start_frame - 2)
    _key_rot(arm, fb["jaw"], (0.0, 0.0, 0.0), f_pre)
    _key_loc(arm, fb["lip_top"], (0.0, 0.0, 0.0), f_pre)
    _key_loc(arm, fb["lip_bot"], (0.0, 0.0, 0.0), f_pre)
    _key_loc(arm, fb["corner_l"], (0.0, smile_bias[0], 0.0), f_pre)
    _key_loc(arm, fb["corner_r"], (0.0, smile_bias[1], 0.0), f_pre)

    # Key every 2 frames so transitions are smooth and distinct (no 1-frame chatter)
    keyed = 0
    for i in range(0, n_frames, 2):
        f = seg_start_frame + i
        e = env[i]
        v = frame_visemes[i]
        if e < 0.09:
            v = "REST"
            gain = 0.0
        else:
            # Stronger, readable articulation (proof-v3): higher floor so quiet
            # syllables still move the mouth, capped to avoid extreme jaw drops.
            gain = min(1.45, 0.80 + 0.65 * e)
            if v == "REST":
                v = "MID"
        jaw_rx, lt_y, lb_y, cx, cy = VISEMES[v]
        if v == "BMP":
            _key_rot(arm, fb["jaw"], (0.0, 0.0, 0.0), f)
            _key_loc(arm, fb["lip_top"], (0.0, lt_y, 0.0), f)
            _key_loc(arm, fb["lip_bot"], (0.0, lb_y, 0.0), f)
        else:
            _key_rot(arm, fb["jaw"], (jaw_rx * gain, 0.0, 0.0), f)
            _key_loc(arm, fb["lip_top"], (0.0, lt_y * gain, 0.0), f)
            _key_loc(arm, fb["lip_bot"], (0.0, lb_y * gain, 0.0), f)
        _key_loc(arm, fb["corner_l"], (cx * gain, smile_bias[0] + cy * gain, 0.0), f)
        _key_loc(arm, fb["corner_r"], (-cx * gain, smile_bias[1] + cy * gain, 0.0), f)
        keyed += 1

    f_end = seg_start_frame + n_frames + 2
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
    """Animate expressive brows (with restrained emphasis accents), open alert eyelids, and natural blinks."""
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

    brow_accent: Dict[int, float] = {}
    for sf, wpath in (speech_wavs or []):
        env = _audio_frame_rms(wpath, fps=fps)
        for i in range(0, len(env), 14):
            if env[i] > 0.72:
                brow_accent[sf + i] = 0.0035 * min(1.1, env[i])

    for f in range(f_start, f_end + 1, 14):
        bl, br, ll, lr, sl, sr = _expr_at(f)
        acc = max((v for kf, v in brow_accent.items() if abs(kf - f) <= 6), default=0.0)
        _key_loc(arm, fb["brow_l"], (0.0, bl + acc, 0.0), f)
        _key_loc(arm, fb["brow_r"], (0.0, br + acc * 0.9, 0.0), f)
        _key_loc(arm, fb["lid_upper_l"], (0.0, ll, 0.0), f)
        _key_loc(arm, fb["lid_upper_r"], (0.0, lr, 0.0), f)

    # Crisp 5-frame natural blinks every ~2.8-3.6 seconds
    # Visible natural blinks (~7 frames) every ~2.2-3.0 s, closing fully so the blink
    # reads even in medium shots.
    lid_close = -0.027 if char["rig_key"] == "snow" else -0.034
    seed = sum(ord(c) for c in char["name"]) % 17
    f = f_start + 26 + seed
    while f < f_end - 8:
        _, _, ll, lr, _, _ = _expr_at(f)
        _key_loc(arm, fb["lid_upper_l"], (0.0, ll, 0.0), f - 2)
        _key_loc(arm, fb["lid_upper_r"], (0.0, lr, 0.0), f - 2)
        _key_loc(arm, fb["lid_upper_l"], (0.0, lid_close, 0.0), f)
        _key_loc(arm, fb["lid_upper_r"], (0.0, lid_close, 0.0), f)
        _key_loc(arm, fb["lid_upper_l"], (0.0, lid_close, 0.0), f + 1)
        _key_loc(arm, fb["lid_upper_r"], (0.0, lid_close, 0.0), f + 1)
        _key_loc(arm, fb["lid_upper_l"], (0.0, ll, 0.0), f + 4)
        _key_loc(arm, fb["lid_upper_r"], (0.0, lr, 0.0), f + 4)
        f += int(round(2.3 * fps)) + (f % max(1, int(round(0.7 * fps))))


def apply_acting_map_face(
    char: Dict[str, Any],
    acting_map: Dict[str, Any],
    char_name: str,
    speech_segments: Optional[Sequence[Dict[str, Any]]] = None,
    f_start: int = 1,
    f_end: Optional[int] = None,
    fps: int = 30,
    default_gaze_point: Tuple[float, float, float] = (0.0, -1.2, 1.2),
) -> Dict[str, Any]:
    """Execute gaze, facial expressions, blinks, and lip-sync directly from contracts/acting-map.json."""
    beats = sorted(acting_map.get("beats", []), key=lambda b: float(b["tStart"]))
    if f_end is None:
        max_t = max(float(b["tEnd"]) for b in beats)
        f_end = max(f_start + 1, int(round(max_t * fps)) + 1)

    gaze_kfs: List[Tuple[int, Tuple[float, float, float]]] = []
    expr_kfs: List[Tuple[int, str, float]] = []

    for b in beats:
        entry = (b.get("acting") or {}).get(char_name)
        if not entry:
            continue
        bf = max(f_start, int(round(float(b["tStart"]) * fps)) + 1)
        gaze = entry.get("gaze") or {}
        wp = gaze.get("worldPoint")
        gf = max(f_start, int(round(float(gaze.get("startSec", b["tStart"])) * fps)) + 1)
        if isinstance(wp, list) and len(wp) == 3:
            gaze_kfs.append((gf, (float(wp[0]), float(wp[1]), float(wp[2]))))
        face = entry.get("face") or {}
        emo = str(face.get("expression") or "neutral")
        inten = float(face.get("intensity", 0.90))
        expr_kfs.append((bf, emo, inten))

    if not gaze_kfs:
        gaze_kfs.append((f_start, default_gaze_point))
    if not expr_kfs:
        expr_kfs.append((f_start, "neutral", 0.85))

    setup_eye_look_at(char, gaze_kfs[0][1])
    animate_eye_look_at(char, gaze_kfs, f_start, f_end, fps=fps, saccade_amp=0.004)

    # Lip-sync for this character's spoken segments
    speech_wavs: List[Tuple[int, str]] = []
    lipsync_reports: List[Dict[str, Any]] = []
    for seg in (speech_segments or []):
        if seg.get("speaker") != char_name:
            continue
        sf = int(seg["fStart"])
        wpath = seg["wav"]
        speech_wavs.append((sf, wpath))
        # Smile bias from matching beat expression
        sb = (0.002, 0.002)
        for kf, emo, inten in expr_kfs:
            if sf >= kf - 6:
                p = EXPRESSION_PRESETS.get(emo, EXPRESSION_PRESETS["neutral"])
                sb = (p[4] * inten * 0.45, p[5] * inten * 0.45)
        rep = apply_phoneme_lipsync(
            char, sf, wpath, words_json_path=seg.get("wordsJson"), fps=fps, smile_bias=sb
        )
        lipsync_reports.append(rep)

    apply_expression_and_blinks(char, expr_kfs, f_start, f_end, fps=fps, speech_wavs=speech_wavs)
    # Listener brow reaction: one visible brow change timed with the body reaction
    # (~0.3 s after the other person starts talking), eased in, held, partially released.
    arm = char["armature"]
    fb = FACIAL_BONES[char["rig_key"]]
    brow_reactions = 0
    for b in beats:
        entry = (b.get("acting") or {}).get(char_name)
        if not entry or entry.get("role") != "listener":
            continue
        t0 = float(b["tStart"]); t1 = float(b["tEnd"])
        emo = str((entry.get("face") or {}).get("expression") or "neutral")
        inten = float((entry.get("face") or {}).get("intensity", 0.9))
        base = EXPRESSION_PRESETS.get(emo, EXPRESSION_PRESETS["neutral"])
        bl, br = base[0] * inten, base[1] * inten
        sign = 1.0 if (bl + br) >= 0 else -1.0
        rs = t0 + 0.30
        ra = min(t1 - 0.5, rs + 0.7)
        rr = min(t1, ra + 1.4)
        if ra <= rs:
            continue
        for t, k in ((rs, 0.0), (ra, 1.0), (rr, 0.6)):
            f = max(f_start, int(round(t * fps)) + 1)
            _key_loc(arm, fb["brow_l"], (0.0, bl + sign * 0.007 * k + (0.003 * k if emo == "skeptical" else 0.0), 0.0), f)
            _key_loc(arm, fb["brow_r"], (0.0, br + sign * 0.007 * k - (0.003 * k if emo == "skeptical" else 0.0), 0.0), f)
        brow_reactions += 1
    return {
        "character": char_name,
        "gazeKeyframes": len(gaze_kfs),
        "expressionKeyframes": len(expr_kfs),
        "spokenSegments": len(lipsync_reports),
        "listenerBrowReactions": brow_reactions,
    }
