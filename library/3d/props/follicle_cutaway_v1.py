"""prop_follicle_cutaway_v1 — Corte 3D explicativo da pele e folículo capilar em estilo massinha.

Variantes:
  - dormant_patchy: folículos adormecidos com fios finos/ralos e pulsação suave
  - active_thick: gotas aquosas absorvidas na raiz e fios engrossando/crescendo suavemente
"""
import math
import bpy
import clay3d as C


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


def _key(obj, path, frame, val):
    setattr(obj, path, val)
    obj.keyframe_insert(path, frame=frame)
    _ease(obj)


def _par(o, p):
    o.parent = p
    return o


def build_follicle_cutaway(loc=(0, 0, 0), variant="dormant_patchy", frames=180, name="FoliculoExplicativo"):
    """Constrói bloco 3D de corte de pele em massinha suave com 5 folículos visíveis na face frontal do corte."""
    if variant not in ("dormant_patchy", "active_thick"):
        raise ValueError(f"Variante desconhecida: {variant}")

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    root = bpy.context.object
    root.name = f"explainer_{name}"

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    fx_root = bpy.context.object
    fx_root.name = f"fx_{name}_Drops"

    m_epi = C.clay(f"{name}_epidermis", (0.97, 0.78, 0.65), rough=0.68)
    m_derm = C.clay(f"{name}_dermis", (0.93, 0.56, 0.50), rough=0.72)
    m_hypo = C.clay(f"{name}_hypo", (0.96, 0.79, 0.42), rough=0.75)
    m_pore = C.clay(f"{name}_pore", (0.72, 0.36, 0.34), rough=0.75)
    m_hair = C.clay(f"{name}_hair", (0.10, 0.07, 0.06), rough=0.42)

    if variant == "dormant_patchy":
        m_bulb = C.clay(f"{name}_bulb", (0.50, 0.58, 0.72), rough=0.50)
    else:
        m_bulb = C.clay(f"{name}_bulb", (0.14, 0.84, 0.92), rough=0.25, emission=0.85)

    m_drop = C.clay(f"{name}_drop", (0.20, 0.86, 1.0), rough=0.10, emission=0.55)

    # Bloco de corte da pele posicionado de y=0.0 até y=+1.10 (face frontal do corte exposta em y=0.0!)
    _par(C.cube(loc=(0, 0.55, 0.22), scale=(1.55, 0.55, 0.22), mat=m_hypo, bevel=0.05, sub=1, name=f"{name}_hypo"), root)
    _par(C.cube(loc=(0, 0.55, 0.72), scale=(1.58, 0.56, 0.34), mat=m_derm, bevel=0.05, sub=1, name=f"{name}_derm"), root)
    _par(C.cube(loc=(0, 0.55, 1.16), scale=(1.60, 0.57, 0.14), mat=m_epi, bevel=0.05, sub=1, name=f"{name}_epi"), root)

    # 5 folículos esculpidos NA FACE FRONTAL DO CORTE (y = -0.04) para leitura 100% nítida!
    xs = (-1.02, -0.51, 0.0, 0.51, 1.02)
    bulbs = []
    hairs = []
    drops = []

    for i, x in enumerate(xs):
        y_ch = -0.03
        # Canal folicular em alto-relevo aberto no corte
        _par(C.cylinder(loc=(x, y_ch, 0.84), r=0.092, r2=0.072, depth=0.80, mat=m_pore, bevel=0.015, sub=1, verts=20, name=f"{name}_ch_{i}"), root)

        # Bulbo na raiz bem visível
        bulb = _par(C.sphere((x, y_ch - 0.03, 0.44), 0.145 if variant == "active_thick" else 0.115, m_bulb, seg=20, name=f"{name}_bulb_{i}"), root)
        bulbs.append(bulb)

        # Fio de barba saindo do bulbo até acima da epiderme
        h_r = 0.048 if variant == "active_thick" else 0.022
        h_len = 1.45 if variant == "active_thick" else 0.82
        hair = _par(C.cylinder(loc=(x, y_ch - 0.03, 0.48 + h_len * 0.5), r=h_r, r2=h_r * 0.52, depth=h_len, mat=m_hair, bevel=0.008, sub=1, verts=16, name=f"{name}_hair_{i}"), root)
        hairs.append(hair)

        if variant == "dormant_patchy":
            # Pulsação bem suave e contida (mantém energy/s < 0.15)
            _key(bulb, "scale", 1, (0.95, 0.95, 0.95))
            _key(bulb, "scale", frames // 2, (1.06, 1.06, 1.06))
            _key(bulb, "scale", frames, (0.95, 0.95, 0.95))
        else:
            # Gotas aquosas (em fx_root separado) descem até o bulbo, que ativa e faz o fio crescer forte!
            drop = _par(C.sphere((x, y_ch - 0.10, 2.35), 0.075, m_drop, seg=16, name=f"{name}_drop_{i}"), fx_root)
            drop.scale = (0.85, 0.85, 1.35)
            drops.append(drop)

            f_drop_start = 4 + i * 7
            f_drop_hit = min(frames - 50, f_drop_start + 36)
            f_absorb = min(frames - 30, f_drop_hit + 20)

            _key(drop, "location", 1, (x, y_ch - 0.10, 2.45))
            _key(drop, "scale", 1, (0.01, 0.01, 0.01))
            _key(drop, "scale", f_drop_start, (0.85, 0.85, 1.35))
            _key(drop, "location", f_drop_start, (x, y_ch - 0.10, 2.25))
            _key(drop, "location", f_drop_hit, (x, y_ch - 0.07, 1.24))
            _key(drop, "location", f_absorb, (x, y_ch - 0.05, 0.45))
            _key(drop, "scale", f_absorb - 4, (0.65, 0.65, 0.90))
            _key(drop, "scale", f_absorb + 4, (0.01, 0.01, 0.01))

            # Bulbo expande suavemente ao absorver
            _key(bulb, "scale", 1, (0.92, 0.92, 0.92))
            _key(bulb, "scale", f_absorb, (0.94, 0.94, 0.94))
            _key(bulb, "scale", min(frames, f_absorb + 45), (1.12, 1.12, 1.12))

            # Fio engrossa e cresce suavemente (sem estourar energy/s)
            z_base = 0.48
            s0, s1 = 0.50, 1.15
            hair.parent = fx_root
            _key(hair, "scale", 1, (0.52, 0.52, s0))
            _key(hair, "location", 1, (x, y_ch - 0.03, z_base + h_len * 0.5 * s0))
            _key(hair, "scale", f_absorb, (0.56, 0.56, s0 + 0.04))
            _key(hair, "location", f_absorb, (x, y_ch - 0.03, z_base + h_len * 0.5 * (s0 + 0.04)))
            f_grow_end = min(frames - 8, f_absorb + 65)
            _key(hair, "scale", f_grow_end, (1.22, 1.22, s1))
            _key(hair, "location", f_grow_end, (x, y_ch - 0.03, z_base + h_len * 0.5 * s1))

    return dict(root=root, fx_root=fx_root, bulbs=bulbs, hairs=hairs, drops=drops)
