"""scene_kit3d — Biblioteca 3D v2 ("Cena Rica") de ambientes, infográficos 3D, cortes e props.

Criada em 22/12/2026 para eliminar vídeos simples ("dois bonecos num fundo vazio").
100% geometria procedural em Blender 4.5 + Cycles CPU (sem arquivos externos e sem IA generativa).
Todos os objetos de fundo usam subdivisão leve (sub=0/1) para manter render rápido em 6 amostras + OIDN.
"""
import math
import random
import bpy
from mathutils import Vector


def _emp(loc=(0, 0, 0), rot=(0, 0, 0), parent=None, name='grp'):
    bpy.ops.object.empty_add(location=loc, rotation=rot)
    e = bpy.context.object
    e.name = name
    if parent:
        e.parent = parent
    return e


def _par(o, p):
    o.parent = p
    return o


def _mat_tex(C, name, color, **kw):
    return getattr(C, 'clay_textured', C.clay)(name, color, **kw)


def _mat_tile(C, name, color, grout=(0.74, 0.82, 0.88), scale=7.0):
    fn = getattr(C, 'tile_mat', None)
    return fn(name, color=color, grout_color=grout, scale=scale) if fn else C.clay(name, color, rough=0.25, coat=0.4)


def _mat_wood(C, name, c1=(0.64, 0.44, 0.27), c2=(0.46, 0.28, 0.16), scale=6.0):
    fn = getattr(C, 'wood_mat', None)
    return fn(name, color1=c1, color2=c2, scale=scale) if fn else C.clay(name, c1, rough=0.65)


def _mat_metal(C, name, color=(0.84, 0.87, 0.92), rough=0.18, metallic=0.90):
    fn = getattr(C, 'metal_mat', None)
    return fn(name, color=color, rough=rough, metallic=metallic) if fn else C.clay(name, color, rough=rough, coat=0.6)


def _mat_glass(C, name, color=(0.86, 0.95, 1.0), alpha=0.22):
    fn = getattr(C, 'glass_mat', None)
    return fn(name, color=color, alpha=alpha) if fn else C.clay(name, color, rough=0.08, alpha=alpha, coat=0.8)


def _mat_emit(C, name, color, strength=3.0):
    fn = getattr(C, 'emissive_mat', None)
    return fn(name, color=color, strength=strength) if fn else C.clay(name, color, rough=0.3, emission=strength)


# ------------------------------------------------------------------ props de storytelling
def prop_plant(C, loc=(0, 0, 0), s=1.0, pot_color=(0.84, 0.56, 0.40), leaf_color=(0.24, 0.66, 0.34), parent=None):
    """Vaso cerâmico com folhas orgânicas."""
    root = _emp(loc, parent=parent, name='plant')
    root.scale = (s, s, s)
    mp = _mat_tex(C, 'plant_pot', pot_color, rough=0.68)
    ms = _mat_tex(C, 'plant_soil', (0.28, 0.19, 0.12), rough=0.92)
    ml = _mat_tex(C, 'plant_leaf', leaf_color, rough=0.58)
    _par(C.cylinder((0, 0, 0.24), r=0.19, r2=0.26, depth=0.48, mat=mp, bevel=0.03, sub=1, verts=20), root)
    _par(C.cylinder((0, 0, 0.47), r=0.265, depth=0.06, mat=mp, bevel=0.02, sub=0, verts=20), root)
    _par(C.cylinder((0, 0, 0.44), r=0.23, depth=0.04, mat=ms, bevel=0.01, sub=0, verts=16), root)
    for i in range(7):
        a = i * (2 * math.pi / 7.0)
        lf = _par(C.sphere((math.cos(a) * 0.16, math.sin(a) * 0.16, 0.66 + (i % 2) * 0.10), 0.16, ml, seg=12), root)
        lf.scale = (0.72, 1.35, 0.36)
        lf.rotation_euler = (math.radians(38), 0, a + math.pi / 2)
    _par(C.sphere((0, 0, 0.78), 0.14, ml, seg=12), root).scale = (0.65, 1.25, 0.40)
    return root


def prop_mug(C, loc=(0, 0, 0), color=(0.96, 0.94, 0.90), liquid_color=(0.30, 0.17, 0.10), s=1.0, parent=None):
    """Xícara com pires, alça e líquido."""
    root = _emp(loc, parent=parent, name='mug')
    root.scale = (s, s, s)
    mc = C.clay('mug_cer', color, rough=0.35, coat=0.35)
    ml = C.clay('mug_liq', liquid_color, rough=0.18, coat=0.6)
    _par(C.cylinder((0, 0, 0.025), r=0.20, r2=0.26, depth=0.05, mat=mc, bevel=0.015, sub=0, verts=24), root)
    _par(C.cylinder((0, 0, 0.19), r=0.13, r2=0.155, depth=0.28, mat=mc, bevel=0.02, sub=1, verts=24), root)
    _par(C.cylinder((0, 0, 0.31), r=0.14, depth=0.03, mat=ml, bevel=0.005, sub=0, verts=20), root)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.09, minor_radius=0.022, location=(0.16, 0, 0.19),
                                     rotation=(math.radians(90), 0, 0))
    h = bpy.context.object; C.assign(h, mc); C.smooth(h, sub=1); _par(h, root)
    return root


def prop_mirror(C, loc=(0, 0, 0), radius=1.05, frame_color=(0.86, 0.89, 0.94), led_color=(0.76, 0.94, 1.0), parent=None):
    """Espelho redondo com aro metálico e halo LED luminoso."""
    root = _emp(loc, parent=parent, name='mirror')
    mf = _mat_metal(C, 'mir_frame', frame_color, rough=0.22, metallic=0.85)
    mg = _mat_glass(C, 'mir_glass', (0.78, 0.92, 0.98), alpha=0.55)
    ml = _mat_emit(C, 'mir_led', led_color, strength=2.6)
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=0.07, location=(0, 0, 0),
                                     rotation=(math.radians(90), 0, 0))
    fr = bpy.context.object; C.assign(fr, mf); C.smooth(fr, sub=1); _par(fr, root)
    bpy.ops.mesh.primitive_torus_add(major_radius=radius - 0.08, minor_radius=0.032, location=(0, -0.04, 0),
                                     rotation=(math.radians(90), 0, 0))
    led = bpy.context.object; C.assign(led, ml); C.smooth(led, sub=1); _par(led, root)
    disc = _par(C.cylinder((0, 0.02, 0), r=radius - 0.06, depth=0.04, mat=mg, bevel=0.01, sub=0,
                           verts=32, rot=(math.radians(90), 0, 0)), root)
    disc.visible_shadow = False
    return root


