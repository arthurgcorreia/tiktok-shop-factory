"""char_stylized_human_v2 — Personagem humano adulto estilizado Pixar/Illumination com Armature completa.

Construído 100% em código paramétrico editável na biblioteca library/3d/:
- Armature hierárquica real (root, pelvis, spine_lower, spine_upper, neck, head,
  clavicle_L/R, upper_arm_L/R, forearm_L/R, hand_L/R, thigh_L/R, shin_L/R, foot_L/R)
- Rosto estilizado esculpido via bmesh + Subdivision Surface (queixo afinado, maçãs do rosto,
  nariz, lábios expressivos, orelhas) com shader de pele Subsurface Scattering
- Olhos grandes expressivos (sclera, íris colorida, pupila, duplo catchlight, pálpebras que
  piscam e semicerram, cílios/delineado parametrizáveis, sobrancelhas articuladas)
- Silhuetas, cabelos e roupas claramente distintos entre variantes (sem bonecos idênticos)
- Trava rígida de grounding no osso root (impossível flutuar acima da cama/chão)
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

from clay_studio3d import add_image_plane, key, mat_pbr, smooth_fcurves


VARIANTS = {
    "bia_estilosa_pijama": dict(
        gender="female",
        skin=(0.91, 0.71, 0.58),
        blush=(0.95, 0.45, 0.46),
        lip_color=(0.76, 0.25, 0.30),
        hair_color=(0.24, 0.11, 0.06),
        hair_style="wavy_layered_bangs",
        iris_color=(0.18, 0.44, 0.28),
        shirt_color=(0.82, 0.34, 0.42),
        trim_color=(0.96, 0.88, 0.84),
        pants_color=(0.72, 0.26, 0.36),
        shoulder_w=0.145,
        chest_w=0.125,
        waist_w=0.095,
        hip_w=0.135,
        head_w=0.105,
        head_h=0.132,
        jaw_taper=0.72,
        lashes=True,
        earrings=True,
        beard=False,
        height_scale=0.95,
    ),
    "leo_charme_pijama": dict(
        gender="male",
        skin=(0.84, 0.63, 0.49),
        blush=(0.88, 0.48, 0.42),
        lip_color=(0.62, 0.34, 0.30),
        hair_color=(0.08, 0.06, 0.05),
        hair_style="textured_quiff_fade",
        iris_color=(0.34, 0.20, 0.09),
        shirt_color=(0.14, 0.20, 0.28),
        trim_color=(0.82, 0.84, 0.88),
        pants_color=(0.11, 0.15, 0.22),
        shoulder_w=0.188,
        chest_w=0.162,
        waist_w=0.132,
        hip_w=0.142,
        head_w=0.116,
        head_h=0.138,
        jaw_taper=0.88,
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
        hair_style="textured_quiff_fade",
        iris_color=(0.16, 0.10, 0.06),
        shirt_color=(0.20, 0.42, 0.34),
        trim_color=(0.90, 0.88, 0.80),
        pants_color=(0.16, 0.18, 0.22),
        shoulder_w=0.180,
        chest_w=0.155,
        waist_w=0.128,
        hip_w=0.138,
        head_w=0.114,
        head_h=0.136,
        jaw_taper=0.86,
        lashes=False,
        earrings=False,
        beard=True,
        height_scale=1.00,
    ),
}


def _mat_skin(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.26
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    return mat


def _mat_fabric(name, color, satin=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36 if satin else 0.78
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.65 if satin else 0.35
    if "Coat Weight" in bsdf.inputs and satin:
        bsdf.inputs["Coat Weight"].default_value = 0.25
    return mat


def _mat_hair(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.62
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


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
    # In Blender BONE parenting, child origin is at bone TAIL; offset by -bone.length along Y to place at bone HEAD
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
    """Cria cabeça estilizada Pixar com queixo afinado, maçãs do rosto suaves e crânio bem proporcionado."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Head proportions: X=width, Y=depth (-Y is front face), Z=height
        nx = x * w
        ny = y * (w * 1.04)
        nz = z * h
        # Taper lower jaw / chin nicely
        if z < 0.0:
            t = abs(z)
            taper = 1.0 - (1.0 - jaw_taper) * (t ** 1.15)
            nx *= taper
            ny *= (0.96 - 0.10 * t)
            # Subtle cute chin forward
            if y < -0.25 and z < -0.55:
                ny -= 0.010 * (1.0 - abs(x))
        # Soft cheeks fullness around z = -0.15, front-sides
        if -0.45 < z < 0.15 and y < 0.1:
            cheek = math.exp(-((z + 0.12) ** 2) / 0.08) * math.exp(-((abs(x) - 0.55) ** 2) / 0.12)
            nx += (0.011 if x > 0 else -0.011) * cheek
            ny -= 0.009 * cheek
        # Slight eye socket recess so eyes sit naturally
        if -0.05 < z < 0.30 and y < -0.55 and 0.18 < abs(x) < 0.65:
            sock = math.exp(-((z - 0.10) ** 2) / 0.025) * math.exp(-((abs(x) - 0.38) ** 2) / 0.04)
            ny += 0.012 * sock
        v.co = Vector((nx, ny, nz))
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat)
    return _smooth(obj, subsurf=2)


