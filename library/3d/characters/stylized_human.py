"""char_stylized_human_v1 — Personagem humano adulto estilizado Pixar/clay paramétrico.

Construído do zero como união de sub-componentes animáveis (cabeça, olhos com catchlight
e pálpebras que piscam, sobrancelhas articuladas, boca com lip-sync, cabelo modular,
pescoço, torso com respiração e pijama texturizado, braços e mãos 100% conectados).
Nunca usa character3d.py, bonecos antigos ou modelos stock.
"""
import math
import os
import sys
import bpy
from clay_studio3d import (
    add_capsule, add_cyl, add_empty, add_image_plane, add_sphere,
    key, mat_pbr, smooth_fcurves,
)
from clay3d import knit_clay

_LIB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)
from hair.stylized_hair import build_stylized_hair


VARIANTS = {
    "leo_casual_pijama": dict(
        skin=(0.90, 0.70, 0.56),
        blush=(0.92, 0.52, 0.48),
        hair_variant="curto_baguncado",
        hair_color=(0.13, 0.09, 0.06),
        iris_color=(0.28, 0.17, 0.10),
        shirt_color=(0.20, 0.24, 0.30),
        pants_color=(0.15, 0.22, 0.36),
        shoulder_w=0.175,
        torso_w=0.165,
        head_scale=1.02,
        lashes=False,
    ),
    "bia_pijama_conforto": dict(
        skin=(0.93, 0.74, 0.61),
        blush=(0.96, 0.54, 0.54),
        hair_variant="longo_ondulado_franja",
        hair_color=(0.20, 0.11, 0.06),
        iris_color=(0.30, 0.19, 0.11),
        shirt_color=(0.68, 0.58, 0.80),
        pants_color=(0.58, 0.48, 0.72),
        shoulder_w=0.152,
        torso_w=0.142,
        head_scale=1.00,
        lashes=True,
    ),
    "jovem_neutro": dict(
        skin=(0.86, 0.65, 0.50),
        blush=(0.90, 0.50, 0.46),
        hair_variant="coque_alto",
        hair_color=(0.10, 0.07, 0.05),
        iris_color=(0.20, 0.13, 0.08),
        shirt_color=(0.90, 0.86, 0.78),
        pants_color=(0.22, 0.26, 0.32),
        shoulder_w=0.165,
        torso_w=0.155,
        head_scale=1.0,
        lashes=False,
    ),
}


