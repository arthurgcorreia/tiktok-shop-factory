"""char_studio_human_v1 — Reusable studio-rigged human character helper (Blender Studio Snow v4 & Rain v3, CC-BY 4.0).

Loads cached studio .blend rigs (downloaded via fetch_studio_rigs.py), switches them to clean FK
mode for predictable Python animation, customizes materials/outfits/hair in code so characters
look distinct per video, and provides high-level posing, facial expression, lip-sync, and blinking
helpers for cheap, expressive full-body acting.

Attribution:
- Snow v4 & Rain v3 characters/rigs by Blender Studio (https://studio.blender.org/characters/),
  licensed under CC-BY 4.0.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy


COMPONENT_ID = "char_studio_human_v1"
RIG_CACHE_DIR = Path("/var/tmp/tsf-studio-rigs")

RIG_CONFIGS = {
    "snow": {
        "blend_rel": "snow/Snow/snow_v4.2.blend",
        "collection": "CH-snow",
        "armature": "RIG-Snow",
        "props_bone": "Properties",
        "char_props_bone": "Properties_Character_Snow",
        "ik_props_to_zero": [
            "ik_spine",
            "ik_left_upperarm",
            "ik_right_upperarm",
            "ik_left_thigh",
            "ik_right_thigh",
        ],
        "hips_z_rest": 0.89,
        "head_z_rest": 1.56,
        "bones": {
            "torso": "TORSO-Spine",
            "hips": "Hips",
            "spine": "FK-Spine",
            "chest": "FK-Chest",
            "neck": "FK-Neck",
            "head": "FK-Head",
            "shoulder_l": "FK-Shoulder.L",
            "shoulder_r": "FK-Shoulder.R",
            "upperarm_l": "FK-UpperArm.L",
            "upperarm_r": "FK-UpperArm.R",
            "forearm_l": "FK-Forearm.L",
            "forearm_r": "FK-Forearm.R",
            "thigh_l": "FK-Thigh.L",
            "thigh_r": "FK-Thigh.R",
            "shin_l": "FK-Shin.L",
            "shin_r": "FK-Shin.R",
            "jaw": "Jaw",
            "brow_l": "MSTR-Eyebrow.L",
            "brow_r": "MSTR-Eyebrow.R",
            "lid_upper_l": "MSTR-Eyelid_Upper.L",
            "lid_upper_r": "MSTR-Eyelid_Upper.R",
            "lid_lower_l": "MSTR-Eyelid_Lower.L",
            "lid_lower_r": "MSTR-Eyelid_Lower.R",
            "lip_corner_l": "ACT-Lips_Corner.L",
            "lip_corner_r": "ACT-Lips_Corner.R",
            "eye_target": "TGT-Eyes",
        },
        "material_slots": {
            "shirt": "snow.shirt",
            "pants": "snow.pants",
            "hair": "snow.hair",
            "skin": "snow.skin",
            "shoe": "snow.shoe",
        },
    },
    "rain": {
        "blend_rel": "rain/Rain v3.3/rain_v3.2.blend",
        "collection": "CH-rain",
        "armature": "RIG-rain",
        "props_bone": "Properties_IKFK",
        "char_props_bone": "Properties_Character_Rain",
        "ik_props_to_zero": [
            "ik_spine",
            "ik_arm_left",
            "ik_arm_right",
            "ik_leg_left",
            "ik_leg_right",
        ],
        "hips_z_rest": 0.89,
        "head_z_rest": 1.43,
        "bones": {
            "torso": "MSTR-Pelvis",
            "hips": "MSTR-Hips",
            "spine": "FK-Spine",
            "chest": "FK-Chest",
            "neck": "FK-Neck",
            "head": "FK-Head",
            "shoulder_l": "MSTR-Clavicle.L",
            "shoulder_r": "MSTR-Clavicle.R",
            "upperarm_l": "FK-Upperarm.L",
            "upperarm_r": "FK-Upperarm.R",
            "forearm_l": "FK-Forearm.L",
            "forearm_r": "FK-Forearm.R",
            "thigh_l": "FK-Thigh.L",
            "thigh_r": "FK-Thigh.R",
            "shin_l": "FK-Shin.L",
            "shin_r": "FK-Shin.R",
            "jaw": "MSTR-Jaw",
            "brow_l": "MSTR-Eyebrow.L",
            "brow_r": "MSTR-Eyebrow.R",
            "lid_upper_l": "ACT-Eyelid_Upper.L",
            "lid_upper_r": "ACT-Eyelid_Upper.R",
            "lid_lower_l": "ACT-Eyelid_Lower.L",
            "lid_lower_r": "ACT-Eyelid_Lower.R",
            "lip_corner_l": "ACT-Lips_Corner.L",
            "lip_corner_r": "ACT-Lips_Corner.R",
            "eye_target": "TGT-Eyes",
        },
        "material_slots": {
            "shirt": "MAT-rain.top",
            "pants": "MAT-rain.jeans",
            "hair": "MAT-rain.hair",
            "hairband": "MAT-rain.hairband",
            "skin": "MAT-rain.body",
            "shoe": "MAT-rain.shoes",
            "scarf": "MAT-rain.scarf",
        },
    },
}


def resolve_rig_blend(rig_key: str) -> Path:
    cfg = RIG_CONFIGS[rig_key]
    p = RIG_CACHE_DIR / cfg["blend_rel"]
    if not p.exists():
        # Fallback: glob in cache dir
        cands = list((RIG_CACHE_DIR / rig_key).rglob("*.blend"))
        if cands:
            return sorted(cands)[0]
        raise FileNotFoundError(
            f"Studio rig '{rig_key}' not found at {p}. Run: "
            f"python3 library/3d/characters/fetch_studio_rigs.py {rig_key}"
        )
    return p


def _tint_material_tree(mat: bpy.types.Material, rgba: Tuple[float, float, float, float], mix_factor: float = 0.78) -> None:
    """Safely recolor a studio material's Principled BSDF Base Color (works whether linked or unlinked)."""
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    inp = bsdf.inputs["Base Color"]
    if not inp.is_linked:
        inp.default_value = rgba
        return
    # Insert a Mix Color node between existing Base Color link and BSDF
    link = inp.links[0]
    from_sock = link.from_socket
    nt.links.remove(link)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MIX"
    mix.inputs["Factor"].default_value = mix_factor
    mix.inputs["B"].default_value = rgba
    nt.links.new(from_sock, mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], inp)