def _make_capsule_limb(name, r_top, r_bot, length, mat):
    """Cria cápsula anatômica contínua ao longo de +Y com juntas esféricas sobrepostas (zero vãos!)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=16, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        if z < -0.5:
            theta = (z + 0.5) * 2.0
            rad = r_top * math.sqrt(max(0.0, 1.0 - theta * theta))
            yy = theta * r_top * 0.85
        elif z > 0.5:
            theta = (z - 0.5) * 2.0
            rad = r_bot * math.sqrt(max(0.0, 1.0 - theta * theta))
            yy = length + theta * r_bot * 0.85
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
    """Cria tronco estilizado orgânico (ombros/peito -> cintura -> quadril) ao longo de +Y."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=18, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        t = (z + 1.0) * 0.5  # 0 = pelvis/hip, 0.45 = waist, 0.85 = chest/shoulders
        if t < 0.45:
            u = t / 0.45
            wx = hip_w * (1.0 - u) + waist_w * u
            wz = (hip_w * 0.74) * (1.0 - u) + (waist_w * 0.76) * u
        else:
            u = (t - 0.45) / 0.55
            wx = waist_w * (1.0 - u) + chest_w * u
            wz = (waist_w * 0.76) * (1.0 - u) + (chest_w * 0.70) * u
        # Cap ends smoothly
        if abs(z) > 0.85:
            cap = math.sqrt(max(0.03, 1.0 - z * z)) / math.sqrt(1.0 - 0.85 * 0.85)
            wx *= cap
            wz *= cap
        # Subtle chest contour on front (-Z in bone local space when bone points +Z -> wait: bone +Y is UP, bone +Z is BACK, bone -Z is FRONT!)
        # Actually we will orient torso bones so bone +Y is UP, bone -Z is FRONT (world -Y)!
        front_bump = 0.0
        if female and 0.55 < t < 0.82 and y < -0.1:
            front_bump = -0.022 * math.sin(((t - 0.55) / 0.27) * math.pi) * max(0.0, -y)
        v.co = Vector((x * wx, t * length, y * wz + front_bump))
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat)
    return _smooth(obj, subsurf=1)


def _add_hair_wavy_female(head_bone, arm, hw, hh, mat_hair, prefix):
    """Cabelo feminino volumoso em camadas onduladas com franja lateral e mechas emoldurando o rosto."""
    parts = []
    # Main crown volume
    crown = _make_sphere(f"{prefix}_HairCrown", 1.0, mat_hair, scale=(hw * 1.16, hh * 1.08, hw * 1.18), subsurf=2)
    _attach_to_bone(crown, arm, head_bone, local_loc=(0.0, hh * 0.22, hw * 0.14))
    parts.append(crown)

    # Flowing side-back layered locks framing cheeks and shoulders
    strand_specs = [
        # (x, y_up, z_back, rx, ry, rz, sx, sy, sz)
        (-hw * 0.96, -hh * 0.10, -hw * 0.06, 0.0, 0.0, 0.22, 0.044, 0.155, 0.052),
        ( hw * 0.96, -hh * 0.10, -hw * 0.06, 0.0, 0.0, -0.22, 0.044, 0.155, 0.052),
        (-hw * 0.86, -hh * 0.55,  hw * 0.28, 0.18, 0.0, 0.15, 0.058, 0.185, 0.065),
        ( hw * 0.86, -hh * 0.55,  hw * 0.28, 0.18, 0.0, -0.15, 0.058, 0.185, 0.065),
        (-hw * 0.42, -hh * 0.62,  hw * 0.82, 0.24, 0.0, 0.08, 0.072, 0.210, 0.075),
        ( hw * 0.42, -hh * 0.62,  hw * 0.82, 0.24, 0.0, -0.08, 0.072, 0.210, 0.075),
        ( 0.0,       -hh * 0.65,  hw * 0.92, 0.22, 0.0, 0.0,  0.085, 0.220, 0.078),
        # Side-swept stylish bangs across forehead
        (-hw * 0.34,  hh * 0.64, -hw * 0.78, 0.28, 0.15, -0.45, 0.082, 0.048, 0.042),
        ( hw * 0.46,  hh * 0.58, -hw * 0.74, 0.25, -0.15, 0.52, 0.068, 0.044, 0.040),
    ]
    for i, (x, y, z, rx, ry, rz, sx, sy, sz) in enumerate(strand_specs):
        st = _make_sphere(f"{prefix}_HairLock_{i}", 1.0, mat_hair, scale=(sx, sy, sz), subsurf=1)
        _attach_to_bone(st, arm, head_bone, local_loc=(x, y, z), local_rot=(rx, ry, rz))
        parts.append(st)
    return parts


