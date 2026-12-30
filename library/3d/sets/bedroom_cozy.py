"""set_cozy_bedroom_v1 — Cenário de quarto aconchegante completo (paredes, piso, criado-mudo,
abajur quente, pisca-pisca, vela aromática, planta e caneca).

Variantes:
  - quarto_clima_noturno: luz quente de abajur + pisca-pisca âmbar + vela acesa
  - quarto_manha_hotel: quarto iluminado com clima hotel 5 estrelas
"""
import math
import os
import sys
import bpy
from clay_studio3d import (
    add_box, add_cyl, add_empty, add_image_plane, add_sphere, assign,
    mat_pbr, mat_tile_floor,
)
from clay3d import knit_clay

_LIB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)
from props.bed_and_pillows import build_couple_bed
from props.candle_lamp import build_romantic_candle


def build_cozy_bedroom(
    variant="quarto_clima_noturno",
    bed_variant="lencol_velho_bolinha",
    frames=90,
    mug_decal_path=None,
):
    """Monta cenário completo de quarto aconchegante e retorna dict de referências."""
    root = add_empty("Bedroom_Root")

    if variant == "quarto_manha_hotel":
        wall_col = (0.86, 0.88, 0.84)
        floor_col = (0.62, 0.46, 0.32)
        rug_col = (0.88, 0.85, 0.78)
    else:
        wall_col = (0.34, 0.29, 0.36)
        floor_col = (0.36, 0.25, 0.17)
        rug_col = (0.58, 0.50, 0.44)

    m_wall = mat_pbr("Bedroom_Wall", wall_col, rough=0.84)
    m_floor = mat_tile_floor("Bedroom_Floor", floor_col, (0.20, 0.13, 0.08), scale=1.8)
    m_rug = knit_clay("Bedroom_Rug", rug_col, rough=0.88)
    m_wood = mat_pbr("Bedroom_Wood", (0.30, 0.19, 0.12), rough=0.52)
    m_shade = mat_pbr("Bedroom_LampShade", (0.98, 0.88, 0.70), rough=0.6, emission=(1.0, 0.82, 0.52), em_strength=1.8)
    m_ceramic = mat_pbr("Bedroom_Ceramic", (0.92, 0.90, 0.86), rough=0.22, coat=0.6)
    m_mug = mat_pbr("Bedroom_Mug", (0.10, 0.10, 0.12), rough=0.28, coat=0.4)
    m_leaf = mat_pbr("Bedroom_Leaf", (0.18, 0.42, 0.22), rough=0.48, subsurf=0.15)
    m_frame = mat_pbr("Bedroom_Frame", (0.68, 0.52, 0.28), rough=0.35, metal=0.4)
    m_art = mat_pbr("Bedroom_Art", (0.90, 0.86, 0.80), rough=0.7)

    # Piso + paredes (sem céu morto!)
    add_box("Floor", (0, 0, -0.05), (4.5, 4.5, 0.05), m_floor, bevel=None, parent=root)
    add_box("BackWall", (0, 1.35, 1.8), (4.5, 0.08, 2.2), m_wall, bevel=None, parent=root)
    add_box("LeftWall", (-2.6, 0.0, 1.8), (0.08, 4.5, 2.2), m_wall, bevel=None, parent=root)
    add_box("RightWall", (2.6, 0.0, 1.8), (0.08, 4.5, 2.2), m_wall, bevel=None, parent=root)
    add_box("Rug", (0, -0.35, 0.01), (1.65, 1.45, 0.012), m_rug, bevel=0.008, parent=root)

    # Cama de casal central
    bed = build_couple_bed(loc=(0, 0.0, 0.0), variant=bed_variant, name="MainBed")
    bed.parent = root

    # Criado-mudo esquerdo + abajur quente + vela aromática
    add_box("Nightstand_L", (-1.38, 0.72, 0.28), (0.28, 0.24, 0.28), m_wood, bevel=0.02, parent=root)
    add_cyl("LampBase_L", (-1.42, 0.76, 0.68), 0.085, 0.24, m_ceramic, bevel=0.02, parent=root)
    add_cyl("LampShade_L", (-1.42, 0.76, 0.90), 0.14, 0.20, m_shade, bevel=0.01, parent=root)
    bpy.ops.object.light_add(type="POINT", location=(-1.42, 0.68, 0.92))
    l_lamp = bpy.context.object
    l_lamp.data.color = (1.0, 0.76, 0.44)
    l_lamp.data.energy = 65.0 if variant == "quarto_clima_noturno" else 35.0
    l_lamp.data.shadow_soft_size = 0.22

    candle = build_romantic_candle(
        loc=(-1.20, 0.60, 0.56),
        variant="vela_acesa_clima" if variant == "quarto_clima_noturno" else "vela_apagada",
        frames=frames,
        name="BedsideCandle",
    )
    candle.parent = root

    # Criado-mudo direito + planta + caneca (com easter egg opcional "FARMANDO AURA")
    add_box("Nightstand_R", (1.38, 0.72, 0.28), (0.28, 0.24, 0.28), m_wood, bevel=0.02, parent=root)
    add_cyl("PlantPot", (1.48, 0.78, 0.64), 0.075, 0.15, m_ceramic, bevel=0.015, parent=root)
    for k in range(5):
        ang = k * math.tau / 5.0
        add_sphere(
            f"Leaf_{k}",
            (1.48 + math.cos(ang) * 0.07, 0.78 + math.sin(ang) * 0.07, 0.78),
            0.055,
            m_leaf,
            scale=(1.35, 0.65, 0.35),
            rot=(0.3, 0.3, ang),
            sub=1,
            parent=root,
        )

    # Caneca no criado-mudo direito
    mug_root = add_empty("AuraMug_Root", loc=(1.14, 0.48, 0.56), parent=root)
    add_cyl("AuraMug_Body", (0, 0, 0.065), 0.052, 0.13, m_mug, bevel=0.008, parent=mug_root)
    if mug_decal_path and os.path.isfile(mug_decal_path):
        add_image_plane(
            "AuraMug_Decal",
            mug_decal_path,
            width=0.088,
            loc=(0, -0.055, 0.068),
            rot=(math.radians(90), 0, 0),
            emit=0.22,
            rough=0.35,
            parent=mug_root,
        )

    # Pisca-pisca (fairy lights) na parede atrás da cabeceira
    m_fairy = mat_pbr("FairyLight", (1.0, 0.85, 0.50), rough=0.1, emission=(1.0, 0.82, 0.42), em_strength=6.5)
    for i in range(13):
        u = (i / 12.0) * 2.0 - 1.0
        fx = u * 1.45
        fz = 1.65 - 0.18 * (1.0 - u * u)
        add_sphere(f"Fairy_{i}", (fx, 1.24, fz), 0.020, m_fairy, sub=0, parent=root)

    # Quadro decorativo minimalista acima da cabeceira
    add_box("WallArt_Frame", (0, 1.26, 1.62), (0.42, 0.02, 0.28), m_frame, bevel=0.008, parent=root)
    add_box("WallArt_Canvas", (0, 1.24, 1.62), (0.37, 0.01, 0.23), m_art, bevel=None, parent=root)

    return dict(root=root, bed=bed, candle=candle, mug=mug_root)