def load_studio_character(
    rig_key: str,
    name_prefix: str,
    location: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    scale: float = 1.0,
    outfit_colors: Optional[Dict[str, Tuple[float, float, float, float]]] = None,
    hide_scarf: bool = True,
    hide_shoes: bool = False,
    parent_collection: Optional[bpy.types.Collection] = None,
) -> Dict[str, object]:
    """Append a Blender Studio rig into the scene, switch to FK, customize materials, and return handle."""
    cfg = RIG_CONFIGS[rig_key]
    blend_path = resolve_rig_blend(rig_key)

    existing_objs = set(bpy.data.objects)
    existing_cols = set(bpy.data.collections)
    existing_mats = set(bpy.data.materials)

    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        target_col = cfg["collection"]
        if target_col in data_from.collections:
            data_to.collections = [target_col]
        else:
            data_to.collections = data_from.collections[:1]

    new_cols = [c for c in bpy.data.collections if c not in existing_cols]
    new_objs = [o for o in bpy.data.objects if o not in existing_objs]
    new_mats = [m for m in bpy.data.materials if m not in existing_mats]

    root_col = next((c for c in new_cols if c.name.startswith(cfg["collection"])), new_cols[0])
    root_col.name = f"{name_prefix}_{rig_key}"

    target_parent = parent_collection or bpy.context.scene.collection
    if root_col.name not in target_parent.children:
        target_parent.children.link(root_col)

    # Locate the main armature (skip META-Snow)
    arm = next(
        (o for o in new_objs if o.type == "ARMATURE" and cfg["armature"].lower() in o.name.lower()),
        next((o for o in new_objs if o.type == "ARMATURE" and "META" not in o.name.upper()), None),
    )
    if arm is None:
        raise RuntimeError(f"Could not find armature {cfg['armature']} in {blend_path}")

    # Hide any helper/widget/viewport-only objects and META armatures from render
    for o in new_objs:
        nlow = o.name.lower()
        if (
            "wgt" in nlow
            or "widget" in nlow
            or "meta-" in nlow
            or "viewport" in nlow
            or "helper" in nlow
            or "dummy" in nlow
            or (hide_scarf and "scarf" in nlow)
            or (hide_shoes and ("shoe" in nlow or "lace" in nlow))
        ):
            o.hide_viewport = True
            o.hide_render = True

    # Also hide widget/helper/viewport sub-collections
    for c in new_cols:
        clow = c.name.lower()
        if any(k in clow for k in ("widget", "helper", "viewport")):
            c.hide_viewport = True
            c.hide_render = True

    # Create a clean root Empty to position/orient the character reliably
    root = bpy.data.objects.new(f"{name_prefix}_Root", None)
    root_col.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation_z)
    root.scale = (scale, scale, scale)

    # Parent top-level rig objects (armature + any unparented meshes) to root
    for o in new_objs:
        if o.parent is None and not o.hide_render:
            o.parent = root
    arm.parent = root
    arm.location = (0.0, 0.0, 0.0)
    arm.rotation_euler = (0.0, 0.0, 0.0)

    # Switch limbs & spine to clean FK mode
    props_pb = arm.pose.bones.get(cfg["props_bone"])
    if props_pb:
        for prop_name in cfg["ik_props_to_zero"]:
            if prop_name in props_pb:
                props_pb[prop_name] = 0.0

    # Set character quality = Render / hide scarf property if present
    char_pb = arm.pose.bones.get(cfg["char_props_bone"])
    if char_pb:
        if "Quality" in char_pb:
            char_pb["Quality"] = 1
        if hide_scarf and "Scarf" in char_pb:
            char_pb["Scarf"] = False
    # Make Rain eyes follow head naturally when head turns
    face_pb = arm.pose.bones.get("Properties_Face")
    if face_pb and "eye_target_parents" in face_pb:
        face_pb["eye_target_parents"] = 0

    # Customize materials in code so characters look distinct
    if outfit_colors:
        slot_map = cfg["material_slots"]
        for slot_key, rgba in outfit_colors.items():
            mat_prefix = slot_map.get(slot_key, slot_key)
            for m in new_mats:
                if m.name.startswith(mat_prefix):
                    _tint_material_tree(m, rgba, mix_factor=0.82 if slot_key != "skin" else 0.35)

    return {
        "rig_key": rig_key,
        "name": name_prefix,
        "root": root,
        "armature": arm,
        "collection": root_col,
        "bones": cfg["bones"],
        "hips_z_rest": cfg["hips_z_rest"],
        "head_z_rest": cfg["head_z_rest"],
    }


