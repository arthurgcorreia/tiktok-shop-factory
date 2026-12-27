"""diorama3d — cenário 3D completo em profundidade (padrão 3D v3).

O vídeo aprovado tapete-gelado-cachorro-3d-v1 mostrou que o que segura a qualidade
é um diorama habitado: piso, paredes, janela, móveis, props e um detalhe vivo
(ventilador, termômetro, planta). Este módulo entrega essas peças parametrizadas.

Não copia a sala do cachorro. Paleta, clima, props e layout ficam a cargo do
agente. Não inclui figura humana de blocos: isso ficou de fora do padrão.
"""
import math

from clay_studio3d import (
    add_box, add_cyl, add_empty, add_image_plane, add_sphere, assign, key,
    mat_pbr, mat_tile_floor, set_smooth, smooth_fcurves,
)

# Paletas de clima. Troque as cores; não precisa repetir a sala do vídeo de referência.
MOOD_PALETTES = {
    "hot": dict(
        tile=(0.88, 0.78, 0.66), grout=(0.68, 0.56, 0.44),
        wall=(0.95, 0.76, 0.56), wainscot=(0.88, 0.66, 0.44),
        sky=(1.0, 0.90, 0.62), sun=True,
    ),
    "cool": dict(
        tile=(0.83, 0.89, 0.94), grout=(0.62, 0.70, 0.78),
        wall=(0.82, 0.90, 0.96), wainscot=(0.72, 0.82, 0.90),
        sky=(0.70, 0.90, 1.0), sun=False,
    ),
    "studio": dict(
        tile=(0.86, 0.84, 0.80), grout=(0.70, 0.68, 0.64),
        wall=(0.90, 0.90, 0.92), wainscot=(0.80, 0.82, 0.86),
        sky=(0.78, 0.90, 1.0), sun=False,
    ),
}


def palette_for(mood="studio", override=None):
    pal = dict(MOOD_PALETTES.get(mood) or MOOD_PALETTES["studio"])
    if override:
        pal.update(override)
    return pal


def build_interior(mood="studio", palette=None, window=True, sun_patch=None):
    """Sala/diorama com piso, 3 paredes, rodapé e janela opcional. Sempre chão em z=0."""
    pal = palette_for(mood, palette)
    root = add_empty("DioramaRoot")
    m_floor = mat_tile_floor("FloorTiles", pal["tile"], pal["grout"], scale=1.4)
    import bpy
    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0, 0.5, 0.0))
    fl = bpy.context.object
    fl.name = "Floor"
    assign(fl, m_floor)
    fl.parent = root

    m_wall = mat_pbr("Wall", pal["wall"], rough=0.78)
    m_wain = mat_pbr("Wainscot", pal["wainscot"], rough=0.68)
    m_base = mat_pbr("Baseboard", (0.94, 0.92, 0.88), rough=0.45)
    add_box("BackWall", (0.1, 2.7, 2.3), (3.8, 0.12, 2.3), m_wall, bevel=0.0, parent=root)
    add_box("BackWain", (0.1, 2.57, 0.55), (3.8, 0.03, 0.55), m_wain, bevel=0.0, parent=root)
    add_box("BackBase", (0.1, 2.55, 0.07), (3.8, 0.04, 0.07), m_base, bevel=0.008, parent=root)
    add_box("LeftWall", (-3.0, 0.2, 2.3), (0.12, 3.6, 2.3), m_wall, bevel=0.0, parent=root)
    add_box("LeftBase", (-2.88, 0.2, 0.07), (0.04, 3.6, 0.07), m_base, bevel=0.008, parent=root)
    add_box("RightWall", (3.2, 0.2, 2.3), (0.12, 3.6, 2.3), m_wall, bevel=0.0, parent=root)
    add_box("RightBase", (3.08, 0.2, 0.07), (0.04, 3.6, 0.07), m_base, bevel=0.008, parent=root)

    if window:
        m_win = mat_pbr("WinFrame", (0.96, 0.95, 0.92), rough=0.35)
        sky = pal["sky"]
        m_sky = mat_pbr("WinSky", sky, rough=1.0, emission=sky, em_strength=1.4)
        add_box("WinGlass", (-1.65, 2.56, 1.85), (0.72, 0.02, 0.88), m_sky, bevel=0.0, parent=root)
        add_box("WinTop", (-1.65, 2.53, 2.75), (0.80, 0.05, 0.05), m_win, bevel=0.01, parent=root)
        add_box("WinBot", (-1.65, 2.51, 0.95), (0.82, 0.08, 0.05), m_win, bevel=0.01, parent=root)
        add_box("WinL", (-2.40, 2.53, 1.85), (0.05, 0.05, 0.92), m_win, bevel=0.01, parent=root)
        add_box("WinR", (-0.90, 2.53, 1.85), (0.05, 0.05, 0.92), m_win, bevel=0.01, parent=root)
        add_box("WinMulV", (-1.65, 2.53, 1.85), (0.03, 0.04, 0.88), m_win, bevel=0.005, parent=root)
        add_box("WinMulH", (-1.65, 2.53, 1.85), (0.72, 0.04, 0.03), m_win, bevel=0.005, parent=root)
        m_wood = mat_pbr("WoodDark", (0.38, 0.22, 0.12), rough=0.45)
        m_curt = mat_pbr("Curtain", (0.10, 0.36, 0.62), rough=0.72)
        add_cyl("CurtRod", (-1.65, 2.45, 2.86), 0.025, 1.95, m_wood, rot=(0, math.radians(90), 0), parent=root)
        for side in (-1, 1):
            for k in range(3):
                cx = -1.65 + side * (0.76 + k * 0.09)
                add_cyl("Curt_%d_%d" % (side, k), (cx, 2.44, 1.88), 0.055, 1.92, m_curt, bevel=0.01, parent=root)

    show_sun = pal.get("sun") if sun_patch is None else sun_patch
    if show_sun:
        m_sun = mat_pbr("SunPatch", (1.0, 0.93, 0.72), rough=0.8, emission=(1.0, 0.88, 0.52), em_strength=0.55, alpha=0.42)
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-0.15, -0.10, 0.003))
        sp = bpy.context.object
        sp.name = "SunPatch"
        sp.scale = (2.1, 1.45, 1.0)
        sp.rotation_euler = (0, 0, math.radians(-10))
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        assign(sp, m_sun)
        sp.parent = root
    return root


