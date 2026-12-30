"""prop_bed_couple_v1 — Cama de casal 3D com variante 'lençol velho cheio de bolinhas' (antes)
e variante neutra arrumada para acompanhar encartes de foto real do produto.

Nunca modela o produto real (o produto real entra sempre por foto/vídeo real).
"""
import math
import random
import bpy
from clay_studio3d import add_box, add_empty, add_sphere, mat_pbr, srgb
from clay3d import knit_clay


def _mat_old_pilled_sheet(name="Mat_OldPilledSheet"):
    """Material procedural PBR de lençol velho desbotado e manchado com textura áspera."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.75
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = srgb((0.68, 0.64, 0.50))  # bege-amarelado velho
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = srgb((0.52, 0.54, 0.44))  # mancha desbotada
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def build_couple_bed(loc=(0, 0, 0), variant="lencol_velho_bolinha", name="Bed"):
    root = add_empty(f"{name}_Root", loc=loc)
    m_wood = mat_pbr(f"{name}_Wood", (0.34, 0.22, 0.14), rough=0.58)
    m_headboard = knit_clay(f"{name}_Headboard", (0.76, 0.70, 0.62), rough=0.78)

    # Base da cama
    add_box(f"{name}_Base", (0, 0.0, 0.18), (0.98, 1.08, 0.18), m_wood, bevel=0.025, parent=root)

    # Cabeceira estofada em gomos verticais
    for i in range(-3, 4):
        add_box(f"{name}_Tuft_{i}", (i * 0.27, 1.06, 0.78), (0.125, 0.065, 0.46), m_headboard, sub=1, bevel=0.03, parent=root)

    if variant == "lencol_velho_bolinha":
        m_sheet = _mat_old_pilled_sheet(f"{name}_OldSheet")
        m_pill = mat_pbr(f"{name}_PillBall", (0.58, 0.55, 0.46), rough=0.95)
        m_pillow = knit_clay(f"{name}_OldPillow", (0.72, 0.69, 0.58), rough=0.88)
        # Colchão com lençol velho amarelado/desbotado
        add_box(f"{name}_Mattress", (0, -0.02, 0.43), (0.94, 1.02, 0.15), m_sheet, sub=2, bevel=0.04, parent=root)
        # Dobras/rugas amassadas no lençol velho
        for k, (rx, ry, ang) in enumerate([(-0.35, -0.45, 0.2), (0.10, -0.35, -0.3), (0.42, -0.52, 0.15), (-0.12, -0.68, -0.1)]):
            add_sphere(f"{name}_Wrinkle_{k}", (rx, ry, 0.575), 0.12, m_sheet, scale=(2.0, 0.45, 0.16), rot=(0, 0, ang), sub=1, parent=root)
        # Bolinhas de tecido (pilling) 3D bem visíveis no close!
        rng = random.Random(67)
        for p in range(65):
            px = rng.uniform(-0.78, 0.78)
            py = rng.uniform(-0.88, 0.25)
            pr = rng.uniform(0.008, 0.018)
            add_sphere(f"{name}_Pill_{p}", (px, py, 0.582 + pr * 0.3), pr, m_pill, scale=(1.1, 0.9, 0.8), seg=10, sub=0, parent=root)
        # Travesseiros velhos murchos
        for side in (-1, 1):
            add_sphere(f"{name}_Pillow_{side}", (side * 0.42, 0.72, 0.64), 0.24, m_pillow, scale=(1.45, 0.82, 0.42), rot=(math.radians(14), 0, side * 0.08), sub=2, parent=root)
    else:
        # Cama neutra limpa e macia para a cena de payoff (acompanhada da foto real do lençol Colchaz!)
        m_sheet = knit_clay(f"{name}_CleanSheet", (0.14, 0.22, 0.40), rough=0.45)
        m_pillow = knit_clay(f"{name}_CleanPillow", (0.94, 0.92, 0.88), rough=0.50)
        add_box(f"{name}_Mattress", (0, -0.02, 0.43), (0.94, 1.02, 0.15), m_sheet, sub=2, bevel=0.05, parent=root)
        for side in (-1, 1):
            add_sphere(f"{name}_Pillow_{side}", (side * 0.42, 0.72, 0.68), 0.27, m_pillow, scale=(1.50, 0.88, 0.55), rot=(math.radians(18), 0, 0), sub=2, parent=root)

    return root