def prop_toothbrush(C, loc=(0, 0, 0), rot=(0, 0, 0), color=(0.20, 0.62, 0.96), s=1.0, parent=None):
    """Escova de dente 3D detalhada com cabo ergonômico e cerdas agrupadas."""
    root = _emp(loc, rot=rot, parent=parent, name='toothbrush')
    root.scale = (s, s, s)
    mb = _mat_tex(C, 'tb_body', color, rough=0.38, coat=0.3)
    mw = C.clay('tb_white', (0.97, 0.97, 0.98), rough=0.55)
    mr = C.clay('tb_rubber', (0.14, 0.34, 0.62), rough=0.82)
    _par(C.cube((0, 0, 0.0), (0.065, 0.055, 0.55), mb, bevel=0.04, sub=1), root)
    _par(C.cube((0, -0.04, -0.05), (0.048, 0.025, 0.24), mr, bevel=0.018, sub=0), root)
    _par(C.cube((0, 0, 0.62), (0.042, 0.040, 0.22), mb, bevel=0.025, sub=1), root)
    _par(C.cube((0, -0.015, 0.88), (0.072, 0.045, 0.16), mb, bevel=0.03, sub=1), root)
    bristles = []
    for rz in range(5):
        for rx in (-0.035, 0.0, 0.035):
            bz = 0.77 + rz * 0.055
            col = mw if (rz % 2 == 0) else C.clay('tb_br_accent', (0.35, 0.84, 0.96), rough=0.6)
            bristles.append(_par(C.cylinder((rx, -0.105, bz), r=0.017, depth=0.14, mat=col, bevel=0.008, sub=0,
                                            verts=10, rot=(math.radians(90), 0, 0)), root))
    return root


def prop_toothpick(C, loc=(0, 0, 0), rot=(0, 0, 0), s=1.0, parent=None):
    """Palito de madeira chanfrado (bom para cenas de mito/jeito errado)."""
    root = _emp(loc, rot=rot, parent=parent, name='toothpick')
    root.scale = (s, s, s)
    mw = _mat_wood(C, 'tp_wood', (0.86, 0.72, 0.50), (0.72, 0.56, 0.34), scale=9.0)
    _par(C.cylinder((0, 0, 0.0), r=0.045, depth=0.72, mat=mw, bevel=0.005, sub=0, verts=12), root)
    _par(C.cylinder((0, 0, 0.54), r=0.045, r2=0.004, depth=0.36, mat=mw, bevel=0.0, sub=0, verts=12), root)
    _par(C.cylinder((0, 0, -0.54), r=0.004, r2=0.045, depth=0.36, mat=mw, bevel=0.0, sub=0, verts=12), root)
    return root


def prop_gear(C, loc=(0, 0, 0), radius=0.45, teeth=10, depth=0.14, color=(0.82, 0.85, 0.90), rot=(math.radians(90), 0, 0), parent=None):
    """Engrenagem mecânica 3D com dentes chanfrados e furo central."""
    root = _emp(loc, rot=rot, parent=parent, name='gear')
    mm = _mat_metal(C, 'gear_m', color, rough=0.22, metallic=0.88)
    md = _mat_metal(C, 'gear_hub', (0.28, 0.32, 0.40), rough=0.35, metallic=0.75)
    _par(C.cylinder((0, 0, 0), r=radius, depth=depth, mat=mm, bevel=0.015, sub=0, verts=max(20, teeth * 2)), root)
    _par(C.cylinder((0, 0, 0), r=radius * 0.34, depth=depth * 1.18, mat=md, bevel=0.015, sub=0, verts=16), root)
    for i in range(teeth):
        a = i * (2 * math.pi / teeth)
        tx = math.cos(a) * (radius + radius * 0.14)
        ty = math.sin(a) * (radius + radius * 0.14)
        t = _par(C.cube((tx, ty, 0), (radius * 0.16, radius * 0.12, depth * 0.46), mm, bevel=0.01, sub=0), root)
        t.rotation_euler = (0, 0, a)
    return root


def prop_piston_pump(C, loc=(0, 0, 0), f0=1, f1=60, cycles=6, s=1.0, parent=None):
    """Conjunto motor + bobina de cobre + came excêntrico + pistão alternativo animado."""
    root = _emp(loc, parent=parent, name='piston_pump')
    root.scale = (s, s, s)
    m_cu = _mat_metal(C, 'pump_cu', (0.90, 0.52, 0.24), rough=0.26, metallic=0.92)
    m_st = _mat_metal(C, 'pump_st', (0.80, 0.84, 0.90), rough=0.20, metallic=0.90)
    m_dk = _mat_tex(C, 'pump_dk', (0.16, 0.20, 0.28), rough=0.45)
    m_gl = _mat_glass(C, 'pump_gl', (0.76, 0.92, 1.0), alpha=0.26)
    m_wt = _mat_emit(C, 'pump_wt', (0.28, 0.82, 1.0), strength=1.1)

    # Motor e bobina de cobre
    _par(C.cylinder((-0.65, 0, -0.35), r=0.38, depth=0.68, mat=m_dk, bevel=0.03, sub=1, verts=24,
                    rot=(0, math.radians(90), 0)), root)
    for ox in (-0.82, -0.65, -0.48):
        _par(C.cylinder((ox, 0, -0.35), r=0.395, depth=0.09, mat=m_cu, bevel=0.01, sub=0, verts=24,
                        rot=(0, math.radians(90), 0)), root)
    # Roda excêntrica / came
    cam = prop_gear(C, (-0.12, -0.05, -0.35), radius=0.32, teeth=8, depth=0.14, color=(0.86, 0.88, 0.92), parent=root)
    C.spin(cam, f0, f1, cycles, axis=2)

    # Câmara cilíndrica translúcida do pistão
    cyl = _par(C.cylinder((0.55, 0, 0.15), r=0.30, depth=1.05, mat=m_gl, bevel=0.02, sub=0, verts=24), root)
    cyl.visible_shadow = False
    _par(C.cylinder((0.55, 0, 0.72), r=0.34, depth=0.10, mat=m_st, bevel=0.02, sub=0, verts=24), root)
    _par(C.cylinder((0.55, 0, -0.38), r=0.34, depth=0.08, mat=m_st, bevel=0.02, sub=0, verts=24), root)

    # Pistão móvel + bloco de água comprimida
    piston = _emp((0.55, 0, 0.02), parent=root, name='piston_head')
    _par(C.cylinder((0, 0, 0), r=0.25, depth=0.16, mat=m_st, bevel=0.02, sub=0, verts=20), piston)
    _par(C.cylinder((0, 0, -0.35), r=0.065, depth=0.68, mat=m_dk, bevel=0.01, sub=0, verts=14), piston)
    water = _par(C.cylinder((0.55, 0, 0.42), r=0.24, depth=0.45, mat=m_wt, bevel=0.01, sub=0, verts=20), root)

    steps = max(6, cycles * 4)
    for i in range(steps + 1):
        u = i / float(steps)
        f = round(f0 + (f1 - f0) * u)
        ang = u * cycles * 2.0 * math.pi
        z_off = math.sin(ang) * 0.22
        C.key(piston, 'location', f, (0.55, 0, 0.02 + z_off))
        C.key(water, 'scale', f, (1.0, 1.0, max(0.35, 1.0 - z_off * 2.2)))
    return dict(root=root, cam=cam, piston=piston, water=water)


