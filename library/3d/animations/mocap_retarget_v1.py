"""anim_mocap_retarget_v1 — Real motion-capture & studio clip retargeting library for Snow v4.2 & Rain v3.2.

Sources & Licenses (all commercially usable):
  1. Quaternius Universal Animation Library (CC0 1.0 Public Domain)
     https://github.com/J-Ponzo/gltf-universal-animation-library
     (Standard free release from https://quaternius.itch.io/universal-animation-library)
  2. CMU Graphics Lab Motion Capture Database — MotionBuilder-friendly BVH conversion by Bruce Hahne
     https://github.com/una-dinosauria/cmu-mocap (original: http://mocap.cs.cmu.edu)
     Free for all uses including commercial (attribution: CMU Graphics Lab Motion Capture Database).
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

COMPONENT_ID = "anim_mocap_retarget_v1"
MOCAP_CACHE_DIR = Path("/var/tmp/tsf-mocap-clips")
QUATERNIUS_GLTF = MOCAP_CACHE_DIR / "quaternius-ual" / "glTF" / "AnimationLibrary_Godot_Standard.gltf"
CMU_DIR = MOCAP_CACHE_DIR / "cmu"
CMU_BASE_URL = "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data"

CLIP_CATALOG: Dict[str, Dict[str, Any]] = {
    "sitting_idle": {"source": "quaternius", "license": "CC0-1.0", "action": "Sitting_Idle_Loop", "upper_only": False, "description": "Natural seated idle with subtle breathing and relaxed arms"},
    "sitting_talk": {"source": "quaternius", "license": "CC0-1.0", "action": "Sitting_Talking_Loop", "upper_only": False, "description": "Seated conversational talking loop with hand gestures"},
    "standing_idle": {"source": "quaternius", "license": "CC0-1.0", "action": "Idle_Loop", "upper_only": False, "description": "Standing relaxed idle loop"},
    "standing_talk": {"source": "quaternius", "license": "CC0-1.0", "action": "Idle_Talking_Loop", "upper_only": False, "description": "Standing talking loop with conversational hand movement"},
    "interact_reach": {"source": "quaternius", "license": "CC0-1.0", "action": "Interact", "upper_only": True, "description": "Reaching out to touch or show an object"},
    "talk_explain_a": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "18_08.bvh", "subj": "018", "start_sec": 1.5, "upper_only": True, "description": "Conversation — explaining animatedly with natural hand gestures (Subject A)"},
    "talk_listen_react_b": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "19_08.bvh", "subj": "019", "start_sec": 1.5, "upper_only": True, "description": "Conversation — listening, nodding, reacting and replying (Subject B)"},
    "roast_indignant_a": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "18_10.bvh", "subj": "018", "start_sec": 2.0, "upper_only": True, "description": "Quarrel/roast — emphatic indignant hand gestures (Subject A)"},
    "defensive_react_b": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "19_10.bvh", "subj": "019", "start_sec": 2.0, "upper_only": True, "description": "Quarrel/defensive — reactive defensive gestures (Subject B)"},
    "roast_emphatic_a": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "18_11.bvh", "subj": "018", "start_sec": 1.5, "upper_only": True, "description": "Animated disagreement with broad expressive gestures (Subject A)"},
    "defensive_plead_b": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "19_11.bvh", "subj": "019", "start_sec": 1.5, "upper_only": True, "description": "Defensive counter-gesturing and pleading hands (Subject B)"},
    "point_and_react": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "22_21.bvh", "subj": "022", "start_sec": 0.5, "upper_only": True, "description": "Seated conversation reaction to emphatic pointing"},
    "point_emphatic": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "23_21.bvh", "subj": "023", "start_sec": 0.5, "upper_only": True, "description": "Seated conversation — emphatic pointing and hand gesture"},
    "arguing_expressive": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "80_48.bvh", "subj": "080", "start_sec": 1.0, "upper_only": True, "description": "Expressive arguing / exasperated hand gestures"},
    "shrug": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "141_21.bvh", "subj": "141", "start_sec": 0.2, "upper_only": True, "description": "Natural shoulder and hand shrug"},
    "storytelling": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "138_11.bvh", "subj": "138", "start_sec": 0.5, "upper_only": True, "description": "Animated storytelling / presenting with hands"},
    "seated_fidget": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "13_05.bvh", "subj": "013", "start_sec": 4.0, "upper_only": True, "description": "Seated chin-in-hand / fidgeting idle"},
    "wave_point": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "13_27.bvh", "subj": "013", "start_sec": 1.0, "upper_only": True, "description": "Waving and pointing hand gesture"},
}

CMU_BONE_MAP = {
    "spine": "Spine", "chest": "Spine1", "neck": "Neck", "head": "Head",
    "shoulder_l": "LeftShoulder", "upperarm_l": "LeftArm", "forearm_l": "LeftForeArm", "hand_l": "LeftHand",
    "shoulder_r": "RightShoulder", "upperarm_r": "RightArm", "forearm_r": "RightForeArm", "hand_r": "RightHand",
}

QUATERNIUS_BONE_MAP = {
    "spine": "DEF-spine.001", "chest": "DEF-spine.003", "neck": "DEF-neck", "head": "DEF-head",
    "shoulder_l": "DEF-shoulder.L", "upperarm_l": "DEF-upper_arm.L", "forearm_l": "DEF-forearm.L", "hand_l": "DEF-hand.L",
    "shoulder_r": "DEF-shoulder.R", "upperarm_r": "DEF-upper_arm.R", "forearm_r": "DEF-forearm.R", "hand_r": "DEF-hand.R",
    "thigh_l": "DEF-thigh.L", "shin_l": "DEF-shin.L", "thigh_r": "DEF-thigh.R", "shin_r": "DEF-shin.R",
}

TARGET_BONE_ORDER = [
    "spine", "chest", "neck", "head",
    "shoulder_l", "upperarm_l", "forearm_l", "hand_l",
    "shoulder_r", "upperarm_r", "forearm_r", "hand_r",
]

TARGET_BONE_MAP = {
    "snow": {
        "spine": "FK-Spine", "chest": "FK-Chest", "neck": "FK-Neck", "head": "FK-Head",
        "shoulder_l": "FK-Shoulder.L", "upperarm_l": "FK-UpperArm.L", "forearm_l": "FK-Forearm.L", "hand_l": "FK-Hand.L",
        "shoulder_r": "FK-Shoulder.R", "upperarm_r": "FK-UpperArm.R", "forearm_r": "FK-Forearm.R", "hand_r": "FK-Hand.R",
        "thigh_l": "FK-Thigh.L", "shin_l": "FK-Knee.L", "thigh_r": "FK-Thigh.R", "shin_r": "FK-Knee.R",
    },
    "rain": {
        "spine": "FK-Spine", "chest": "FK-Chest", "neck": "FK-Neck", "head": "FK-Head",
        "shoulder_l": "MSTR-Clavicle.L", "upperarm_l": "FK-Upperarm.L", "forearm_l": "FK-Forearm.L", "hand_l": "FK-Hand.L",
        "shoulder_r": "MSTR-Clavicle.R", "upperarm_r": "FK-Upperarm.R", "forearm_r": "FK-Forearm.R", "hand_r": "FK-Hand.R",
        "thigh_l": "FK-Thigh.L", "shin_l": "FK-Shin.L", "thigh_r": "FK-Thigh.R", "shin_r": "FK-Shin.R",
    },
}

def ensure_clip_cached(clip_id: str) -> Path:
    if clip_id not in CLIP_CATALOG:
        raise KeyError(f"Unknown mocap clip {clip_id!r}. Available: {sorted(CLIP_CATALOG)}")
    meta = CLIP_CATALOG[clip_id]
    if meta["source"] == "quaternius":
        if not QUATERNIUS_GLTF.is_file():
            MOCAP_CACHE_DIR.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "clone", "--depth", "1", "https://github.com/J-Ponzo/gltf-universal-animation-library.git", str(MOCAP_CACHE_DIR / "quaternius-ual")], check=True)
        return QUATERNIUS_GLTF
    elif meta["source"] == "cmu":
        CMU_DIR.mkdir(parents=True, exist_ok=True)
        out = CMU_DIR / meta["file"]
        if not out.is_file() or out.stat().st_size == 0:
            url = f"{CMU_BASE_URL}/{meta['subj']}/{meta['file']}"
            subprocess.run(["curl", "-sLf", url, "-o", str(out)], check=True)
        return out
    raise ValueError(f"Unsupported source: {meta['source']}")

_EXTRACTED_CACHE: Dict[Tuple[str, int], List[Dict[str, Any]]] = {}

def _detect_source_facing_fix(src_arm, bone_map: Dict[str, str]):
    from mathutils import Matrix
    lb = src_arm.data.bones.get(bone_map.get("upperarm_l", ""))
    rb = src_arm.data.bones.get(bone_map.get("upperarm_r", ""))
    if lb and rb:
        vec_r_to_l = src_arm.matrix_world.to_3x3() @ (lb.head_local - rb.head_local)
        if vec_r_to_l.x < 0.0:
            return Matrix.Rotation(math.pi, 3, "Z")
    return Matrix.Identity(3)

def _hips_yaw_inv(ev, src_world_rot):
    from mathutils import Matrix
    pb_l = ev.pose.bones.get("LeftUpLeg") or ev.pose.bones.get("LeftShoulder") or ev.pose.bones.get("DEF-thigh.L")
    pb_r = ev.pose.bones.get("RightUpLeg") or ev.pose.bones.get("RightShoulder") or ev.pose.bones.get("DEF-thigh.R")
    if pb_l and pb_r:
        v_rl = src_world_rot @ (pb_l.head - pb_r.head)
        yaw = math.atan2(v_rl.y, v_rl.x)
        return Matrix.Rotation(-yaw, 3, "Z")
    return Matrix.Identity(3)

def extract_clip_deltas(clip_id: str, fps: int = 30) -> List[Dict[str, Any]]:
    cache_key = (clip_id, fps)
    if cache_key in _EXTRACTED_CACHE:
        return _EXTRACTED_CACHE[cache_key]
    import bpy
    from mathutils import Matrix
    meta = CLIP_CATALOG[clip_id]
    path = ensure_clip_cached(clip_id)
    before_objs = set(bpy.data.objects)
    before_acts = set(bpy.data.actions)
    before_arms = set(bpy.data.armatures)
    if meta["source"] == "cmu":
        bpy.ops.import_anim.bvh(filepath=str(path), global_scale=0.056, update_scene_fps=False, update_scene_duration=False)
        bone_map = CMU_BONE_MAP
    else:
        bpy.ops.import_scene.gltf(filepath=str(path))
        bone_map = QUATERNIUS_BONE_MAP
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    src_arm = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if src_arm is None:
        raise RuntimeError(f"No armature found when importing {clip_id} from {path}")
    if meta["source"] == "quaternius":
        act_name = meta["action"]
        act = next((a for a in bpy.data.actions if a not in before_acts and (a.name == act_name or a.name.startswith(act_name))), None)
        if act is None:
            act = next((a for a in bpy.data.actions if act_name in a.name), None)
        if act is None:
            raise RuntimeError(f"Action {act_name!r} not found in {path}")
        if not src_arm.animation_data:
            src_arm.animation_data_create()
        src_arm.animation_data.action = act
        src_fps = 30.0
    else:
        act = src_arm.animation_data.action if src_arm.animation_data else None
        src_fps = 120.0
    f_min = int(round(act.frame_range[0])) if act else 1
    f_max = int(round(act.frame_range[1])) if act else 30
    align_mat = _detect_source_facing_fix(src_arm, bone_map)
    src_world_rot = align_mat @ src_arm.matrix_world.to_3x3()
    scene = bpy.context.scene
    saved_frame = scene.frame_current
    rest_rots: Dict[str, Any] = {}
    if meta["source"] == "cmu":
        scene.frame_set(f_min)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = src_arm.evaluated_get(dg)
        rest_yaw_inv = _hips_yaw_inv(ev, src_world_rot)
        for role, bname in bone_map.items():
            pb = ev.pose.bones.get(bname)
            if pb:
                rest_rots[role] = (rest_yaw_inv @ src_world_rot @ pb.matrix.to_3x3()).normalized()
    else:
        for role, bname in bone_map.items():
            db = src_arm.data.bones.get(bname)
            if db:
                rest_rots[role] = (src_world_rot @ db.matrix_local.to_3x3()).normalized()
    start_sec = float(meta.get("start_sec", 0.0))
    start_src_f = f_min + int(round(start_sec * src_fps))
    if start_src_f >= f_max - int(src_fps * 0.5):
        start_src_f = f_min + (1 if meta["source"] == "cmu" else 0)
    step = max(1, int(round(src_fps / float(fps))))
    max_samples = fps * 12
    samples: List[Dict[str, Any]] = []
    f = start_src_f
    while f <= f_max and len(samples) < max_samples:
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = src_arm.evaluated_get(dg)
        frame_deltas: Dict[str, Any] = {}
        root_yaw_inv = _hips_yaw_inv(ev, src_world_rot) if meta["source"] == "cmu" else Matrix.Identity(3)
        for role, bname in bone_map.items():
            if role not in rest_rots:
                continue
            pb = ev.pose.bones.get(bname)
            if not pb:
                continue
            cur_rot = (root_yaw_inv @ src_world_rot @ pb.matrix.to_3x3()).normalized()
            delta_mat = cur_rot @ rest_rots[role].inverted()
            frame_deltas[role] = delta_mat.to_quaternion().normalized()
        samples.append(frame_deltas)
        f += step
    scene.frame_set(saved_frame)
    for o in new_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions):
        if a not in before_acts and a.users == 0:
            bpy.data.actions.remove(a)
    for ar in list(bpy.data.armatures):
        if ar not in before_arms and ar.users == 0:
            bpy.data.armatures.remove(ar)
    _EXTRACTED_CACHE[cache_key] = samples
    return samples

def _slerp_delta(q_delta, weight: float):
    from mathutils import Quaternion
    ident = Quaternion((1.0, 0.0, 0.0, 0.0))
    if weight <= 0.0:
        return ident
    if weight >= 1.0:
        return q_delta
    return ident.slerp(q_delta, weight)

def _apply_armature_deltas_exact(arm, rig_key: str, deltas: Dict[str, Any], frame: int, base_euler_offsets=None, role_weights=None) -> None:
    from mathutils import Euler, Matrix, Quaternion
    tmap = TARGET_BONE_MAP[rig_key]
    arm_rots: Dict[str, Matrix] = {}
    for pb in arm.pose.bones:
        if pb.name not in tmap.values():
            arm_rots[pb.name] = pb.bone.matrix_local.to_3x3()
    for role in TARGET_BONE_ORDER:
        bname = tmap.get(role)
        if not bname:
            continue
        pb = arm.pose.bones.get(bname)
        if not pb:
            continue
        db = pb.bone
        B0 = db.matrix_local.to_3x3()
        if pb.parent:
            P0 = pb.parent.bone.matrix_local.to_3x3()
            P_cur = arm_rots.get(pb.parent.name, P0)
            parent_carry = P_cur @ P0.inverted() @ B0
        else:
            parent_carry = B0
        q_delta = deltas.get(role, Quaternion((1.0, 0.0, 0.0, 0.0)))
        if role in ("spine", "chest"):
            e = q_delta.to_euler("XYZ")
            e.x = max(-0.26, min(0.26, e.x))
            e.y = max(-0.20, min(0.20, e.y))
            e.z = max(-0.35, min(0.35, e.z))
            q_delta = e.to_quaternion()
        w = (role_weights or {}).get(role, 1.0)
        q_scaled = _slerp_delta(q_delta, w)
        if base_euler_offsets and role in base_euler_offsets:
            q_off = Euler(base_euler_offsets[role], "XYZ").to_quaternion()
            q_scaled = (q_off @ q_scaled).normalized()
        R_des = (q_scaled.to_matrix() @ B0).normalized()
        R_basis = (parent_carry.inverted() @ R_des).normalized()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = R_basis.to_quaternion().normalized()
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        arm_rots[bname] = R_des

def apply_relaxed_seated_legs(char: Dict[str, Any], frame: int, legs_extended: bool = True) -> None:
    from mathutils import Euler, Matrix
    arm = char["armature"]
    rig_key = char["rig_key"]
    tmap = TARGET_BONE_MAP[rig_key]
    thigh_rx = -1.42 if legs_extended else -1.45
    shin_rx = -1.25 if legs_extended else -0.25
    for side, sgn in (("l", 1.0), ("r", -1.0)):
        tpb = arm.pose.bones.get(tmap[f"thigh_{side}"])
        spb = arm.pose.bones.get(tmap[f"shin_{side}"])
        if not tpb:
            continue
        T0 = tpb.bone.matrix_local.to_3x3()
        P0 = tpb.parent.bone.matrix_local.to_3x3() if tpb.parent else Matrix.Identity(3)
        R_thigh_des = (Euler((thigh_rx, 0.0, sgn * 0.08), "XYZ").to_matrix() @ T0).normalized()
        R_thigh_basis = ((P0 @ P0.inverted() @ T0).inverted() @ R_thigh_des).normalized()
        tpb.rotation_mode = "QUATERNION"
        tpb.rotation_quaternion = R_thigh_basis.to_quaternion().normalized()
        tpb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        if spb:
            S0 = spb.bone.matrix_local.to_3x3()
            carry = R_thigh_des @ T0.inverted() @ S0
            R_shin_des = (Euler((shin_rx, 0.0, sgn * 0.06), "XYZ").to_matrix() @ S0).normalized()
            R_shin_basis = (carry.inverted() @ R_shin_des).normalized()
            spb.rotation_mode = "QUATERNION"
            spb.rotation_quaternion = R_shin_basis.to_quaternion().normalized()
            spb.keyframe_insert(data_path="rotation_quaternion", frame=frame)

def apply_natural_hand_curl(char: Dict[str, Any], f_start: int, f_end: int, curl: float = 0.38) -> None:
    arm = char["armature"]
    props = arm.pose.bones.get("Properties_IKFK")
    if props:
        for k in ("ik_fingers_left", "ik_fingers_right"):
            if k in props:
                props[k] = 0.0
    finger_bones = [pb for pb in arm.pose.bones if pb.name.startswith("FK-Finger_") and "_Carpal." not in pb.name]
    if not finger_bones:
        return
    for f in range(f_start, f_end + 1, 15):
        wave = 0.08 * math.sin(f * 0.09)
        for pb in finger_bones:
            pb.rotation_mode = "XYZ"
            c = curl * (0.55 if "Thumb" in pb.name else 1.0) + wave
            pb.rotation_euler = (c, 0.0, 0.0)
            pb.keyframe_insert(data_path="rotation_euler", frame=f)

def apply_mocap_sequence(
    char: Dict[str, Any],
    segments: Sequence[Dict[str, Any]],
    f_start: int,
    f_end: int,
    fps: int = 30,
    seated: bool = True,
    legs_extended: bool = True,
    blend_frames: int = 10,
    sample_step: int = 2,
    breathing_amp: float = 0.028,
) -> Dict[str, Any]:
    from mathutils import Quaternion
    arm = char["armature"]
    rig_key = char["rig_key"]
    clip_data = {seg["clip"]: extract_clip_deltas(seg["clip"], fps=fps) for seg in segments}
    if seated:
        apply_relaxed_seated_legs(char, f_start, legs_extended=legs_extended)
        apply_relaxed_seated_legs(char, f_end, legs_extended=legs_extended)
    apply_natural_hand_curl(char, f_start, f_end, curl=0.35)
    def _sample_seg(seg: Dict[str, Any], f: int):
        frames_list = clip_data[seg["clip"]]
        n_clip = max(1, len(frames_list))
        off = int(seg.get("clip_offset", 0))
        idx = (off + max(0, f - int(seg["f_start"]))) % n_clip
        deltas = frames_list[idx]
        ty = float(seg.get("torso_yaw", 0.0))
        tp = float(seg.get("torso_pitch", 0.0))
        hy = float(seg.get("head_yaw", ty))
        hp = float(seg.get("head_pitch", 0.0))
        inten = float(seg.get("intensity", 0.90))
        t_sec = f / float(fps)
        breath = breathing_amp * math.sin(2.0 * math.pi * 0.27 * t_sec)
        sway = 0.018 * math.sin(2.0 * math.pi * 0.16 * t_sec + 0.7)
        offsets = {
            "spine": (tp * 0.5 + breath * 0.4, sway, ty * 0.45),
            "chest": (tp * 0.5 + breath, sway * 0.8, ty * 0.55),
            "neck": (hp * 0.35, 0.0, (hy - ty) * 0.35),
            "head": (hp * 0.65, 0.0, (hy - ty) * 0.65),
            "shoulder_l": (0.0, -breath * 0.6, 0.0),
            "shoulder_r": (0.0, breath * 0.6, 0.0),
        }
        weights = {
            "spine": 0.45 * inten, "chest": 0.60 * inten, "neck": 0.55 * inten, "head": 0.65 * inten,
            "shoulder_l": 0.80 * inten, "shoulder_r": 0.80 * inten,
            "upperarm_l": 0.95 * inten, "upperarm_r": 0.95 * inten,
            "forearm_l": 1.00 * inten, "forearm_r": 1.00 * inten,
            "hand_l": 0.85 * inten, "hand_r": 0.85 * inten,
        }
        return deltas, offsets, weights
    ordered = sorted(segments, key=lambda s: int(s["f_start"]))
    sample_frames = list(range(f_start, f_end + 1, max(1, sample_step)))
    if f_end not in sample_frames:
        sample_frames.append(f_end)
    ident = Quaternion((1.0, 0.0, 0.0, 0.0))
    for f in sample_frames:
        active_idx = 0
        for i, seg in enumerate(ordered):
            if f >= int(seg["f_start"]):
                active_idx = i
        seg_a = ordered[active_idx]
        d_a, o_a, w_a = _sample_seg(seg_a, f)
        if active_idx > 0 and blend_frames > 0:
            dist = f - int(seg_a["f_start"])
            if 0 <= dist < blend_frames:
                seg_prev = ordered[active_idx - 1]
                d_p, o_p, w_p = _sample_seg(seg_prev, f)
                u = dist / float(blend_frames)
                alpha = u * u * (3.0 - 2.0 * u)
                merged_d = {}
                for role in TARGET_BONE_ORDER:
                    qp = _slerp_delta(d_p.get(role, ident), w_p.get(role, 1.0))
                    qa = _slerp_delta(d_a.get(role, ident), w_a.get(role, 1.0))
                    merged_d[role] = qp.slerp(qa, alpha)
                merged_o = {}
                for role in set(o_p) | set(o_a):
                    vp = o_p.get(role, (0.0, 0.0, 0.0))
                    va = o_a.get(role, (0.0, 0.0, 0.0))
                    merged_o[role] = tuple(vp[k] * (1.0 - alpha) + va[k] * alpha for k in range(3))
                _apply_armature_deltas_exact(arm, rig_key, merged_d, f, base_euler_offsets=merged_o, role_weights=None)
                continue
        _apply_armature_deltas_exact(arm, rig_key, d_a, f, base_euler_offsets=o_a, role_weights=w_a)
    return {
        "character": char["name"],
        "rig_key": rig_key,
        "clipsUsed": [s["clip"] for s in ordered],
        "licenses": sorted({CLIP_CATALOG[s["clip"]]["license"] for s in ordered}),
        "framesKeyed": len(sample_frames),
    }
