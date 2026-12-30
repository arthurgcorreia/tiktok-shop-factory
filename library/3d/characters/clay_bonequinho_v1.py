"""clay_bonequinho_v1 — bonequinhos simples de massinha (elenco padrão 3D desde 30/12/2026, 15:21 BRT).

Recriação parametrizada do estilo dos melhores vídeos do canal:
- corda-pular-3d-v1 (349,8 mil views): função person() do pack — cilindros e esferas lisos,
  cabeça redonda, olhos brancos com pupila, sobrancelhas, boca simples, faixa de cabeça.
- ref-7705289827498904852-3d-v1 (Kokeshi, 91 mil): moça com cabelo longo (touca + laterais + costas + franja),
  vestido, nariz e bochechas.
- kit-shakan-bodysplash-3d-v1 e kit-dermachem-acido-salicilico-3d-v1: mesmo bonequinho com variações.

Sem esqueleto, sem mocap, sem lip-sync: peças presas a pivôs (empties) e movimentos suaves com easing.
Não importa lib/blender/character3d.py (character_v2 continua proibido).

Uso:
    import sys; sys.path.append("library/3d/characters")
    import clay_bonequinho_v1 as BQ
    p = BQ.build_bonequinho(variant="moca_vestido_rosa")
    BQ.animate_idle(p, 1, 90)
    BQ.animate_wave(p, "R", 30, 70)
"""
import math
import os
import sys

import bpy

_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib", "blender")
if os.path.isdir(_LIB) and _LIB not in sys.path:
    sys.path.insert(0, _LIB)
import clay3d as C  # noqa: E402

SKIN_TONES = {
    "clara": (0.98, 0.80, 0.68),
    "media": (0.93, 0.70, 0.55),
    "morena": (0.72, 0.48, 0.34),
    "negra": (0.42, 0.26, 0.18),
}

HAIR_STYLES = ("short", "long", "bun", "curly", "cap", "headband", "beanie", "none")
BEARD_STYLES = ("none", "stubble", "full", "mustache")
OUTFITS = ("tee_shorts", "dress", "hoodie", "tank")

# Variantes nomeadas (>= 2 exigidas pela biblioteca). Cores em RGB linear-ish sRGB 0..1.
VARIANTS = {
    "esportista_faixa_vermelha": dict(hair="headband", outfit="tee_shorts", skin="clara",
                                     colors=dict(shirt=(0.25, 0.55, 0.92), bottom=(0.16, 0.16, 0.20),
                                                 hair=(0.12, 0.08, 0.06), accent=(0.92, 0.16, 0.18))),
    "moca_cabelo_longo": dict(hair="long", outfit="dress", skin="clara",
                             colors=dict(shirt=(0.95, 0.45, 0.62), bottom=(0.95, 0.45, 0.62),
                                         hair=(0.10, 0.07, 0.06), accent=(0.85, 0.20, 0.30)), blush=True),
    "moca_coque": dict(hair="bun", outfit="hoodie", skin="media",
                       colors=dict(shirt=(0.55, 0.40, 0.85), bottom=(0.20, 0.20, 0.28),
                                   hair=(0.25, 0.14, 0.08), accent=(0.98, 0.80, 0.30)), blush=True),
    "rapaz_barba_bone": dict(hair="cap", beard="full", outfit="tee_shorts", skin="morena",
                             colors=dict(shirt=(0.20, 0.62, 0.55), bottom=(0.18, 0.22, 0.32),
                                         hair=(0.08, 0.06, 0.05), accent=(0.95, 0.85, 0.25))),
    "senhor_gorro_barba": dict(hair="beanie", beard="stubble", outfit="hoodie", skin="clara",
                               colors=dict(shirt=(0.55, 0.55, 0.60), bottom=(0.25, 0.25, 0.30),
                                           hair=(0.75, 0.75, 0.76), accent=(0.30, 0.35, 0.55))),
    "rapaz_cacheado": dict(hair="curly", outfit="tank", skin="negra",
                           colors=dict(shirt=(0.97, 0.97, 0.95), bottom=(0.22, 0.42, 0.88),
                                       hair=(0.08, 0.06, 0.05), accent=(0.95, 0.35, 0.25))),
}