def prop_heart_3d(C, loc=(0, 0, 0), color=(0.96, 0.20, 0.34), s=1.0, parent=None):
    """Coração 3D esculpido (curva Bezier extrudada + bisel, não 3 bolinhas!)."""
    pts = [
        (0.0, -0.58),
        (0.62, -0.05),
        (0.66, 0.42),
        (0.32, 0.62),
        (0.0, 0.34),
        (-0.32, 0.62),
        (-0.66, 0.42),
        (-0.62, -0.05),
    ]
    cu = bpy.data.curves.new('heart_curve', 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = 0.16
    cu.bevel_depth = 0.08
    cu.bevel_resolution = 4
    sp = cu.splines.new('BEZIER')
    sp.use_cyclic_u = True
    sp.bezier_points.add(len(pts) - 1)
    for bp, (x, y) in zip(sp.bezier_points, pts):
        bp.co = (x, y, 0.0)
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('heart3d', cu)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (math.radians(90), 0, 0)
    o.scale = (s, s, s)
    cu.materials.append(C.clay('heart_mat', color, rough=0.28, coat=0.5, emission=0.18))
    if parent:
        o.parent = parent
    return o


def prop_sweat_drop(C, loc=(0, 0, 0), color=(0.35, 0.80, 1.0), s=1.0, parent=None):
    """Gota de suor/água esculpida."""
    root = _emp(loc, parent=parent, name='sweat_drop')
    root.scale = (s, s, s)
    mw = C.clay('sw_mat', color, rough=0.14, coat=0.9, emission=0.12)
    _par(C.sphere((0, 0, 0), 0.11, mw, seg=14), root)
    _par(C.cylinder((0, 0, 0.11), r=0.105, r2=0.008, depth=0.19, mat=mw, bevel=0.0, sub=0, verts=14), root)
    return root


def prop_stink_waves(C, loc=(0, 0, 0), f0=1, f1=60, color=(0.56, 0.78, 0.24), count=3, s=1.0, parent=None):
    """Ondinhas sinuosas sutis de hálito/odor subindo e oscilando."""
    root = _emp(loc, parent=parent, name='stink_waves')
    root.scale = (s, s, s)
    mw = C.clay('stink_mat', color, rough=0.45, alpha=0.80, emission=0.25)
    waves = []
    for i in range(count):
        ox = (i - (count - 1) / 2.0) * 0.24
        pts = [(ox, 0, 0.0), (ox + 0.08, 0, 0.24), (ox - 0.08, 0, 0.48), (ox + 0.05, 0, 0.72)]
        w = C.fiber_tube(pts, radius=0.032, mat=mw, name=f'stink_{i}')
        w.parent = root
        C.key(w, 'location', f0, (0, 0, -0.05))
        C.key(w, 'location', f1, (0.04 if i % 2 else -0.04, 0, 0.58), ease=True)
        waves.append(w)
    return root


def prop_sparkles(C, loc=(0, 0, 0), count=5, spread=0.85, color=(1.0, 0.90, 0.30), f0=1, f1=45, seed=11, parent=None):
    """Estrelinhas/brilhos 3D estilizados (octaedros alongados)."""
    rnd = random.Random(seed)
    root = _emp(loc, parent=parent, name='sparkles')
    ms = _mat_emit(C, 'spark_mat', color, strength=2.8)
    for i in range(count):
        p = (rnd.uniform(-spread, spread), rnd.uniform(-0.25, 0.25), rnd.uniform(-spread * 0.7, spread * 0.7))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.06, 0.12), location=p)
        o = bpy.context.object; o.scale = (0.55, 0.55, 1.55); C.assign(o, ms); _par(o, root)
        st = f0 + i * 3
        C.key(o, 'scale', max(1, st - 1), (0.001, 0.001, 0.001))
        C.key(o, 'scale', st + 5, (0.65, 0.65, 1.85), ease=True)
        C.key(o, 'scale', min(f1, st + 14), (0.35, 0.35, 1.1), ease=True)
        C.spin(o, f0, f1, 0.6, axis=2)
    return root


# ------------------------------------------------------------------ infográficos e mecânica 3D
def gauge_3d(C, loc, val0=0.15, val1=0.92, f0=1, f1=45, radius=0.9, rot=(0, 0, 0), parent=None):
    """Medidor semicircular chanfrado 3D com faixas de cor e ponteiro animado."""
    root = _emp(loc, rot=rot, parent=parent, name='gauge_3d')
    m_rim = _mat_metal(C, 'g_rim', (0.85, 0.88, 0.92), rough=0.22, metallic=0.82)
    m_bg = C.clay('g_bg', (0.10, 0.14, 0.22), rough=0.55)
    m_nd = _mat_emit(C, 'g_nd', (1.0, 0.96, 0.90), strength=1.4)
    # Base circular traseira
    _par(C.cylinder((0, 0.06, 0), r=radius * 1.08, depth=0.10, mat=m_rim, bevel=0.025, sub=0, verts=32,
                    rot=(math.radians(90), 0, 0)), root)
    _par(C.cylinder((0, 0.01, 0), r=radius * 0.98, depth=0.06, mat=m_bg, bevel=0.015, sub=0, verts=32,
                    rot=(math.radians(90), 0, 0)), root)
    # Segmentos coloridos (azul -> verde -> âmbar -> vermelho)
    seg_cols = [(0.16, 0.72, 0.98), (0.18, 0.84, 0.50), (0.98, 0.74, 0.18), (0.96, 0.26, 0.24)]
    for i, col in enumerate(seg_cols):
        ms = _mat_emit(C, f'g_seg_{i}', col, strength=1.6)
        for j in range(3):
            u = (i * 3 + j + 0.5) / 12.0
            a = math.pi * (1.0 - u)
            px = math.cos(a) * radius * 0.76
            pz = math.sin(a) * radius * 0.76
            dot = _par(C.cube((px, -0.05, pz), (radius * 0.11, 0.04, radius * 0.065), ms, bevel=0.015, sub=0), root)
            dot.rotation_euler = (0, -a, 0)
    # Ponteiro articulado + cubo central
    needle = _emp((0, -0.09, 0), parent=root, name='gauge_needle')
    _par(C.cube((radius * 0.34, 0, 0), (radius * 0.36, 0.028, 0.042), m_nd, bevel=0.01, sub=0), needle)
    _par(C.cylinder((0, -0.11, 0), r=radius * 0.13, depth=0.08, mat=m_rim, bevel=0.02, sub=0, verts=16,
                    rot=(math.radians(90), 0, 0)), root)
    # Animar ponteiro: 0.0 -> esquerda (pi), 1.0 -> direita (0)
    a0 = math.pi * (1.0 - max(0.0, min(1.0, val0)))
    a1 = math.pi * (1.0 - max(0.0, min(1.0, val1)))
    C.key(needle, 'rotation_euler', f0, (0, -a0, 0), ease=True)
    C.key(needle, 'rotation_euler', f1, (0, -a1, 0), ease=True)
    return dict(root=root, needle=needle)


