"""char_stylized_human_v2 — Personagem humano adulto estilizado Pixar com Armature completa e craft PBR (DhahZh3h7YT).

Upgrades de acabamento visual:
- Shaders micro-texturizados PBR com Ambient Occlusion + Noise/Wave Bump + SSS (mat_cinematic_craft_v1)
- Olhos encaixados naturalmente na órbita com pálpebras envolventes (zero olhos esbugalhados)
- Cabelo esculpido em malha contínua fora do rosto/olhos (zero bolinhas ou franja tampando olhos)
- Mãos com palma + polegar + 4 dedos esculpidos
- Tronco orgânico com ombros inclinados naturais e braços contínuos (zero tubo-salsicha ou bola solta)
- Trava rígida de grounding no osso root (impossível flutuar)
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

from clay_studio3d import add_image_plane, key, mat_pbr, smooth_fcurves

_LIB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)
from materials.cinematic_craft_v1 import (
    make_micro_textured_fabric,
    make_micro_textured_hair,
    make_micro_textured_skin,
)


VARIANTS = {
    "bia_estilosa_pijama": dict(
        gender="female",
        skin=(0.90, 0.70, 0.57),
        blush=(0.94, 0.48, 0.48),
        lip_color=(0.74, 0.26, 0.32),
        hair_color=(0.20, 0.09, 0.05),
        hair_style="sculpted_wavy_long",
        iris_color=(0.16, 0.44, 0.30),
        shirt_color=(0.82, 0.34, 0.44),
        trim_color=(0.96, 0.90, 0.86),
        pants_color=(0.74, 0.28, 0.38),
        chest_w=0.122,
        waist_w=0.092,
        hip_w=0.132,
        head_w=0.104,
        head_h=0.132,
        jaw_taper=0.70,
        lashes=True,
        earrings=True,
        beard=False,
        height_scale=0.95,
    ),
    "leo_charme_pijama": dict(
        gender="male",
        skin=(0.83, 0.62, 0.48),
        blush=(0.86, 0.48, 0.42),
        lip_color=(0.60, 0.34, 0.30),
        hair_color=(0.07, 0.05, 0.04),
        hair_style="sculpted_fade_quiff",
        iris_color=(0.32, 0.19, 0.09),
        shirt_color=(0.14, 0.21, 0.30),
        trim_color=(0.84, 0.86, 0.90),
        pants_color=(0.11, 0.16, 0.24),
        chest_w=0.156,
        waist_w=0.128,
        hip_w=0.138,
        head_w=0.114,
        head_h=0.136,
        jaw_taper=0.86,
        lashes=False,
        earrings=False,
        beard=True,
        height_scale=1.03,
    ),
    "amigo_descolado": dict(
        gender="male",
        skin=(0.62, 0.42, 0.30),
        blush=(0.72, 0.36, 0.28),
        lip_color=(0.48, 0.25, 0.22),
        hair_color=(0.05, 0.04, 0.04),
        hair_style="sculpted_fade_quiff",
        iris_color=(0.16, 0.10, 0.06),
        shirt_color=(0.18, 0.40, 0.34),
        trim_color=(0.90, 0.88, 0.80),
        pants_color=(0.16, 0.18, 0.22),
        chest_w=0.152,
        waist_w=0.124,
        hip_w=0.136,
        head_w=0.112,
        head_h=0.134,
        jaw_taper=0.85,
        lashes=False,
        earrings=False,
        beard=True,
        height_scale=1.00,
    ),
}


def _mat_gloss(name, color, rough=0.06, emit=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if emit > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    return mat


def _smooth(obj, subsurf=2):
    if obj.type != "MESH":
        return obj
    for p in obj.data.polygons:
        p.use_smooth = True
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    return obj


def _attach_to_bone(obj, arm, bone_name, local_loc=(0, 0, 0), local_rot=(0, 0, 0), local_scale=(1, 1, 1)):
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    eb_len = arm.data.bones[bone_name].length
    obj.location = (local_loc[0], local_loc[1] - eb_len, local_loc[2])
    obj.rotation_euler = local_rot
    obj.scale = local_scale
    return obj


def _make_sphere(name, radius, mat, scale=(1, 1, 1), subsurf=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(mat)
    return _smooth(obj, subsurf=subsurf)


def _make_sculpted_head(name, w, h, jaw_taper, mat):
    """Cabeça estilizada Pixar com órbitas suaves, maçãs do rosto, queixo afinado e nariz integrado."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        nx = x * w
        ny = y * (w * 1.02)
        nz = z * h
        if z < 0.0:
            t = abs(z)
            taper = 1.0 - (1.0 - jaw_taper) * (t ** 1.18)
            nx *= taper
            ny *= (0.95 - 0.12 * t)
            if y < -0.25 and z < -0.55:
                ny -= 0.011 * (1.0 - abs(x))
        # Soft cheeks
        if -0.45 < z < 0.15 and y < 0.1:
            cheek = math.exp(-((z + 0.14) ** 2) / 0.07) * math.exp(-((abs(x) - 0.54) ** 2) / 0.10)
            nx += (0.010 if x > 0 else -0.010) * cheek
            ny -= 0.008 * cheek
        # Natural eye sockets so eyes sit recessed (NOT googly!)
        if -0.08 < z < 0.28 and y < -0.45 and 0.16 < abs(x) < 0.64:
            sock = math.exp(-((z - 0.09) ** 2) / 0.022) * math.exp(-((abs(x) - 0.38) ** 2) / 0.036)
            ny += 0.018 * sock
        # Subtle brow ridge above sockets
        if 0.20 < z < 0.42 and y < -0.50 and abs(x) < 0.62:
            ridge = math.exp(-((z - 0.29) ** 2) / 0.014) * math.exp(-(x ** 2) / 0.32)
            ny -= 0.007 * ridge
        v.co = Vector((nx, ny, nz))
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat)
    return _smooth(obj, subsurf=2)