def build_stylized_human(
    name="Human",
    variant="leo_casual_pijama",
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    chest_decal_path=None,
    seated=True,
):
    """Cria personagem humano estilizado e retorna dict de pivots/sub-componentes animáveis."""
    cfg = dict(VARIANTS.get(variant) or VARIANTS["leo_casual_pijama"])
    root = add_empty(f"{name}_Root", loc=loc, rot=rot)

    m_skin = mat_pbr(f"{name}_Skin", cfg["skin"], rough=0.46, subsurf=0.25)
    m_blush = mat_pbr(f"{name}_Blush", cfg["blush"], rough=0.55, subsurf=0.22)
    m_sclera = mat_pbr(f"{name}_Sclera", (0.99, 0.99, 1.0), rough=0.06, coat=0.9)
    m_iris = mat_pbr(f"{name}_Iris", cfg["iris_color"], rough=0.06, coat=1.0)
    m_pupil = mat_pbr(f"{name}_Pupil", (0.015, 0.015, 0.02), rough=0.04, coat=1.0)
    m_spec = mat_pbr(f"{name}_Spec", (1.0, 1.0, 1.0), rough=0.0, emission=(1.0, 1.0, 1.0), em_strength=2.8)
    m_brow = mat_pbr(f"{name}_Brow", cfg["hair_color"], rough=0.55)
    m_mouth_in = mat_pbr(f"{name}_MouthIn", (0.28, 0.07, 0.09), rough=0.45)
    m_teeth = mat_pbr(f"{name}_Teeth", (0.98, 0.97, 0.95), rough=0.15, coat=0.5)
    m_lip = mat_pbr(f"{name}_Lip", (0.84, 0.46, 0.45), rough=0.40, subsurf=0.15)
    m_shirt = knit_clay(f"{name}_Shirt", cfg["shirt_color"], rough=0.74)
    m_collar = mat_pbr(f"{name}_Collar", tuple(min(1.0, c + 0.14) for c in cfg["shirt_color"]), rough=0.68)
    m_pants = knit_clay(f"{name}_Pants", cfg["pants_color"], rough=0.76)

    torso = add_empty(f"{name}_TorsoPivot", loc=(0, 0, 0.0), parent=root)
    tw = cfg["torso_w"]
    add_sphere(f"{name}_Chest", (0, 0, 0.23), tw, m_shirt, scale=(1.05, 0.78, 1.48), sub=2, parent=torso)
    add_cyl(f"{name}_Collar", (0, -0.01, 0.44), 0.075, 0.036, m_collar, bevel=0.012, parent=torso)
    add_sphere(f"{name}_Hips", (0, 0.01, 0.04), tw * 1.04, m_pants, scale=(1.08, 0.85, 0.72), sub=2, parent=root)
    if seated:
        for side in (-1, 1):
            add_capsule(
                f"{name}_Thigh_{side}",
                (side * 0.090, -0.17, 0.01),
                0.066,
                0.34,
                m_pants,
                rot=(0, math.radians(6), math.radians(90 + side * 12)),
                sub=2,
                parent=root,
            )

    if chest_decal_path and os.path.isfile(chest_decal_path):
        add_image_plane(
            f"{name}_ChestDecal",
            chest_decal_path,
            width=0.076,
            loc=(0.058, -tw * 0.80, 0.28),
            rot=(math.radians(84), 0, math.radians(10)),
            emit=0.14,
            rough=0.65,
            parent=torso,
        )

    add_cyl(f"{name}_Neck", (0, -0.005, 0.47), 0.050, 0.09, m_skin, bevel=0.015, parent=torso)
    hs = cfg["head_scale"]
    head = add_empty(f"{name}_HeadPivot", loc=(0, -0.01, 0.625), parent=torso)
    head.scale = (hs, hs, hs)

    # Crânio + queixo suave
    add_sphere(f"{name}_Cranium", (0, 0, 0.01), 0.176, m_skin, scale=(0.98, 0.96, 1.04), sub=2, parent=head)
    add_sphere(f"{name}_Jaw", (0, -0.032, -0.070), 0.116, m_skin, scale=(1.04, 0.92, 0.78), sub=2, parent=head)
    for side in (-1, 1):
        add_sphere(f"{name}_Cheek_{side}", (side * 0.094, -0.138, -0.028), 0.030, m_blush, scale=(1.1, 0.28, 0.72), sub=1, parent=head)
        add_sphere(f"{name}_Ear_{side}", (side * 0.168, 0.005, -0.005), 0.034, m_skin, scale=(0.55, 0.85, 1.15), sub=1, parent=head)

    add_sphere(f"{name}_Nose", (0, -0.174, -0.008), 0.023, m_skin, scale=(1.05, 1.15, 0.88), sub=2, parent=head)

    # Olhos grandes expressivos (bem visíveis com esclera branca limpa + íris + catchlight duplo)
    eyes, lids, brows = [], [], []
    for side in (-1, 1):
        ex = side * 0.064
        eye_p = add_empty(f"{name}_EyePivot_{side}", loc=(ex, -0.146, 0.026), parent=head)
        add_sphere(f"{name}_Sclera_{side}", (0, 0, 0), 0.038, m_sclera, scale=(0.98, 0.70, 1.06), sub=1, parent=eye_p)
        add_sphere(f"{name}_Iris_{side}", (0, -0.021, 0.0), 0.023, m_iris, scale=(1.0, 0.45, 1.05), sub=1, parent=eye_p)
        add_sphere(f"{name}_Pupil_{side}", (0, -0.026, 0.0), 0.013, m_pupil, scale=(1.0, 0.40, 1.05), sub=0, parent=eye_p)
        add_sphere(f"{name}_Spec1_{side}", (side * 0.007, -0.031, 0.010), 0.0070, m_spec, scale=(1.0, 0.4, 1.0), sub=0, parent=eye_p)
        add_sphere(f"{name}_Spec2_{side}", (-side * 0.006, -0.031, -0.007), 0.0040, m_spec, scale=(1.0, 0.4, 1.0), sub=0, parent=eye_p)
        eyes.append(eye_p)

        lid = add_sphere(f"{name}_Lid_{side}", (ex, -0.148, 0.058), 0.042, m_skin, scale=(1.06, 0.80, 0.14), sub=1, parent=head)
        lids.append(lid)

        if cfg["lashes"]:
            add_capsule(
                f"{name}_Lash_{side}",
                (ex + side * 0.018, -0.168, 0.052),
                0.0055,
                0.036,
                m_pupil,
                rot=(0, side * math.radians(-18), side * math.radians(-12)),
                sub=1,
                parent=head,
            )

        brow = add_capsule(
            f"{name}_Brow_{side}",
            (ex, -0.168, 0.080),
            0.010,
            0.056,
            m_brow,
            rot=(0, side * math.radians(-6), 0),
            sub=1,
            parent=head,
        )
        brows.append(brow)

    mouth_p = add_empty(f"{name}_MouthPivot", loc=(0, -0.154, -0.072), parent=head)
    mouth_cavity = add_sphere(f"{name}_MouthCav", (0, -0.006, 0), 0.031, m_mouth_in, scale=(1.25, 0.45, 0.32), sub=1, parent=mouth_p)
    add_sphere(f"{name}_Teeth", (0, -0.012, 0.008), 0.021, m_teeth, scale=(1.15, 0.35, 0.28), sub=1, parent=mouth_p)
    add_capsule(f"{name}_UpperLip", (0, -0.016, 0.013), 0.0085, 0.054, m_lip, rot=(0, 0, 0), sub=1, parent=mouth_p)
    lower_lip = add_capsule(f"{name}_LowerLip", (0, -0.016, -0.011), 0.0085, 0.048, m_lip, rot=(0, 0, 0), sub=1, parent=mouth_p)

    hair_root = build_stylized_hair(head, variant=cfg["hair_variant"], color=cfg["hair_color"], prefix=f"{name}_Hair")

    # Braços e mãos 100% CONECTADOS (esfera de ombro -> cilindro/cápsula vertical no Z -> cotovelo -> antebraço -> mão)
    arms = {}
    sw = cfg["shoulder_w"]
    for side, tag in ((-1, "L"), (1, "R")):
        sh = add_empty(f"{name}_Shoulder_{tag}", loc=(side * sw, 0.0, 0.355), parent=torso)
        # Esfera de ombro encaixada no torso
        add_sphere(f"{name}_ShCap_{tag}", (0, 0, 0), 0.046, m_shirt, sub=1, parent=sh)
        # Braço superior descendo ao longo de -Z (add_cyl é nativamente ao longo de Z!)
        add_cyl(f"{name}_UpperArm_{tag}", (0, 0, -0.095), 0.039, 0.19, m_shirt, bevel=0.012, parent=sh)
        # Cotovelo + antebraço dobrado para frente (-Y)
        elbow = add_empty(f"{name}_Elbow_{tag}", loc=(0, 0, -0.19), parent=sh)
        add_sphere(f"{name}_ElbowCap_{tag}", (0, 0, 0), 0.037, m_skin, sub=1, parent=elbow)
        add_cyl(f"{name}_Forearm_{tag}", (0, -0.09, 0.01), 0.033, 0.18, m_skin, rot=(math.radians(82), 0, 0), bevel=0.010, parent=elbow)
        hand = add_empty(f"{name}_Hand_{tag}", loc=(0, -0.18, 0.02), parent=elbow)
        add_sphere(f"{name}_Palm_{tag}", (0, 0, 0), 0.038, m_skin, scale=(0.95, 1.15, 0.68), sub=2, parent=hand)
        add_capsule(f"{name}_Thumb_{tag}", (-side * 0.030, -0.012, 0.006), 0.012, 0.038, m_skin,
                    rot=(0, 0, math.radians(55 * side)), sub=1, parent=hand)
        arms[tag] = dict(shoulder=sh, elbow=elbow, hand=hand)

    return dict(
        root=root, torso=torso, head=head, hair=hair_root,
        eyes=eyes, lids=lids, brows=brows,
        mouth=mouth_p, mouth_cavity=mouth_cavity, lower_lip=lower_lip, arms=arms,
    )