def timer_3d(C, loc, f0=1, f1=60, sweeps=1.0, radius=0.85, parent=None):
    """Cronômetro 3D detalhado com aro metálico, botão superior e 12 marcadores."""
    root = _emp(loc, parent=parent, name='timer_3d')
    m_rim = _mat_metal(C, 'tm_rim', (0.18, 0.24, 0.34), rough=0.28, metallic=0.65)
    m_face = C.clay('tm_face', (0.96, 0.98, 1.0), rough=0.35)
    m_btn = _mat_emit(C, 'tm_btn', (1.0, 0.78, 0.16), strength=0.8)
    m_hand = _mat_emit(C, 'tm_hand', (0.96, 0.24, 0.20), strength=1.2)
    _par(C.cylinder((0, 0.05, 0), r=radius, depth=0.22, mat=m_rim, bevel=0.04, sub=1, verts=32,
                    rot=(math.radians(90), 0, 0)), root)
    _par(C.cylinder((0, -0.05, 0), r=radius * 0.86, depth=0.05, mat=m_face, bevel=0.01, sub=0, verts=32,
                    rot=(math.radians(90), 0, 0)), root)
    _par(C.cylinder((0, 0.02, radius * 1.12), r=radius * 0.18, depth=0.20, mat=m_btn, bevel=0.025, sub=0, verts=16), root)
    for i in range(12):
        a = i * (2 * math.pi / 12.0)
        _par(C.sphere((math.sin(a) * radius * 0.72, -0.09, math.cos(a) * radius * 0.72),
                      radius * (0.055 if i % 3 == 0 else 0.036), m_rim, seg=10), root)
    hand = _emp((0, -0.11, 0), parent=root, name='timer_hand')
    _par(C.cube((0, 0, radius * 0.30), (0.038, 0.025, radius * 0.32), m_hand, bevel=0.01, sub=0), hand)
    _par(C.sphere((0, -0.12, 0), radius * 0.09, m_rim, seg=12), root)
    C.key(hand, 'rotation_euler', f0, (0, 0, 0))
    C.key(hand, 'rotation_euler', f1, (0, sweeps * 2 * math.pi, 0))
    return dict(root=root, hand=hand)


def progress_bar_3d(C, loc, val0=0.1, val1=1.0, f0=1, f1=45, width=2.4, color=(0.18, 0.78, 0.96), parent=None):
    """Barra de progresso 3D chanfrada com preenchimento emissivo."""
    root = _emp(loc, parent=parent, name='progress_bar_3d')
    m_bg = C.clay('pb_bg', (0.14, 0.18, 0.28), rough=0.55)
    m_rim = _mat_metal(C, 'pb_rim', (0.86, 0.90, 0.95), rough=0.25, metallic=0.6)
    m_fl = _mat_emit(C, 'pb_fill', color, strength=2.2)
    _par(C.cube((0, 0.04, 0), (width / 2 + 0.08, 0.08, 0.22), m_rim, bevel=0.06, sub=0), root)
    _par(C.cube((0, 0.0, 0), (width / 2, 0.06, 0.15), m_bg, bevel=0.04, sub=0), root)
    fill_piv = _emp((-width / 2, -0.05, 0), parent=root, name='pb_pivot')
    _par(C.cube((width / 2, 0, 0), (width / 2, 0.05, 0.12), m_fl, bevel=0.03, sub=0), fill_piv)
    C.key(fill_piv, 'scale', f0, (max(0.02, val0), 1.0, 1.0), ease=True)
    C.key(fill_piv, 'scale', f1, (max(0.02, val1), 1.0, 1.0), ease=True)
    return dict(root=root, fill=fill_piv)


def badge_check_3d(C, loc, radius=0.52, parent=None):
    """Placa circular 3D chanfrada verde com símbolo ✓ branco em alto-relevo."""
    root = _emp(loc, parent=parent, name='badge_check_3d')
    m_g = _mat_emit(C, 'bc_green', (0.18, 0.80, 0.42), strength=0.65)
    m_w = _mat_emit(C, 'bc_white', (0.98, 0.99, 1.0), strength=1.1)
    _par(C.cylinder((0, 0.04, 0), r=radius, depth=0.14, mat=m_w, bevel=0.035, sub=1, verts=28,
                    rot=(math.radians(90), 0, 0)), root)
    _par(C.cylinder((0, -0.02, 0), r=radius * 0.84, depth=0.08, mat=m_g, bevel=0.02, sub=0, verts=28,
                    rot=(math.radians(90), 0, 0)), root)
    a = _par(C.cube((-radius * 0.22, -0.09, -radius * 0.04), (radius * 0.24, 0.04, radius * 0.09), m_w, bevel=0.02, sub=0), root)
    a.rotation_euler = (0, math.radians(42), 0)
    b = _par(C.cube((radius * 0.16, -0.09, radius * 0.06), (radius * 0.42, 0.04, radius * 0.09), m_w, bevel=0.02, sub=0), root)
    b.rotation_euler = (0, math.radians(-46), 0)
    return root


def badge_x_3d(C, loc, radius=0.52, parent=None):
    """Placa circular 3D chanfrada vermelha com símbolo ✕ branco em alto-relevo."""
    root = _emp(loc, parent=parent, name='badge_x_3d')
    m_r = _mat_emit(C, 'bx_red', (0.94, 0.24, 0.22), strength=0.75)
    m_w = _mat_emit(C, 'bx_white', (0.98, 0.99, 1.0), strength=1.1)
    _par(C.cylinder((0, 0.04, 0), r=radius, depth=0.14, mat=m_w, bevel=0.035, sub=1, verts=28,
                    rot=(math.radians(90), 0, 0)), root)
    _par(C.cylinder((0, -0.02, 0), r=radius * 0.84, depth=0.08, mat=m_r, bevel=0.02, sub=0, verts=28,
                    rot=(math.radians(90), 0, 0)), root)
    for ang in (45, -45):
        bar = _par(C.cube((0, -0.09, 0), (radius * 0.48, 0.04, radius * 0.095), m_w, bevel=0.02, sub=0), root)
        bar.rotation_euler = (0, math.radians(ang), 0)
    return root


def magnifier_ring_3d(C, loc, radius=1.35, color=(0.18, 0.78, 0.98), with_handle=True, parent=None):
    """Anel de lupa/HUD 3D brilhante para destacar cortes transversais e mecanismos."""
    root = _emp(loc, parent=parent, name='magnifier_ring')
    m_m = _mat_metal(C, 'mag_metal', (0.86, 0.90, 0.95), rough=0.18, metallic=0.90)
    m_e = _mat_emit(C, 'mag_emit', color, strength=2.6)
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=0.075, location=(0, 0, 0),
                                     rotation=(math.radians(90), 0, 0))
    outer = bpy.context.object; C.assign(outer, m_m); C.smooth(outer, sub=1); _par(outer, root)
    bpy.ops.mesh.primitive_torus_add(major_radius=radius - 0.07, minor_radius=0.032, location=(0, -0.03, 0),
                                     rotation=(math.radians(90), 0, 0))
    glow = bpy.context.object; C.assign(glow, m_e); C.smooth(glow, sub=1); _par(glow, root)
    if with_handle:
        h = _par(C.cylinder((radius * 0.88, 0, -radius * 0.88), r=0.095, depth=1.05, mat=m_m, bevel=0.02, sub=0,
                            verts=16, rot=(0, math.radians(-45), 0)), root)
        _par(C.cylinder((radius * 1.18, 0, -radius * 1.18), r=0.115, depth=0.45, mat=m_e, bevel=0.02, sub=0,
                        verts=16, rot=(0, math.radians(-45), 0)), root)
        return dict(root=root, handle=h)
    return root