ARM_POSES = {
    "down": ((0, 0, 0), (0, 0, 0)),
    "rope": ((math.radians(-10), 0, math.radians(-38)), (math.radians(-25), 0, 0)),
    "up": ((math.radians(-165), 0, math.radians(-12)), (0, 0, 0)),
    "chest": ((math.radians(-55), 0, math.radians(35)), (math.radians(-70), 0, 0)),
    "hips": ((math.radians(-8), 0, math.radians(-22)), (math.radians(-75), 0, math.radians(20))),
    "wave": ((math.radians(-150), 0, math.radians(-30)), (math.radians(-35), 0, 0)),
    "point": ((math.radians(-80), 0, 0), (math.radians(-10), 0, 0)),
}


def _emp(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    e.empty_display_size = 0.1
    if parent is not None:
        e.parent = parent
    return e


def _par(o, p):
    o.parent = p
    return o


def _mat(name, color, rough=0.8, coat=0.0):
    return C.clay(name, tuple(color), rough=rough, coat=coat)


def build_bonequinho(loc=(0, 0, 0), rotz=0.0, scale=1.0, variant="esportista_faixa_vermelha",
                     name="bonequinho", hair=None, beard=None, outfit=None, skin=None,
                     colors=None, blush=None, expression="neutral", pose="down"):
    """Monta um bonequinho de massinha. Devolve dict com pivôs animáveis."""
    v = dict(VARIANTS.get(variant, VARIANTS["esportista_faixa_vermelha"]))
    hair = hair or v.get("hair", "short")
    beard = beard or v.get("beard", "none")
    outfit = outfit or v.get("outfit", "tee_shorts")
    skin = skin or v.get("skin", "clara")
    blush = v.get("blush", False) if blush is None else blush
    cols = dict(v.get("colors", {}))
    cols.update(colors or {})
    skin_rgb = SKIN_TONES.get(skin, SKIN_TONES["clara"]) if isinstance(skin, str) else tuple(skin)
    tag = name

    M = dict(
        skin=_mat(tag + "_skin", skin_rgb, rough=0.72),
        shirt=_mat(tag + "_shirt", cols.get("shirt", (0.25, 0.55, 0.92)), rough=0.85),
        bottom=_mat(tag + "_bottom", cols.get("bottom", (0.16, 0.16, 0.20)), rough=0.8),
        hair=_mat(tag + "_hair", cols.get("hair", (0.12, 0.08, 0.06)), rough=0.9),
        accent=_mat(tag + "_accent", cols.get("accent", (0.92, 0.16, 0.18)), rough=0.7),
        shoe=_mat(tag + "_shoe", (0.97, 0.97, 0.98), rough=0.6),
        sole=_mat(tag + "_sole", (0.92, 0.25, 0.22), rough=0.6),
        eye=_mat(tag + "_eye", (1, 1, 1), rough=0.3),
        pupil=_mat(tag + "_pupil", (0.05, 0.05, 0.06), rough=0.2, coat=0.6),
        mouth=_mat(tag + "_mouth", (0.55, 0.12, 0.15), rough=0.6),
        blush=_mat(tag + "_blush", (0.98, 0.55, 0.55), rough=0.8),
        beard=_mat(tag + "_beard", tuple(min(1.0, c * 1.15 + 0.02) for c in cols.get("hair", (0.12, 0.08, 0.06))), rough=0.95),
    )

    root = _emp("char_" + tag, loc)
    root.rotation_euler = (0, 0, rotz)
    root.scale = (scale, scale, scale)
    body = _emp(tag + "_body", (0, 0, 0), root)

    # pernas e sapatos
    for sx in (-1, 1):
        _par(C.cylinder(loc=(sx * 0.18, 0, 0.58), r=0.11, depth=0.98, mat=M["skin"], bevel=0.03, sub=1, verts=24), body)
        _par(C.cube(loc=(sx * 0.18, -0.07, 0.09), scale=(0.13, 0.22, 0.08), mat=M["shoe"], bevel=0.06, sub=1), body)
        _par(C.cube(loc=(sx * 0.18, -0.07, 0.02), scale=(0.135, 0.225, 0.02), mat=M["sole"], bevel=0.01, sub=0), body)

    # roupa
    if outfit == "dress":
        _par(C.cylinder(loc=(0, 0, 1.45), r=0.52, r2=0.36, depth=1.25, mat=M["shirt"], bevel=0.08, sub=1, verts=32), body)
    else:
        _par(C.cylinder(loc=(0, 0, 1.2), r=0.37, depth=0.42, mat=M["bottom"], bevel=0.1, sub=1, verts=32), body)
        torso = _par(C.cylinder(loc=(0, 0, 1.8), r=0.36, r2=0.39, depth=0.95, mat=M["shirt"], bevel=0.12, sub=1, verts=32), body)
        if outfit == "tank":
            torso.scale = (0.92, 0.92, 1.0)
        if outfit == "hoodie":
            hood = _par(C.sphere((0, 0.16, 2.22), 0.30, M["shirt"], seg=24), body)
            hood.scale = (1.25, 0.8, 0.55)
    _par(C.cylinder(loc=(0, 0, 2.35), r=0.09, depth=0.2, mat=M["skin"], bevel=0.02, sub=1, verts=16), body)

    # cabeça
    head = _emp(tag + "_head", (0, 0, 2.8), body)
    _par(C.sphere((0, 0, 0), 0.43, M["skin"], seg=32), head)
    hr = M["hair"]
    if hair in ("short", "headband"):
        _par(C.sphere((0, 0.04, 0.10), 0.43, hr, seg=32), head).scale = (1.02, 1.0, 0.82)
    elif hair == "long":
        _par(C.sphere((0, 0.05, 0.08), 0.45, hr, seg=32), head).scale = (1.02, 1.0, 0.95)
        for sx in (-1, 1):
            _par(C.sphere((sx * 0.40, 0.08, -0.28), 0.17, hr, seg=20), head).scale = (0.8, 1.0, 2.4)
        _par(C.sphere((0, 0.30, -0.35), 0.30, hr, seg=24), head).scale = (1.25, 0.7, 2.2)
        _par(C.sphere((0.0, -0.30, 0.33), 0.22, hr, seg=20), head).scale = (1.8, 0.6, 0.45)
    elif hair == "bun":
        _par(C.sphere((0, 0.04, 0.10), 0.44, hr, seg=32), head).scale = (1.02, 1.0, 0.85)
        _par(C.sphere((0, 0.42, 0.30), 0.17, hr, seg=20), head)
    elif hair == "curly":
        import random
        rnd = random.Random(5)
        for _ in range(22):
            a = rnd.uniform(0, 2 * math.pi)
            el = rnd.uniform(0.15, 1.35)
            p = (0.40 * math.cos(el) * math.cos(a), 0.40 * math.cos(el) * math.sin(a) + 0.06, 0.40 * math.sin(el) + 0.06)
            if p[1] < -0.2 and p[2] < 0.25:
                continue
            _par(C.sphere(p, rnd.uniform(0.15, 0.21), hr, seg=16), head)
    if hair == "headband":
        bpy.ops.mesh.primitive_torus_add(major_radius=0.43, minor_radius=0.055, location=(0, 0, 0.20))
        t = bpy.context.object
        C.smooth(t, sub=1)
        C.assign(t, M["accent"])
        t.parent = head
    if hair == "cap":
        _par(C.sphere((0, 0.02, 0.14), 0.45, M["accent"], seg=32), head).scale = (1.02, 1.0, 0.75)
        _par(C.cube(loc=(0, -0.50, 0.16), scale=(0.30, 0.16, 0.025), mat=M["accent"], bevel=0.02, sub=1), head)
    if hair == "beanie":
        _par(C.sphere((0, 0.02, 0.12), 0.46, M["accent"], seg=32), head).scale = (1.02, 1.0, 0.85)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.44, minor_radius=0.06, location=(0, 0, 0.12))
        t = bpy.context.object
        C.smooth(t, sub=1)
        C.assign(t, M["accent"])
        t.parent = head

    # rosto
    eyes, pupils, brows, lids = [], [], [], []
    for sx in (-1, 1):
        eyes.append(_par(C.sphere((sx * 0.15, -0.36, 0.02), 0.095, M["eye"], seg=20), head))
        pupils.append(_par(C.sphere((sx * 0.15, -0.44, 0.02), 0.05, M["pupil"], seg=16), head))
        brows.append(_par(C.cube(loc=(sx * 0.15, -0.39, 0.15), scale=(0.07, 0.02, 0.018), mat=hr, bevel=0.01, sub=0), head))
        lid = _par(C.sphere((sx * 0.15, -0.365, 0.02), 0.10, M["skin"], seg=20), head)
        lid.scale = (1.0, 1.0, 0.001)
        lids.append(lid)
        if blush:
            ch = _par(C.sphere((sx * 0.27, -0.31, -0.12), 0.07, M["blush"], seg=16), head)
            ch.scale = (1.1, 0.35, 0.7)
    _par(C.sphere((0, -0.42, -0.05), 0.055, M["skin"], seg=16), head)
    mouth = _par(C.cube(loc=(0, -0.41, -0.18), scale=(0.09, 0.03, 0.025), mat=M["mouth"], bevel=0.02, sub=1), head)

    # barba
    if beard in ("stubble", "full"):
        b = _par(C.sphere((0, -0.06, -0.20), 0.40, M["beard"], seg=32), head)
        b.scale = (1.0, 0.95, 0.72 if beard == "full" else 0.62)
        # deixa o rosto aparecer: a barba fica levemente atrás da frente do rosto
        b.location = (0, 0.0, -0.20)
    if beard in ("full", "mustache"):
        for sx in (-1, 1):
            m = _par(C.sphere((sx * 0.07, -0.41, -0.12), 0.06, M["beard"], seg=16), head)
            m.scale = (1.4, 0.45, 0.55)

    # braços com pivôs de ombro e cotovelo
    shoulders, elbows = {}, {}
    for side, sx in (("L", -1), ("R", 1)):
        sh = _emp(tag + "_shoulder_" + side, (sx * 0.44, 0, 2.18), body)
        _par(C.sphere((0, 0, 0), 0.10, M["skin"] if outfit == "tank" else M["shirt"], seg=16), sh)
        _par(C.cylinder(loc=(0, 0, -0.30), r=0.085, depth=0.60, mat=M["skin"], bevel=0.03, sub=1, verts=20), sh)
        el = _emp(tag + "_elbow_" + side, (0, 0, -0.60), sh)
        _par(C.sphere((0, 0, 0), 0.082, M["skin"], seg=16), el)
        _par(C.cylinder(loc=(0, 0, -0.28), r=0.075, depth=0.56, mat=M["skin"], bevel=0.03, sub=1, verts=20), el)
        _par(C.sphere((0, 0, -0.60), 0.11, M["skin"], seg=20), el)
        shoulders[side], elbows[side] = sh, el

    p = dict(root=root, body=body, head=head, mouth=mouth, eyes=eyes, pupils=pupils, brows=brows, lids=lids,
             shoulders=shoulders, elbows=elbows, variant=variant, materials=M)
    set_pose(p, pose)
    set_expression(p, expression)
    return p