def animate_human_living(rig, f_start, f_end, fps=30, speak_ranges=None, blink_offset=0):
    torso = rig["torso"]
    lids = rig["lids"]
    mouth_cav = rig["mouth_cavity"]
    lower_lip = rig["lower_lip"]
    speak_ranges = speak_ranges or []

    for f in range(f_start, f_end + 1, 18):
        phase = (f - f_start) / float(fps) * 1.9
        s = 1.0 + 0.022 * math.sin(phase)
        key(torso, "scale", f, (1.0, s, 1.0 + 0.015 * math.sin(phase)))
    smooth_fcurves(torso)

    blink_period = int(fps * 3.1)
    for lid in lids:
        key(lid, "scale", f_start, (1.06, 0.80, 0.14))
        f = f_start + 24 + (blink_offset % 45)
        while f < f_end - 6:
            key(lid, "scale", f - 2, (1.06, 0.80, 0.14))
            key(lid, "scale", f,     (1.06, 0.86, 1.05))
            key(lid, "scale", f + 3, (1.06, 0.80, 0.14))
            f += blink_period
        key(lid, "scale", f_end, (1.06, 0.80, 0.14))

    for f in range(f_start, f_end + 1, 3):
        t = (f - f_start) / float(fps)
        speaking = any(a <= t <= b for a, b in speak_ranges)
        if speaking:
            open_amt = 0.45 + 0.55 * abs(math.sin(t * 17.5) * math.cos(t * 7.3))
            key(mouth_cav, "scale", f, (1.25, 0.45, 0.30 + 0.72 * open_amt))
            key(lower_lip, "location", f, (0, -0.016, -0.011 - 0.016 * open_amt))
        else:
            key(mouth_cav, "scale", f, (1.25, 0.45, 0.26))
            key(lower_lip, "location", f, (0, -0.016, -0.010))
    smooth_fcurves(mouth_cav)
    smooth_fcurves(lower_lip)