def split_divider_3d(C, x=0.0, height=6.2, color=(0.98, 0.80, 0.20), parent=None):
    """Divisória vertical 3D com medalhão central para comparações Antes x Depois / Errado x Certo."""
    root = _emp((x, -0.35, 1.8), parent=parent, name='split_divider')
    mw = _mat_emit(C, 'div_white', (0.98, 0.99, 1.0), strength=1.5)
    mc = _mat_emit(C, 'div_badge', color, strength=1.8)
    _par(C.cube((0, 0, 0), (0.045, 0.045, height / 2), mw, bevel=0.015, sub=0), root)
    _par(C.cylinder((0, -0.04, 0), r=0.38, depth=0.09, mat=mc, bevel=0.03, sub=1, verts=24,
                    rot=(math.radians(90), 0, 0)), root)
    return root


def cutaway_slab_3d(C, layers, width=6.0, depth=2.6, top_z=0.0, parent=None):
    """Bloco em corte transversal em camadas horizontais empilhadas para baixo a partir de top_z.
    layers = [(thickness, color_rgb, rough, name), ...]"""
    root = _emp((0, 0, 0), parent=parent, name='cutaway_slab')
    z_cur = top_z
    objs = []
    for i, item in enumerate(layers):
        th, col = item[0], item[1]
        rgh = item[2] if len(item) > 2 else 0.72
        nm = item[3] if len(item) > 3 else f'layer_{i}'
        mat = _mat_tex(C, f'cw_{nm}', col, rough=rgh, bump_scale=22.0, bump_strength=0.04)
        o = _par(C.cube((0, depth / 2, z_cur - th / 2), (width / 2, depth / 2, th / 2), mat, bevel=0.03, sub=0, name=nm), root)
        objs.append(o)
        z_cur -= th
    return dict(root=root, layers=objs, bottom_z=z_cur)


def water_jet_3d(C, p0, p1, f0, f1, pulses=8, radius=0.075, color=(0.30, 0.86, 1.0), parent=None):
    """Jato d'água pulsado animado com núcleo translúcido, pulsos viajando e gotas de respingo."""
    root = _emp((0, 0, 0), parent=parent, name='water_jet')
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    length = max(0.05, diff.length)
    mid = v0.lerp(v1, 0.5)
    quat = diff.normalized().to_track_quat('Z', 'Y')
    m_core = _mat_emit(C, 'wj_core', (0.72, 0.96, 1.0), strength=2.6)
    m_ring = _mat_emit(C, 'wj_ring', color, strength=3.4)
    core = _par(C.cylinder(tuple(mid), r=radius * 0.58, r2=radius * 0.86, depth=length, mat=m_core,
                           bevel=0.0, sub=0, verts=16, rot=tuple(quat.to_euler())), root)
    core.visible_shadow = False
    C.key(core, 'scale', max(1, f0 - 1), (0.001, 0.001, 0.001))
    C.key(core, 'scale', f0 + 3, (1.0, 1.0, 1.0), ease=True)
    span = max(4, f1 - f0)
    for i in range(pulses):
        st = f0 + int(i * span / max(1, pulses))
        en = min(f1, st + max(6, span // max(2, pulses // 2)))
        sp = _par(C.sphere(tuple(v0), radius * 1.45, m_ring, seg=12), root)
        sp.visible_shadow = False
        C.key(sp, 'location', max(1, st - 1), tuple(v0))
        C.key(sp, 'scale', max(1, st - 1), (0.001, 0.001, 0.001))
        C.key(sp, 'scale', st + 2, (1.0, 1.0, 1.35))
        C.key(sp, 'location', en, tuple(v1))
        C.key(sp, 'scale', en, (1.25, 1.25, 0.75))
        C.key(sp, 'scale', min(f1 + 1, en + 2), (0.001, 0.001, 0.001))
    # Respingo no ponto de impacto
    particle_burst_3d(C, tuple(v1), count=10, kind='droplet', f0=f0 + 4, f1=f1, spread=0.55, seed=19, parent=root)
    return root


def particle_burst_3d(C, loc, count=14, kind='sparkle', f0=1, f1=30, spread=1.0, seed=7, parent=None):
    """Partículas 3D estilizadas: sparkle, droplet, bubble, confetti ou plaque."""
    rnd = random.Random(seed)
    root = _emp(loc, parent=parent, name=f'burst_{kind}')
    palette = {
        'sparkle': _mat_emit(C, 'pb_sp', (1.0, 0.90, 0.34), strength=2.8),
        'droplet': _mat_emit(C, 'pb_dr', (0.34, 0.86, 1.0), strength=1.5),
        'bubble': _mat_glass(C, 'pb_bb', (0.82, 0.96, 1.0), alpha=0.45),
        'confetti': None,
        'plaque': _mat_tex(C, 'pb_pl', (0.84, 0.74, 0.30), rough=0.82),
    }
    conf_cols = [(0.18, 0.78, 0.96), (0.98, 0.78, 0.16), (0.24, 0.84, 0.48), (0.96, 0.32, 0.42)]
    for i in range(count):
        m = palette[kind] or _mat_emit(C, f'pb_cf_{i % 4}', conf_cols[i % 4], strength=0.7)
        p0 = (rnd.uniform(-0.18, 0.18), rnd.uniform(-0.14, 0.14), rnd.uniform(-0.18, 0.18))
        dx, dy, dz = rnd.uniform(-spread, spread), rnd.uniform(-0.3, 0.3), rnd.uniform(-spread * 0.4, spread * 1.1)
        if kind == 'confetti':
            o = _par(C.cube(p0, (0.08, 0.018, 0.055), m, bevel=0.008, sub=0), root)
        elif kind == 'plaque':
            o = _par(C.fuzzy_pill(p0, rnd.uniform(0.08, 0.14), m, seed=seed * 30 + i), root)
        elif kind == 'sparkle':
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.07, 0.12), location=p0)
            o = bpy.context.object; o.scale = (0.55, 0.55, 1.45); C.assign(o, m); _par(o, root)
        else:
            o = _par(C.sphere(p0, rnd.uniform(0.055, 0.115), m, seg=12), root)
            o.visible_shadow = False
        st = f0 + (i % 5) * 2
        C.key(o, 'scale', max(1, st - 1), (0.001, 0.001, 0.001))
        C.key(o, 'scale', st + 3, tuple(o.scale), ease=True)
        C.key(o, 'location', st, p0)
        C.key(o, 'location', f1, (p0[0] + dx, p0[1] + dy, p0[2] + dz), ease=True)
        if kind in ('confetti', 'sparkle'):
            C.spin(o, st, f1, 0.8 + (i % 3) * 0.4, axis=2)
    return root