def prop_round_rug(parent, loc=(0.85, 1.55, 0.0), colors=None):
    cols = colors or ((0.16, 0.58, 0.56), (0.96, 0.90, 0.78), (0.90, 0.44, 0.16))
    mats = [mat_pbr("Rug%d" % i, c, rough=0.88) for i, c in enumerate(cols)]
    add_cyl("RugOuter", (loc[0], loc[1], 0.005), 0.92, 0.010, mats[0], verts=48, bevel=0.003, parent=parent)
    add_cyl("RugMid", (loc[0], loc[1], 0.007), 0.68, 0.008, mats[1], verts=48, bevel=0.002, parent=parent)
    add_cyl("RugIn", (loc[0], loc[1], 0.009), 0.44, 0.008, mats[2], verts=48, bevel=0.002, parent=parent)


def prop_armchair(parent, loc=(0.95, 1.72, 0.0), rot_z=-22, fabric=(0.09, 0.25, 0.52)):
    chair = add_empty("Armchair", loc=loc, rot=(0, 0, math.radians(rot_z)), parent=parent)
    m_chair = mat_pbr("ChairFabric", fabric, rough=0.82)
    m_hi = mat_pbr("ChairFabricHi", tuple(min(1.0, v + 0.04) for v in fabric), rough=0.80)
    m_wood = mat_pbr("ChairWood", (0.38, 0.22, 0.12), rough=0.45)
    for lx in (-0.42, 0.42):
        for ly in (-0.36, 0.36):
            add_cyl("ChairLeg_%s_%s" % (lx, ly), (lx, ly, 0.08), 0.04, 0.16, m_wood, bevel=0.006, parent=chair)
    add_box("ChairBase", (0, 0, 0.28), (0.50, 0.44, 0.13), m_chair, sub=1, bevel=0.05, parent=chair)
    add_box("ChairCushion", (0, -0.02, 0.45), (0.43, 0.40, 0.09), m_hi, sub=2, bevel=0.05, parent=chair)
    add_box("ChairBack", (0, 0.36, 0.78), (0.48, 0.13, 0.42), m_chair, sub=2, bevel=0.06, parent=chair)
    add_box("ChairArmL", (-0.47, -0.02, 0.54), (0.10, 0.43, 0.20), m_chair, sub=2, bevel=0.05, parent=chair)
    add_box("ChairArmR", (0.47, -0.02, 0.54), (0.10, 0.43, 0.20), m_chair, sub=2, bevel=0.05, parent=chair)
    return chair