def set_pose(p, pose="down", frame=None):
    arms = ARM_POSES.get(pose, ARM_POSES["down"])
    for side, sx in (("L", -1), ("R", 1)):
        sh_rot, el_rot = arms
        p["shoulders"][side].rotation_euler = (sh_rot[0], sh_rot[1], -sx * sh_rot[2] if side == "L" else sh_rot[2])
        p["elbows"][side].rotation_euler = el_rot
        if frame is not None:
            p["shoulders"][side].keyframe_insert("rotation_euler", frame=frame)
            p["elbows"][side].keyframe_insert("rotation_euler", frame=frame)


def set_expression(p, expr="neutral", frame=None):
    m = p["mouth"]
    table = {
        "neutral": ((1.0, 1, 1.0), 0.0),
        "smile": ((1.5, 1, 1.2), 0.0),
        "tired": ((1.5, 1, 2.6), 0.0),
        "surprised": ((1.1, 1, 3.2), 0.0),
        "sad": ((0.9, 1, 0.7), math.radians(180)),
    }
    sc, rz = table.get(expr, table["neutral"])
    m.scale = sc
    m.rotation_euler = (0, rz, 0)
    if frame is not None:
        m.keyframe_insert("scale", frame=frame)


def _ease(obj):
    ad = obj.animation_data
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