# ------------------------------------------------------------------ ambientes completos (≥ 6 elementos)
def env_bathroom(C, accent=(0.18, 0.72, 0.90), floor_z=0.0):
    """Banheiro limpo e detalhado: azulejos, bancada mármore, pia, torneira cromada,
    espelho LED, copo com escovas, saboneteira pump, toalhas enroladas e planta."""
    root = _emp((0, 0, floor_z), name='env_bathroom')
    mt = _mat_tile(C, 'bath_tile', (0.89, 0.96, 0.99), (0.70, 0.82, 0.88), scale=5.5)
    mf = _mat_wood(C, 'bath_floor', (0.72, 0.56, 0.42), (0.58, 0.42, 0.30), scale=5.0)
    mb = _mat_tex(C, 'bath_bench', (0.94, 0.95, 0.97), rough=0.25, coat=0.45)
    mc = _mat_tex(C, 'bath_cab', (0.20, 0.42, 0.56), rough=0.62)
    mm = _mat_metal(C, 'bath_chrome', (0.88, 0.90, 0.94), rough=0.14, metallic=0.92)
    mw = C.clay('bath_white', (0.97, 0.98, 0.99), rough=0.22, coat=0.55)
    ma = _mat_tex(C, 'bath_accent', accent, rough=0.50)

    # Piso + parede de azulejos + rodapé
    _par(C.cube((0, 0.5, -0.05), (9.0, 7.0, 0.05), mf, bevel=0.0, sub=0), root)
    _par(C.cube((0, 2.35, 3.6), (9.0, 0.14, 3.9), mt, bevel=0.0, sub=0), root)
    _par(C.cube((0, 2.18, 0.16), (9.0, 0.06, 0.16), mb, bevel=0.02, sub=0), root)

    # Balcão + bancada + cuba cerâmica
    _par(C.cube((0, 1.48, 0.72), (3.1, 0.68, 0.72), mc, bevel=0.04, sub=0), root)
    _par(C.cube((0, 1.42, 1.50), (3.3, 0.78, 0.08), mb, bevel=0.03, sub=1), root)
    _par(C.cylinder((0, 1.32, 1.62), r=0.58, r2=0.66, depth=0.18, mat=mw, bevel=0.03, sub=1, verts=28), root)
    # Torneira cromada curva + registros
    _par(C.cylinder((0, 1.82, 1.84), r=0.065, depth=0.56, mat=mm, bevel=0.01, sub=0, verts=16), root)
    _par(C.cylinder((0, 1.58, 2.08), r=0.052, depth=0.48, mat=mm, bevel=0.01, sub=0, verts=16,
                    rot=(math.radians(90), 0, 0)), root)
    _par(C.cylinder((0, 1.35, 2.00), r=0.045, depth=0.14, mat=mm, bevel=0.008, sub=0, verts=14), root)
    for sx in (-0.28, 0.28):
        _par(C.cylinder((sx, 1.82, 1.65), r=0.055, depth=0.14, mat=mm, bevel=0.01, sub=0, verts=14), root)

    # Espelho redondo LED + prateleira lateral
    prop_mirror(C, (0, 2.18, 3.25), radius=1.08, led_color=(0.74, 0.94, 1.0), parent=root)
    _par(C.cube((-2.05, 2.00, 2.85), (0.68, 0.18, 0.05), mb, bevel=0.015, sub=0), root)
    # Toalhas enroladas na prateleira
    for idx, tz in enumerate((2.98, 3.16)):
        _par(C.cylinder((-2.05 + idx * 0.12, 2.00, tz), r=0.10, depth=0.58, mat=ma if idx else mw,
                        bevel=0.03, sub=1, verts=16, rot=(0, math.radians(90), 0)), root)

    # Copo com escovas na bancada + saboneteira pump + planta
    _par(C.cylinder((1.35, 1.38, 1.72), r=0.14, depth=0.28, mat=mw, bevel=0.02, sub=0, verts=18), root)
    prop_toothbrush(C, (1.30, 1.38, 1.85), rot=(0, math.radians(12), 0), color=accent, s=0.34, parent=root)
    prop_toothbrush(C, (1.40, 1.40, 1.85), rot=(0, math.radians(-10), 0), color=(0.95, 0.42, 0.48), s=0.34, parent=root)
    _par(C.cylinder((-1.32, 1.38, 1.76), r=0.14, depth=0.36, mat=ma, bevel=0.03, sub=1, verts=18), root)
    _par(C.cylinder((-1.32, 1.38, 2.02), r=0.04, depth=0.18, mat=mm, bevel=0.008, sub=0, verts=12), root)
    _par(C.cube((-1.32, 1.28, 2.09), (0.04, 0.11, 0.025), mm, bevel=0.01, sub=0), root)
    prop_plant(C, (2.35, 1.45, 1.58), s=0.72, pot_color=(0.94, 0.94, 0.96), parent=root)
    return root