def _pb(char: Dict[str, object], role: str):
    arm = char["armature"]
    bname = char["bones"].get(role, role)
    return arm.pose.bones.get(bname)


def key_bone_rot(char: Dict[str, object], role: str, euler_xyz: Tuple[float, float, float], frame: int) -> None:
    pb = _pb(char, role)
    if not pb:
        return
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_mode = "XYZ"
    pb.rotation_euler = euler_xyz
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def key_bone_loc(char: Dict[str, object], role: str, loc_xyz: Tuple[float, float, float], frame: int) -> None:
    pb = _pb(char, role)
    if not pb:
        return
    pb.location = loc_xyz
    pb.keyframe_insert(data_path="location", frame=frame)


def apply_seated_bed_base_pose(
    char: Dict[str, object],
    frame: int,
    lean_forward: float = 0.08,
    torso_twist: float = 0.0,
    head_yaw: float = 0.0,
    head_pitch: float = 0.0,
    head_roll: float = 0.0,
    left_arm: Tuple[float, float, float] = (0.35, 0.0, -1.05),
    right_arm: Tuple[float, float, float] = (0.35, 0.0, 1.05),
    left_forearm: Tuple[float, float, float] = (0.0, 0.0, 0.55),
    right_forearm: Tuple[float, float, float] = (0.0, 0.0, -0.55),
    legs_extended: bool = True,
) -> None:
    """Apply a natural seated-on-bed pose (legs extended on mattress or knees bent, arms out of T-pose)."""
    # Legs forward on bed (+X rotation swings thigh forward toward -Y)
    thigh_x = -1.48 if legs_extended else -1.42
    shin_x = 0.14 if legs_extended else 1.15
    key_bone_rot(char, "thigh_l", (thigh_x, 0.0, 0.10), frame)
    key_bone_rot(char, "thigh_r", (thigh_x, 0.0, -0.10), frame)
    key_bone_rot(char, "shin_l", (shin_x, 0.0, 0.0), frame)
    key_bone_rot(char, "shin_r", (shin_x, 0.0, 0.0), frame)

    # Spine & chest
    key_bone_rot(char, "spine", (lean_forward * 0.55, torso_twist * 0.45, 0.0), frame)
    key_bone_rot(char, "chest", (lean_forward * 0.45, torso_twist * 0.55, 0.0), frame)

    # Neck & head
    key_bone_rot(char, "neck", (head_pitch * 0.35, head_yaw * 0.35, head_roll * 0.3), frame)
    key_bone_rot(char, "head", (head_pitch * 0.65, head_yaw * 0.65, head_roll * 0.7), frame)

    # Arms relaxed & expressive (never T-pose)
    key_bone_rot(char, "upperarm_l", left_arm, frame)
    key_bone_rot(char, "upperarm_r", right_arm, frame)
    key_bone_rot(char, "forearm_l", left_forearm, frame)
    key_bone_rot(char, "forearm_r", right_forearm, frame)