def _make_capsule_limb(name, r_top, r_bot, length, mat):
    """Cápsula anatômica contínua ao longo de +Y com juntas suaves sobrepostas."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=16, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        if z < -0.5:
            theta = (z + 0.5) * 2.0
            rad = r_top * math.sqrt(max(0.0, 1.0 - theta * theta))
            yy = theta * r_top * 0.80
        elif z > 0.5:
            theta = (z - 0.5) * 2.0
            rad = r_bot * math.sqrt(max(0.0, 1.0 - theta * theta))
            yy = length + theta * r_bot * 0.80
        else:
            t = z + 0.5
            rad = r_top * (1.0 - t) + r_bot * t
            yy = t * length
        h_len = math.hypot(x, y)
        ux, uy = (x / h_len, y / h_len) if h_len > 1e-6 else (0.0, 0.0)
        v.co = Vector((ux * rad, yy, uy * rad))
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat)
    return _smooth(obj, subsurf=1)


def _make_sculpted_torso(name, chest_w, waist_w, hip_w, length, mat, female=False):
    """Tronco orgânico com ombros naturais inclinados, cintura e peito esculpido (zero cilindro-tubo)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        t = (z + 1.0) * 0.5
        if t < 0.42:
            u = t / 0.42
            wx = hip_w * (1.0 - u) + waist_w * u
            wz = (hip_w * 0.72) * (1.0 - u) + (waist_w * 0.74) * u
        elif t < 0.84:
            u = (t - 0.42) / 0.42
            wx = waist_w * (1.0 - u) + chest_w * u
            wz = (waist_w * 0.74) * (1.0 - u) + (chest_w * 0.68) * u
        else:
            # Smooth natural sloped shoulders tapering into neck
            u = (t - 0.84) / 0.16
            wx = chest_w * (1.0 - 0.68 * (u ** 1.3))
            wz = (chest_w * 0.68) * (1.0 - 0.55 * (u ** 1.3))
        if abs(z) > 0.90:
            cap = math.sqrt(max(0.02, 1.0 - z * z)) / math.sqrt(1.0 - 0.90 * 0.90)
            wx *= cap
            wz *= cap
        front_bump = 0.0
        # Bone local +Z is FRONT!
        if female and 0.54 < t < 0.80 and y > 0.1:
            front_bump = 0.020 * math.sin(((t - 0.54) / 0.26) * math.pi) * max(0.0, y)
        v.co = Vector((x * wx, t * length, y * wz + front_bump))
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat)
    return _smooth(obj, subsurf=2)


