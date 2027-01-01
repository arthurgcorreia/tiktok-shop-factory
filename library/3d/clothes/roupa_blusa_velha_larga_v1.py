"""roupa_blusa_velha_larga_v1 — blusa velha, larga e desbotada para o bonequinho de massinha.

Cobre a camiseta original do bonequinho com uma blusa bem mais larga, comprida e de
cor lavada/desbotada, com mangas folgadas presas aos ombros (acompanham os braços),
gola caída, barra irregular, manchas e remendo. Usada nos planos "antes" de histórias
em que o personagem aparece com roupa velha e larga.

Uso:
    p = BQ.build_bonequinho(...)
    from roupa_blusa_velha_larga_v1 import apply_old_loose_shirt
    apply_old_loose_shirt(p, variant="cinza_desbotado")

Variantes: cinza_desbotado, bege_desbotado, verde_desbotado.
Funciona com as bases corda, kokeshi e curly do char_clay_bonequinho_v1.
"""
import math
import bpy
import clay3d as C

VARIANTS = {
    "cinza_desbotado": dict(shirt=(0.56, 0.57, 0.55), stain=(0.40, 0.41, 0.39), patch=(0.50, 0.46, 0.40), collar=(0.46, 0.47, 0.45)),
    "bege_desbotado": dict(shirt=(0.70, 0.65, 0.53), stain=(0.52, 0.47, 0.36), patch=(0.58, 0.52, 0.40), collar=(0.58, 0.53, 0.42)),
    "verde_desbotado": dict(shirt=(0.50, 0.56, 0.46), stain=(0.36, 0.41, 0.33), patch=(0.55, 0.52, 0.40), collar=(0.41, 0.46, 0.38)),
}


def _descendants(o):
    out = []
    for ch in o.children:
        out.append(ch)
        out.extend(_descendants(ch))
    return out


def _shirt_material(p):
    mats = p.get("materials", {})
    return mats.get("shirt")


def apply_old_loose_shirt(p, variant="cinza_desbotado", width=1.0, name=None):
    """Veste o bonequinho p com a blusa velha larga. Devolve a lista de objetos criados."""
    v = VARIANTS[variant]
    tag = name or p["body"].name.replace("_body", "")
    body, head = p["body"], p["head"]
    shirt_mat = _shirt_material(p)
    created = []

    # 1) Esconde a camiseta original (malhas do tronco com o material da camiseta).
    hidden = []
    for o in body.children:
        if o.type == "MESH" and shirt_mat is not None and any(m == shirt_mat for m in o.data.materials):
            if o.location.z > 1.3:
                o.hide_render = True
                o.hide_viewport = True
                hidden.append(o.name)
    # Peças de moletom (capuz/bolso), se houver.
    for o in body.children:
        if o.type == "MESH" and shirt_mat is not None and o not in hidden and any(m == shirt_mat for m in o.data.materials):
            if o.location.z > 1.3:
                o.hide_render = True
                hidden.append(o.name)

    M = dict(
        shirt=C.clay(tag + "_blusa_velha", v["shirt"], rough=0.95),
        stain=C.clay(tag + "_blusa_velha_mancha", v["stain"], rough=0.97),
        patch=C.clay(tag + "_blusa_velha_remendo", v["patch"], rough=0.97),
        collar=C.clay(tag + "_blusa_velha_gola", v["collar"], rough=0.95),
    )

    def par(o, parent):
        o.parent = parent
        created.append(o)
        return o

    w = width
    # 2) Tronco largo: mais largo embaixo (cai solto), comprido até cobrir o quadril.
    torso = par(C.cylinder(loc=(0, 0, 1.66), r=0.60 * w, r2=0.50 * w, depth=1.12, mat=M["shirt"],
                           bevel=0.10, sub=1, verts=40, name=tag + "_blusa_velha_tronco"), body)
    torso.scale = (1.0, 0.80, 1.0)
    # Ombros caídos e largos.
    yoke = par(C.sphere((0, 0, 2.12), 0.50 * w, M["shirt"], seg=32, name=tag + "_blusa_velha_ombros"), body)
    yoke.scale = (1.12, 0.78, 0.42)
    # Gola redonda caída, um pouco torta.
    collar = par(C.cylinder(loc=(0, -0.01, 2.25), r=0.20, r2=0.22, depth=0.07, mat=M["collar"],
                            bevel=0.02, sub=1, verts=32, name=tag + "_blusa_velha_gola"), body)
    collar.scale = (1.15, 0.95, 1.0)
    collar.rotation_euler = (math.radians(4), math.radians(-5), 0)
    # Barra irregular: pequenas dobras na barra.
    for i, (x, dz, sx) in enumerate(((-0.36, -0.03, 0.20), (-0.05, 0.02, 0.22), (0.30, -0.04, 0.18))):
        fold = par(C.sphere((x * w, -0.40 * w, 1.12 + dz), 0.10, M["shirt"], seg=16,
                            name=tag + "_blusa_velha_barra_%d" % i), body)
        fold.scale = (sx / 0.10, 0.45, 0.55)
    # Manchas desbotadas e remendo na frente.
    st1 = par(C.sphere((-0.20 * w, -0.455 * w, 1.55), 0.10, M["stain"], seg=16, name=tag + "_blusa_velha_mancha_1"), body)
    st1.scale = (1.3, 0.18, 0.9)
    st2 = par(C.sphere((0.24 * w, -0.44 * w, 1.95), 0.07, M["stain"], seg=16, name=tag + "_blusa_velha_mancha_2"), body)
    st2.scale = (1.0, 0.18, 1.2)
    patch = par(C.cube(loc=(0.17 * w, -0.465 * w, 1.42), scale=(0.11, 0.012, 0.09), mat=M["patch"],
                       bevel=0.01, sub=0, name=tag + "_blusa_velha_remendo"), body)
    patch.rotation_euler = (0, math.radians(8), 0)

    # 3) Mangas folgadas presas aos ombros, cobrindo o braço até perto do cotovelo.
    for side in ("L", "R"):
        sh = p["shoulders"][side]
        sleeve = par(C.cylinder(loc=(0, 0, -0.24), r=0.20 * w, r2=0.17 * w, depth=0.50, mat=M["shirt"],
                                bevel=0.05, sub=1, verts=28, name=tag + "_blusa_velha_manga_" + side), sh)
        cuff = par(C.cylinder(loc=(0, 0, -0.47), r=0.185 * w, depth=0.05, mat=M["collar"],
                              bevel=0.015, sub=1, verts=28, name=tag + "_blusa_velha_punho_" + side), sh)
        # o braço de cima do moletom pode estar pintado; mantém como está.
    p["old_shirt"] = dict(variant=variant, hidden=hidden, objects=[o.name for o in created])
    return created