def set_expression(char: Dict[str, object], emotion: str, frame: int, intensity: float = 1.0) -> None:
    """Set high-level facial expression (brows, eyelids, mouth corners, subtle jaw) on Snow or Rain."""
    s = float(intensity)
    presets = {
        "neutral":     (0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.00),
        "flirty":      (0.006, 0.002, -0.006, -0.005, 0.013, 0.010, 0.03),
        "happy":       (0.007, 0.007, -0.002, -0.002, 0.016, 0.016, 0.05),
        "smug":        (0.009, -0.003, -0.005, -0.002, 0.014, 0.005, 0.02),
        "shock":       (0.014, 0.014, 0.006, 0.006, -0.004, -0.004, 0.24),
        "disgust":     (-0.009, -0.007, -0.005, -0.004, -0.011, -0.009, 0.04),
        "awkward":     (0.008, -0.004, -0.002, -0.002, 0.005, -0.005, 0.04),
        "indignant":   (-0.010, -0.010, 0.003, 0.003, -0.008, -0.008, 0.06),
    }
    bl, br, ll, lr, ml, mr, jaw = presets.get(emotion, presets["neutral"])
    key_bone_loc(char, "brow_l", (0.0, bl * s, 0.0), frame)
    key_bone_loc(char, "brow_r", (0.0, br * s, 0.0), frame)
    key_bone_loc(char, "lid_upper_l", (0.0, ll * s, 0.0), frame)
    key_bone_loc(char, "lid_upper_r", (0.0, lr * s, 0.0), frame)
    key_bone_loc(char, "lip_corner_l", (0.0, ml * s, 0.0), frame)
    key_bone_loc(char, "lip_corner_r", (0.0, mr * s, 0.0), frame)
    if jaw > 0.0:
        key_bone_rot(char, "jaw", (jaw * s, 0.0, 0.0), frame)


def animate_speech_lipsync(
    char: Dict[str, object],
    f_start: int,
    f_end: int,
    energy: float = 1.0,
) -> None:
    """Animate natural syllable-cadence jaw opening & head micro-nods during spoken dialogue."""
    if f_end <= f_start + 2:
        return
    step = 4
    key_bone_rot(char, "jaw", (0.0, 0.0, 0.0), max(1, f_start - 1))
    for i, f in enumerate(range(f_start, f_end, step)):
        amp = (0.14 + 0.16 * abs(math.sin(i * 1.37 + 0.4))) * energy if (i % 2 == 0) else 0.03
        key_bone_rot(char, "jaw", (amp, 0.0, 0.0), f)
    key_bone_rot(char, "jaw", (0.0, 0.0, 0.0), f_end)


def add_natural_blinks(char: Dict[str, object], f_start: int, f_end: int, period: int = 75, offset: int = 18) -> None:
    """Insert crisp 5-frame natural blinks on upper eyelids."""
    f = f_start + offset
    while f < f_end - 6:
        key_bone_loc(char, "lid_upper_l", (0.0, 0.0, 0.0), f - 2)
        key_bone_loc(char, "lid_upper_r", (0.0, 0.0, 0.0), f - 2)
        key_bone_loc(char, "lid_upper_l", (0.0, -0.018, 0.0), f)
        key_bone_loc(char, "lid_upper_r", (0.0, -0.018, 0.0), f)
        key_bone_loc(char, "lid_upper_l", (0.0, 0.0, 0.0), f + 3)
        key_bone_loc(char, "lid_upper_r", (0.0, 0.0, 0.0), f + 3)
        f += period