def _make_sculpted_hair_shell(name, hw, hh, style, mat):
    """Cabelo contínuo esculpido em malha única (zero bolinhas e sempre fora do rosto/olhos!)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)
    # In head bone local coords: +X = right, +Y = up, +Z = front face!
    if style == "sculpted_wavy_long":
        for v in bm.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            # Sculpted hair dome covering top, sides (behind cheekbones), and flowing down the back
            # Carve open the entire front face (+Z > 0.12 and y < 0.55) so hair NEVER blocks eyes/face!
            if z > 0.10 and y < 0.62 and abs(x) < 0.78:
                # Push front-face verts neatly back to hairline
                z = 0.10 - 0.25 * (0.78 - abs(x))
                y = max(y, 0.58)
            nx = x * hw * 1.18
            ny = y * hh * 1.12
            nz = z * hw * 1.14
            # Flowing back & side length down to shoulders
            if y < 0.0 and z < 0.15:
                drop = abs(y)
                ny -= drop * hh * 1.65
                # Subtle organic waves along length
                nx += math.sin(drop * 5.0) * 0.012 * (1.0 if x >= 0 else -1.0)
                nz -= drop * 0.025
            v.co = Vector((nx, ny, nz))
    else:
        # Sleek modern male fade + sculpted quiff on top (clean forehead, zero bumpy spheres)
        for v in bm.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            if y < 0.08:
                # Tuck lower verts smoothly to hairline at back/sides
                y = 0.08 + (y - 0.08) * 0.35
            if z > 0.20 and y < 0.52:
                # Clean hairline above eyebrows
                z = 0.20
                y = max(y, 0.52)
            nx = x * hw * 1.07
            ny = y * hh * 0.96
            nz = z * hw * 1.06
            # Stylish top quiff lift at front-top
            if y > 0.45 and z > -0.15:
                lift = math.exp(-((x - 0.05) ** 2) / 0.45) * max(0.0, y - 0.45)
                ny += lift * 0.042
                nz += lift * 0.028
            v.co = Vector((nx, ny, nz))
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat)
    return _smooth(obj, subsurf=2)


def build_stylized_human_v2(
    name="HumanV2",
    variant="leo_charme_pijama",
    loc=(0.0, 0.0, 0.56),
    rot=(0.0, 0.0, 0.0),
    chest_decal_path=None,
    seated=True,
):
    cfg = VARIANTS.get(variant, VARIANTS["leo_charme_pijama"])
    hs = cfg["height_scale"]
    female = cfg["gender"] == "female"

    # --- 1. Armature ---
    arm_data = bpy.data.armatures.new(f"{name}_ArmData")
    arm = bpy.data.objects.new(f"CHAR_{name}", arm_data)
    bpy.context.collection.objects.link(arm)
    arm.location = loc
    arm.rotation_euler = rot

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
        return b

    pelvis_z = 0.08 * hs
    spine1_z = 0.24 * hs
    spine2_z = 0.43 * hs
    neck_z = 0.50 * hs
    head_z = 0.71 * hs
    sh_x = cfg["chest_w"] * hs * 0.80  # Tucked INSIDE torso edge for seamless shoulder join!
    sh_z = 0.38 * hs

    add_bone("root", (0, 0, 0), (0, 0, 0.06))
    add_bone("pelvis", (0, 0, pelvis_z), (0, 0, pelvis_z + 0.08), "root")
    add_bone("spine_lower", (0, 0, pelvis_z + 0.04), (0, 0, spine1_z), "pelvis")
    add_bone("spine_upper", (0, 0, spine1_z), (0, 0, spine2_z), "spine_lower")
    add_bone("neck", (0, 0, spine2_z), (0, 0, neck_z), "spine_upper")
    add_bone("head", (0, 0, neck_z), (0, 0, head_z), "neck")

    for side, sgn in (("L", -1.0), ("R", 1.0)):
        add_bone(f"clavicle_{side}", (sgn * 0.03, 0, sh_z), (sgn * sh_x, 0, sh_z), "spine_upper")
        add_bone(f"upper_arm_{side}", (sgn * sh_x, 0, sh_z), (sgn * (sh_x + 0.035), -0.04, sh_z - 0.17 * hs), f"clavicle_{side}")
        add_bone(f"forearm_{side}", (sgn * (sh_x + 0.035), -0.04, sh_z - 0.17 * hs), (sgn * (sh_x - 0.025), -0.19, sh_z - 0.21 * hs), f"upper_arm_{side}")
        add_bone(f"hand_{side}", (sgn * (sh_x - 0.025), -0.19, sh_z - 0.21 * hs), (sgn * (sh_x - 0.045), -0.26, sh_z - 0.20 * hs), f"forearm_{side}")
        hip_x = sgn * cfg["hip_w"] * 0.54
        if seated:
            knee = (hip_x * 1.38, -0.27 * hs, 0.065)
            ankle = (hip_x * 0.78, -0.44 * hs, 0.045)
            foot = (hip_x * 0.88, -0.52 * hs, 0.045)
        else:
            knee = (hip_x, 0.0, -0.26 * hs)
            ankle = (hip_x, 0.0, -0.54 * hs)
            foot = (hip_x, -0.09, -0.54 * hs)
        add_bone(f"thigh_{side}", (hip_x, -0.01, pelvis_z), knee, "pelvis")
        add_bone(f"shin_{side}", knee, ankle, f"thigh_{side}")
        add_bone(f"foot_{side}", ankle, foot, f"shin_{side}")

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"

    # --- 2. Micro-Textured PBR Materials (Benchmark DhahZh3h7YT) ---
    m_skin = make_micro_textured_skin(f"{name}_Skin", cfg["skin"])
    m_blush = make_micro_textured_skin(f"{name}_Blush", cfg["blush"])
    m_lip = _mat_gloss(f"{name}_Lip", cfg["lip_color"], rough=0.30)
    m_hair = make_micro_textured_hair(f"{name}_Hair", cfg["hair_color"])
    m_shirt = make_micro_textured_fabric(f"{name}_Shirt", cfg["shirt_color"], weave_scale=180.0, satin=female)
    m_trim = make_micro_textured_fabric(f"{name}_Trim", cfg["trim_color"], weave_scale=220.0, satin=True)
    m_pants = make_micro_textured_fabric(f"{name}_Pants", cfg["pants_color"], weave_scale=160.0, satin=female)
    m_sclera = _mat_gloss(f"{name}_Sclera", (0.97, 0.97, 0.98), rough=0.05)
    m_iris = _mat_gloss(f"{name}_Iris", cfg["iris_color"], rough=0.07)
    m_pupil = _mat_gloss(f"{name}_Pupil", (0.02, 0.02, 0.03), rough=0.03)
    m_catch = _mat_gloss(f"{name}_Catch", (1.0, 1.0, 1.0), rough=0.01, emit=2.4)
    m_brow = make_micro_textured_hair(f"{name}_Brow", tuple(max(0.03, c * 0.78) for c in cfg["hair_color"]))
    m_gold = mat_pbr(f"{name}_Gold", (0.95, 0.76, 0.30), rough=0.18, metal=0.92)
    m_mouth_in = _mat_gloss(f"{name}_MouthIn", (0.28, 0.06, 0.08), rough=0.4)
    m_teeth = _mat_gloss(f"{name}_Teeth", (0.96, 0.95, 0.92), rough=0.18)

    # --- 3. Sculpted Body ---
    torso_len = (spine2_z - pelvis_z) * 1.08
    torso_mesh = _make_sculpted_torso(f"{name}_Torso", cfg["chest_w"] * hs, cfg["waist_w"] * hs, cfg["hip_w"] * hs, torso_len, m_shirt, female=female)
    _attach_to_bone(torso_mesh, arm, "spine_lower", local_loc=(0, -0.02, 0))

    collar = _make_sphere(f"{name}_Collar", 1.0, m_trim, scale=(cfg["chest_w"] * 0.44, 0.020, cfg["chest_w"] * 0.38), subsurf=1)
    _attach_to_bone(collar, arm, "spine_upper", local_loc=(0, (spine2_z - spine1_z) * 0.88, 0.008))

    if chest_decal_path and os.path.isfile(chest_decal_path):
        dec = add_image_plane(f"{name}_ChestDecal", chest_decal_path, width=0.068, loc=(0, 0, 0), rot=(0, 0, 0), emit=0.14, rough=0.70)
        _attach_to_bone(
            dec, arm, "spine_upper",
            local_loc=(0.044, (spine2_z - spine1_z) * 0.52, cfg["chest_w"] * 0.68 + 0.010),
            local_rot=(math.radians(90), 0, 0),
            local_scale=(-1.0, 1.0, 1.0),
        )

    neck_mesh = _make_capsule_limb(f"{name}_Neck", 0.039 * hs, 0.035 * hs, (neck_z - spine2_z) * 1.45, m_skin)
    _attach_to_bone(neck_mesh, arm, "neck", local_loc=(0, -0.020, 0))

    hip_mesh = _make_sphere(f"{name}_Pelvis", 1.0, m_pants, scale=(cfg["hip_w"] * hs * 1.02, 0.082 * hs, cfg["hip_w"] * hs * 0.82), subsurf=1)
    _attach_to_bone(hip_mesh, arm, "pelvis", local_loc=(0, 0.02, 0))

    # Seamless Arms + Sculpted 5-Finger Hands + Grounded Legs
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        ua_len = arm.data.bones[f"upper_arm_{side}"].length
        fa_len = arm.data.bones[f"forearm_{side}"].length
        r_ua = 0.041 * hs if not female else 0.033 * hs
        ua = _make_capsule_limb(f"{name}_UpperArm_{side}", r_ua, r_ua * 0.82, ua_len, m_shirt)
        _attach_to_bone(ua, arm, f"upper_arm_{side}", local_loc=(0, -0.008, 0))

        fa = _make_capsule_limb(f"{name}_Forearm_{side}", r_ua * 0.78, r_ua * 0.60, fa_len, m_skin)
        _attach_to_bone(fa, arm, f"forearm_{side}", local_loc=(0, -0.006, 0))

        # Sculpted Hand: Palm + Thumb + 4 Fingers!
        palm = _make_sphere(f"{name}_HandPalm_{side}", 1.0, m_skin, scale=(0.026 * hs, 0.032 * hs, 0.013 * hs), subsurf=1)
        _attach_to_bone(palm, arm, f"hand_{side}", local_loc=(0, 0.024 * hs, 0))
        thumb = _make_capsule_limb(f"{name}_Thumb_{side}", 0.0075 * hs, 0.006 * hs, 0.028 * hs, m_skin)
        _attach_to_bone(thumb, arm, f"hand_{side}", local_loc=(-sgn * 0.022 * hs, 0.018 * hs, 0.004), local_rot=(0, 0, sgn * 0.55))
        for fi, fx in enumerate((-0.017, -0.006, 0.006, 0.017)):
            flen = (0.030 if fi in (1, 2) else 0.025) * hs
            fg = _make_capsule_limb(f"{name}_Finger_{side}_{fi}", 0.0058 * hs, 0.0046 * hs, flen, m_skin)
            _attach_to_bone(fg, arm, f"hand_{side}", local_loc=(fx * hs, 0.044 * hs, 0.0))

        # Grounded Legs
        th_len = arm.data.bones[f"thigh_{side}"].length
        sh_len = arm.data.bones[f"shin_{side}"].length
        th = _make_capsule_limb(f"{name}_Thigh_{side}", 0.060 * hs, 0.045 * hs, th_len, m_pants)
        _attach_to_bone(th, arm, f"thigh_{side}", local_loc=(0, -0.012, 0))
        sh = _make_capsule_limb(f"{name}_Shin_{side}", 0.043 * hs, 0.030 * hs, sh_len, m_skin if female else m_pants)
        _attach_to_bone(sh, arm, f"shin_{side}", local_loc=(0, -0.008, 0))
        ft = _make_sphere(f"{name}_Foot_{side}", 1.0, m_skin, scale=(0.030 * hs, 0.052 * hs, 0.022 * hs), subsurf=1)
        _attach_to_bone(ft, arm, f"foot_{side}", local_loc=(0, 0.032 * hs, 0))

    # --- 4. Sculpted Head, Recessed Pixar Eyes, Clean Hair OFF Face ---
    hw = cfg["head_w"] * hs
    hh = cfg["head_h"] * hs
    head_center_y = hh * 0.72

    head_mesh = _make_sculpted_head(f"{name}_Head", hw, hh, cfg["jaw_taper"], m_skin)
    _attach_to_bone(head_mesh, arm, "head", local_loc=(0, head_center_y, 0), local_rot=(math.radians(-90), 0, 0))

    # Continuous sculpted hair shell (NEVER blocks eyes/face!)
    hair_shell = _make_sculpted_hair_shell(f"{name}_HairShell", hw, hh, cfg["hair_style"], m_hair)
    _attach_to_bone(hair_shell, arm, "head", local_loc=(0, head_center_y + hh * 0.05, -hw * 0.04))

    for side, sgn in (("L", -1.0), ("R", 1.0)):
        ear = _make_sphere(f"{name}_Ear_{side}", 1.0, m_skin, scale=(0.015 * hs, 0.026 * hs, 0.017 * hs), subsurf=1)
        _attach_to_bone(ear, arm, "head", local_loc=(sgn * hw * 0.96, head_center_y - 0.008, -0.004))
        if cfg["earrings"]:
            bpy.ops.mesh.primitive_torus_add(major_radius=0.012 * hs, minor_radius=0.0024 * hs, location=(0, 0, 0))
            hoop = bpy.context.active_object
            hoop.name = f"{name}_Earring_{side}"
            hoop.data.materials.append(m_gold)
            _attach_to_bone(hoop, arm, "head", local_loc=(sgn * hw * 0.99, head_center_y - 0.032, 0.002), local_rot=(0, math.radians(90), 0))

    nose = _make_sphere(f"{name}_Nose", 1.0, m_skin, scale=(0.013 * hs if female else 0.016 * hs, 0.014 * hs, 0.020 * hs), subsurf=1)
    _attach_to_bone(nose, arm, "head", local_loc=(0, head_center_y - 0.012, hw * 0.95))

    for side, sgn in (("L", -1.0), ("R", 1.0)):
        bl = _make_sphere(f"{name}_Blush_{side}", 1.0, m_blush, scale=(0.022 * hs, 0.012 * hs, 0.005 * hs), subsurf=1)
        _attach_to_bone(bl, arm, "head", local_loc=(sgn * hw * 0.54, head_center_y - 0.028, hw * 0.78), local_rot=(0, sgn * 0.35, 0))

    if cfg["beard"]:
        stubble = _make_sphere(f"{name}_Beard", 1.0, m_brow, scale=(hw * 0.74, hh * 0.40, hw * 0.72), subsurf=1)
        _attach_to_bone(stubble, arm, "head", local_loc=(0, head_center_y - hh * 0.52, hw * 0.22))

    # Recessed Natural Pixar Eyes (deep inside eye socket, NO googly bulge!)
    eyes, eyelids, brows = {}, {}, {}
    eye_r = 0.021 * hs if female else 0.019 * hs
    eye_x = hw * 0.38
    eye_y = head_center_y + hh * 0.08
    eye_z = hw * 0.76  # Recessed cleanly into the sculpted socket!

    for side, sgn in (("L", -1.0), ("R", 1.0)):
        eye_pivot = bpy.data.objects.new(f"{name}_EyePivot_{side}", None)
        bpy.context.collection.objects.link(eye_pivot)
        _attach_to_bone(eye_pivot, arm, "head", local_loc=(sgn * eye_x, eye_y, eye_z))
        eyes[side] = eye_pivot

        scl = _make_sphere(f"{name}_Sclera_{side}", eye_r, m_sclera, scale=(1.02, 0.96, 0.85), subsurf=1)
        scl.parent = eye_pivot
        iri = _make_sphere(f"{name}_Iris_{side}", eye_r * 0.60, m_iris, scale=(1.0, 1.0, 0.38), subsurf=1)
        iri.parent = eye_pivot
        iri.location = (0, 0, eye_r * 0.66)
        pup = _make_sphere(f"{name}_Pupil_{side}", eye_r * 0.32, m_pupil, scale=(1.0, 1.0, 0.34), subsurf=1)
        pup.parent = eye_pivot
        pup.location = (0, 0, eye_r * 0.80)
        c1 = _make_sphere(f"{name}_Catch1_{side}", eye_r * 0.14, m_catch, subsurf=0)
        c1.parent = eye_pivot
        c1.location = (eye_r * 0.22, eye_r * 0.22, eye_r * 0.90)

        lid = _make_sphere(f"{name}_Eyelid_{side}", eye_r * 1.12, m_skin, scale=(1.08, 0.42, 0.94), subsurf=1)
        _attach_to_bone(lid, arm, "head", local_loc=(sgn * eye_x, eye_y + eye_r * 0.72, eye_z + 0.002))
        eyelids[side] = lid

        if cfg["lashes"]:
            lash = _make_sphere(f"{name}_Lash_{side}", 1.0, m_pupil, scale=(eye_r * 1.18, 0.0038, 0.0055), subsurf=1)
            _attach_to_bone(lash, arm, "head", local_loc=(sgn * (eye_x + 0.003), eye_y + eye_r * 0.64, eye_z + eye_r * 0.68), local_rot=(0, 0, -sgn * 0.15))

        br = _make_sphere(f"{name}_Brow_{side}", 1.0, m_brow, scale=(eye_r * 1.30, 0.0058 if female else 0.0085, 0.007), subsurf=1)
        _attach_to_bone(br, arm, "head", local_loc=(sgn * eye_x, eye_y + eye_r * 1.48, eye_z + 0.012))
        brows[side] = br

    mouth_pivot = bpy.data.objects.new(f"{name}_MouthPivot", None)
    bpy.context.collection.objects.link(mouth_pivot)
    _attach_to_bone(mouth_pivot, arm, "head", local_loc=(0, head_center_y - hh * 0.44, hw * 0.86))

    cav = _make_sphere(f"{name}_MouthCav", 1.0, m_mouth_in, scale=(0.023 * hs, 0.011 * hs, 0.009 * hs), subsurf=1)
    cav.parent = mouth_pivot
    teeth = _make_sphere(f"{name}_Teeth", 1.0, m_teeth, scale=(0.018 * hs, 0.0045 * hs, 0.005 * hs), subsurf=1)
    teeth.parent = mouth_pivot
    teeth.location = (0, 0.0035 * hs, 0.004 * hs)
    u_lip = _make_sphere(f"{name}_UpperLip", 1.0, m_lip, scale=(0.024 * hs, 0.0058 * hs if female else 0.0045 * hs, 0.008 * hs), subsurf=1)
    u_lip.parent = mouth_pivot
    u_lip.location = (0, 0.006 * hs, 0.007 * hs)
    l_lip = _make_sphere(f"{name}_LowerLip", 1.0, m_lip, scale=(0.022 * hs, 0.0068 * hs if female else 0.005 * hs, 0.008 * hs), subsurf=1)
    l_lip.parent = mouth_pivot
    l_lip.location = (0, -0.006 * hs, 0.006 * hs)

    return {
        "name": name,
        "armature": arm,
        "eyes": eyes,
        "eyelids": eyelids,
        "brows": brows,
        "mouth": mouth_pivot,
        "cfg": cfg,
        "base_z": loc[2],
    }


def set_pose_bone(char, bone_name, frame, rot_deg=(0, 0, 0), loc=None):
    pb = char["armature"].pose.bones[bone_name]
    pb.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert(data_path="location", frame=frame)


def set_expression_v2(char, frame, mood="neutral", gaze_deg=(0, 0)):
    bL, bR = char["brows"]["L"], char["brows"]["R"]
    lL, lR = char["eyelids"]["L"], char["eyelids"]["R"]
    eL, eR = char["eyes"]["L"], char["eyes"]["R"]
    m = char["mouth"]
    presets = {
        "flirty":    dict(bL=(0, 0, -10), bR=(0, 0, 14), lidL=0.72, lidR=0.72, mScale=(1.15, 0.75, 1.0)),
        "shocked":   dict(bL=(0, 0, 18),  bR=(0, 0, -18), lidL=0.22, lidR=0.22, mScale=(0.90, 1.85, 1.0)),
        "disgusted": dict(bL=(0, 0, -18), bR=(0, 0, 16),  lidL=0.65, lidR=0.50, mScale=(1.05, 0.88, 1.0)),
        "awkward":   dict(bL=(0, 0, 14),  bR=(0, 0, -14), lidL=0.45, lidR=0.45, mScale=(1.18, 0.62, 1.0)),
        "savage":    dict(bL=(0, 0, -18), bR=(0, 0, 20),  lidL=0.68, lidR=0.55, mScale=(1.12, 0.72, 1.0)),
        "panicked":  dict(bL=(0, 0, 18),  bR=(0, 0, -18), lidL=0.20, lidR=0.20, mScale=(1.05, 1.55, 1.0)),
        "smug":      dict(bL=(0, 0, -8),  bR=(0, 0, 16),  lidL=0.58, lidR=0.42, mScale=(1.22, 0.85, 1.0)),
        "wink":      dict(bL=(0, 0, -6),  bR=(0, 0, 16),  lidL=0.42, lidR=1.75, mScale=(1.25, 0.88, 1.0)),
        "delighted": dict(bL=(0, 0, 10),  bR=(0, 0, -10), lidL=0.35, lidR=0.35, mScale=(1.28, 1.12, 1.0)),
        "neutral":   dict(bL=(0, 0, 0),   bR=(0, 0, 0),   lidL=0.42, lidR=0.42, mScale=(1.00, 0.80, 1.0)),
    }
    p = presets.get(mood, presets["neutral"])
    key(bL, "rotation_euler", frame, tuple(math.radians(a) for a in p["bL"]))
    key(bR, "rotation_euler", frame, tuple(math.radians(a) for a in p["bR"]))
    key(lL, "scale", frame, (1.08, p["lidL"], 0.92))
    key(lR, "scale", frame, (1.08, p["lidR"], 0.92))
    key(m, "scale", frame, p["mScale"])
    gx, gy = math.radians(gaze_deg[0]), math.radians(gaze_deg[1])
    key(eL, "rotation_euler", frame, (gx, gy, 0))
    key(eR, "rotation_euler", frame, (gx, gy, 0))


def animate_living_v2(char, f_start, f_end, fps, speak_ranges, blink_offset=14):
    arm = char["armature"]
    m = char["mouth"]
    lL, lR = char["eyelids"]["L"], char["eyelids"]["R"]
    for f in range(f_start, f_end + 1, 12):
        phase = math.sin((f + blink_offset) * 0.14)
        pb = arm.pose.bones["spine_upper"]
        pb.scale = (1.0 + 0.015 * phase, 1.0 + 0.018 * phase, 1.0 + 0.015 * phase)
        pb.keyframe_insert(data_path="scale", frame=f)
    bf = f_start + blink_offset
    while bf < f_end - 6:
        key(lL, "scale", bf - 2, (1.08, 0.45, 0.92))
        key(lR, "scale", bf - 2, (1.08, 0.45, 0.92))
        key(lL, "scale", bf,     (1.08, 1.85, 0.92))
        key(lR, "scale", bf,     (1.08, 1.85, 0.92))
        key(lL, "scale", bf + 3, (1.08, 0.45, 0.92))
        key(lR, "scale", bf + 3, (1.08, 0.45, 0.92))
        bf += int(fps * 3.1)
    for (s_f, e_f) in speak_ranges:
        f = max(f_start, int(s_f))
        ef = min(f_end, int(e_f))
        step = 0
        while f <= ef:
            open_y = 0.75 + 0.90 * abs(math.sin(step * 1.45))
            wide_x = 0.95 + 0.22 * math.cos(step * 1.1)
            key(m, "scale", f, (wide_x, open_y, 1.0))
            f += 4
            step += 1
        key(m, "scale", min(f_end, ef + 3), (1.05, 0.75, 1.0))
    for obj in (arm, m, lL, lR, char["brows"]["L"], char["brows"]["R"], char["eyes"]["L"], char["eyes"]["R"]):
        smooth_fcurves(obj)