def _add_hair_quiff_male(head_bone, arm, hw, hh, mat_hair, prefix):
    """Cabelo masculino moderno (fade lateral limpo + topete texturizado estiloso)."""
    parts = []
    cap = _make_sphere(f"{prefix}_HairCap", 1.0, mat_hair, scale=(hw * 1.07, hh * 0.82, hw * 1.08), subsurf=1)
    _attach_to_bone(cap, arm, head_bone, local_loc=(0.0, hh * 0.38, hw * 0.12))
    parts.append(cap)

    tufts = [
        (-hw * 0.36, hh * 0.86, -hw * 0.34, 0.15, 0.0,  0.25, 0.055, 0.048, 0.062),
        ( 0.0,       hh * 0.94, -hw * 0.42, 0.22, 0.0,  0.08, 0.068, 0.056, 0.070),
        ( hw * 0.36, hh * 0.84, -hw * 0.26, 0.12, 0.0, -0.22, 0.052, 0.045, 0.058),
        (-hw * 0.18, hh * 0.88,  hw * 0.16, -0.1, 0.0,  0.10, 0.062, 0.050, 0.064),
        ( hw * 0.22, hh * 0.84,  hw * 0.22, -0.1, 0.0, -0.12, 0.058, 0.048, 0.060),
    ]
    for i, (x, y, z, rx, ry, rz, sx, sy, sz) in enumerate(tufts):
        t = _make_sphere(f"{prefix}_HairTuft_{i}", 1.0, mat_hair, scale=(sx, sy, sz), subsurf=1)
        _attach_to_bone(t, arm, head_bone, local_loc=(x, y, z), local_rot=(rx, ry, rz))
        parts.append(t)
    return parts


