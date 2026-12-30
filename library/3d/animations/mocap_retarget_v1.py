"""anim_mocap_retarget_v1 — Natural, restrained, purposeful acting library for Snow v4.2 & Rain v3.2.

Supports two workflows:
  1. Primary (recommended): Acting-map-driven eased studio poses (apply_acting_map_body),
     executing contracts/acting-map.json with strict anatomical joint limits, calm rest poses
     for listeners, and 1-2 purposeful eased emphasis gestures for speakers.
  2. Secondary: Smoothed, joint-clamped conversational mocap retargeting (apply_mocap_sequence)
     from Quaternius UAL (CC0 1.0) and CMU Mocap (free commercial with attribution).

Fixes (30/12/2026):
  - Removed raw noisy unsmoothed CMU quarrel loops and continuous finger-wave jitter.
  - Added temporal Gaussian quaternion smoothing and strict anatomical joint limits
    (wrists clamped to +-0.42 rad so twisted/bent-back wrists are impossible).
  - Added ground_character_feet() so seated/standing feet never sink below floor_z.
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

# Strict anatomical joint limits in armature-space delta Euler (radians): (max_x, max_y, max_z)
JOINT_LIMITS_RAD: Dict[str, Tuple[float, float, float]] = {
    "spine":      (0.22, 0.16, 0.30),
    "chest":      (0.22, 0.16, 0.32),
    "neck":       (0.28, 0.22, 0.42),
    "head":       (0.36, 0.26, 0.55),
    "shoulder_l": (0.22, 0.25, 0.25),
    "shoulder_r": (0.22, 0.25, 0.25),
    "upperarm_l": (1.15, 1.45, 1.15),
    "upperarm_r": (1.15, 1.45, 1.15),
    "forearm_l":  (1.25, 1.45, 1.25),
    "forearm_r":  (1.25, 1.45, 1.25),
    # Strict wrist limits prevent twisted or bent-back hands
    "hand_l":     (0.42, 0.35, 0.32),
    "hand_r":     (0.42, 0.35, 0.32),
}

# Verified calm/conversational mocap catalog (aggressive clips marked calm=False and avoided by default)
CLIP_CATALOG: Dict[str, Dict[str, Any]] = {
    "sitting_idle": {"source": "quaternius", "license": "CC0-1.0", "action": "Sitting_Idle_Loop", "upper_only": False, "calm": True, "description": "Natural seated idle with subtle breathing and relaxed arms"},
    "sitting_talk": {"source": "quaternius", "license": "CC0-1.0", "action": "Sitting_Talking_Loop", "upper_only": False, "calm": True, "description": "Seated conversational talking loop with restrained hand gestures"},
    "standing_idle": {"source": "quaternius", "license": "CC0-1.0", "action": "Idle_Loop", "upper_only": False, "calm": True, "description": "Standing relaxed idle loop"},
    "standing_talk": {"source": "quaternius", "license": "CC0-1.0", "action": "Idle_Talking_Loop", "upper_only": False, "calm": True, "description": "Standing talking loop with restrained conversational hand movement"},
    "interact_reach": {"source": "quaternius", "license": "CC0-1.0", "action": "Interact", "upper_only": True, "calm": True, "description": "Reaching out gently to touch or show an object"},
    "talk_explain_a": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "18_08.bvh", "subj": "018", "start_sec": 1.5, "upper_only": True, "calm": True, "description": "Conversation — explaining with smoothed natural hand gestures (Subject A)"},
    "talk_listen_react_b": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "19_08.bvh", "subj": "019", "start_sec": 1.5, "upper_only": True, "calm": False, "description": "Conversation — active reply (use only at low intensity; prefer rest_lap for listeners)"},
    "roast_indignant_a": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "18_10.bvh", "subj": "018", "start_sec": 2.0, "upper_only": True, "calm": False, "description": "Deprecated aggressive quarrel clip — prefer acting-map gesture_disbelief_one_hand"},
    "defensive_react_b": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "19_10.bvh", "subj": "019", "start_sec": 2.0, "upper_only": True, "calm": False, "description": "Deprecated aggressive quarrel clip — prefer acting-map rest_lap"},
    "roast_emphatic_a": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "18_11.bvh", "subj": "018", "start_sec": 1.5, "upper_only": True, "calm": False, "description": "Deprecated broad quarrel clip — prefer acting-map emphasisBeats"},
    "defensive_plead_b": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "19_11.bvh", "subj": "019", "start_sec": 1.5, "upper_only": True, "calm": False, "description": "Deprecated pleading clip — prefer acting-map gesture_plead_both_hands"},
    "point_and_react": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "22_21.bvh", "subj": "022", "start_sec": 0.5, "upper_only": True, "calm": False, "description": "Seated conversation reaction (high energy; clamp heavily if used)"},
    "point_emphatic": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "23_21.bvh", "subj": "023", "start_sec": 0.5, "upper_only": True, "calm": False, "description": "Seated emphatic pointing (prefer gesture_point_down)"},
    "shrug": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "141_21.bvh", "subj": "141", "start_sec": 0.2, "upper_only": True, "calm": True, "description": "Natural shoulder and hand shrug"},
    "storytelling": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "138_11.bvh", "subj": "138", "start_sec": 0.5, "upper_only": True, "calm": True, "description": "Measured storytelling with hands"},
    "seated_fidget": {"source": "cmu", "license": "CMU-Mocap-Free-Commercial", "file": "13_05.bvh", "subj": "013", "start_sec": 4.0, "upper_only": True, "calm": True, "description": "Seated relaxed idle"},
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
        "shoulder_l": "FK-Shoulder.L", "upperarm_l": "FK-UpperArm.L", "forearm_l": "FK-Forearm.L", "hand_l": "Wrist.L",
        "shoulder_r": "FK-Shoulder.R", "upperarm_r": "FK-UpperArm.R", "forearm_r": "FK-Forearm.R", "hand_r": "Wrist.R",
        "thigh_l": "FK-Thigh.L", "shin_l": "FK-Knee.L", "thigh_r": "FK-Thigh.R", "shin_r": "FK-Knee.R",
    },
    "rain": {
        "spine": "FK-Spine", "chest": "FK-Chest", "neck": "FK-Neck", "head": "FK-Head",
        "shoulder_l": "MSTR-Clavicle.L", "upperarm_l": "FK-Upperarm.L", "forearm_l": "FK-Forearm.L", "hand_l": "FK-Hand.L",
        "shoulder_r": "MSTR-Clavicle.R", "upperarm_r": "FK-Upperarm.R", "forearm_r": "FK-Forearm.R", "hand_r": "FK-Hand.R",
        "thigh_l": "FK-Thigh.L", "shin_l": "FK-Shin.L", "thigh_r": "FK-Thigh.R", "shin_r": "FK-Shin.R",
    },
}

# Clean, hand-authored, anatomically safe pose presets in armature-space delta Euler (radians)
# T-pose reference: Left arm points +X, Right arm points -X, Character faces -Y, Up is +Z.
# For Left arm: +ry drops arm down toward -Z; -rz brings arm forward toward -Y.
# For Right arm (mirrored across YZ): -ry drops arm down toward -Z; +rz brings arm forward toward -Y.
ACTING_POSE_PRESETS: Dict[str, Dict[str, Tuple[float, float, float]]] = {
    # --- CALM REST POSES (arms forward over lap, NEVER backward into bed/chair) ---
    # T-pose: Left arm +X, Right arm -X, Character faces -Y, Up +Z.
    # +ry (L) / -ry (R) drops arm down toward -Z; -rx swings arm FORWARD toward -Y (lap/chest)!
    "rest_lap": {
        # Relaxed seated rest: upper arms hang close to the torso, forearms come forward,
        # hands rest loosely on/near the thighs (NOT splayed out to the sides).
        "shoulder_l": ( 0.00,  0.04,  0.00),
        "upperarm_l": (-0.50,  1.15, -0.90),
        "forearm_l":  (-0.20,  0.50, -1.25),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.04,  0.00),
        "upperarm_r": (-0.50, -1.15,  0.90),
        "forearm_r":  (-0.20, -0.50,  1.25),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    "rest_relaxed": {
        "shoulder_l": ( 0.00,  0.10,  0.00),
        "upperarm_l": (-0.20,  1.34, -0.12),
        "forearm_l":  (-0.85,  0.88, -0.32),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.10,  0.00),
        "upperarm_r": (-0.20, -1.34,  0.12),
        "forearm_r":  (-0.85, -0.88,  0.32),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    "rest_crossed": {
        "shoulder_l": ( 0.00,  0.06, -0.06),
        "upperarm_l": (-0.42,  1.15, -0.34),
        "forearm_l":  (-1.25,  0.42, -0.78),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.06,  0.06),
        "upperarm_r": (-0.42, -1.15,  0.34),
        "forearm_r":  (-1.25, -0.42,  0.78),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    "rest_lean_back": {
        "shoulder_l": ( 0.00,  0.10,  0.02),
        "upperarm_l": (-0.18,  1.32, -0.10),
        "forearm_l":  (-0.78,  0.92, -0.28),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.10, -0.02),
        "upperarm_r": (-0.18, -1.32,  0.10),
        "forearm_r":  (-0.78, -0.92,  0.28),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    # --- PURPOSEFUL SPEAKER EMPHASIS GESTURES (start from rest_lap; elbow bent, hand rises
    # forward in front of the torso, eased in/out, then back to rest) ---
    "gesture_calm_open": {
        # Both hands lift moderately forward, palms opening ("calma, amor")
        "shoulder_l": ( 0.00,  0.03, -0.02),
        "upperarm_l": (-0.50,  1.15, -1.00),
        "forearm_l":  (-0.20,  0.15, -1.05),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.03,  0.02),
        "upperarm_r": (-0.50, -1.15,  1.00),
        "forearm_r":  (-0.20, -0.15,  1.05),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    "gesture_point_down": {
        # Right hand lifts and turns toward the bedsheet; left arm stays at rest
        "shoulder_l": ( 0.00,  0.04,  0.00),
        "upperarm_l": (-0.50,  1.15, -0.90),
        "forearm_l":  (-0.20,  0.50, -1.25),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.02,  0.04),
        "upperarm_r": (-0.65, -1.05,  1.00),
        "forearm_r":  (-0.20,  0.05,  0.80),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    "gesture_palm_up_shrug": {
        "shoulder_l": ( 0.00,  0.02, -0.04),
        "upperarm_l": (-0.50,  1.15, -1.10),
        "forearm_l":  (-0.20, -0.20, -0.90),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.02,  0.04),
        "upperarm_r": (-0.50, -1.15,  1.10),
        "forearm_r":  (-0.20,  0.20,  0.90),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    "gesture_disbelief_one_hand": {
        # Left hand lifts forward in disbelief ("Esquecer?!"); right arm stays at rest
        "shoulder_l": ( 0.00,  0.02, -0.04),
        "upperarm_l": (-0.50,  1.15, -1.10),
        "forearm_l":  (-0.20, -0.20, -0.90),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.04,  0.00),
        "upperarm_r": (-0.50, -1.15,  0.90),
        "forearm_r":  (-0.20, -0.50,  1.25),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    "gesture_plead_both_hands": {
        "shoulder_l": ( 0.00,  0.02, -0.04),
        "upperarm_l": (-0.50,  1.15, -1.10),
        "forearm_l":  (-0.20, -0.20, -0.90),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.02,  0.04),
        "upperarm_r": (-0.50, -1.15,  1.10),
        "forearm_r":  (-0.20,  0.20,  0.90),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
    "gesture_dismiss_wave": {
        # Right hand lifts forward in a light dismissive gesture; left arm stays at rest
        "shoulder_l": ( 0.00,  0.04,  0.00),
        "upperarm_l": (-0.50,  1.15, -0.90),
        "forearm_l":  (-0.20,  0.50, -1.25),
        "hand_l": ( 0.00,  0.00,  0.00),
        "shoulder_r": ( 0.00, -0.02,  0.04),
        "upperarm_r": (-0.50, -1.15,  1.10),
        "forearm_r":  (-0.20,  0.20,  0.90),
        "hand_r": ( 0.00,  0.00,  0.00),
    },
}

def _clamp_delta_quat(role: str, q_delta):
    """Enforce strict anatomical joint limits on armature-space delta quaternion."""
    lim = JOINT_LIMITS_RAD.get(role)
    if not lim:
        return q_delta
    e = q_delta.to_euler("XYZ")
    e.x = max(-lim[0], min(lim[0], e.x))
    e.y = max(-lim[1], min(lim[1], e.y))
    e.z = max(-lim[2], min(lim[2], e.z))
    return e.to_quaternion().normalized()


def smooth_clip_deltas(samples: List[Dict[str, Any]], radius: int = 3) -> List[Dict[str, Any]]:
    """Temporal Gaussian quaternion smoothing to eliminate high-frequency mocap optical jitter."""
    if len(samples) <= 2 or radius <= 0:
        return samples
    from mathutils import Quaternion
    weights = [math.exp(-0.5 * (k / max(1.0, radius * 0.55)) ** 2) for k in range(-radius, radius + 1)]
    out: List[Dict[str, Any]] = []
    n = len(samples)
    for i in range(n):
        smoothed: Dict[str, Any] = {}
        roles = samples[i].keys()
        for role in roles:
            q_ref = samples[i][role]
            acc = [0.0, 0.0, 0.0, 0.0]
            w_sum = 0.0
            for offset, w in zip(range(-radius, radius + 1), weights):
                j = max(0, min(n - 1, i + offset))
                q = samples[j].get(role, q_ref)
                # Ensure shortest hemisphere
                dot = q_ref.w * q.w + q_ref.x * q.x + q_ref.y * q.y + q_ref.z * q.z
                sgn = -1.0 if dot < 0.0 else 1.0
                acc[0] += w * sgn * q.w
                acc[1] += w * sgn * q.x
                acc[2] += w * sgn * q.y
                acc[3] += w * sgn * q.z
                w_sum += w
            q_avg = Quaternion((acc[0] / w_sum, acc[1] / w_sum, acc[2] / w_sum, acc[3] / w_sum)).normalized()
            smoothed[role] = _clamp_delta_quat(role, q_avg)
        out.append(smoothed)
    return out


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


def extract_clip_deltas(clip_id: str, fps: int = 30, smooth_radius: int = 4) -> List[Dict[str, Any]]:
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
            frame_deltas[role] = _clamp_delta_quat(role, delta_mat.to_quaternion().normalized())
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
    samples = smooth_clip_deltas(samples, radius=smooth_radius)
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
        q_delta = _clamp_delta_quat(role, deltas.get(role, Quaternion((1.0, 0.0, 0.0, 0.0))))
        w = (role_weights or {}).get(role, 1.0)
        q_scaled = _slerp_delta(q_delta, w)
        if base_euler_offsets and role in base_euler_offsets:
            q_off = Euler(base_euler_offsets[role], "XYZ").to_quaternion()
            q_scaled = _clamp_delta_quat(role, (q_off @ q_scaled).normalized())
        R_des = (q_scaled.to_matrix() @ B0).normalized()
        R_basis = (parent_carry.inverted() @ R_des).normalized()
        pb.rotation_mode = "QUATERNION"
        q_new = R_basis.to_quaternion().normalized()
        if pb.rotation_quaternion.dot(q_new) < 0.0:
            q_new = -q_new
        pb.rotation_quaternion = q_new
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        arm_rots[bname] = R_des


def apply_relaxed_seated_legs(char: Dict[str, Any], frame: int, legs_extended: bool = False) -> None:
    from mathutils import Euler, Matrix
    arm = char["armature"]
    rig_key = char["rig_key"]
    tmap = TARGET_BONE_MAP[rig_key]
    thigh_rx = -1.42 if legs_extended else -1.48
    shin_rx = -1.25 if legs_extended else -0.08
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
            R_shin_des = (Euler((shin_rx, 0.0, sgn * 0.05), "XYZ").to_matrix() @ S0).normalized()
            R_shin_basis = (carry.inverted() @ R_shin_des).normalized()
            spb.rotation_mode = "QUATERNION"
            spb.rotation_quaternion = R_shin_basis.to_quaternion().normalized()
            spb.keyframe_insert(data_path="rotation_quaternion", frame=frame)


def ground_character_feet(char: Dict[str, Any], floor_z: float = 0.0, ref_frame: int = 1) -> float:
    """Measure evaluated lowest mesh Z of character at ref_frame and lift armature root so feet rest cleanly on floor_z."""
    import bpy
    from mathutils import Vector
    arm = char["armature"]
    scene = bpy.context.scene
    saved = scene.frame_current
    scene.frame_set(ref_frame)
    dg = bpy.context.evaluated_depsgraph_get()
    min_z = None
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        p = obj.parent
        belongs = False
        while p is not None:
            if p == arm:
                belongs = True
                break
            p = p.parent
        if not belongs:
            continue
        ev = obj.evaluated_get(dg)
        for corner in ev.bound_box:
            wz = (ev.matrix_world @ Vector(corner)).z
            if min_z is None or wz < min_z:
                min_z = wz
    if min_z is not None:
        dz = floor_z - min_z
        if abs(dz) > 0.001:
            arm.location.z += dz
    scene.frame_set(saved)
    return float(arm.location.z)


def apply_natural_hand_curl(char: Dict[str, Any], f_start: int, f_end: int, curl: float = 0.34) -> None:
    """Set a calm, relaxed finger curl (NO sinusoidal finger wave / jitter)."""
    arm = char["armature"]
    props = arm.pose.bones.get("Properties_IKFK")
    if props:
        for k in ("ik_fingers_left", "ik_fingers_right"):
            if k in props:
                props[k] = 0.0
    finger_bones = [pb for pb in arm.pose.bones if pb.name.startswith("FK-Finger_") and "_Carpal." not in pb.name]
    if not finger_bones:
        return
    for f in (f_start, f_end):
        for pb in finger_bones:
            pb.rotation_mode = "XYZ"
            c = curl * (0.50 if "Thumb" in pb.name else 1.0)
            pb.rotation_euler = (c, 0.0, 0.0)
            pb.keyframe_insert(data_path="rotation_euler", frame=f)


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _lerp_tuple3(a: Tuple[float, float, float], b: Tuple[float, float, float], t: float) -> Tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def apply_acting_map_body(
    char: Dict[str, Any],
    acting_map: Dict[str, Any],
    char_name: str,
    f_start: int = 1,
    f_end: Optional[int] = None,
    fps: int = 30,
    seated: bool = True,
    legs_extended: bool = False,
    floor_z: Optional[float] = None,
    sample_step: int = 2,
    breathing_amp: float = 0.030,
) -> Dict[str, Any]:
    """Execute contracts/acting-map.json directly with smooth eased studio poses and strict joint limits.

    - Listeners stay calm in their restPose with subtle breathing and motivated small head/torso reactions.
    - Speakers stay in restPose and execute only their planned emphasisBeats (ease-in, brief hold, ease-out).
    - Zero noisy mocap jitter, zero broken wrists, zero finger-wave seizure.
    """
    from mathutils import Euler, Quaternion

    arm = char["armature"]
    rig_key = char["rig_key"]
    beats = sorted(acting_map.get("beats", []), key=lambda b: float(b["tStart"]))
    if not beats:
        raise ValueError("acting_map has no beats")
    if f_end is None:
        max_t = max(float(b["tEnd"]) for b in beats)
        f_end = max(f_start + 1, int(round(max_t * fps)) + 1)

    char_meta = next((c for c in acting_map.get("characters", []) if c.get("name") == char_name), {})
    default_rest = str(char_meta.get("defaultRestPose") or "rest_lap")
    if default_rest not in ACTING_POSE_PRESETS:
        default_rest = "rest_lap"

    if seated:
        apply_relaxed_seated_legs(char, f_start, legs_extended=legs_extended)
        apply_relaxed_seated_legs(char, f_end, legs_extended=legs_extended)

    # Calm finger curl from first beat's hands spec (or default 0.34)
    first_curl = 0.34
    for b in beats:
        entry = (b.get("acting") or {}).get(char_name)
        if entry and isinstance(entry.get("hands"), dict) and isinstance(entry["hands"].get("curl"), (int, float)):
            first_curl = float(entry["hands"]["curl"])
            break
    apply_natural_hand_curl(char, f_start, f_end, curl=first_curl)

    # Pre-build per-beat specs for this character
    beat_specs: List[Dict[str, Any]] = []
    for b in beats:
        entry = (b.get("acting") or {}).get(char_name)
        if not entry:
            continue
        arms = entry.get("arms") or {}
        head = entry.get("head") or {}
        torso = entry.get("torso") or {}
        role = entry.get("role", "listener")
        rest_name = str(arms.get("restPose") or default_rest)
        if rest_name not in ACTING_POSE_PRESETS:
            rest_name = default_rest
        emph = []
        if role == "speaker":
            for eb in (arms.get("emphasisBeats") or []):
                p = str(eb.get("preset") or rest_name)
                if p in ACTING_POSE_PRESETS:
                    emph.append((float(eb["tStart"]), float(eb["tApex"]), float(eb["tEnd"]), p))
        # Listener reactions: explicit "reactions" from the map, otherwise ONE motivated
        # reaction derived from the mapped head/torso/face change of this beat.
        reactions = []
        if role == "listener":
            explicit = entry.get("reactions") or (entry.get("head") or {}).get("reactions") or []
            for rc in explicit:
                try:
                    reactions.append((float(rc["tStart"]), float(rc["tApex"]), float(rc["tEnd"]), str(rc.get("type") or "head")))
                except Exception:
                    pass
            if not reactions:
                bs0 = float(b["tStart"]); be0 = float(b["tEnd"])
                rs = bs0 + 0.30
                ra = min(be0 - 0.6, rs + 0.75)
                re_ = min(be0 + 0.2, ra + 1.3)
                if ra > rs and re_ > ra:
                    reactions.append((rs, ra, re_, "mapped"))
        beat_specs.append({
            "t_start": float(b["tStart"]),
            "t_end": float(b["tEnd"]),
            "role": role,
            "rest_pose": rest_name,
            "emphasis": emph,
            "reactions": reactions,
            "head_yaw": math.radians(float(head.get("yawDeg", 0.0))),
            "head_pitch": math.radians(float(head.get("pitchDeg", 0.0))),
            "head_roll": math.radians(float(head.get("rollDeg", 0.0))),
            "torso_yaw": math.radians(float(torso.get("yawDeg", 0.0))),
            "torso_lean": math.radians(float(torso.get("leanDeg", 0.0))),
        })

    if not beat_specs:
        raise ValueError(f"Character {char_name!r} not found in acting_map beats")

    def _eval_at_time(t_sec: float):
        # Smooth blend across beat transitions over 0.45s
        trans_sec = 0.45
        idx = 0
        for i, bs in enumerate(beat_specs):
            if t_sec >= bs["t_start"]:
                idx = i
        cur = beat_specs[idx]
        hy, hp, hr = cur["head_yaw"], cur["head_pitch"], cur["head_roll"]
        ty, tl = cur["torso_yaw"], cur["torso_lean"]
        rest_euler = ACTING_POSE_PRESETS[cur["rest_pose"]]

        if idx > 0 and (t_sec - cur["t_start"]) < trans_sec:
            prev = beat_specs[idx - 1]
            alpha = _smoothstep((t_sec - cur["t_start"]) / trans_sec)
            hy = prev["head_yaw"] + (hy - prev["head_yaw"]) * alpha
            hp = prev["head_pitch"] + (hp - prev["head_pitch"]) * alpha
            hr = prev["head_roll"] + (hr - prev["head_roll"]) * alpha
            ty = prev["torso_yaw"] + (ty - prev["torso_yaw"]) * alpha
            tl = prev["torso_lean"] + (tl - prev["torso_lean"]) * alpha
            prev_rest = ACTING_POSE_PRESETS[prev["rest_pose"]]
            rest_euler = {k: _lerp_tuple3(prev_rest[k], rest_euler[k], alpha) for k in rest_euler}

        # Listener: arrive from the previous beat, then perform ONE visible reaction
        # (toward the mapped head/torso attitude), hold briefly, and settle ~35% back.
        if cur["role"] == "listener" and cur["reactions"]:
            base_hy, base_hp, base_hr, base_ty, base_tl = 0.0, 0.0, 0.0, 0.0, 0.0
            if idx > 0:
                prev = beat_specs[idx - 1]
                base_hy, base_hp, base_hr = prev["head_yaw"], prev["head_pitch"], prev["head_roll"]
                base_ty, base_tl = prev["torso_yaw"], prev["torso_lean"]
            # ensure the mapped reaction is big enough to read on screen (>= ~9 deg head)
            tgt_hy, tgt_hp, tgt_hr = cur["head_yaw"], cur["head_pitch"], cur["head_roll"]
            if abs(tgt_hy - base_hy) < math.radians(9.0) and abs(tgt_hr - base_hr) < math.radians(6.0):
                tgt_hr = base_hr + math.radians(7.0) * (1.0 if tgt_hr >= base_hr else -1.0)
                tgt_hp = base_hp + math.radians(-5.0)
            tgt_tl = cur["torso_lean"]
            if abs(tgt_tl - base_tl) < math.radians(3.0):
                tgt_tl = base_tl + math.radians(-3.0)
            rw = 0.0
            for rs, ra, re_, _rtype in cur["reactions"]:
                if t_sec < rs:
                    continue
                if t_sec <= ra:
                    rw = max(rw, _smoothstep((t_sec - rs) / max(0.05, ra - rs)))
                elif t_sec <= re_:
                    rw = max(rw, 1.0 - 0.35 * _smoothstep((t_sec - ra) / max(0.05, re_ - ra)))
                else:
                    rw = max(rw, 0.65)
            # before the reaction starts, keep the pose carried from the previous beat,
            # blended over the beat transition
            pre = 0.0
            if idx > 0 and (t_sec - cur["t_start"]) < trans_sec:
                pre = 1.0 - _smoothstep((t_sec - cur["t_start"]) / trans_sec)
            w_react = max(rw, 0.0)
            hy = base_hy + (tgt_hy - base_hy) * w_react
            hp = base_hp + (tgt_hp - base_hp) * w_react
            hr = base_hr + (tgt_hr - base_hr) * w_react
            ty = base_ty + (cur["torso_yaw"] - base_ty) * w_react
            tl = base_tl + (tgt_tl - base_tl) * w_react
            if pre > 0.0 and idx > 0:
                hy = hy + (prev["head_yaw"] - hy) * pre
                hp = hp + (prev["head_pitch"] - hp) * pre
                hr = hr + (prev["head_roll"] - hr) * pre

        # Apply speaker emphasis beat envelope if active (ease-in -> brief apex hold -> ease-out)
        arm_euler = dict(rest_euler)
        gesture_w = 0.0
        for es, ea, ee, pname in cur["emphasis"]:
            if es <= t_sec <= ee:
                target = ACTING_POSE_PRESETS[pname]
                if t_sec <= ea:
                    w = _smoothstep((t_sec - es) / max(0.05, ea - es))
                else:
                    # Short 0.12s natural hold near apex before easing back
                    hold_end = min(ee - 0.10, ea + 0.12)
                    if t_sec <= hold_end:
                        w = 1.0
                    else:
                        w = 1.0 - _smoothstep((t_sec - hold_end) / max(0.08, ee - hold_end))
                arm_euler = {k: _lerp_tuple3(arm_euler[k], target[k], w) for k in arm_euler}
                gesture_w = max(gesture_w, w)
                break

        # Speaker: head and torso join the gesture (small nod + lean at the apex), then relax
        if gesture_w > 0.0:
            hp += math.radians(5.5) * gesture_w
            tl += math.radians(3.0) * gesture_w
            hr += math.radians(2.5) * gesture_w * (1.0 if hy >= 0 else -1.0)

        # Subtle slow physiological breathing (0.22 Hz, zero jitter, zero sway)
        breath = breathing_amp * math.sin(2.0 * math.pi * 0.22 * t_sec)
        deltas: Dict[str, Any] = {}
        deltas["spine"] = Euler((tl * 0.45 + breath * 0.35, 0.0, ty * 0.45), "XYZ").to_quaternion()
        deltas["chest"] = Euler((tl * 0.55 + breath, 0.0, ty * 0.55), "XYZ").to_quaternion()
        deltas["neck"]  = Euler((hp * 0.38, hr * 0.35, (hy - ty) * 0.38), "XYZ").to_quaternion()
        deltas["head"]  = Euler((hp * 0.62, hr * 0.65, (hy - ty) * 0.62), "XYZ").to_quaternion()
        for role, ev in arm_euler.items():
            # Add tiny shoulder lift from breathing only
            if role == "shoulder_l":
                ev = (ev[0], ev[1] - breath * 0.35, ev[2])
            elif role == "shoulder_r":
                ev = (ev[0], ev[1] + breath * 0.35, ev[2])
            deltas[role] = Euler(ev, "XYZ").to_quaternion()
        return deltas

    sample_frames = list(range(f_start, f_end + 1, max(1, sample_step)))
    if f_end not in sample_frames:
        sample_frames.append(f_end)

    for f in sample_frames:
        t_sec = (f - 1) / float(fps)
        deltas = _eval_at_time(t_sec)
        _apply_armature_deltas_exact(arm, rig_key, deltas, f)

    # Ground feet cleanly on floor_z if provided (or from staging.floorZ)
    fz = floor_z if floor_z is not None else acting_map.get("staging", {}).get("floorZ")
    grounded_z = None
    if isinstance(fz, (int, float)):
        grounded_z = ground_character_feet(char, floor_z=float(fz), ref_frame=f_start)

    return {
        "mode": "acting_map_eased_poses",
        "character": char_name,
        "beatsApplied": len(beat_specs),
        "framesKeyed": len(sample_frames),
        "groundedRootZ": grounded_z,
    }


def apply_mocap_sequence(
    char: Dict[str, Any],
    segments: Sequence[Dict[str, Any]],
    f_start: int,
    f_end: int,
    fps: int = 30,
    seated: bool = True,
    legs_extended: bool = False,
    blend_frames: int = 18,
    sample_step: int = 3,
    breathing_amp: float = 0.012,
) -> Dict[str, Any]:
    """Smoothed, joint-clamped mocap retargeting (backward-compatible; prefer apply_acting_map_body)."""
    from mathutils import Quaternion
    arm = char["armature"]
    rig_key = char["rig_key"]
    clip_data = {seg["clip"]: extract_clip_deltas(seg["clip"], fps=fps, smooth_radius=4) for seg in segments}
    if seated:
        apply_relaxed_seated_legs(char, f_start, legs_extended=legs_extended)
        apply_relaxed_seated_legs(char, f_end, legs_extended=legs_extended)
    apply_natural_hand_curl(char, f_start, f_end, curl=0.34)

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
        # Cap intensity to restrained natural range
        inten = min(0.60, float(seg.get("intensity", 0.45)))
        t_sec = f / float(fps)
        breath = breathing_amp * math.sin(2.0 * math.pi * 0.22 * t_sec)
        offsets = {
            "spine": (tp * 0.5 + breath * 0.4, 0.0, ty * 0.45),
            "chest": (tp * 0.5 + breath, 0.0, ty * 0.55),
            "neck": (hp * 0.35, 0.0, (hy - ty) * 0.35),
            "head": (hp * 0.65, 0.0, (hy - ty) * 0.65),
            "shoulder_l": (0.0, -breath * 0.4, 0.0),
            "shoulder_r": (0.0, breath * 0.4, 0.0),
        }
        weights = {
            "spine": 0.35 * inten, "chest": 0.45 * inten, "neck": 0.45 * inten, "head": 0.55 * inten,
            "shoulder_l": 0.55 * inten, "shoulder_r": 0.55 * inten,
            "upperarm_l": 0.70 * inten, "upperarm_r": 0.70 * inten,
            "forearm_l": 0.75 * inten, "forearm_r": 0.75 * inten,
            "hand_l": 0.40 * inten, "hand_r": 0.40 * inten,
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
                alpha = _smoothstep(dist / float(blend_frames))
                merged_d = {}
                for role in TARGET_BONE_ORDER:
                    qp = _slerp_delta(d_p.get(role, ident), w_p.get(role, 1.0))
                    qa = _slerp_delta(d_a.get(role, ident), w_a.get(role, 1.0))
                    merged_d[role] = qp.slerp(qa, alpha)
                merged_o = {}
                for role in set(o_p) | set(o_a):
                    vp = o_p.get(role, (0.0, 0.0, 0.0))
                    va = o_a.get(role, (0.0, 0.0, 0.0))
                    merged_o[role] = _lerp_tuple3(vp, va, alpha)
                _apply_armature_deltas_exact(arm, rig_key, merged_d, f, base_euler_offsets=merged_o)
                continue
        _apply_armature_deltas_exact(arm, rig_key, d_a, f, base_euler_offsets=o_a, role_weights=w_a)
    return {"clips": sorted(clip_data.keys()), "framesKeyed": len(sample_frames), "smoothed": True}
