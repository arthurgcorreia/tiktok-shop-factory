"""clay_actor3d — kit de personagem clay com vida (padrão 3D v3).

O vídeo aprovado usou uma cachorrinha procedural com malha suave, olhos com
brilho de córnea, respiração, orelhas e cauda. Este módulo extrai esse ofício
sem obrigar o próximo vídeo a repetir a Mel, a sala ou o produto.

Regras:
  - personagem identificável, clay, aterrado em z=0, sempre com micro-animação;
  - humano de blocos, o boneco procedural antigo e modelos stock/rigados continuam proibidos;
  - o agente escolhe espécie, paleta, pose e acting. build_quadruped é um ponto
    de partida parametrizado, não um mascote fixo.
"""
import math

from clay_studio3d import (
    add_capsule, add_cyl, add_empty, add_sphere, assign, key, mat_pbr,
    set_smooth, smooth_fcurves,
)


def actor_mats(prefix, fur, fur_dark, cream, collar=(0.90, 0.14, 0.16)):
    return dict(
        fur=mat_pbr(prefix + "Fur", fur, rough=0.56, subsurf=0.14),
        fur_dark=mat_pbr(prefix + "Ear", fur_dark, rough=0.58, subsurf=0.12),
        cream=mat_pbr(prefix + "Cream", cream, rough=0.60, subsurf=0.10),
        nose=mat_pbr(prefix + "Nose", (0.04, 0.03, 0.03), rough=0.12, coat=0.9),
        eye=mat_pbr(prefix + "Eye", (0.02, 0.02, 0.025), rough=0.05, coat=1.0),
        spec=mat_pbr(prefix + "Spec", (1.0, 1.0, 1.0), rough=0.0, emission=(1.0, 1.0, 1.0), em_strength=2.2),
        tongue=mat_pbr(prefix + "Tongue", (0.96, 0.36, 0.48), rough=0.25, coat=0.5, subsurf=0.15),
        collar=mat_pbr(prefix + "Collar", collar, rough=0.35, coat=0.2),
        tag=mat_pbr(prefix + "Tag", (0.98, 0.78, 0.18), rough=0.20, metal=0.88),
    )


def add_catchlight_eyes(head, mats, closed=False, mood="studio"):
    if closed:
        for side in (-1, 1):
            ey = side * 0.082
            add_capsule("ClosedEye_%d" % side, (0.145, ey, 0.042), 0.011, 0.068, mats["nose"],
                        rot=(side * math.radians(10), 0, math.radians(90)), sub=1, parent=head)
        return
    for side in (-1, 1):
        ey = side * 0.082
        add_sphere("Eye_%d" % side, (0.128, ey, 0.048), 0.042, mats["eye"], scale=(0.75, 0.92, 1.05), sub=1, parent=head)
        add_sphere("Spec1_%d" % side, (0.149, ey + side * 0.010, 0.060), 0.012, mats["spec"], scale=(0.45, 0.9, 0.9), sub=0, parent=head)
        add_sphere("Spec2_%d" % side, (0.150, ey - side * 0.008, 0.037), 0.007, mats["spec"], scale=(0.45, 0.9, 0.9), sub=0, parent=head)
        brow_rot_x = side * (math.radians(-18) if mood == "hot" else math.radians(12))
        add_capsule("Brow_%d" % side, (0.132, ey, 0.105 if mood == "cool" else 0.098), 0.014, 0.065, mats["fur_dark"],
                    rot=(brow_rot_x, 0, math.radians(90)), sub=1, parent=head)


