"""Reusable 3D Clay Tongue & Bacteria Explainer Diorama (prop_tongue_diorama_v1).

Simple, smooth matte-clay aesthetic matching char_clay_bonequinho_v1 (corda-pular / Kokeshi).
Variants:
  - saburra_bacterias: pink clay tongue with papillae, cream-white saburra coating, cute green bacteria & sulfur puffs
  - lingua_limpa_fresca: vibrant clean pink clay tongue with cyan freshness sparkles
"""
from __future__ import annotations

import math
import bpy


def _clay_mat(name: str, rgba, rough: float = 0.58, subsurf: float = 0.08):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = subsurf
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.28
    return mat


def _smooth(obj):
    if obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def _add_bacterium(parent, name: str, loc, scale: float, m_body, m_white, m_dark):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.parent = parent
    root.location = loc
    root.scale = (scale, scale, scale)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.14, location=(0, 0, 0.14))
    body = bpy.context.active_object
    body.name = f"{name}_body"
    body.scale = (1.1, 0.95, 0.92)
    body.data.materials.append(m_body)
    _smooth(body)
    body.parent = root

    for side, sx in (("L", -0.055), ("R", 0.055)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.042, location=(sx, -0.11, 0.18))
        eye = bpy.context.active_object
        eye.name = f"{name}_eye_{side}"
        eye.data.materials.append(m_white)
        _smooth(eye)
        eye.parent = root

        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.02, location=(sx, -0.145, 0.182))
        pup = bpy.context.active_object
        pup.name = f"{name}_pupil_{side}"
        pup.data.materials.append(m_dark)
        _smooth(pup)
        pup.parent = root

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.132, 0.115))
    mouth = bpy.context.active_object
    mouth.name = f"{name}_mouth"
    mouth.scale = (0.06, 0.015, 0.018)
    mouth.data.materials.append(m_dark)
    mouth.parent = root

    for side, sx in (("L", -0.07), ("R", 0.07)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.032, location=(sx, 0.0, 0.27))
        nub = bpy.context.active_object
        nub.name = f"{name}_nub_{side}"
        nub.data.materials.append(m_body)
        _smooth(nub)
        nub.parent = root

    return root


