"""prop_gut_microbiome_v1 — Diorama 3D explicativo da flora e barreira intestinal canina.

Componente reutilizável da biblioteca 3D (library/3d/props/gut_microbiome_v1.py).
Mostra um segmento estilizado em clay de barreira intestinal + partículas da flora
+ anel/escudo de imunidade, em duas variantes:
  - "desequilibrado": tubo coral-avermelhado irritado com partículas agitadas escapando
  - "equilibrado": tubo verde-menta calmo com probióticos verdes e escudo dourado intacto
"""
import math
import os
import sys
import bpy

_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib", "blender")
if os.path.isdir(_LIB) and _LIB not in sys.path:
    sys.path.insert(0, _LIB)
from clay_studio3d import add_empty, add_sphere, add_cyl, assign, key, mat_pbr, set_smooth, smooth_fcurves  # noqa: E402

VARIANTS = ("desequilibrado", "equilibrado", "transicao")


def build_gut_microbiome(loc=(0, 0, 1.05), scale=1.0, variant="desequilibrado", frames=90, name="GutDiorama"):
    """Constrói o diorama 3D estilizado da flora intestinal canina."""
    if variant not in VARIANTS:
        variant = "desequilibrado"
    root = add_empty(name, loc=loc)
    root.scale = (scale, scale, scale)
    nf = max(2, int(frames))

    if variant == "desequilibrado":
        tube_col = (0.88, 0.28, 0.24)
        ring_col = (0.95, 0.42, 0.18)
        part_col = (0.96, 0.20, 0.16)
        good_col = (0.28, 0.78, 0.46)
        shield_col = (0.95, 0.35, 0.25)
    elif variant == "transicao":
        tube_col = (0.58, 0.68, 0.42)
        ring_col = (0.36, 0.78, 0.52)
        part_col = (0.92, 0.44, 0.24)
        good_col = (0.16, 0.84, 0.46)
        shield_col = (0.34, 0.86, 0.56)
    else:
        tube_col = (0.22, 0.74, 0.48)
        ring_col = (0.96, 0.80, 0.24)
        part_col = (0.24, 0.86, 0.52)
        good_col = (0.14, 0.82, 0.44)
        shield_col = (0.98, 0.82, 0.26)

    m_tube = mat_pbr(name + "_Tube", tube_col, rough=0.45)
    m_ring = mat_pbr(name + "_Ring", ring_col, rough=0.35, metal=0.15)
    m_part = mat_pbr(name + "_Part", part_col, rough=0.32)
    m_good = mat_pbr(name + "_Good", good_col, rough=0.28)
    m_shield = mat_pbr(name + "_Shield", shield_col, rough=0.22, metal=0.25)

    # Segmento curvo/ondulado em clay representando o canal intestinal (5 anéis conectados)
    core = add_empty(name + "_Core", loc=(0, 0, 0), parent=root)
    for i in range(6):
        ang = (i - 2.5) * 0.42
        x = (i - 2.5) * 0.22
        z = math.sin(ang * 1.4) * 0.14
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.22,
            minor_radius=0.085,
            location=(x, 0.0, z),
            rotation=(0.0, math.radians(90) + math.cos(ang) * 0.25, 0.0),
        )
        t = bpy.context.object
        t.name = f"{name}_Seg_{i}"
        set_smooth(t, sub=1)
        assign(t, m_tube)
        t.parent = core

    # Anel/Escudo de imunidade envolvendo o diorama
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.78,
        minor_radius=0.032,
        location=(0.0, 0.0, 0.0),
        rotation=(math.radians(78), 0.0, 0.0),
    )
    halo = bpy.context.object
    halo.name = f"{name}_ShieldHalo"
    set_smooth(halo, sub=1)
    assign(halo, m_shield)
    halo.parent = root

    # Rotação suave do núcleo + halo
    for f in (1, nf // 2, nf):
        u = (f - 1) / float(max(1, nf - 1))
        key(core, "rotation_euler", f, (0.0, math.sin(u * math.pi * 2) * 0.08, u * math.radians(24)))
        key(halo, "rotation_euler", f, (math.radians(78), math.sin(u * math.pi * 2) * 0.15, -u * math.radians(55)))
    smooth_fcurves(core)
    smooth_fcurves(halo)

    # Partículas da flora (agitadas escapando no desequilibrado; organizadas e calmas no equilibrado)
    for j in range(12):
        theta = (j / 12.0) * math.pi * 2
        is_good = (variant == "equilibrado") or (variant == "transicao" and j % 2 == 0)
        mat_p = m_good if is_good else m_part
        r_base = 0.44 if variant == "equilibrado" else (0.58 if variant == "transicao" else 0.66)
        p = add_sphere(f"{name}_Flora_{j}", (math.cos(theta) * r_base, math.sin(theta) * 0.35, math.sin(theta * 2) * 0.25), 0.055 if is_good else 0.062, mat_p, parent=root)
        for step in range(5):
            f = 1 + int(round((nf - 1) * step / 4.0))
            u = step / 4.0
            a = theta + u * math.pi * (1.4 if variant == "desequilibrado" else 0.8)
            rad = r_base + (0.16 * math.sin(u * math.pi * 2 + j) if variant == "desequilibrado" else 0.04 * math.sin(u * math.pi * 2 + j))
            px = math.cos(a) * rad
            py = math.sin(a) * 0.32
            pz = math.sin(a * 2 + j) * (0.30 if variant == "desequilibrado" else 0.16)
            key(p, "location", f, (px, py, pz))
        smooth_fcurves(p)

    # Núcleo central luminoso (escudo de imunidade no estado equilibrado)
    if variant in ("equilibrado", "transicao"):
        badge = add_cyl(f"{name}_Badge", (0.0, -0.30, 0.56), 0.16, 0.05, m_ring, rot=(math.radians(90), 0, 0), bevel=0.015, parent=root)
        for step in range(4):
            f = 1 + int(round((nf - 1) * step / 3.0))
            s = 0.94 + 0.12 * math.sin(step * math.pi / 1.5)
            key(badge, "scale", f, (s, s, s))
        smooth_fcurves(badge)

    return root
