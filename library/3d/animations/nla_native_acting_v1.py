"""anim_nla_native_acting_v1 — Native Blender NLA studio motion-capture acting engine.

Plays authored Rocketbox studio mocap clips (talk, listen, idle, idle_breathe, idle_look_around,
wave, sit_chair_idle, etc.) directly on the character's native Bip01 skeleton through Blender
NLA tracks with smooth crossfades.

Zero custom retargeting math: clavicles, shoulders, spine, chest, neck, head, arms, wrists,
and fingers move with authentic human fluidity.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

COMPONENT_ID = "anim_nla_native_acting_v1"


def _assign_object_slot(strip: Any, action: Any) -> None:
    """Blender 4.4+ slotted action support for NLA strips."""
    if hasattr(strip, "action_slot") and getattr(action, "slots", None):
        for sl in action.slots:
            if sl.target_id_type == "OBJECT":
                strip.action_slot = sl
                return


def schedule_nla_clips(
    armature: Any,
    actions: Dict[str, Any],
    segments: List[Dict[str, Any]],
    fps: float = 24.0,
    blend_frames: int = 10,
) -> List[Dict[str, Any]]:
    """Schedule a sequence of native NLA strips with smooth crossfade blends.

    Each segment dict:
      - clip: str (e.g. 'talk', 'listen', 'idle', 'idle_breathe', 'wave')
      - t_start: float (seconds)
      - t_end: float (seconds)
      - clip_offset_sec: float (optional offset into the source mocap clip for variety)
      - scale: float (optional playback speed multiplier, default 1.0)
    """
    armature.animation_data_create()
    armature.animation_data.action = None
    for tr in list(armature.animation_data.nla_tracks):
        armature.animation_data.nla_tracks.remove(tr)

    # One NLA track per segment (stacked bottom-to-top) guarantees zero strip collisions
    # and clean crossfade blending via blend_in.

    scheduled = []
    ordered = sorted(segments, key=lambda s: float(s["t_start"]))
    for idx, seg in enumerate(ordered):
        clip_name = seg["clip"]
        act = actions.get(clip_name) or actions.get("idle")
        if act is None:
            raise KeyError(f"Action '{clip_name}' not found in {list(actions.keys())}")

        t0 = float(seg["t_start"])
        t1 = float(seg["t_end"])
        f0 = max(1, int(round(t0 * fps)) + 1)
        f1 = max(f0 + 4, int(round(t1 * fps)) + 1)

        # Overlap by blend_frames with previous strip for seamless NLA crossfade
        strip_start = max(1, f0 - (blend_frames // 2 if idx > 0 else 0))
        strip_end = f1 + (blend_frames // 2 if idx < len(ordered) - 1 else 0)
        desired_len = max(4, strip_end - strip_start)

        src_start, src_end = float(act.frame_range[0]), float(act.frame_range[1])
        src_len = max(10.0, src_end - src_start)
        offset_frames = float(seg.get("clip_offset_sec", 0.0)) * fps
        act_start = src_start + (offset_frames % max(1.0, src_len - 24.0))
        act_end = min(src_end, act_start + desired_len)

        tr = armature.animation_data.nla_tracks.new()
        tr.name = f"NativeMocap_{idx:02d}_{clip_name}"
        strip = tr.strips.new(f"{clip_name}_{idx}", strip_start, act)
        _assign_object_slot(strip, act)
        strip.action_frame_start = act_start
        strip.action_frame_end = act_end
        strip.scale = float(seg.get("scale", 1.0))
        if (act_end - act_start) < desired_len - 2:
            strip.repeat = max(1.0, desired_len / max(1.0, act_end - act_start))
        strip.frame_end = strip_end
        strip.extrapolation = "HOLD" if idx == 0 else ("HOLD_FORWARD" if idx == len(ordered) - 1 else "NOTHING")
        strip.blend_type = "REPLACE"
        strip.use_auto_blend = False
        strip.blend_in = float(blend_frames) if idx > 0 else 0.0
        strip.blend_out = float(blend_frames) if idx < len(ordered) - 1 else 0.0

        scheduled.append({
            "clip": clip_name,
            "track": tr.name,
            "frames": [strip_start, strip_end],
            "actionRange": [round(act_start, 1), round(act_end, 1)],
        })

    return scheduled


def apply_acting_map_nla(
    armature: Any,
    actions: Dict[str, Any],
    acting_map: Dict[str, Any],
    char_name: str,
    total_duration_sec: float,
    fps: float = 24.0,
    blend_frames: int = 10,
    clip_offsets: Optional[Dict[str, float]] = None,
) -> List[Dict[str, Any]]:
    """Build and schedule native NLA segments for a character directly from contracts/acting-map.json."""
    offsets = clip_offsets or {}
    beats = sorted(acting_map.get("beats", []), key=lambda b: float(b.get("tStart", 0.0)))
    segments: List[Dict[str, Any]] = []
    cursor = 0.0

    for b_idx, beat in enumerate(beats):
        t0 = max(cursor, float(beat.get("tStart", 0.0)))
        t1 = min(total_duration_sec, float(beat.get("tEnd", total_duration_sec)))
        if t0 > cursor + 0.60:
            segments.append({
                "clip": "idle",
                "t_start": cursor,
                "t_end": t0,
                "clip_offset_sec": offsets.get("idle", 0.5),
            })

        entry = (beat.get("acting") or {}).get(char_name) or {}
        role = entry.get("role", "listener")
        if role == "speaker":
            clip = "talk"
            off = offsets.get(f"talk_{b_idx}", offsets.get("talk", 2.0 + b_idx * 4.5))
        else:
            clip = "listen"
            off = offsets.get(f"listen_{b_idx}", offsets.get("listen", 1.5 + b_idx * 3.5))

        if t1 > t0 + 0.05:
            segments.append({
                "clip": clip,
                "t_start": t0,
                "t_end": t1,
                "clip_offset_sec": off,
            })
            cursor = t1

    if cursor < total_duration_sec - 0.05:
        segments.append({
            "clip": "idle",
            "t_start": cursor,
            "t_end": total_duration_sec,
            "clip_offset_sec": offsets.get("idle_end", 2.0),
        })

    if not segments:
        segments.append({"clip": "idle", "t_start": 0.0, "t_end": total_duration_sec, "clip_offset_sec": 0.0})

    return schedule_nla_clips(armature, actions, segments, fps=fps, blend_frames=blend_frames)
