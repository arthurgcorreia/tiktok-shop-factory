"""char_studio_human_v1 — Loader e controlador reutilizável para rigs humanos de estúdio (Blender Studio Snow v4 e Rain v3, CC-BY 4.0)."""
from __future__ import annotations
import math, os, sys
import bpy
from mathutils import Euler, Vector

_CHAR_DIR = os.path.dirname(os.path.abspath(__file__))
if _CHAR_DIR not in sys.path:
    sys.path.insert(0, _CHAR_DIR)
from fetch_studio_rigs import DEFAULT_CACHE, ensure_rig

def load_studio_character(
    name: str,
    rig_key: str = "snow",
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
    scale: float = 1.0,
    cache_dir: str = DEFAULT_CACHE,
    material_tints: dict[str, tuple[float, float, float]] | None = None,
) -> dict:
    """Faz append da coleção principal do rig Blender Studio (Snow/Rain), posiciona e retorna handles."""
    blend_path = ensure_rig(rig_key, cache_dir=cache_dir)
    before_objs = set(bpy.data.objects)
    before_cols = set(bpy.data.collections)
    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        candidates = [
            c for c in data_from.collections
            if not any(tok in c.lower() for tok in ("wgt", "widget", "light", "cam", "scene", "stage", "floor", "bg"))
        ]
        chosen = []
        for c in candidates:
            if rig_key in c.lower() or "char" in c.lower():
                chosen = [c]
                break
        if not chosen and candidates:
            chosen = [candidates[0]]
        elif not chosen and data_from.collections:
            chosen = [data_from.collections[0]]
        data_to.collections = chosen
    new_cols = [c for c in bpy.data.collections if c not in before_cols]
    for col in new_cols:
        if col.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(col)
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    arm = None
    meshes = []
    for o in new_objs:
        low = o.name.lower()
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if low.startswith("wgt") or "widget" in low or "geo-wgt" in low:
            o.hide_render = True
            o.hide_viewport = True
            continue
        if o.type == "ARMATURE":
            arm = o
        elif o.type == "MESH":
            meshes.append(o)
    if arm is None:
        raise RuntimeError(f"No ARMATURE found in {blend_path}")
    arm.name = f"CHAR_{name}"
    arm.location = Vector(loc)
    arm.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    arm.scale = (scale, scale, scale)
    if material_tints:
        seen_mats = set()
        for m_obj in meshes:
            for slot in m_obj.material_slots:
                mat = slot.material
                if not mat or mat in seen_mats or not mat.use_nodes:
                    continue
                seen_mats.add(mat)
                mlow = mat.name.lower()
                for key_sub, rgb in material_tints.items():
                    if key_sub.lower() in mlow:
                        bsdf = mat.node_tree.nodes.get("Principled BSDF")
                        if bsdf and "Base Color" in bsdf.inputs:
                            inp = bsdf.inputs["Base Color"]
                            if not inp.is_linked:
                                inp.default_value = (*rgb, 1.0)
                            else:
                                link = inp.links[0]
                                src_sock = link.from_socket
                                mix = mat.node_tree.nodes.new("ShaderNodeMix")
                                mix.data_type = "RGBA"
                                mix.blend_type = "COLOR"
                                mix.inputs["Factor"].default_value = 0.65
                                mix.inputs["B"].default_value = (*rgb, 1.0)
                                mat.node_tree.links.remove(link)
                                mat.node_tree.links.new(src_sock, mix.inputs["A"])
                                mat.node_tree.links.new(mix.outputs["Result"], inp)
    return {"name": name, "rig_key": rig_key, "armature": arm, "meshes": meshes, "collections": new_cols}

def find_bone(arm, *patterns: str):
    pbs = arm.pose.bones
    for pat in patterns:
        if pat in pbs:
            return pbs[pat]
    for pat in patterns:
        plow = pat.lower()
        for b in pbs:
            if plow in b.name.lower():
                return b
    return None

def key_bone_rot(arm, bone_patterns, frame: int, rot_deg=(0.0, 0.0, 0.0), loc=None):
    if isinstance(bone_patterns, str):
        bone_patterns = (bone_patterns,)
    pb = find_bone(arm, *bone_patterns)
    if pb is None:
        return None
    eul = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion()
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    else:
        pb.rotation_euler = eul
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    if loc is not None:
        pb.location = Vector(loc)
        pb.keyframe_insert(data_path="location", frame=frame)
    return pb

def animate_studio_lipsync_and_blink(char: dict, f_start: int, f_end: int, fps: int, speak_ranges: list[tuple[int, int]], blink_offset: int = 12):
    arm = char["armature"]
    jaw = find_bone(arm, "jaw_master", "MSTR-Jaw", "Jaw", "jaw")
    chest = find_bone(arm, "torso", "chest", "STR-Chest", "spine_fk.002", "spine_fk.003", "FK-Chest")
    eyelid_l = find_bone(arm, "lid.T.L.002", "CTRL-Eyelid_Top.L", "eyelid_top.L", "blink.L")
    eyelid_r = find_bone(arm, "lid.T.R.002", "CTRL-Eyelid_Top.R", "eyelid_top.R", "blink.R")
    if chest is not None:
        for f in range(f_start, f_end + 1, 15):
            ph = math.sin((f + blink_offset) * 0.14)
            chest.scale = (1.0 + 0.008 * ph, 1.0 + 0.010 * ph, 1.0 + 0.008 * ph)
            chest.keyframe_insert(data_path="scale", frame=f)
    if jaw is not None:
        for (sf, ef) in speak_ranges:
            f = max(f_start, int(sf))
            end_f = min(f_end, int(ef))
            step = 0
            while f <= end_f:
                ang = 4.0 + 14.0 * abs(math.sin(step * 1.45))
                key_bone_rot(arm, (jaw.name,), f, (ang, 0.0, 0.0))
                f += 4
                step += 1
            key_bone_rot(arm, (jaw.name,), min(f_end, end_f + 3), (0.0, 0.0, 0.0))
    if eyelid_l is not None and eyelid_r is not None:
        bf = f_start + blink_offset
        while bf < f_end - 6:
            for lid in (eyelid_l, eyelid_r):
                lid.location.y = 0.0
                lid.keyframe_insert(data_path="location", frame=bf - 2)
                lid.location.y = -0.014
                lid.keyframe_insert(data_path="location", frame=bf)
                lid.location.y = 0.0
                lid.keyframe_insert(data_path="location", frame=bf + 3)
            bf += int(fps * 3.2)