def env_cafe_date(C, floor_z=0.0):
    """Cenário de café/bistrô aconchegante para cenas de encontro e reação social."""
    root = _emp((0, 0, floor_z), name='env_cafe_date')
    mw_dark = _mat_wood(C, 'cafe_slat', (0.36, 0.22, 0.14), (0.24, 0.14, 0.09), scale=7.0)
    m_wall = _mat_tex(C, 'cafe_wall', (0.20, 0.18, 0.26), rough=0.84)
    m_floor = _mat_wood(C, 'cafe_floor', (0.44, 0.30, 0.20), (0.34, 0.22, 0.14), scale=4.5)
    m_cloth = _mat_tex(C, 'cafe_cloth', (0.94, 0.88, 0.80), rough=0.88)
    m_gold = _mat_metal(C, 'cafe_gold', (0.92, 0.72, 0.34), rough=0.25, metallic=0.88)
    m_glow = _mat_emit(C, 'cafe_glow', (1.0, 0.80, 0.44), strength=3.4)
    m_art = _mat_tex(C, 'cafe_art', (0.86, 0.56, 0.36), rough=0.70)

    # Piso e parede com ripas verticais de madeira
    _par(C.cube((0, 0.5, -0.05), (9.0, 7.0, 0.05), m_floor, bevel=0.0, sub=0), root)
    _par(C.cube((0, 2.55, 3.6), (9.0, 0.15, 3.9), m_wall, bevel=0.0, sub=0), root)
    for i in range(-9, 10):
        _par(C.cube((i * 0.48, 2.38, 1.8), (0.12, 0.06, 1.9), mw_dark, bevel=0.015, sub=0), root)
    # Quadro decorativo dourado
    _par(C.cube((-1.95, 2.34, 3.45), (0.78, 0.05, 0.58), m_gold, bevel=0.02, sub=0), root)
    _par(C.cube((-1.95, 2.31, 3.45), (0.68, 0.04, 0.48), m_art, bevel=0.01, sub=0), root)
    # Luminárias pendentes quentes + bokeh ao fundo
    for lx in (-1.45, 1.45):
        _par(C.cylinder((lx, 1.45, 4.95), r=0.022, depth=1.6, mat=m_gold, bevel=0.0, sub=0, verts=8), root)
        _par(C.cylinder((lx, 1.45, 4.05), r=0.22, r2=0.34, depth=0.24, mat=m_gold, bevel=0.02, sub=0, verts=18), root)
        _par(C.sphere((lx, 1.45, 3.95), 0.14, m_glow, seg=12), root)
    for bx, bz, br in ((-2.4, 4.1, 0.16), (-0.7, 4.35, 0.12), (0.85, 4.2, 0.15), (2.25, 3.7, 0.14), (2.6, 4.5, 0.11)):
        b = _par(C.sphere((bx, 2.25, bz), br, m_glow, seg=10), root)
        b.visible_shadow = False

    # Mesa bistrô redonda no primeiro plano com toalha, 2 xícaras e velinha
    _par(C.cylinder((0, -0.58, 0.08), r=0.58, depth=0.08, mat=m_gold, bevel=0.02, sub=0, verts=24), root)
    _par(C.cylinder((0, -0.58, 0.68), r=0.08, depth=1.22, mat=m_gold, bevel=0.01, sub=0, verts=16), root)
    _par(C.cylinder((0, -0.58, 1.32), r=0.95, depth=0.08, mat=m_cloth, bevel=0.03, sub=1, verts=32), root)
    prop_mug(C, (-0.42, -0.52, 1.36), s=0.82, parent=root)
    prop_mug(C, (0.42, -0.52, 1.36), color=(0.98, 0.88, 0.90), s=0.82, parent=root)
    # Abajur/velinha quente de mesa
    _par(C.cylinder((0, -0.78, 1.44), r=0.085, depth=0.18, mat=m_gold, bevel=0.015, sub=0, verts=16), root)
    _par(C.sphere((0, -0.78, 1.58), 0.075, m_glow, seg=10), root)
    prop_plant(C, (2.35, 1.75, 0.0), s=1.35, pot_color=(0.82, 0.48, 0.34), parent=root)
    return root


def env_living_room(C, wall_rgb=(0.95, 0.91, 0.84), floor_z=0.0):
    """Sala de estar aconchegante: parede com rodapé, sofá, quadro, abajur, tapete e planta."""
    root = _emp((0, 0, floor_z), name='env_living_room')
    mw = _mat_tex(C, 'lr_wall', wall_rgb, rough=0.86)
    mf = _mat_wood(C, 'lr_floor', (0.70, 0.52, 0.36), (0.54, 0.38, 0.25), scale=4.5)
    mr = _mat_tex(C, 'lr_rug', (0.88, 0.82, 0.74), rough=0.92)
    ms = _mat_tex(C, 'lr_sofa', (0.28, 0.54, 0.62), rough=0.86)
    mc = _mat_tex(C, 'lr_cush', (0.95, 0.64, 0.34), rough=0.84)
    mg = _mat_emit(C, 'lr_lamp', (1.0, 0.86, 0.56), strength=2.6)
    m_wood = _mat_wood(C, 'lr_table', (0.48, 0.32, 0.20), (0.36, 0.22, 0.14), scale=6.0)

    _par(C.cube((0, 0.4, -0.05), (9.0, 7.0, 0.05), mf, bevel=0.0, sub=0), root)
    _par(C.cube((0, 0.1, 0.02), (2.9, 1.9, 0.02), mr, bevel=0.02, sub=0), root)
    _par(C.cube((0, 2.55, 3.6), (9.0, 0.15, 3.9), mw, bevel=0.0, sub=0), root)
    _par(C.cube((0, 2.38, 0.18), (9.0, 0.06, 0.18), C.clay('lr_base', (0.96, 0.96, 0.97), rough=0.6), bevel=0.015, sub=0), root)
    # Sofá estofado com almofadas
    _par(C.cube((0, 1.15, 0.44), (1.95, 0.78, 0.28), ms, bevel=0.14, sub=1), root)
    _par(C.cube((0, 1.72, 1.18), (1.95, 0.24, 0.58), ms, bevel=0.14, sub=1), root)
    for sx in (-1.92, 1.92):
        _par(C.cube((sx, 1.15, 0.82), (0.20, 0.80, 0.46), ms, bevel=0.12, sub=1), root)
    for cx in (-1.28, 1.28):
        cu = _par(C.cube((cx, 1.42, 1.05), (0.32, 0.12, 0.30), mc, bevel=0.09, sub=1), root)
        cu.rotation_euler = (math.radians(-14), 0, math.radians(10 if cx < 0 else -10))
    # Mesa lateral + abajur + quadro + planta
    _par(C.cylinder((-2.65, 1.25, 0.78), r=0.42, depth=0.08, mat=m_wood, bevel=0.02, sub=0, verts=20), root)
    _par(C.cylinder((-2.65, 1.25, 0.39), r=0.08, depth=0.78, mat=m_wood, bevel=0.01, sub=0, verts=12), root)
    _par(C.cylinder((-2.65, 1.25, 1.25), r=0.22, r2=0.15, depth=0.36, mat=mg, bevel=0.02, sub=0, verts=18), root)
    _par(C.cube((0.0, 2.36, 3.25), (1.10, 0.05, 0.72), m_wood, bevel=0.02, sub=0), root)
    _par(C.cube((0.0, 2.32, 3.25), (0.96, 0.04, 0.58), mc, bevel=0.01, sub=0), root)
    prop_plant(C, (2.55, 1.45, 0.0), s=1.25, parent=root)
    return root


def env_bedroom(C, floor_z=0.0):
    """Quarto aconchegante com cabeceira, cama, travesseiros, criado-mudo, abajur e planta."""
    root = _emp((0, 0, floor_z), name='env_bedroom')
    mw = _mat_tex(C, 'br_wall', (0.90, 0.92, 0.98), rough=0.88)
    mf = _mat_wood(C, 'br_floor', (0.68, 0.50, 0.35), (0.52, 0.36, 0.24), scale=4.5)
    mb = _mat_tex(C, 'br_bed', (0.28, 0.36, 0.56), rough=0.86)
    ms = _mat_tex(C, 'br_sheet', (0.96, 0.97, 0.99), rough=0.84)
    mp = _mat_tex(C, 'br_pil', (0.95, 0.76, 0.80), rough=0.86)
    mg = _mat_emit(C, 'br_lamp', (1.0, 0.88, 0.62), strength=2.6)
    m_wood = _mat_wood(C, 'br_wood', (0.54, 0.36, 0.22), (0.40, 0.26, 0.16), scale=6.0)

    _par(C.cube((0, 0.5, -0.05), (9.0, 7.0, 0.05), mf, bevel=0.0, sub=0), root)
    _par(C.cube((0, 2.55, 3.6), (9.0, 0.15, 3.9), mw, bevel=0.0, sub=0), root)
    _par(C.cube((0, 1.98, 1.45), (1.85, 0.14, 0.85), mb, bevel=0.10, sub=1), root)
    _par(C.cube((0, 0.95, 0.52), (1.75, 1.15, 0.42), ms, bevel=0.10, sub=1), root)
    _par(C.cube((0, 0.55, 0.66), (1.78, 0.65, 0.34), mb, bevel=0.10, sub=1), root)
    for px in (-0.72, 0.72):
        _par(C.cube((px, 1.56, 1.04), (0.56, 0.24, 0.16), mp, bevel=0.10, sub=1), root)
    _par(C.cube((-2.35, 1.55, 0.45), (0.45, 0.40, 0.45), m_wood, bevel=0.04, sub=0), root)
    _par(C.cylinder((-2.35, 1.55, 1.12), r=0.22, r2=0.14, depth=0.34, mat=mg, bevel=0.02, sub=0, verts=18), root)
    prop_plant(C, (2.35, 1.65, 0.0), s=1.15, parent=root)
    return root