def _key(obj, path, frame, value, index=-1):
    setattr_done = False
    if index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
        setattr_done = True
    obj.keyframe_insert(path, frame=frame, index=index)
    _ease(obj)
    return setattr_done


def animate_idle(p, f0, f1, period=48, amp=0.018):
    """Respiração suave do corpo (escala z) — vida sem agitação."""
    body = p["body"]
    base = tuple(body.scale)
    f = f0
    k = 0
    while f <= f1:
        s = 1.0 + (amp if k % 2 else 0.0)
        _key(body, "scale", f, (base[0], base[1], base[2] * s))
        f += max(2, period // 2)
        k += 1


def animate_blink(p, frames, dur=4):
    for f in frames:
        for lid in p["lids"]:
            _key(lid, "scale", f, (1.0, 1.0, 0.001))
            _key(lid, "scale", f + dur // 2, (1.0, 1.0, 1.0))
            _key(lid, "scale", f + dur, (1.0, 1.0, 0.001))


def animate_head_turn(p, f0, f1, yaw_deg=12.0, pitch_deg=0.0):
    """Vira a cabeça suavemente e volta (olhar para algo e retornar)."""
    h = p["head"]
    mid = (f0 + f1) // 2
    _key(h, "rotation_euler", f0, (0, 0, 0))
    _key(h, "rotation_euler", mid, (math.radians(pitch_deg), 0, math.radians(yaw_deg)))
    _key(h, "rotation_euler", f1, (0, 0, 0))


def animate_nod(p, f0, f1, pitch_deg=10.0):
    h = p["head"]
    q = (f1 - f0) // 3
    _key(h, "rotation_euler", f0, (0, 0, 0))
    _key(h, "rotation_euler", f0 + q, (math.radians(pitch_deg), 0, 0))
    _key(h, "rotation_euler", f0 + 2 * q, (math.radians(-pitch_deg * 0.3), 0, 0))
    _key(h, "rotation_euler", f1, (0, 0, 0))


def animate_wave(p, side, f0, f1, cycles=2, amp_deg=18.0):
    """Aceno: levanta o braço com easing, balança o antebraço devagar e volta ao repouso."""
    sh, el = p["shoulders"][side], p["elbows"][side]
    sx = -1 if side == "L" else 1
    up = ARM_POSES["wave"]
    rise = f0 + max(6, (f1 - f0) // 4)
    fall = f1 - max(6, (f1 - f0) // 4)
    _key(sh, "rotation_euler", f0, tuple(sh.rotation_euler))
    _key(sh, "rotation_euler", rise, (up[0][0], 0, sx * up[0][2]))
    _key(sh, "rotation_euler", fall, (up[0][0], 0, sx * up[0][2]))
    _key(sh, "rotation_euler", f1, (0, 0, 0))
    n = max(1, cycles * 2)
    for i in range(n + 1):
        f = rise + int((fall - rise) * i / n)
        a = math.radians(amp_deg) * (1 if i % 2 else -1) if 0 < i < n else 0
        _key(el, "rotation_euler", f, (up[1][0], a, 0))
    _key(el, "rotation_euler", f1, (0, 0, 0))


def animate_arm_to(p, side, f0, f1, pose="point"):
    sh, el = p["shoulders"][side], p["elbows"][side]
    sx = -1 if side == "L" else 1
    tgt = ARM_POSES.get(pose, ARM_POSES["point"])
    _key(sh, "rotation_euler", f0, tuple(sh.rotation_euler))
    _key(sh, "rotation_euler", f1, (tgt[0][0], 0, sx * tgt[0][2]))
    _key(el, "rotation_euler", f0, tuple(el.rotation_euler))
    _key(el, "rotation_euler", f1, tgt[1])


def animate_hop(p, f0, f1, height=0.30, period=17):
    """Pulinho com squash leve na aterrissagem (como o pulo de corda)."""
    b = p["body"]
    f = f0
    while f <= f1:
        u = (f - f0) / float(period)
        z = height * math.cos(math.pi * u) ** 2
        b.location = (0, 0, z)
        b.keyframe_insert("location", frame=f)
        # squash contínuo perto do chão (sem salto brusco de escala)
        c = math.cos(math.pi * u)
        land = max(0.0, 1.0 - abs(c) / 0.35) if abs(c) < 0.35 else 0.0
        b.scale = (1.0 + 0.04 * land, 1.0 + 0.04 * land, 1.0 - 0.06 * land)
        b.keyframe_insert("scale", frame=f)
        f += 1


def animate_pop_in(p, frame, dur=6):
    r = p["root"]
    final = tuple(r.scale)
    _key(r, "scale", frame, (0.001, 0.001, 0.001))
    _key(r, "scale", frame + dur, final)