def build_tongue_diorama(
    loc=(0.0, 0.0, 0.0),
    scale: float = 1.0,
    variant: str = "saburra_bacterias",
    name: str = "prop_tongue_diorama",
):
    """Build matte-clay tongue explainer diorama.

    Returns dict with keys: root, tongue, papillae, saburra_blobs, bacteria, sulfur_puffs, sparkles.
    """
    clean = variant == "lingua_limpa_fresca"
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    root.scale = (scale, scale, scale)

    m_gum = _clay_mat("td_gum", (0.90, 0.42, 0.48), rough=0.52)
    m_tongue = _clay_mat("td_tongue_clean" if clean else "td_tongue_dull",
                         (0.95, 0.45, 0.54) if clean else (0.86, 0.49, 0.54), rough=0.55)
    m_papilla = _clay_mat("td_pap_clean" if clean else "td_pap_dull",
                          (0.98, 0.56, 0.63) if clean else (0.90, 0.64, 0.64), rough=0.58)
    m_saburra = _clay_mat("td_saburra", (0.95, 0.92, 0.78), rough=0.72)
    m_bact = _clay_mat("td_bact", (0.36, 0.78, 0.22), rough=0.48)
    m_white = _clay_mat("td_white", (0.98, 0.98, 0.98), rough=0.35)
    m_dark = _clay_mat("td_dark", (0.08, 0.08, 0.10), rough=0.35)
    m_sulfur = _clay_mat("td_sulfur", (0.76, 0.86, 0.24), rough=0.62)
    m_spark = _clay_mat("td_spark", (0.32, 0.88, 0.98), rough=0.22)

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.22, depth=0.22, location=(0, 0, 0.11))
    base = bpy.context.active_object
    base.name = f"{name}_base"
    base.data.materials.append(m_gum)
    _smooth(base)
    base.parent = root

    for i in range(9):
        ang = math.radians(-145 + i * 13.75)
        tx = 1.02 * math.cos(ang)
        ty = 1.02 * math.sin(ang)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, ty, 0.29))
        tooth = bpy.context.active_object
        tooth.name = f"{name}_tooth_{i}"
        tooth.scale = (0.19, 0.15, 0.24)
        tooth.rotation_euler = (0, 0, ang + math.pi / 2)
        bev = tooth.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.04
        bev.segments = 2
        tooth.data.materials.append(m_white)
        _smooth(tooth)
        tooth.parent = root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.88, location=(0, 0.05, 0.24))
    tongue = bpy.context.active_object
    tongue.name = f"{name}_tongue"
    tongue.scale = (0.92, 1.08, 0.24)
    tongue.data.materials.append(m_tongue)
    _smooth(tongue)
    tongue.parent = root

    papillae = []
    for gx in range(-4, 5):
        for gy in range(-4, 5):
            px = gx * 0.165
            py = gy * 0.175 + 0.05
            if (px / 0.74) ** 2 + ((py - 0.05) / 0.86) ** 2 > 0.96:
                continue
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.046, depth=0.14, location=(px, py, 0.44))
            pap = bpy.context.active_object
            pap.name = f"{name}_pap_{gx}_{gy}"
            pap.data.materials.append(m_papilla)
            _smooth(pap)
            pap.parent = root
            papillae.append(pap)

    saburra_blobs = []
    bacteria = []
    sulfur_puffs = []
    sparkles = []

    if not clean:
        coords = [
            (-0.38, 0.28), (-0.12, 0.35), (0.18, 0.32), (0.40, 0.18),
            (-0.42, 0.02), (-0.16, 0.06), (0.12, 0.04), (0.36, -0.06),
            (-0.28, -0.24), (0.02, -0.26), (0.28, -0.24), (0.0, 0.50),
        ]
        for idx, (bx, by) in enumerate(coords):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.14, location=(bx, by, 0.50))
            blob = bpy.context.active_object
            blob.name = f"{name}_saburra_{idx}"
            blob.scale = (1.25, 1.15, 0.36)
            blob.data.materials.append(m_saburra)
            _smooth(blob)
            blob.parent = root
            saburra_blobs.append(blob)

        bact_pos = [
            (-0.32, 0.18, 0.50, 0.95),
            (0.06, 0.32, 0.50, 1.05),
            (0.34, 0.04, 0.50, 0.90),
            (-0.14, -0.18, 0.50, 1.00),
            (0.22, -0.22, 0.50, 0.85),
        ]
        for idx, (bx, by, bz, sc) in enumerate(bact_pos):
            b = _add_bacterium(root, f"{name}_bact_{idx}", (bx, by, bz), sc, m_bact, m_white, m_dark)
            bacteria.append(b)

        for idx, (sx, sy, sz, sr) in enumerate([
            (-0.22, 0.10, 0.95, 0.11),
            (0.16, 0.22, 1.15, 0.13),
            (-0.04, -0.12, 1.32, 0.10),
            (0.28, -0.05, 1.05, 0.09),
        ]):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=sr, location=(sx, sy, sz))
            puff = bpy.context.active_object
            puff.name = f"{name}_sulfur_{idx}"
            puff.data.materials.append(m_sulfur)
            _smooth(puff)
            puff.parent = root
            sulfur_puffs.append(puff)
    else:
        for idx, (sx, sy, sz) in enumerate([
            (-0.36, 0.15, 0.72), (-0.10, 0.30, 0.88), (0.24, 0.18, 0.80),
            (0.38, -0.12, 0.74), (-0.18, -0.22, 0.84), (0.08, -0.04, 0.96),
        ]):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.065, location=(sx, sy, sz))
            sp = bpy.context.active_object
            sp.name = f"{name}_spark_{idx}"
            sp.scale = (0.7, 0.7, 1.45)
            sp.data.materials.append(m_spark)
            sp.parent = root
            sparkles.append(sp)

    return {
        "root": root,
        "tongue": tongue,
        "papillae": papillae,
        "saburra_blobs": saburra_blobs,
        "bacteria": bacteria,
        "sulfur_puffs": sulfur_puffs,
        "sparkles": sparkles,
    }