def build_stylized_human_v2(
    name="HumanV2",
    variant="leo_charme_pijama",
    loc=(0.0, 0.0, 0.56),
    rot=(0.0, 0.0, 0.0),
    chest_decal_path=None,
    seated=True,
):
    """Cria personagem estilizado v2 com Armature completa, rosto Pixar e grounding travado em loc[2]."""
    cfg = VARIANTS.get(variant, VARIANTS["leo_charme_pijama"])
    hs = cfg["height_scale"]
    female = cfg["gender"] == "female"

    # --- 1. Create Armature ---
    arm_data = bpy.data.armatures.new(f"{name}_ArmData")
    arm = bpy.data.objects.new(f"CHAR_{name}", arm_data)
    bpy.context.collection.objects.link(arm)
    arm.location = loc
    arm.rotation_euler = rot
    arm.show_in_front = False

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None, roll=0.0):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = roll
        if parent:
            b.parent = eb[parent]
        return b

    # Grounded seated origin: z=0 is mattress top (loc[2])
    pelvis_z = 0.08 * hs
    spine1_z = 0.24 * hs
    spine2_z = 0.44 * hs
    neck_z = 0.51 * hs
    head_z = 0.72 * hs
    sh_x = cfg["chest_w"] * hs * 0.86
    sh_z = 0.40 * hs

    # Orient torso bones with roll=0 -> local +Y along bone (UP), local +Z facing world +Y (BACK), local -Z facing world -Y (FRONT)
    add_bone("root", (0, 0, 0), (0, 0, 0.06))
    add_bone("pelvis", (0, 0, pelvis_z), (0, 0, pelvis_z + 0.08), "root")
    add_bone("spine_lower", (0, 0, pelvis_z + 0.04), (0, 0, spine1_z), "pelvis")
    add_bone("spine_upper", (0, 0, spine1_z), (0, 0, spine2_z), "spine_lower")
    add_bone("neck", (0, 0, spine2_z), (0, 0, neck_z), "spine_upper")
    add_bone("head", (0, 0, neck_z), (0, 0, head_z), "neck")

    for side, sgn in (("L", -1.0), ("R", 1.0)):
        # Arms
        add_bone(f"clavicle_{side}", (sgn * 0.03, 0, sh_z), (sgn * sh_x, 0, sh_z), "spine_upper")
        add_bone(f"upper_arm_{side}", (sgn * sh_x, 0, sh_z), (sgn * (sh_x + 0.03), -0.04, sh_z - 0.18 * hs), f"clavicle_{side}")
        add_bone(f"forearm_{side}", (sgn * (sh_x + 0.03), -0.04, sh_z - 0.18 * hs), (sgn * (sh_x - 0.03), -0.20, sh_z - 0.21 * hs), f"upper_arm_{side}")
        add_bone(f"hand_{side}", (sgn * (sh_x - 0.03), -0.20, sh_z - 0.21 * hs), (sgn * (sh_x - 0.05), -0.27, sh_z - 0.20 * hs), f"forearm_{side}")
        # Seated legs resting naturally on mattress (z >= 0.04 -> touching mattress!)
        hip_x = sgn * cfg["hip_w"] * 0.56
        if seated:
            knee = (hip_x * 1.45, -0.27 * hs, 0.065)
            ankle = (hip_x * 0.72, -0.44 * hs, 0.045)
            foot = (hip_x * 0.85, -0.52 * hs, 0.045)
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

    # --- 2. Materials ---
    m_skin = _mat_skin(f"{name}_Skin", cfg["skin"])
    m_blush = _mat_skin(f"{name}_Blush", cfg["blush"])
    m_lip = _mat_gloss(f"{name}_Lip", cfg["lip_color"], rough=0.28)
    m_hair = _mat_hair(f"{name}_Hair", cfg["hair_color"])
    m_shirt = _mat_fabric(f"{name}_Shirt", cfg["shirt_color"], satin=female)
    m_trim = _mat_fabric(f"{name}_Trim", cfg["trim_color"], satin=True)
    m_pants = _mat_fabric(f"{name}_Pants", cfg["pants_color"], satin=female)
    m_sclera = _mat_gloss(f"{name}_Sclera", (0.98, 0.98, 0.99), rough=0.05)
    m_iris = _mat_gloss(f"{name}_Iris", cfg["iris_color"], rough=0.08)
    m_pupil = _mat_gloss(f"{name}_Pupil", (0.02, 0.02, 0.03), rough=0.03)
    m_catch = _mat_gloss(f"{name}_Catch", (1.0, 1.0, 1.0), rough=0.01, emit=2.8)
    m_brow = _mat_hair(f"{name}_Brow", tuple(max(0.03, c * 0.78) for c in cfg["hair_color"]))
    m_gold = mat_pbr(f"{name}_Gold", (0.95, 0.76, 0.30), rough=0.18, metal=0.92)
    m_mouth_in = _mat_gloss(f"{name}_MouthIn", (0.28, 0.06, 0.08), rough=0.4)
    m_teeth = _mat_gloss(f"{name}_Teeth", (0.96, 0.95, 0.92), rough=0.18)

    # --- 3. Sculpted Body Meshes attached cleanly to Pose Bones ---
    torso_len = (spine2_z - pelvis_z) * 1.04
    torso_mesh = _make_sculpted_torso(
        f"{name}_Torso",
        cfg["chest_w"] * hs,
        cfg["waist_w"] * hs,
        cfg["hip_w"] * hs,
        torso_len,
        m_shirt,
        female=female,
    )
    _attach_to_bone(torso_mesh, arm, "spine_lower", local_loc=(0, -0.02, 0))

    # Cute pajama collar / V-neck trim
    collar = _make_sphere(f"{name}_Collar", 1.0, m_trim, scale=(cfg["chest_w"] * 0.56, 0.026, cfg["chest_w"] * 0.48), subsurf=1)
    _attach_to_bone(collar, arm, "spine_upper", local_loc=(0, (spine2_z - spine1_z) * 0.92, -0.01))

    # Optional chest meme decal ("67")
    if chest_decal_path and os.path.isfile(chest_decal_path):
        dec = add_image_plane(
            f"{name}_ChestDecal",
            chest_decal_path,
            width=0.075,
            loc=(0, 0, 0),
            rot=(0, 0, 0),
            emit=0.18,
            rough=0.65,
        )
        _attach_to_bone(
            dec, arm, "spine_upper",
            local_loc=(0.048, (spine2_z - spine1_z) * 0.55, -(cfg["chest_w"] * 0.72 + 0.008)),
            local_rot=(math.radians(90), 0, math.radians(180)),
        )

    # Neck
    neck_mesh = _make_capsule_limb(f"{name}_Neck", 0.042 * hs, 0.038 * hs, (neck_z - spine2_z) * 1.35, m_skin)
    _attach_to_bone(neck_mesh, arm, "neck", local_loc=(0, -0.015, 0))

    # Pelvis / hips shorts/pants base
    hip_mesh = _make_sphere(f"{name}_Pelvis", 1.0, m_pants, scale=(cfg["hip_w"] * hs * 1.04, 0.085 * hs, cfg["hip_w"] * hs * 0.86), subsurf=1)
    _attach_to_bone(hip_mesh, arm, "pelvis", local_loc=(0, 0.02, 0))

    # Arms & Hands & Legs
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        ua_len = arm.data.bones[f"upper_arm_{side}"].length
        fa_len = arm.data.bones[f"forearm_{side}"].length
        delt = _make_sphere(f"{name}_ShoulderCap_{side}", 0.049 * hs if not female else 0.040 * hs, m_shirt, scale=(1.05, 1.05, 1.0), subsurf=1)
        _attach_to_bone(delt, arm, f"upper_arm_{side}", local_loc=(0, 0.0, 0))
        ua = _make_capsule_limb(f"{name}_UpperArm_{side}", 0.046 * hs if not female else 0.037 * hs, 0.036 * hs if not female else 0.030 * hs, ua_len, m_shirt)
        _attach_to_bone(ua, arm, f"upper_arm_{side}", local_loc=(0, 0.0, 0))
        # Forearm (skin for stylish pajama)
        fa = _make_capsule_limb(f"{name}_Forearm_{side}", 0.033 * hs if not female else 0.027 * hs, 0.025 * hs if not female else 0.021 * hs, fa_len * 1.04, m_skin)
        _attach_to_bone(fa, arm, f"forearm_{side}", local_loc=(0, -0.008, 0))
        # Sculpted hand (palm + thumb + fingers cluster)
        palm = _make_sphere(f"{name}_HandPalm_{side}", 1.0, m_skin, scale=(0.030 * hs, 0.044 * hs, 0.018 * hs), subsurf=1)
        _attach_to_bone(palm, arm, f"hand_{side}", local_loc=(0, 0.032 * hs, 0))
        thumb = _make_sphere(f"{name}_Thumb_{side}", 1.0, m_skin, scale=(0.012 * hs, 0.026 * hs, 0.011 * hs), subsurf=1)
        _attach_to_bone(thumb, arm, f"hand_{side}", local_loc=(-sgn * 0.026 * hs, 0.028 * hs, -0.006), local_rot=(0, 0, sgn * 0.55))

        # Legs
        th_len = arm.data.bones[f"thigh_{side}"].length
        sh_len = arm.data.bones[f"shin_{side}"].length
        th = _make_capsule_limb(f"{name}_Thigh_{side}", 0.064 * hs, 0.048 * hs, th_len * 1.06, m_pants)
        _attach_to_bone(th, arm, f"thigh_{side}", local_loc=(0, -0.015, 0))
        sh_mat = m_skin if female else m_pants
        sh = _make_capsule_limb(f"{name}_Shin_{side}", 0.046 * hs, 0.032 * hs, sh_len * 1.05, sh_mat)
        _attach_to_bone(sh, arm, f"shin_{side}", local_loc=(0, -0.010, 0))
        ft = _make_sphere(f"{name}_Foot_{side}", 1.0, m_skin, scale=(0.032 * hs, 0.055 * hs, 0.024 * hs), subsurf=1)
        _attach_to_bone(ft, arm, f"foot_{side}", local_loc=(0, 0.035 * hs, 0))

    # --- 4. Sculpted Head & Expressive Pixar Face ---
    hw = cfg["head_w"] * hs
    hh = cfg["head_h"] * hs
    head_center_y = hh * 0.72  # along head bone (+Y is UP)

    head_mesh = _make_sculpted_head(f"{name}_Head", hw, hh, cfg["jaw_taper"], m_skin)
    # In head bone local coords: +Y is UP, -Z is FRONT (world -Y), +X is RIGHT
    # _make_sculpted_head has +Z=UP, -Y=FRONT -> rotate X by +90 deg maps local Z->-Y? Let's map cleanly:
    # Rot X(+90 deg): (x, y, z) -> (x, -z, y) -> NO! Rot X(-90 deg): (x, y, z) -> (x, z, -y) so +Z->+Y(UP) and -Y->+Z(BACK)?
    # Let's check: Rot X(+90): (x, y, z) -> (x, -z, y). Rot X(-90): (x, y, z) -> (x, z, -y). Wait: in head bone, bone points UP (+Z world), so bone local +Y = world +Z, bone local +Z = world +Y (BACK), bone local -Z = world -Y (FRONT).
    # In _make_sculpted_head, UP is +Z, FRONT is -Y. We want +Z -> +Y (bone UP) and -Y -> -Z (bone FRONT, so +Y -> +Z).
    # Matrix for (x, y, z) -> (x, z, y) is reflection; instead rotate X by -90 deg gives (x, z, -y), and if we also flip Y in _make_sculpted_head or rotate Z 180?
    # Better: Rot X(+90) + Rot Y(180)? Let's verify: Rot X(-90) maps (0,0,1)->(0,1,0) [UP->+Y] and (0,-1,0)->(0,0,1) [FRONT->+Z]. Wait: in Blender default edit bone from (0,0,0) to (0,0,1) with roll=0, bone +Y = world +Z, bone +X = world +X, bone +Z = world -Y (FRONT)!
    # Let's double check right-hand rule: X=(1,0,0), Y=(0,0,1) -> Z = X cross Y = (0, -1, 0) = WORLD -Y (FRONT)!!
    # YES!! X cross Y = (1,0,0) x (0,0,1) = (0, -1, 0) = FRONT!
    # So in bone local space: +X = Right, +Y = UP, +Z = FRONT (toward camera at -Y)!
    # And Rot X(-90 deg) maps _make_sculpted_head's +Z(UP) -> +Y(bone UP) and -Y(FRONT) -> +Z(bone FRONT)!!
    _attach_to_bone(head_mesh, arm, "head", local_loc=(0, head_center_y, 0), local_rot=(math.radians(-90), 0, 0))

    # Ears + optional gold hoop earrings
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        ear = _make_sphere(f"{name}_Ear_{side}", 1.0, m_skin, scale=(0.016 * hs, 0.028 * hs, 0.018 * hs), subsurf=1)
        _attach_to_bone(ear, arm, "head", local_loc=(sgn * hw * 0.98, head_center_y - 0.008, -0.005))
        if cfg["earrings"]:
            bpy.ops.mesh.primitive_torus_add(major_radius=0.014 * hs, minor_radius=0.0028 * hs, location=(0, 0, 0))
            hoop = bpy.context.active_object
            hoop.name = f"{name}_Earring_{side}"
            hoop.data.materials.append(m_gold)
            _attach_to_bone(hoop, arm, "head", local_loc=(sgn * hw * 1.01, head_center_y - 0.036, 0.002), local_rot=(0, math.radians(90), 0))

    # Cute sculpted nose (in bone local: +Z is FRONT, +Y is UP)
    nose = _make_sphere(f"{name}_Nose", 1.0, m_skin, scale=(0.014 * hs if female else 0.018 * hs, 0.016 * hs, 0.022 * hs), subsurf=1)
    _attach_to_bone(nose, arm, "head", local_loc=(0, head_center_y - 0.012, hw * 0.98))

    # Soft cheek blush
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        bl = _make_sphere(f"{name}_Blush_{side}", 1.0, m_blush, scale=(0.024 * hs, 0.014 * hs, 0.006 * hs), subsurf=1)
        _attach_to_bone(bl, arm, "head", local_loc=(sgn * hw * 0.56, head_center_y - 0.028, hw * 0.78), local_rot=(0, sgn * 0.35, 0))

    # Subtle stubble/short beard for Léo
    if cfg["beard"]:
        stubble = _make_sphere(f"{name}_Beard", 1.0, m_brow, scale=(hw * 0.76, hh * 0.44, hw * 0.74), subsurf=1)
        _attach_to_bone(stubble, arm, "head", local_loc=(0, head_center_y - hh * 0.50, hw * 0.24))

    # Expressive Eyes (sclera, iris, pupil, dual catchlights, upper eyelids, lashes, brows)
    eyes = {}
    eyelids = {}
    brows = {}
    eye_r = 0.027 * hs if female else 0.024 * hs
    eye_x = hw * 0.40
    eye_y = head_center_y + hh * 0.09
    eye_z = hw * 0.86

    for side, sgn in (("L", -1.0), ("R", 1.0)):
        eye_pivot = bpy.data.objects.new(f"{name}_EyePivot_{side}", None)
        bpy.context.collection.objects.link(eye_pivot)
        _attach_to_bone(eye_pivot, arm, "head", local_loc=(sgn * eye_x, eye_y, eye_z))
        eyes[side] = eye_pivot

        scl = _make_sphere(f"{name}_Sclera_{side}", eye_r, m_sclera, scale=(1.05, 1.0, 0.85), subsurf=1)
        scl.parent = eye_pivot
        iri = _make_sphere(f"{name}_Iris_{side}", eye_r * 0.62, m_iris, scale=(1.0, 1.0, 0.45), subsurf=1)
        iri.parent = eye_pivot
        iri.location = (0, 0, eye_r * 0.64)
        pup = _make_sphere(f"{name}_Pupil_{side}", eye_r * 0.34, m_pupil, scale=(1.0, 1.0, 0.38), subsurf=1)
        pup.parent = eye_pivot
        pup.location = (0, 0, eye_r * 0.79)
        c1 = _make_sphere(f"{name}_Catch1_{side}", eye_r * 0.16, m_catch, subsurf=0)
        c1.parent = eye_pivot
        c1.location = (eye_r * 0.24, eye_r * 0.24, eye_r * 0.90)
        c2 = _make_sphere(f"{name}_Catch2_{side}", eye_r * 0.08, m_catch, subsurf=0)
        c2.parent = eye_pivot
        c2.location = (-eye_r * 0.18, -eye_r * 0.16, eye_r * 0.88)

        # Eyelid (scales/rotates down for blink or flirty half-lid!)
        lid = _make_sphere(f"{name}_Eyelid_{side}", eye_r * 1.12, m_skin, scale=(1.08, 0.45, 0.92), subsurf=1)
        _attach_to_bone(lid, arm, "head", local_loc=(sgn * eye_x, eye_y + eye_r * 0.76, eye_z + 0.002))
        eyelids[side] = lid

        # Curved Eyelashes / subtle winged eyeliner for female
        if cfg["lashes"]:
            lash = _make_sphere(f"{name}_Lash_{side}", 1.0, m_pupil, scale=(eye_r * 1.25, 0.0045, 0.006), subsurf=1)
            _attach_to_bone(lash, arm, "head", local_loc=(sgn * (eye_x + 0.004), eye_y + eye_r * 0.68, eye_z + eye_r * 0.65), local_rot=(0, 0, -sgn * 0.18))

        # Expressive Eyebrows
        br = _make_sphere(f"{name}_Brow_{side}", 1.0, m_brow, scale=(eye_r * 1.32, 0.0065 if female else 0.0095, 0.0075), subsurf=1)
        _attach_to_bone(br, arm, "head", local_loc=(sgn * eye_x, eye_y + eye_r * 1.48, eye_z + 0.008))
        brows[side] = br

    # Expressive Mouth (upper lip, lower lip, inner cavity, teeth)
    mouth_pivot = bpy.data.objects.new(f"{name}_MouthPivot", None)
    bpy.context.collection.objects.link(mouth_pivot)
    _attach_to_bone(mouth_pivot, arm, "head", local_loc=(0, head_center_y - hh * 0.44, hw * 0.88))

    cav = _make_sphere(f"{name}_MouthCav", 1.0, m_mouth_in, scale=(0.025 * hs, 0.012 * hs, 0.010 * hs), subsurf=1)
    cav.parent = mouth_pivot
    teeth = _make_sphere(f"{name}_Teeth", 1.0, m_teeth, scale=(0.020 * hs, 0.005 * hs, 0.006 * hs), subsurf=1)
    teeth.parent = mouth_pivot
    teeth.location = (0, 0.004 * hs, 0.005 * hs)
    u_lip = _make_sphere(f"{name}_UpperLip", 1.0, m_lip, scale=(0.026 * hs, 0.0065 * hs if female else 0.005 * hs, 0.009 * hs), subsurf=1)
    u_lip.parent = mouth_pivot
    u_lip.location = (0, 0.007 * hs, 0.008 * hs)
    l_lip = _make_sphere(f"{name}_LowerLip", 1.0, m_lip, scale=(0.024 * hs, 0.0075 * hs if female else 0.0055 * hs, 0.009 * hs), subsurf=1)
    l_lip.parent = mouth_pivot
    l_lip.location = (0, -0.007 * hs, 0.007 * hs)

    # Hair (note: in bone local space, +Z is FRONT, -Z is BACK, +Y is UP! Let's flip z_back -> -z_back in hair helpers!)
    if cfg["hair_style"] == "wavy_layered_bangs":
        # Re-orient hair helpers: +Z is front, -Z is back!
        crown = _make_sphere(f"{name}_HairCrown", 1.0, m_hair, scale=(hw * 1.18, hh * 1.06, hw * 1.16), subsurf=2)
        _attach_to_bone(crown, arm, "head", local_loc=(0.0, head_center_y + hh * 0.16, -hw * 0.16))
        locks = [
            (-hw * 0.96, head_center_y - hh * 0.12,  hw * 0.04, 0.0, 0.0,  0.18, 0.044, 0.155, 0.052),
            ( hw * 0.96, head_center_y - hh * 0.12,  hw * 0.04, 0.0, 0.0, -0.18, 0.044, 0.155, 0.052),
            (-hw * 0.88, head_center_y - hh * 0.56, -hw * 0.28, -0.18, 0.0,  0.14, 0.060, 0.190, 0.065),
            ( hw * 0.88, head_center_y - hh * 0.56, -hw * 0.28, -0.18, 0.0, -0.14, 0.060, 0.190, 0.065),
            (-hw * 0.44, head_center_y - hh * 0.64, -hw * 0.80, -0.22, 0.0,  0.08, 0.072, 0.215, 0.074),
            ( hw * 0.44, head_center_y - hh * 0.64, -hw * 0.80, -0.22, 0.0, -0.08, 0.072, 0.215, 0.074),
            ( 0.0,       head_center_y - hh * 0.68, -hw * 0.90, -0.20, 0.0,  0.0,  0.086, 0.225, 0.078),
            # Smooth sleek side-parted curtain bangs hugging the forehead naturally
            (-hw * 0.38, head_center_y + hh * 0.66,  hw * 0.56, -0.35, -0.12, -0.35, 0.068, 0.036, 0.034),
            ( hw * 0.48, head_center_y + hh * 0.60,  hw * 0.54, -0.30,  0.12,  0.38, 0.056, 0.034, 0.032),
        ]
        for i, (x, y, z, rx, ry, rz, sx, sy, sz) in enumerate(locks):
            st = _make_sphere(f"{name}_HairLock_{i}", 1.0, m_hair, scale=(sx, sy, sz), subsurf=1)
            _attach_to_bone(st, arm, "head", local_loc=(x, y, z), local_rot=(rx, ry, rz))
    else:
        cap = _make_sphere(f"{name}_HairCap", 1.0, m_hair, scale=(hw * 1.07, hh * 0.80, hw * 1.08), subsurf=1)
        _attach_to_bone(cap, arm, "head", local_loc=(0.0, head_center_y + hh * 0.36, -hw * 0.14))
        tufts = [
            (-hw * 0.36, head_center_y + hh * 0.86,  hw * 0.36, -0.15, 0.0,  0.25, 0.056, 0.048, 0.064),
            ( 0.0,       head_center_y + hh * 0.94,  hw * 0.44, -0.22, 0.0,  0.08, 0.070, 0.058, 0.072),
            ( hw * 0.36, head_center_y + hh * 0.84,  hw * 0.28, -0.12, 0.0, -0.22, 0.054, 0.046, 0.060),
            (-hw * 0.18, head_center_y + hh * 0.88, -hw * 0.18,  0.10, 0.0,  0.10, 0.064, 0.052, 0.066),
            ( hw * 0.22, head_center_y + hh * 0.84, -hw * 0.24,  0.10, 0.0, -0.12, 0.060, 0.048, 0.062),
        ]
        for i, (x, y, z, rx, ry, rz, sx, sy, sz) in enumerate(tufts):
            t = _make_sphere(f"{name}_HairTuft_{i}", 1.0, m_hair, scale=(sx, sy, sz), subsurf=1)
            _attach_to_bone(t, arm, "head", local_loc=(x, y, z), local_rot=(rx, ry, rz))

    # Fix collar/chest decal Z sign (+Z is FRONT in bone local space!)
    for obj in bpy.data.objects:
        if obj.name == f"{name}_ChestDecal":
            obj.location.z = +(cfg["chest_w"] * 0.72 + 0.012)
            obj.rotation_euler = (math.radians(90), 0, 0)
            obj.scale = (-1.0, 1.0, 1.0)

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
    """Expressões faciais ricas: sobrancelhas, pálpebras (inclusive olhar malicioso/piscadinha), olhar e boca."""
    bL, bR = char["brows"]["L"], char["brows"]["R"]
    lL, lR = char["eyelids"]["L"], char["eyelids"]["R"]
    eL, eR = char["eyes"]["L"], char["eyes"]["R"]
    m = char["mouth"]

    # Base brow Y is preserved via rotation + scale; use rotation & scale for crisp expressions
    presets = {
        "flirty":    dict(bL=(0, 0, -10), bR=(0, 0, 14), lidL=0.72, lidR=0.72, mScale=(1.15, 0.75, 1.0)),
        "shocked":   dict(bL=(0, 0, 18),  bR=(0, 0, -18), lidL=0.22, lidR=0.22, mScale=(0.90, 1.95, 1.0)),
        "disgusted": dict(bL=(0, 0, -20), bR=(0, 0, 16),  lidL=0.65, lidR=0.50, mScale=(1.05, 0.90, 1.0)),
        "awkward":   dict(bL=(0, 0, 14),  bR=(0, 0, -14), lidL=0.45, lidR=0.45, mScale=(1.20, 0.60, 1.0)),
        "savage":    dict(bL=(0, 0, -18), bR=(0, 0, 22),  lidL=0.68, lidR=0.55, mScale=(1.12, 0.72, 1.0)),
        "panicked":  dict(bL=(0, 0, 20),  bR=(0, 0, -20), lidL=0.20, lidR=0.20, mScale=(1.05, 1.65, 1.0)),
        "smug":      dict(bL=(0, 0, -8),  bR=(0, 0, 18),  lidL=0.58, lidR=0.42, mScale=(1.25, 0.85, 1.0)),
        "wink":      dict(bL=(0, 0, -6),  bR=(0, 0, 16),  lidL=0.42, lidR=1.75, mScale=(1.28, 0.90, 1.0)),
        "delighted": dict(bL=(0, 0, 10),  bR=(0, 0, -10), lidL=0.35, lidR=0.35, mScale=(1.30, 1.15, 1.0)),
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
    """Respiração contínua no tronco, piscadas naturais e lip-sync expressivo sincronizado com a fala."""
    arm = char["armature"]
    m = char["mouth"]
    lL, lR = char["eyelids"]["L"], char["eyelids"]["R"]

    # Breathing on spine_upper (root Z stays 100% locked -> zero floating!)
    for f in range(f_start, f_end + 1, 12):
        phase = math.sin((f + blink_offset) * 0.14)
        pb = arm.pose.bones["spine_upper"]
        pb.scale = (1.0 + 0.015 * phase, 1.0 + 0.018 * phase, 1.0 + 0.015 * phase)
        pb.keyframe_insert(data_path="scale", frame=f)

    # Natural blinks every ~3.2s
    bf = f_start + blink_offset
    while bf < f_end - 6:
        key(lL, "scale", bf - 2, (1.08, 0.45, 0.92))
        key(lR, "scale", bf - 2, (1.08, 0.45, 0.92))
        key(lL, "scale", bf,     (1.08, 1.85, 0.92))
        key(lR, "scale", bf,     (1.08, 1.85, 0.92))
        key(lL, "scale", bf + 3, (1.08, 0.45, 0.92))
        key(lR, "scale", bf + 3, (1.08, 0.45, 0.92))
        bf += int(fps * 3.1)

    # Expressive mouth visemes during speak_ranges
    for (s_f, e_f) in speak_ranges:
        f = max(f_start, int(s_f))
        ef = min(f_end, int(e_f))
        step = 0
        while f <= ef:
            open_y = 0.75 + 0.95 * abs(math.sin(step * 1.45))
            wide_x = 0.95 + 0.25 * math.cos(step * 1.1)
            key(m, "scale", f, (wide_x, open_y, 1.0))
            f += 4
            step += 1
        key(m, "scale", min(f_end, ef + 3), (1.05, 0.75, 1.0))

    for obj in (arm, m, lL, lR, char["brows"]["L"], char["brows"]["R"], char["eyes"]["L"], char["eyes"]["R"]):
        smooth_fcurves(obj)
