"""char_clay_dog_rigged_v1 — Cachorro clay com esqueleto (ARMATURE) completo.

Todo ser vivo em vídeos 3D TikTok Shop precisa de animação esquelética via
Armature e pose.bones (nunca transformação rígida só em nível de objeto).

Convenção de eixos (garantida por align_roll):
  - Ossos horizontais (pelvis, spine, chest, jaw, tongue_01, tongue_02):
      tail em +X, align_roll((0, 0, 1)) -> local +X = direita (-Y), +Y = frente (+X), +Z = cima (+Z).
      Pitch (mergulhar focinho para baixo) = +X; levantar = -X.
      Yaw (virar para esquerda/direita) = +Z / -Z.
      Subir/descer pelve no mundo = location.z (+Z).
  - Ossos verticais (root, neck, head, orelhas, pernas):
      align_roll((1, 0, 0)) -> local +Z = frente (+X), local +X = esquerda (+Y).
      Pitch (inclinar para frente/baixo) = +X; para trás = -X.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
_LIB_BLENDER = os.path.join(_REPO, "lib", "blender")
if _LIB_BLENDER not in sys.path:
    sys.path.insert(0, _LIB_BLENDER)

from clay_studio3d import (
    add_capsule, add_cyl, add_sphere, assign, mat_pbr, set_smooth,
)

PALETTES = {
    "caramelo": dict(
        fur=(0.94, 0.40, 0.10),
        fur_dark=(0.76, 0.27, 0.06),
        cream=(0.98, 0.76, 0.48),
        collar=(0.14, 0.62, 0.34),
    ),
    "golden": dict(
        fur=(0.92, 0.72, 0.36),
        fur_dark=(0.76, 0.54, 0.22),
        cream=(0.98, 0.88, 0.66),
        collar=(0.16, 0.52, 0.88),
    ),
    "chocolate": dict(
        fur=(0.38, 0.20, 0.11),
        fur_dark=(0.24, 0.12, 0.06),
        cream=(0.76, 0.56, 0.38),
        collar=(0.90, 0.20, 0.18),
    ),
}


def _dog_mats(prefix: str, pal: dict, red_belly: bool = False, red_paw: bool = False) -> dict:
    belly_col = (0.95, 0.42, 0.40) if red_belly else pal["cream"]
    paw_col = (0.94, 0.42, 0.40) if red_paw else pal["cream"]
    return dict(
        fur=mat_pbr(prefix + "_Fur", pal["fur"], rough=0.55, subsurf=0.12),
        fur_dark=mat_pbr(prefix + "_Dark", pal["fur_dark"], rough=0.58, subsurf=0.10),
        cream=mat_pbr(prefix + "_Cream", pal["cream"], rough=0.60, subsurf=0.10),
        belly=mat_pbr(prefix + "_Belly", belly_col, rough=0.58, subsurf=0.12),
        paw_L=mat_pbr(prefix + "_PawL", paw_col, rough=0.56, subsurf=0.12),
        nose=mat_pbr(prefix + "_Nose", (0.04, 0.03, 0.03), rough=0.12, coat=0.9),
        eye=mat_pbr(prefix + "_Eye", (0.02, 0.02, 0.025), rough=0.05, coat=1.0),
        spec=mat_pbr(prefix + "_Spec", (1.0, 1.0, 1.0), rough=0.0, emission=(1.0, 1.0, 1.0), em_strength=2.2),
        tongue=mat_pbr(prefix + "_Tongue", (0.96, 0.36, 0.48), rough=0.25, coat=0.5, subsurf=0.15),
        collar=mat_pbr(prefix + "_Collar", pal["collar"], rough=0.35, coat=0.2),
        tag=mat_pbr(prefix + "_Tag", (0.98, 0.78, 0.18), rough=0.20, metal=0.88),
        irritated=mat_pbr(prefix + "_Irritated", (0.92, 0.24, 0.22), rough=0.55, subsurf=0.10),
    )


def _ease_armature(arm_obj) -> None:
    ad = arm_obj.animation_data
    if not ad or not ad.action:
        return
    try:
        fcurves = ad.action.fcurves
    except AttributeError:
        fcurves = []
        for layer in getattr(ad.action, "layers", []):
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    fcurves.extend(bag.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "AUTO"


def _bind_to_bone(obj, arm_obj, bone_name: str) -> None:
    bpy.context.view_layer.update()
    world_mat = obj.matrix_world.copy()
    pb = arm_obj.pose.bones[bone_name]
    bone_tail_mat = arm_obj.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.length, 0.0))
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = bone_tail_mat.inverted()
    obj.matrix_world = world_mat


def _set_rot(arm_obj, bone_name: str, deg_xyz: tuple[float, float, float], frame: int | None = None) -> None:
    pb = arm_obj.pose.bones[bone_name]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler(tuple(math.radians(a) for a in deg_xyz), "XYZ")
    if frame is not None:
        pb.keyframe_insert("rotation_euler", frame=int(frame))


def _set_loc(arm_obj, bone_name: str, loc_xyz: tuple[float, float, float], frame: int | None = None) -> None:
    pb = arm_obj.pose.bones[bone_name]
    pb.location = Vector(loc_xyz)
    if frame is not None:
        pb.keyframe_insert("location", frame=int(frame))


def build_rigged_dog(
    loc=(0.0, 0.0, 0.0),
    rot_z: float = 0.0,
    scale: float = 1.0,
    variant: str = "caramelo",
    pose: str = "sit",
    mood: str = "neutral",
    red_belly: bool = False,
    red_paw: bool = False,
    eyes_closed: bool = False,
    colors: dict | None = None,
    name: str = "Pacoca",
) -> dict:
    """Constrói o cachorro clay com Armature completa e patas aterradas em z=0."""
    pal = dict(PALETTES.get(variant, PALETTES["caramelo"]))
    if colors:
        pal.update(colors)
    tag = f"char_{name}"
    mats = _dog_mats(tag, pal, red_belly=red_belly, red_paw=red_paw)

    arm_data = bpy.data.armatures.new(tag + "_armature")
    arm_obj = bpy.data.objects.new(tag + "_rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    arm_obj.location = Vector(loc)
    arm_obj.rotation_euler = Euler((0.0, 0.0, rot_z), "XYZ")
    arm_obj.scale = Vector((scale, scale, scale))
    arm_obj["living_being"] = True
    arm_obj["skeletal_rig"] = True
    arm_obj["component_id"] = "char_clay_dog_rigged_v1"

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname: str, head, tail, parent: str | None = None, connect: bool = False, roll_vec=(0.0, 0.0, 1.0)):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.align_roll(Vector(roll_vec))
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    # Raiz + coluna horizontal (+X) com Z apontando para cima
    add_bone("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.14), roll_vec=(1.0, 0.0, 0.0))
    add_bone("pelvis", (-0.18, 0.0, 0.255), (-0.06, 0.0, 0.255), "root", False, (0.0, 0.0, 1.0))
    add_bone("spine", (-0.06, 0.0, 0.255), (0.10, 0.0, 0.265), "pelvis", True, (0.0, 0.0, 1.0))
    add_bone("chest", (0.10, 0.0, 0.265), (0.25, 0.0, 0.285), "spine", True, (0.0, 0.0, 1.0))
    # Pescoço e cabeça verticais com Z apontando para frente (+X)
    add_bone("neck", (0.23, 0.0, 0.29), (0.31, 0.0, 0.44), "chest", False, (1.0, 0.0, 0.0))
    add_bone("head", (0.31, 0.0, 0.44), (0.31, 0.0, 0.62), "neck", True, (1.0, 0.0, 0.0))
    # Mandíbula e língua horizontais (+X) com Z para cima
    add_bone("jaw", (0.39, 0.0, 0.415), (0.52, 0.0, 0.395), "head", False, (0.0, 0.0, 1.0))
    add_bone("tongue_01", (0.44, 0.0, 0.405), (0.52, 0.0, 0.385), "jaw", False, (0.0, 0.0, 1.0))
    add_bone("tongue_02", (0.52, 0.0, 0.385), (0.59, 0.0, 0.355), "tongue_01", True, (0.0, 0.0, 1.0))

    for sname, sy in (("L", 1.0), ("R", -1.0)):
        add_bone(f"ear_{sname}", (0.28, sy * 0.145, 0.515), (0.27, sy * 0.175, 0.32), "head", False, (1.0, 0.0, 0.0))
        # Pata dianteira apontando para baixo (-Z), com +Z apontando para frente (+X)
        add_bone(f"front_shoulder_{sname}", (0.19, sy * 0.10, 0.265), (0.20, sy * 0.10, 0.20), "chest", False, (1.0, 0.0, 0.0))
        add_bone(f"front_upper_{sname}", (0.20, sy * 0.10, 0.20), (0.21, sy * 0.10, 0.115), f"front_shoulder_{sname}", True, (1.0, 0.0, 0.0))
        add_bone(f"front_lower_{sname}", (0.21, sy * 0.10, 0.115), (0.22, sy * 0.10, 0.042), f"front_upper_{sname}", True, (1.0, 0.0, 0.0))
        add_bone(f"front_paw_{sname}", (0.22, sy * 0.10, 0.042), (0.28, sy * 0.10, 0.036), f"front_lower_{sname}", True, (0.0, 0.0, 1.0))
        # Pata traseira
        add_bone(f"back_hip_{sname}", (-0.18, sy * 0.11, 0.245), (-0.19, sy * 0.11, 0.175), "pelvis", False, (1.0, 0.0, 0.0))
        add_bone(f"back_upper_{sname}", (-0.19, sy * 0.11, 0.175), (-0.21, sy * 0.105, 0.105), f"back_hip_{sname}", True, (1.0, 0.0, 0.0))
        add_bone(f"back_lower_{sname}", (-0.21, sy * 0.105, 0.105), (-0.19, sy * 0.105, 0.042), f"back_upper_{sname}", True, (1.0, 0.0, 0.0))
        add_bone(f"back_paw_{sname}", (-0.19, sy * 0.105, 0.042), (-0.13, sy * 0.105, 0.036), f"back_lower_{sname}", True, (0.0, 0.0, 1.0))

    # Cauda contínua em 3 ossos
    add_bone("tail_01", (-0.24, 0.0, 0.275), (-0.31, 0.0, 0.325), "pelvis", False, (0.0, 0.0, 1.0))
    add_bone("tail_02", (-0.31, 0.0, 0.325), (-0.36, 0.0, 0.385), "tail_01", True, (0.0, 0.0, 1.0))
    add_bone("tail_03", (-0.36, 0.0, 0.385), (-0.39, 0.0, 0.445), "tail_02", True, (0.0, 0.0, 1.0))

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

    meshes = {}

    def _make_part(pname: str, bone_name: str, builder_fn):
        obj = builder_fn()
        bpy.context.view_layer.update()
        local_mat = obj.matrix_world.copy()
        obj.matrix_world = arm_obj.matrix_world @ local_mat
        _bind_to_bone(obj, arm_obj, bone_name)
        meshes[pname] = obj
        return obj

    # Corpo suave e contínuo
    _make_part("pelvis_mesh", "pelvis", lambda: add_sphere(tag + "_Pelvis", (-0.15, 0.0, 0.255), 0.148, mats["fur"], scale=(1.15, 1.02, 0.96), sub=2))
    _make_part("spine_mesh", "spine", lambda: add_capsule(tag + "_Spine", (0.01, 0.0, 0.265), 0.146, 0.44, mats["fur"], sub=2))
    _make_part("belly_mesh", "spine", lambda: add_capsule(tag + "_Belly", (0.03, 0.0, 0.205), 0.108, 0.38, mats["belly"], sub=2))
    if red_belly:
        for i, bx in enumerate((-0.04, 0.04, 0.11)):
            _make_part(f"rash_{i}", "spine", lambda bx=bx, i=i: add_sphere(tag + f"_Rash{i}", (bx, 0.055 * (1 if i % 2 else -1), 0.155), 0.034, mats["irritated"], scale=(1.2, 0.85, 0.55), sub=1))
    _make_part("chest_mesh", "chest", lambda: add_sphere(tag + "_Chest", (0.18, 0.0, 0.285), 0.148, mats["fur"], scale=(1.10, 0.98, 1.02), sub=2))
    _make_part("chest_cream", "chest", lambda: add_sphere(tag + "_ChestCream", (0.245, 0.0, 0.265), 0.095, mats["cream"], scale=(0.85, 0.88, 1.05), sub=2))

    # Pescoço + coleira
    _make_part("neck_mesh", "neck", lambda: add_cyl(tag + "_Neck", (0.265, 0.0, 0.365), 0.092, 0.17, mats["fur"], rot=(0.0, math.radians(24), 0.0), bevel=0.02))

    def _build_collar():
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.115, minor_radius=0.024,
            location=(0.27, 0.0, 0.355), rotation=(0.0, math.radians(24), 0.0),
        )
        col = bpy.context.object
        col.name = tag + "_Collar"
        set_smooth(col, sub=1)
        assign(col, mats["collar"])
        return col

    _make_part("collar", "neck", _build_collar)
    _make_part("tag", "neck", lambda: add_cyl(tag + "_Tag", (0.37, 0.0, 0.31), 0.030, 0.011, mats["tag"], rot=(0.0, math.radians(68), 0.0), bevel=0.003))

    # Cabeça
    hx, hz = 0.33, 0.48
    _make_part("skull", "head", lambda: add_sphere(tag + "_Skull", (hx, 0.0, hz), 0.165, mats["fur"], scale=(1.08, 0.96, 0.98), sub=2))
    _make_part("snout", "head", lambda: add_capsule(tag + "_Snout", (hx + 0.135, 0.0, hz - 0.022), 0.075, 0.22, mats["fur"], sub=2))
    _make_part("cheek_L", "head", lambda: add_sphere(tag + "_CheekL", (hx + 0.055, 0.072, hz - 0.038), 0.054, mats["fur"], sub=1))
    _make_part("cheek_R", "head", lambda: add_sphere(tag + "_CheekR", (hx + 0.055, -0.072, hz - 0.038), 0.054, mats["fur"], sub=1))
    _make_part("nose", "head", lambda: add_sphere(tag + "_Nose", (hx + 0.245, 0.0, hz - 0.002), 0.042, mats["nose"], scale=(0.85, 1.12, 0.92), sub=1))

    for side in (-1, 1):
        ey = side * 0.082
        if eyes_closed:
            _make_part(f"eye_closed_{side}", "head", lambda side=side, ey=ey: add_capsule(
                tag + f"_ClosedEye_{side}", (hx + 0.145, ey, hz + 0.042), 0.011, 0.068, mats["nose"],
                rot=(side * math.radians(10), 0.0, math.radians(90)), sub=1))
        else:
            _make_part(f"eye_{side}", "head", lambda side=side, ey=ey: add_sphere(
                tag + f"_Eye_{side}", (hx + 0.128, ey, hz + 0.048), 0.042, mats["eye"], scale=(0.75, 0.92, 1.05), sub=1))
            _make_part(f"spec1_{side}", "head", lambda side=side, ey=ey: add_sphere(
                tag + f"_Spec1_{side}", (hx + 0.149, ey + side * 0.010, hz + 0.060), 0.012, mats["spec"], scale=(0.45, 0.9, 0.9), sub=0))
            _make_part(f"spec2_{side}", "head", lambda side=side, ey=ey: add_sphere(
                tag + f"_Spec2_{side}", (hx + 0.150, ey - side * 0.008, hz + 0.037), 0.007, mats["spec"], scale=(0.45, 0.9, 0.9), sub=0))
            brow_rot = side * (math.radians(-18) if mood in ("sad", "hot", "itchy") else math.radians(12))
            _make_part(f"brow_{side}", "head", lambda side=side, ey=ey, brow_rot=brow_rot: add_capsule(
                tag + f"_Brow_{side}", (hx + 0.132, ey, hz + 0.102), 0.014, 0.065, mats["fur_dark"],
                rot=(brow_rot, 0.0, math.radians(90)), sub=1))

    # Mandíbula + língua contínua
    _make_part("jaw_mesh", "jaw", lambda: add_sphere(tag + "_Jaw", (hx + 0.125, 0.0, hz - 0.072), 0.054, mats["cream"], scale=(1.15, 0.85, 0.55), sub=1))
    _make_part("tongue_base", "tongue_01", lambda: add_capsule(tag + "_Tongue1", (hx + 0.165, 0.0, hz - 0.082), 0.028, 0.095, mats["tongue"], rot=(0.0, math.radians(24), 0.0), sub=2))
    _make_part("tongue_tip", "tongue_02", lambda: add_sphere(tag + "_Tongue2", (hx + 0.22, 0.0, hz - 0.102), 0.030, mats["tongue"], scale=(1.35, 0.95, 0.48), sub=2))

    for sname, sy in (("L", 1.0), ("R", -1.0)):
        _make_part(f"ear_{sname}", f"ear_{sname}", lambda sname=sname, sy=sy: add_capsule(
            tag + f"_Ear_{sname}", (hx - 0.045, sy * 0.165, hz - 0.055), 0.055, 0.27, mats["fur_dark"],
            rot=(sy * math.radians(-14), math.radians(80), 0.0), sub=2))

    # Patas articuladas contínuas
    for sname, sy in (("L", 1.0), ("R", -1.0)):
        paw_mat = mats["paw_L"] if (sname == "L" and red_paw) else mats["cream"]
        _make_part(f"f_upper_{sname}", f"front_upper_{sname}", lambda sname=sname, sy=sy: add_cyl(
            tag + f"_FUpper_{sname}", (0.205, sy * 0.10, 0.165), 0.046, 0.125, mats["fur"], bevel=0.014))
        _make_part(f"f_lower_{sname}", f"front_lower_{sname}", lambda sname=sname, sy=sy: add_cyl(
            tag + f"_FLower_{sname}", (0.215, sy * 0.10, 0.082), 0.042, 0.105, mats["fur"], bevel=0.012))
        _make_part(f"f_paw_{sname}", f"front_paw_{sname}", lambda sname=sname, sy=sy, paw_mat=paw_mat: add_sphere(
            tag + f"_FPaw_{sname}", (0.245, sy * 0.10, 0.036), 0.048, paw_mat, scale=(1.25, 0.95, 0.74), sub=1))

        _make_part(f"b_upper_{sname}", f"back_upper_{sname}", lambda sname=sname, sy=sy: add_sphere(
            tag + f"_BUpper_{sname}", (-0.195, sy * 0.11, 0.155), 0.074, mats["fur"], scale=(1.05, 0.85, 1.15), sub=1))
        _make_part(f"b_lower_{sname}", f"back_lower_{sname}", lambda sname=sname, sy=sy: add_cyl(
            tag + f"_BLower_{sname}", (-0.205, sy * 0.105, 0.082), 0.044, 0.10, mats["fur"], bevel=0.012))
        _make_part(f"b_paw_{sname}", f"back_paw_{sname}", lambda sname=sname, sy=sy: add_sphere(
            tag + f"_BPaw_{sname}", (-0.17, sy * 0.105, 0.036), 0.048, mats["cream"], scale=(1.25, 0.95, 0.74), sub=1))

    # Cauda contínua (sobreposição entre segmentos para não soltar)
    _make_part("tail_1", "tail_01", lambda: add_sphere(tag + "_Tail1", (-0.275, 0.0, 0.30), 0.044, mats["fur"], scale=(1.35, 0.88, 1.15), sub=1))
    _make_part("tail_2", "tail_02", lambda: add_sphere(tag + "_Tail2", (-0.335, 0.0, 0.355), 0.040, mats["fur"], scale=(1.25, 0.88, 1.25), sub=1))
    _make_part("tail_3", "tail_03", lambda: add_sphere(tag + "_Tail3", (-0.378, 0.0, 0.415), 0.036, mats["cream"], scale=(1.05, 0.92, 1.30), sub=1))

    rig = dict(
        root=arm_obj,
        armature=arm_obj,
        rig=arm_obj,
        meshes=meshes,
        materials=mats,
        variant=variant,
        name=name,
    )
    set_dog_pose(rig, pose=pose, frame=None)
    return rig


def set_dog_pose(rig: dict, pose: str = "sit", frame: int | None = None) -> None:
    """Define postura base usando somente ossos da Armature."""
    arm = rig["armature"]
    for pb in arm.pose.bones:
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    if pose == "sit":
        _set_loc(arm, "pelvis", (0.0, 0.0, -0.075), frame)
        _set_rot(arm, "pelvis", (14.0, 0.0, 0.0), frame)
        _set_rot(arm, "spine", (4.0, 0.0, 0.0), frame)
        _set_rot(arm, "chest", (-6.0, 0.0, 0.0), frame)
        _set_rot(arm, "neck", (10.0, 0.0, 0.0), frame)
        _set_rot(arm, "head", (8.0, 0.0, 0.0), frame)
        for s in ("L", "R"):
            _set_rot(arm, f"front_shoulder_{s}", (10.0, 0.0, 0.0), frame)
            _set_rot(arm, f"back_hip_{s}", (46.0, 0.0, 0.0), frame)
            _set_rot(arm, f"back_upper_{s}", (-24.0, 0.0, 0.0), frame)
    elif pose == "lie_flat":
        _set_loc(arm, "pelvis", (0.0, 0.0, -0.115), frame)
        _set_rot(arm, "neck", (14.0, 0.0, 0.0), frame)
        _set_rot(arm, "head", (8.0, 0.0, 0.0), frame)
        for s in ("L", "R"):
            _set_rot(arm, f"front_shoulder_{s}", (76.0, 0.0, 0.0), frame)
            _set_rot(arm, f"back_hip_{s}", (-74.0, 0.0, 0.0), frame)
    elif pose == "curious":
        _set_rot(arm, "head", (-6.0, 0.0, 14.0), frame)
        _set_rot(arm, "ear_L", (0.0, 0.0, -14.0), frame)
        _set_rot(arm, "ear_R", (0.0, 0.0, 8.0), frame)
    elif pose == "happy_bow":
        _set_loc(arm, "pelvis", (0.0, 0.0, -0.04), frame)
        _set_rot(arm, "spine", (16.0, 0.0, 0.0), frame)
        _set_rot(arm, "neck", (-20.0, 0.0, 0.0), frame)
        _set_rot(arm, "head", (-8.0, 0.0, 0.0), frame)
        for s in ("L", "R"):
            _set_rot(arm, f"front_shoulder_{s}", (44.0, 0.0, 0.0), frame)
    if frame is not None:
        _ease_armature(arm)


def animate_dog_lick_paw(rig: dict, f0: int, f1: int, side: str = "L", licks: int = 3) -> None:
    """Animação esquelética clara do cachorro levantando a pata dianteira e lambendo-a com a língua."""
    arm = rig["armature"]
    sy = 1.0 if side == "L" else -1.0
    other = "R" if side == "L" else "L"
    span = max(14, f1 - f0)
    enter = f0 + max(8, span // 5)
    exit_f = f1 - max(6, span // 6)

    set_dog_pose(rig, "sit", frame=f0)
    # Sentado ereto, levanta a pata dianteira bem visível e curva pescoço/cabeça para baixo até lamber a pata
    _set_loc(arm, "pelvis", (0.0, 0.0, -0.075), enter)
    _set_rot(arm, "pelvis", (14.0, 0.0, 0.0), enter)
    _set_rot(arm, "spine", (2.0, 0.0, sy * 6.0), enter)
    _set_rot(arm, "chest", (-8.0, 0.0, sy * 8.0), enter)
    _set_rot(arm, "neck", (28.0, 0.0, sy * 10.0), enter)
    _set_rot(arm, "head", (24.0, 0.0, sy * 8.0), enter)
    # Pata dianteira sobe alto PARA FRENTE (+X) encontrando o focinho e a língua!
    _set_rot(arm, f"front_shoulder_{side}", (84.0, 0.0, -sy * 14.0), enter)
    _set_rot(arm, f"front_upper_{side}", (22.0, 0.0, 0.0), enter)
    _set_rot(arm, f"front_lower_{side}", (-14.0, 0.0, 0.0), enter)
    _set_rot(arm, f"front_paw_{side}", (-18.0, 0.0, 0.0), enter)
    _set_rot(arm, f"front_shoulder_{other}", (10.0, 0.0, 0.0), enter)

    steps = max(2, licks * 2)
    for i in range(steps + 1):
        f = enter + int((exit_f - enter) * i / steps)
        down = (i % 2 == 0)
        _set_rot(arm, "head", (36.0 if down else 22.0, 0.0, sy * 12.0), f)
        _set_rot(arm, "jaw", (-26.0 if down else -10.0, 0.0, 0.0), f)
        _set_rot(arm, "tongue_01", (-22.0 if down else 4.0, 0.0, 0.0), f)
        _set_rot(arm, "tongue_02", (-24.0 if down else 10.0, 0.0, 0.0), f)
        _set_rot(arm, f"front_paw_{side}", (26.0 if down else 12.0, 0.0, 0.0), f)
        ft = min(f1, f + 2)
        _set_rot(arm, "ear_L", (16.0 if down else 8.0, 0.0, 8.0), ft)
        _set_rot(arm, "ear_R", (16.0 if down else 8.0, 0.0, -8.0), ft)
        _set_rot(arm, "tail_01", (-6.0, 0.0, 8.0 if down else -8.0), ft)
        _set_rot(arm, "tail_02", (-4.0, 0.0, 10.0 if down else -10.0), min(f1, ft + 2))

    _set_rot(arm, "jaw", (-8.0, 0.0, 0.0), f1)
    _set_rot(arm, "tongue_01", (-4.0, 0.0, 0.0), f1)
    _set_rot(arm, "tongue_02", (0.0, 0.0, 0.0), f1)
    _set_rot(arm, "head", (16.0, 0.0, sy * 6.0), f1)
    _set_rot(arm, f"front_shoulder_{side}", (58.0, 0.0, -sy * 10.0), f1)
    _ease_armature(arm)


def animate_dog_scratch_itch(rig: dict, f0: int, f1: int, side: str = "R", cycles: int = 5) -> None:
    """Cachorro sentado se coçando com a pata traseira + cabeça inclinada + orelhas balançando."""
    arm = rig["armature"]
    sy = 1.0 if side == "L" else -1.0
    enter = f0 + max(6, (f1 - f0) // 6)
    exit_f = f1 - max(6, (f1 - f0) // 6)
    set_dog_pose(rig, "sit", frame=f0)
    _set_rot(arm, "spine", (-4.0, -sy * 10.0, -sy * 10.0), enter)
    _set_rot(arm, "neck", (18.0, -sy * 12.0, -sy * 12.0), enter)
    _set_rot(arm, "head", (16.0, -sy * 14.0, -sy * 10.0), enter)
    steps = max(4, cycles * 2)
    for i in range(steps + 1):
        f = enter + int((exit_f - enter) * i / steps)
        up = (i % 2 == 0)
        _set_rot(arm, f"back_hip_{side}", (-95.0 if up else -70.0, 0.0, sy * 14.0), f)
        _set_rot(arm, f"back_upper_{side}", (28.0 if up else 10.0, 0.0, 0.0), f)
        _set_rot(arm, f"back_lower_{side}", (28.0 if up else 8.0, 0.0, 0.0), f)
        _set_rot(arm, f"ear_{side}", (24.0 if up else 8.0, 0.0, sy * 16.0), min(f1, f + 2))
        _set_rot(arm, "tail_01", (10.0, 0.0, -sy * (10.0 if up else 4.0)), f)
    set_dog_pose(rig, "sit", frame=f1)
    _ease_armature(arm)


def animate_dog_lie_discomfort(rig: dict, f0: int, f1: int) -> None:
    """Deitado abatido mostrando a barriguinha irritada, respiração pesada e orelhas caídas."""
    arm = rig["armature"]
    set_dog_pose(rig, "lie_flat", frame=f0)
    for f in range(f0, f1 + 1, 12):
        ph = math.sin((f - f0) * 0.22)
        _set_rot(arm, "pelvis", (0.0, 14.0 + 4.0 * ph, 0.0), f)
        _set_rot(arm, "spine", (3.0 * ph, 4.0, 0.0), f)
        _set_rot(arm, "chest", (-4.0 * ph, 0.0, 0.0), f)
        _set_rot(arm, "head", (12.0 + 4.0 * ph, 0.0, 5.0 * math.sin((f - f0) * 0.09)), f)
        _set_rot(arm, "ear_L", (16.0 + 4.0 * ph, 0.0, 10.0), min(f1, f + 2))
        _set_rot(arm, "ear_R", (16.0 + 4.0 * ph, 0.0, -10.0), min(f1, f + 2))
        _set_rot(arm, "jaw", (12.0 + 5.0 * max(0.0, ph), 0.0, 0.0), f)
        _set_rot(arm, "tongue_01", (12.0 + 6.0 * max(0.0, ph), 0.0, 0.0), f)
    _ease_armature(arm)


def animate_dog_eat_gummy(rig: dict, f0: int, f1: int) -> None:
    """Cachorro animado comendo a gominha como petisco (mandíbula + cabeça + cauda em ondas)."""
    arm = rig["armature"]
    set_dog_pose(rig, "sit", frame=f0)
    for f in range(f0, f1 + 1, 6):
        t = (f - f0) / float(max(1, f1 - f0))
        chomp = math.sin((f - f0) * 0.72)
        wag = math.sin((f - f0) * 0.55)
        wag2 = math.sin((f - f0) * 0.55 - 0.7)
        wag3 = math.sin((f - f0) * 0.55 - 1.4)
        _set_rot(arm, "spine", (-6.0 + 5.0 * math.sin(t * math.pi * 2), 0.0, 4.0 * wag), f)
        _set_rot(arm, "neck", (12.0 - 8.0 * math.sin(t * math.pi), 0.0, 0.0), f)
        _set_rot(arm, "head", (4.0 + 10.0 * chomp, 0.0, 5.0 * wag), f)
        _set_rot(arm, "jaw", (16.0 + 14.0 * max(0.0, chomp), 0.0, 0.0), f)
        _set_rot(arm, "tongue_01", (8.0 * max(0.0, chomp), 0.0, 0.0), f)
        _set_rot(arm, "ear_L", (-6.0 + 8.0 * chomp, 0.0, -8.0), f)
        _set_rot(arm, "ear_R", (-6.0 + 8.0 * chomp, 0.0, 8.0), f)
        _set_rot(arm, "tail_01", (-14.0, 0.0, 26.0 * wag), f)
        _set_rot(arm, "tail_02", (-10.0, 0.0, 30.0 * wag2), f)
        _set_rot(arm, "tail_03", (-8.0, 0.0, 32.0 * wag3), f)
    _ease_armature(arm)


def animate_dog_happy_bounce(rig: dict, f0: int, f1: int) -> None:
    """Salto alegre com antecipação, transferência de peso e follow-through de orelhas e cauda."""
    arm = rig["armature"]
    set_dog_pose(rig, "stand", frame=f0)
    for f in range(f0, f1 + 1, 7):
        ph = (f - f0) * 0.34
        hop = max(0.0, math.sin(ph))
        antic = min(0.0, math.sin(ph))
        wag = math.sin((f - f0) * 0.65)
        _set_loc(arm, "pelvis", (0.0, 0.0, 0.08 * hop + 0.025 * antic), f)
        _set_rot(arm, "pelvis", (-10.0 * hop + 8.0 * antic, 0.0, 5.0 * wag), f)
        _set_rot(arm, "spine", (-8.0 * hop - 6.0 * antic, 0.0, 4.0 * wag), f)
        _set_rot(arm, "head", (-10.0 * hop + 6.0 * antic, 0.0, 6.0 * wag), f)
        _set_rot(arm, "jaw", (12.0 + 6.0 * hop, 0.0, 0.0), f)
        _set_rot(arm, "tongue_01", (14.0, 0.0, 0.0), f)
        for s in ("L", "R"):
            _set_rot(arm, f"front_shoulder_{s}", (24.0 * hop - 10.0 * antic, 0.0, 0.0), f)
            _set_rot(arm, f"back_hip_{s}", (-20.0 * hop + 10.0 * antic, 0.0, 0.0), f)
        ft = min(f1, f + 2)
        _set_rot(arm, "ear_L", (-14.0 * hop + 10.0 * antic, 0.0, -10.0), ft)
        _set_rot(arm, "ear_R", (-14.0 * hop + 10.0 * antic, 0.0, 10.0), ft)
        _set_rot(arm, "tail_01", (-18.0, 0.0, 28.0 * wag), f)
        _set_rot(arm, "tail_02", (-14.0, 0.0, 32.0 * math.sin((f - f0) * 0.65 - 0.8)), ft)
        _set_rot(arm, "tail_03", (-10.0, 0.0, 35.0 * math.sin((f - f0) * 0.65 - 1.5)), min(f1, ft + 2))
    _ease_armature(arm)


def animate_dog_idle(rig: dict, f0: int, f1: int, pose: str = "sit", panting: bool = False, wag: bool = False, curious: bool = False) -> None:
    """Respiração orgânica em cadeia via Armature."""
    arm = rig["armature"]
    set_dog_pose(rig, pose, frame=f0)
    bp = tuple(math.degrees(a) for a in arm.pose.bones["pelvis"].rotation_euler)
    bs = tuple(math.degrees(a) for a in arm.pose.bones["spine"].rotation_euler)
    bh = tuple(math.degrees(a) for a in arm.pose.bones["head"].rotation_euler)
    step = 6 if (panting or wag) else 12
    for f in range(f0, f1 + 1, step):
        ph = (f - f0) * (0.42 if panting else 0.16)
        s = math.sin(ph)
        c = math.cos(ph * 0.5)
        _set_rot(arm, "pelvis", (bp[0] + 1.8 * s, bp[1], bp[2]), f)
        _set_rot(arm, "spine", (bs[0] + 2.8 * s, 0.0, 2.2 * c), f)
        _set_rot(arm, "chest", (-2.2 * s, 0.0, 0.0), f)
        _set_rot(arm, "head", (bh[0] + 3.5 * s, (10.0 if curious else 3.0) * c, 5.0 * math.sin(ph * 0.4)), f)
        _set_rot(arm, "ear_L", (5.0 * s, 0.0, -8.0 * c if curious else 4.0 * s), min(f1, f + 2))
        _set_rot(arm, "ear_R", (5.0 * s, 0.0, 8.0 * c if curious else -4.0 * s), min(f1, f + 2))
        if panting:
            _set_rot(arm, "jaw", (14.0 + 6.0 * max(0.0, s), 0.0, 0.0), f)
            _set_rot(arm, "tongue_01", (14.0 + 7.0 * s, 0.0, 0.0), f)
            _set_rot(arm, "tongue_02", (10.0 + 8.0 * s, 0.0, 0.0), min(f1, f + 1))
        if wag:
            w = math.sin((f - f0) * 0.55)
            _set_rot(arm, "tail_01", (-15.0, 0.0, 24.0 * w), f)
            _set_rot(arm, "tail_02", (-10.0, 0.0, 28.0 * math.sin((f - f0) * 0.55 - 0.7)), min(f1, f + 2))
            _set_rot(arm, "tail_03", (-8.0, 0.0, 30.0 * math.sin((f - f0) * 0.55 - 1.4)), min(f1, f + 4))
    _ease_armature(arm)