def prop_credenza(parent, loc=(-0.15, 2.22, 0.0)):
    cred = add_empty("Credenza", loc=loc, parent=parent)
    m_cred = mat_pbr("Walnut", (0.46, 0.26, 0.12), rough=0.42)
    m_wood = mat_pbr("CredWood", (0.38, 0.22, 0.12), rough=0.45)
    m_brass = mat_pbr("Brass", (0.85, 0.65, 0.22), rough=0.25, metal=0.85)
    for lx in (-0.48, 0.48):
        for ly in (-0.18, 0.18):
            add_cyl("CredLeg_%s_%s" % (lx, ly), (lx, ly, 0.06), 0.028, 0.12, m_wood, bevel=0.005, parent=cred)
    add_box("CredBody", (0, 0, 0.40), (0.55, 0.24, 0.29), m_cred, bevel=0.02, parent=cred)
    add_box("CredPull1", (0, -0.25, 0.50), (0.10, 0.015, 0.018), m_brass, bevel=0.005, parent=cred)
    add_box("CredPull2", (0, -0.25, 0.28), (0.10, 0.015, 0.018), m_brass, bevel=0.005, parent=cred)
    add_box("Book1", (-0.34, -0.02, 0.81), (0.032, 0.10, 0.12), mat_pbr("BkBlue", (0.14, 0.42, 0.78), rough=0.6), bevel=0.006, parent=cred)
    add_box("Book2", (-0.27, -0.02, 0.80), (0.030, 0.10, 0.11), mat_pbr("BkYel", (0.94, 0.72, 0.16), rough=0.6), bevel=0.006, parent=cred)
    add_box("Book3", (-0.20, -0.02, 0.82), (0.034, 0.10, 0.13), mat_pbr("BkRed", (0.82, 0.20, 0.18), rough=0.6), bevel=0.006, parent=cred)
    return cred


def prop_plant(parent, loc=(0.17, 2.22, 0.78)):
    m_pot = mat_pbr("Terracotta", (0.76, 0.36, 0.18), rough=0.65)
    m_leaf = mat_pbr("LeafGreen", (0.20, 0.62, 0.24), rough=0.55, subsurf=0.1)
    add_cyl("Pot", loc, 0.10, 0.18, m_pot, bevel=0.01, parent=parent)
    add_sphere("PlantBush1", (loc[0], loc[1], loc[2] + 0.18), 0.14, m_leaf, sub=1, parent=parent)
    add_sphere("PlantBush2", (loc[0] - 0.06, loc[1] - 0.04, loc[2] + 0.22), 0.09, m_leaf, sub=1, parent=parent)


def prop_screen(parent, img_path, loc=(-0.15, 2.50, 1.62), width=1.12):
    """TV/quadro com imagem de contexto (nunca o produto modelado)."""
    m_bezel = mat_pbr("ScreenBezel", (0.08, 0.09, 0.11), rough=0.35, metal=0.2)
    add_box("ScreenBezel", (loc[0], loc[1] + 0.03, loc[2]), (0.60, 0.03, 0.38), m_bezel, bevel=0.015, parent=parent)
    return add_image_plane("ScreenPhoto", img_path, width=width, loc=loc, rot=(math.radians(90), 0, 0), emit=0.85, rough=0.15, parent=parent)


def prop_framed_art(parent, img_path, loc=(-0.98, 2.51, 1.62), width=0.36):
    m_wood = mat_pbr("ArtWood", (0.38, 0.22, 0.12), rough=0.45)
    add_box("ArtFrame", (loc[0], loc[1] + 0.03, loc[2]), (0.22, 0.025, 0.22), m_wood, bevel=0.01, parent=parent)
    return add_image_plane("ArtPhoto", img_path, width=width, loc=loc, rot=(math.radians(90), 0, 0), emit=0.15, rough=0.45, parent=parent)