def env_studio_stage(C, accent=(0.16, 0.72, 0.95), dark=False, nf=60):
    """Palco de estúdio hero com arco luminoso, pedestal chanfrado duplo, aro emissivo e formas flutuantes."""
    root = _emp((0, 0, 0), name='env_studio_stage')
    bg_col = (0.09, 0.13, 0.22) if dark else (0.88, 0.94, 0.99)
    ped_col = (0.14, 0.19, 0.30) if dark else (0.96, 0.98, 1.0)
    m_bg = _mat_tex(C, 'st_bg', bg_col, rough=0.88)
    m_ped = _mat_tex(C, 'st_ped', ped_col, rough=0.38, coat=0.35)
    m_acc = _mat_emit(C, 'st_acc', accent, strength=2.6)
    m_met = _mat_metal(C, 'st_met', (0.86, 0.90, 0.95), rough=0.18, metallic=0.90)

    # Chão + parede curva de fundo
    _par(C.cube((0, 1.0, -0.05), (12.0, 10.0, 0.05), m_bg, bevel=0.0, sub=0), root)
    _par(C.cube((0, 4.8, 4.2), (12.0, 0.15, 5.2), m_bg, bevel=0.0, sub=0), root)
    # Arco arquitetônico luminoso ao fundo (preenche o terço superior!)
    bpy.ops.mesh.primitive_torus_add(major_radius=3.15, minor_radius=0.10, location=(0, 3.6, 3.15),
                                     rotation=(math.radians(90), 0, 0))
    arch = bpy.context.object; C.assign(arch, m_acc); C.smooth(arch, sub=1); _par(arch, root)
    bpy.ops.mesh.primitive_torus_add(major_radius=3.65, minor_radius=0.055, location=(0, 3.9, 3.15),
                                     rotation=(math.radians(90), 0, 0))
    arch2 = bpy.context.object; C.assign(arch2, m_met); C.smooth(arch2, sub=1); _par(arch2, root)

    # Pedestal chanfrado duplo + friso metálico + aro giratório
    _par(C.cylinder((0, 0, 0.22), r=2.05, depth=0.44, mat=m_ped, bevel=0.06, sub=1, verts=48), root)
    _par(C.cylinder((0, 0, 0.62), r=1.62, depth=0.42, mat=m_ped, bevel=0.06, sub=1, verts=48), root)
    ring = _par(C.cylinder((0, 0, 0.45), r=1.82, depth=0.06, mat=m_acc, bevel=0.01, sub=0, verts=48), root)
    C.spin(ring, 1, max(2, nf), 0.5, axis=2)

    # Esferas/gotas geométricas flutuantes preenchendo os 3 terços verticais
    rnd = random.Random(42)
    m_b1 = _mat_glass(C, 'st_b1', accent, alpha=0.38)
    m_b2 = _mat_emit(C, 'st_b2', (1.0, 0.96, 0.85) if dark else (0.55, 0.90, 1.0), strength=0.9)
    for i in range(12):
        ang = i * (2 * math.pi / 12.0)
        rx = math.cos(ang) * rnd.uniform(2.0, 3.5)
        ry = rnd.uniform(1.2, 3.2)
        rz = rnd.uniform(1.0, 6.4)
        b = _par(C.sphere((rx, ry, rz), rnd.uniform(0.14, 0.30), m_b1 if i % 2 else m_b2, seg=16), root)
        b.visible_shadow = False
        C.key(b, 'location', 1, (rx, ry, rz))
        C.key(b, 'location', max(2, nf), (rx + rnd.uniform(-0.3, 0.3), ry, rz + rnd.uniform(0.35, 0.85)), ease=True)
    return dict(root=root, pedestal_top=0.83, arch=arch, ring=ring)


# ------------------------------------------------------------------ palco hero do produto real (~75%)
def hero_product_stage(C, cutout_path, cam_moves, nf, accent=(0.18, 0.72, 0.94), dark=False,
                       height=4.8, x=0.0, z_extra=0.92, res=(720, 1280), samples=6,
                       extra_props_fn=None, cutout_fn=None, shadow_fn=None):
    """Palco completo de reveal do produto real recortado (preenche os 3 terços verticais, zero céu vazio)."""
    sky_top = (0.07, 0.14, 0.28) if dark else (0.52, 0.80, 0.98)
    sky_bot = (0.14, 0.22, 0.38) if dark else (0.90, 0.96, 1.0)
    C.new_scene(nf, res=res, samples=samples, engine='CYCLES')
    C.sky_world(top=sky_top, bottom=sky_bot, ambient=0.65)
    stage = env_studio_stage(C, accent=accent, dark=dark, nf=nf)
    z0 = stage['pedestal_top'] + height / 2 + (z_extra - 0.83)

    if cutout_fn is None:
        m, img = C.image_cutout_mat('hero_cut', cutout_path, emission=1.05)
        w = height * img.size[0] / img.size[1]
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, 0, z0), rotation=(math.radians(90), 0, 0))
        prod = bpy.context.object; prod.scale = (w, height, 1); C.assign(prod, m); prod.visible_shadow = False
    else:
        prod = cutout_fn(cutout_path, height, (x, 0, z0))

    float_fn = getattr(C, 'float_bob', None)
    if float_fn:
        float_fn(prod, 1, nf, dz=0.12, rot_deg=3.5, cycles=1.0)
    if shadow_fn:
        shadow_fn((x + 0.08, 0.05, stage['pedestal_top'] + 0.02), height * 0.34, 0.45, 0.34)
    if extra_props_fn:
        extra_props_fn(stage)

    lp = getattr(C, 'lighting_preset', None)
    if lp:
        lp('hero_product', target=(x, 0, z0 * 0.72), scale=1.05)
    else:
        C.studio_lights(target=(x, 0, z0 * 0.72), scale=1.05, key=700)

    (l0, t0), (l1, t1) = cam_moves
    cam, tgt = C.camera(l0, t0, lens=54)
    C.move(cam, 1, nf, l0, l1)
    C.move(tgt, 1, nf, t0, t1)
    return prod, cam, tgt, stage