def animate_breathe(torso, frames, panting=False):
    nf = max(1, int(frames))
    breath_rate = 12 if panting else 36
    breath_amp = 0.032 if panting else 0.015
    step = max(4, breath_rate // 2)
    for f in range(1, nf + 1, step):
        s = 1.0 + breath_amp * math.sin(f * (2 * math.pi / breath_rate))
        torso.scale = (1.0, s, s)
        torso.keyframe_insert("scale", frame=f)
    smooth_fcurves(torso)


def animate_idle_head(head, frames, head_pitch=0.0, curious=False):
    nf = max(1, int(frames))
    for f in range(1, nf + 1, 18):
        t = f / float(max(1, nf))
        yaw = math.radians(8) * math.sin(t * math.pi * 3.0)
        roll = math.radians(12 if curious else 4) * math.sin(t * math.pi * 2.0)
        head.rotation_euler = (roll, head_pitch + math.radians(4) * math.sin(t * math.pi * 4.0), yaw)
        head.keyframe_insert("rotation_euler", frame=f)
    smooth_fcurves(head)


def animate_floppy(piv, frames, side=1, amp_deg=5):
    nf = max(1, int(frames))
    for f in range(1, nf + 1, 15):
        sway = side * math.radians(amp_deg) * math.sin(f * 0.25 + side)
        piv.rotation_euler = (sway, 0, 0)
        piv.keyframe_insert("rotation_euler", frame=f)
    smooth_fcurves(piv)


def animate_wag(piv, frames, amp_deg=28):
    nf = max(1, int(frames))
    for f in range(1, nf + 1, 5):
        piv.rotation_euler = (0, 0, math.radians(amp_deg) * math.sin(f * 0.85))
        piv.keyframe_insert("rotation_euler", frame=f)
    smooth_fcurves(piv)


def build_quadruped(loc=(0, 0, 0), rot_z=0.0, pose="sit", mood="studio", panting=False,
                    wag=False, eyes_closed=False, frames=30, colors=None, name="ClayActor"):
    """Quadrúpede clay parametrizado (cachorro, gato ou mascote). Patas em z=0.

    pose: sit | lie_flat | stand | sleep | curious
    colors: dict opcional com fur, fur_dark, cream, collar
    """
    pal = dict(fur=(0.94, 0.40, 0.10), fur_dark=(0.78, 0.28, 0.06), cream=(0.98, 0.74, 0.44), collar=(0.90, 0.14, 0.16))
    if colors:
        pal.update(colors)
    mats = actor_mats(name, pal["fur"], pal["fur_dark"], pal["cream"], pal["collar"])
    dog = add_empty(name, loc=loc, rot=(0, 0, rot_z))
    nf = max(1, int(frames))
    pose_key = "lie_flat" if pose in ("lie_flat", "sleep") else pose

    if pose_key == "lie_flat":
        body_z, body_tilt = 0.165, 0.0
        head_loc = (0.36, 0.0, 0.26 if pose != "sleep" else 0.21)
        head_pitch = math.radians(8 if pose != "sleep" else 16)
    elif pose_key == "sit":
        body_z, body_tilt = 0.24, math.radians(-24)
        head_loc, head_pitch = (0.28, 0.0, 0.54), math.radians(4)
    else:
        body_z, body_tilt = 0.26, 0.0
        head_loc = (0.39, 0.0, 0.46)
        head_pitch = math.radians(-5 if pose == "curious" else 0)

    torso = add_empty(name + "Torso", loc=(0, 0, body_z), rot=(0, body_tilt, 0), parent=dog)
    add_capsule("BodyMesh", (0, 0, 0), 0.155, 0.68, mats["fur"], sub=2, parent=torso)
    add_capsule("BellyPatch", (0.04, 0, -0.055), 0.115, 0.52, mats["cream"], sub=2, parent=torso)
    animate_breathe(torso, nf, panting=panting)

    neck_x = 0.26 if pose_key == "lie_flat" else (0.19 if pose_key == "sit" else 0.29)
    neck_z = 0.22 if pose_key == "lie_flat" else (0.39 if pose_key == "sit" else 0.36)
    add_cyl("Neck", (neck_x, 0, neck_z), 0.095, 0.16, mats["fur"], rot=(0, math.radians(22), 0), bevel=0.02, parent=dog)
    import bpy
    bpy.ops.mesh.primitive_torus_add(major_radius=0.118, minor_radius=0.026, location=(neck_x + 0.01, 0, neck_z - 0.01),
                                    rotation=(0, math.radians(22), 0))
    col = bpy.context.object
    col.name = "Collar"
    set_smooth(col, sub=1)
    assign(col, mats["collar"])
    col.parent = dog
    add_cyl("CollarTag", (neck_x + 0.11, 0, neck_z - 0.06), 0.032, 0.012, mats["tag"], rot=(0, math.radians(70), 0), bevel=0.003, parent=dog)

    head = add_empty(name + "Head", loc=head_loc, rot=(0, head_pitch, 0), parent=dog)
    add_sphere("Skull", (0, 0, 0), 0.165, mats["fur"], scale=(1.08, 0.96, 0.98), sub=2, parent=head)
    add_capsule("Snout", (0.14, 0, -0.025), 0.078, 0.24, mats["fur"], sub=2, parent=head)
    add_sphere("CheekL", (0.055, 0.072, -0.040), 0.055, mats["fur"], sub=1, parent=head)
    add_sphere("CheekR", (0.055, -0.072, -0.040), 0.055, mats["fur"], sub=1, parent=head)
    add_sphere("Nose", (0.255, 0, -0.005), 0.042, mats["nose"], scale=(0.85, 1.12, 0.92), sub=1, parent=head)
    add_catchlight_eyes(head, mats, closed=eyes_closed or pose == "sleep", mood=mood)

    if panting:
        tongue_piv = add_empty("TonguePivot", loc=(0.18, 0, -0.072), parent=head)
        add_capsule("Tongue", (0.03, 0, -0.045), 0.032, 0.11, mats["tongue"], rot=(0, math.radians(65), 0), sub=2, parent=tongue_piv)
        for f in range(1, nf + 1, 4):
            tongue_piv.rotation_euler = (0, math.radians(16) * math.sin(f * 0.95), 0)
            tongue_piv.keyframe_insert("rotation_euler", frame=f)
        smooth_fcurves(tongue_piv)

    ear_droop = math.radians(18 if mood == "hot" else 5)
    for side in (-1, 1):
        ear_piv = add_empty("EarPivot_%d" % side, loc=(-0.03, side * 0.145, 0.065), parent=head)
        add_capsule("Ear_%d" % side, (-0.02, side * 0.035, -0.145), 0.056, 0.30, mats["fur_dark"],
                    rot=(side * (math.radians(-14) - ear_droop * 0.4), math.radians(78), 0), sub=2, parent=ear_piv)
        animate_floppy(ear_piv, nf, side=side, amp_deg=12 if pose == "curious" else 5)

    animate_idle_head(head, nf, head_pitch=head_pitch, curious=(pose == "curious"))

    paw_r = 0.048
    if pose_key == "lie_flat":
        for side in (-1, 1):
            add_capsule("LegF_%d" % side, (0.34, side * 0.11, 0.050), 0.046, 0.20, mats["fur"], sub=1, parent=dog)
            add_sphere("PawF_%d" % side, (0.43, side * 0.11, 0.042), paw_r, mats["cream"], scale=(1.2, 0.95, 0.72), sub=1, parent=dog)
            add_capsule("LegB_%d" % side, (-0.28, side * 0.13, 0.052), 0.050, 0.19, mats["fur"], sub=1, parent=dog)
            add_sphere("PawB_%d" % side, (-0.36, side * 0.13, 0.042), paw_r, mats["cream"], scale=(1.15, 0.95, 0.72), sub=1, parent=dog)
    elif pose_key == "sit":
        for side in (-1, 1):
            add_cyl("LegF_%d" % side, (0.19, side * 0.095, 0.155), 0.045, 0.24, mats["fur"], bevel=0.015, parent=dog)
            add_sphere("PawF_%d" % side, (0.21, side * 0.095, 0.036), paw_r, mats["cream"], scale=(1.25, 0.95, 0.75), sub=1, parent=dog)
            add_sphere("ThighB_%d" % side, (-0.16, side * 0.13, 0.12), 0.09, mats["fur"], sub=1, parent=dog)
            add_sphere("PawB_%d" % side, (-0.08, side * 0.14, 0.036), paw_r, mats["cream"], scale=(1.25, 0.95, 0.75), sub=1, parent=dog)
    else:
        for side in (-1, 1):
            add_cyl("LegF_%d" % side, (0.22, side * 0.095, 0.13), 0.046, 0.21, mats["fur"], bevel=0.015, parent=dog)
            add_sphere("PawF_%d" % side, (0.24, side * 0.095, 0.036), paw_r, mats["cream"], scale=(1.25, 0.95, 0.75), sub=1, parent=dog)
            add_cyl("LegB_%d" % side, (-0.23, side * 0.095, 0.13), 0.048, 0.21, mats["fur"], bevel=0.015, parent=dog)
            add_sphere("PawB_%d" % side, (-0.21, side * 0.095, 0.036), paw_r, mats["cream"], scale=(1.25, 0.95, 0.75), sub=1, parent=dog)

    tail_z = 0.165 if pose_key == "lie_flat" else (0.15 if pose_key == "sit" else 0.27)
    tail_x = -0.27 if pose_key != "sit" else -0.25
    tail_piv = add_empty("TailPivot", loc=(tail_x, 0, tail_z), parent=dog)
    tail_pitch = math.radians(-30 if wag else 18)
    add_capsule("TailMesh", (-0.08, 0, 0.04 if wag else 0.0), 0.028, 0.22, mats["fur"], rot=(0, tail_pitch, 0), sub=1, parent=tail_piv)
    if wag:
        animate_wag(tail_piv, nf)
    return dog