def set_expression(rig, frame, mood="neutral"):
    bL, bR = rig["brows"]
    mouth = rig["mouth"]
    if mood == "romantic":
        key(bL, "location", frame, (-0.064, -0.168, 0.083))
        key(bR, "location", frame, ( 0.064, -0.168, 0.083))
        key(bL, "rotation_euler", frame, (0, math.radians(-8), 0))
        key(bR, "rotation_euler", frame, (0, math.radians(8), 0))
        key(mouth, "scale", frame, (1.08, 1.0, 0.85))
    elif mood == "shocked":
        key(bL, "location", frame, (-0.064, -0.168, 0.098))
        key(bR, "location", frame, ( 0.064, -0.168, 0.098))
        key(bL, "rotation_euler", frame, (0, math.radians(14), 0))
        key(bR, "rotation_euler", frame, (0, math.radians(-14), 0))
        key(mouth, "scale", frame, (0.95, 1.0, 1.35))
    elif mood == "angry":
        key(bL, "location", frame, (-0.064, -0.168, 0.075))
        key(bR, "location", frame, ( 0.064, -0.168, 0.075))
        key(bL, "rotation_euler", frame, (0, math.radians(20), 0))
        key(bR, "rotation_euler", frame, (0, math.radians(-20), 0))
        key(mouth, "scale", frame, (1.05, 1.0, 1.10))
    elif mood == "awkward":
        key(bL, "location", frame, (-0.064, -0.168, 0.086))
        key(bR, "location", frame, ( 0.064, -0.168, 0.078))
        key(bL, "rotation_euler", frame, (0, math.radians(-16), 0))
        key(bR, "rotation_euler", frame, (0, math.radians(14), 0))
        key(mouth, "scale", frame, (0.90, 1.0, 0.78))
    elif mood == "delighted":
        key(bL, "location", frame, (-0.064, -0.168, 0.092))
        key(bR, "location", frame, ( 0.064, -0.168, 0.092))
        key(bL, "rotation_euler", frame, (0, math.radians(-12), 0))
        key(bR, "rotation_euler", frame, (0, math.radians(12), 0))
        key(mouth, "scale", frame, (1.28, 1.0, 1.18))
    elif mood == "smug":
        key(bL, "location", frame, (-0.064, -0.168, 0.090))
        key(bR, "location", frame, ( 0.064, -0.168, 0.078))
        key(bL, "rotation_euler", frame, (0, math.radians(-14), 0))
        key(bR, "rotation_euler", frame, (0, math.radians(6), 0))
        key(mouth, "scale", frame, (1.22, 1.0, 1.05))
    else:
        key(bL, "location", frame, (-0.064, -0.168, 0.080))
        key(bR, "location", frame, ( 0.064, -0.168, 0.080))
        key(bL, "rotation_euler", frame, (0, math.radians(-5), 0))
        key(bR, "rotation_euler", frame, (0, math.radians(5), 0))
        key(mouth, "scale", frame, (1.0, 1.0, 1.0))