def prop_thermometer(parent, loc=(0.62, 2.52, 1.62), high=True):
    m_bg = mat_pbr("ThermBg", (0.96, 0.96, 0.98), rough=0.25)
    col = (0.95, 0.16, 0.14) if high else (0.16, 0.68, 0.98)
    emit = (1.0, 0.22, 0.16) if high else (0.18, 0.72, 1.0)
    m_merc = mat_pbr("ThermMerc", col, rough=0.15, emission=emit, em_strength=1.2)
    add_box("ThermBoard", loc, (0.09, 0.02, 0.34), m_bg, bevel=0.015, parent=parent)
    add_sphere("ThermBulb", (loc[0], loc[1] - 0.03, loc[2] - 0.24), 0.052, m_merc, sub=1, parent=parent)
    merc_h = 0.44 if high else 0.18
    add_cyl("ThermCol", (loc[0], loc[1] - 0.03, loc[2] - 0.24 + merc_h * 0.5), 0.022, merc_h, m_merc, bevel=0.005, parent=parent)


def prop_standing_fan(parent, loc=(1.85, 1.05, 0.0), rot_z=-120, spin=True, frames=30):
    fan = add_empty("StandingFan", loc=loc, rot=(0, 0, math.radians(rot_z)), parent=parent)
    m_fan = mat_pbr("FanWhite", (0.90, 0.93, 0.96), rough=0.30)
    m_blade = mat_pbr("FanBlade", (0.28, 0.64, 0.88), rough=0.28)
    m_chrome = mat_pbr("FanChrome", (0.85, 0.88, 0.92), rough=0.18, metal=0.92)
    add_cyl("FanBase", (0, 0, 0.025), 0.22, 0.05, m_fan, bevel=0.01, parent=fan)
    add_cyl("FanPole", (0, 0, 0.56), 0.025, 1.05, m_chrome, parent=fan)
    add_sphere("FanMotor", (0, 0.05, 1.12), 0.08, m_fan, parent=fan)
    import bpy
    bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.014, location=(0, -0.04, 1.12), rotation=(math.radians(90), 0, 0))
    cage = bpy.context.object
    cage.name = "FanCage"
    assign(cage, m_chrome)
    cage.parent = fan
    hub = add_empty("FanHub", loc=(0, -0.04, 1.12), parent=fan)
    add_sphere("HubCap", (0, 0, 0), 0.05, m_fan, parent=hub)
    for k in range(4):
        ang = k * (math.pi / 2.0)
        add_box("Blade_%d" % k, (math.cos(ang) * 0.13, 0, math.sin(ang) * 0.13), (0.11, 0.008, 0.045), m_blade,
                rot=(math.radians(15), -ang, 0), bevel=0.006, parent=hub)
    if spin:
        nf = max(1, int(frames))
        key(hub, "rotation_euler", 1, (0, 0, 0))
        key(hub, "rotation_euler", nf, (0, nf * 0.45, 0))
        if hub.animation_data and hub.animation_data.action:
            for fc in hub.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
    return fan, hub


def prop_bowl(parent, loc=(-1.25, 0.55, 0.0), color=(0.16, 0.58, 0.92)):
    bowl = add_empty("Bowl", loc=loc, parent=parent)
    m_bowl = mat_pbr("BowlBody", color, rough=0.25, coat=0.4)
    m_water = mat_pbr("BowlWater", (0.45, 0.85, 1.0), rough=0.05, coat=0.8)
    add_cyl("BowlBody", (0, 0, 0.055), 0.19, 0.11, m_bowl, bevel=0.015, parent=bowl)
    add_cyl("BowlSurf", (0, 0, 0.095), 0.155, 0.03, m_water, bevel=0.005, parent=bowl)
    return bowl


def prop_ball(parent, loc=(0.82, 0.42, 0.085), color=(0.18, 0.78, 0.28)):
    return add_sphere("PlayBall", loc, 0.085, mat_pbr("Ball", color, rough=0.38, coat=0.2), sub=1, parent=parent)


def furnish_living(root, frames=30, mood="studio", fan_spin=True, mercury_high=True,
                   screen_path=None, art_path=None):
    """Preenche o diorama com profundidade (>= 6 props). Layout livre: o agente pode omitir peças."""
    prop_round_rug(root)
    prop_armchair(root)
    prop_credenza(root)
    prop_plant(root)
    prop_thermometer(root, high=mercury_high)
    prop_standing_fan(root, spin=fan_spin, frames=frames)
    prop_bowl(root)
    prop_ball(root)
    if screen_path:
        prop_screen(root, screen_path)
    if art_path:
        prop_framed_art(root, art_path)
    return root


def build_furnished_diorama(mood="studio", frames=30, palette=None, **furnish):
    root = build_interior(mood=mood, palette=palette)
    furnish_living(root, frames=frames, mood=mood, **furnish)
    return root
