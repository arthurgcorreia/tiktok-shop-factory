"""prop_romantic_candle_v1 — Vela aromática em copo de vidro com chama animada.

Variantes:
  - vela_acesa_clima: chama dourada tremeluzente + luz quente
  - vela_apagada: vela decorativa sem chama
"""
import math
import bpy
from clay_studio3d import add_cyl, add_empty, add_sphere, key, mat_pbr, smooth_fcurves


def build_romantic_candle(loc=(0, 0, 0), variant="vela_acesa_clima", frames=90, name="Candle"):
    root = add_empty(f"{name}_Root", loc=loc)
    m_glass = mat_pbr(f"{name}_Glass", (0.94, 0.88, 0.80), rough=0.14, coat=0.9, alpha=0.55)
    m_wax = mat_pbr(f"{name}_Wax", (0.96, 0.92, 0.82), rough=0.45, subsurf=0.30)
    m_wick = mat_pbr(f"{name}_Wick", (0.08, 0.06, 0.05), rough=0.8)

    add_cyl(f"{name}_Jar", (0, 0, 0.065), 0.052, 0.13, m_glass, bevel=0.008, parent=root)
    add_cyl(f"{name}_Wax", (0, 0, 0.052), 0.044, 0.095, m_wax, bevel=0.006, parent=root)
    add_cyl(f"{name}_Wick", (0, 0, 0.106), 0.003, 0.018, m_wick, bevel=0.001, parent=root)

    if variant == "vela_acesa_clima":
        m_flame = mat_pbr(
            f"{name}_Flame", (1.0, 0.72, 0.18), rough=0.1,
            emission=(1.0, 0.65, 0.12), em_strength=7.0,
        )
        flame = add_sphere(f"{name}_FlameObj", (0, 0, 0.132), 0.016, m_flame, scale=(0.65, 0.65, 1.55), sub=1, parent=root)
        bpy.ops.object.light_add(type="POINT", location=(loc[0], loc[1], loc[2] + 0.16))
        pt = bpy.context.object
        pt.name = f"{name}_Light"
        pt.data.color = (1.0, 0.70, 0.32)
        pt.data.energy = 16.0
        pt.data.shadow_soft_size = 0.08

        nf = max(1, int(frames))
        for f in range(1, nf + 1, 6):
            wobble = 0.14 * math.sin(f * 0.55) + 0.08 * math.cos(f * 1.1)
            key(flame, "scale", f, (0.65 + wobble * 0.1, 0.65, 1.55 + wobble * 0.35))
            pt.data.energy = 15.0 + 3.5 * math.sin(f * 0.65)
            pt.data.keyframe_insert("energy", frame=f)
        smooth_fcurves(flame)
    return root
