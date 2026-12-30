"""hair_stylized_v1 — Cabelos estilizados paramétricos em camadas suaves (Pixar/clay).

Variantes reutilizáveis:
  - curto_baguncado: topete moderno bagunçado acima da testa (rosto 100% livre)
  - longo_ondulado_franja: cabelo longo suave enquadrando o rosto sem cobrir olhos/sobrancelhas
  - coque_alto: coque alto casual com mechas suaves
"""
import math
import bpy
from clay_studio3d import add_empty, add_sphere, assign, mat_pbr


def _add_strand(name, pts, radii, mat, parent=None):
    curve_data = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = 5
    curve_data.use_fill_caps = True
    spl = curve_data.splines.new("NURBS")
    spl.points.add(len(pts) - 1)
    for i, (p, r) in enumerate(zip(pts, radii)):
        spl.points[i].co = (p[0], p[1], p[2], 1.0)
        spl.points[i].radius = r
    spl.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    assign(obj, mat)
    if parent:
        obj.parent = parent
    return obj


def build_stylized_hair(
    head_parent,
    variant="curto_baguncado",
    color=(0.14, 0.09, 0.06),
    prefix="Hair",
):
    """Constrói cabelo estilizado suave conectado ao head_parent, deixando rosto/olhos 100% livres."""
    root = add_empty(f"{prefix}_Root", loc=(0, 0, 0), parent=head_parent)
    # Acabamento argila/Pixar macio (sem brilho plástico duro)
    mat_hair = mat_pbr(f"{prefix}_Mat", color, rough=0.64, coat=0.06, subsurf=0.08)

    # Calota posicionada atrás/acima da testa (y=+0.055, z=+0.072) para NUNCA tampar olhos/sobrancelhas
    add_sphere(
        f"{prefix}_Cap",
        (0.0, 0.052, 0.078),
        0.168,
        mat_hair,
        scale=(1.04, 0.96, 0.86),
        sub=2,
        parent=root,
    )

    if variant == "curto_baguncado":
        # Nuca limpa
        add_sphere(f"{prefix}_Back", (0.0, 0.078, 0.005), 0.148, mat_hair, scale=(0.98, 0.78, 0.92), sub=2, parent=root)
        # Topete moderno alto acima da linha da testa (z >= 0.145)
        tufts = [
            ([(-0.07, 0.02, 0.19), (-0.09, -0.07, 0.21), (-0.11, -0.14, 0.165)], [0.045, 0.042, 0.022]),
            ([(-0.01, 0.03, 0.20), (-0.02, -0.08, 0.24), (-0.03, -0.15, 0.185)], [0.052, 0.048, 0.024]),
            ([(0.05, 0.03, 0.20), (0.06, -0.08, 0.23), (0.08, -0.15, 0.175)], [0.048, 0.044, 0.022]),
            ([(0.10, 0.02, 0.17), (0.13, -0.04, 0.18), (0.14, -0.10, 0.135)], [0.038, 0.035, 0.018]),
            ([(-0.11, 0.02, 0.16), (-0.14, -0.04, 0.16), (-0.15, -0.09, 0.120)], [0.036, 0.032, 0.016]),
        ]
        for idx, (pts, rads) in enumerate(tufts):
            _add_strand(f"{prefix}_Tuft_{idx}", pts, rads, mat_hair, parent=root)

    elif variant == "longo_ondulado_franja":
        # Volume posterior macio
        add_sphere(f"{prefix}_BackVol", (0.0, 0.095, -0.035), 0.182, mat_hair, scale=(1.10, 0.84, 1.18), sub=2, parent=root)
        # Franja lateral suave acima das sobrancelhas (z >= 0.135)
        bangs = [
            ([(0.00, 0.01, 0.20), (-0.07, -0.09, 0.185), (-0.14, -0.10, 0.125)], [0.044, 0.040, 0.020]),
            ([(0.01, 0.01, 0.20), (0.08, -0.09, 0.185), (0.15, -0.09, 0.120)], [0.046, 0.042, 0.022]),
        ]
        for idx, (pts, rads) in enumerate(bangs):
            _add_strand(f"{prefix}_Bang_{idx}", pts, rads, mat_hair, parent=root)
        # Ondas laterais caindo suavemente atrás das bochechas e nos ombros
        for side in (-1, 1):
            for j, oy in enumerate((0.00, 0.06)):
                sx = side * (0.162 + j * 0.014)
                pts = [
                    (sx * 0.88, oy + 0.01, 0.13),
                    (sx * 1.10, oy + 0.02, -0.02),
                    (sx * 1.00, oy + 0.05, -0.18),
                    (sx * 1.12, oy + 0.01, -0.32),
                ]
                rads = [0.042, 0.046, 0.040, 0.020]
                _add_strand(f"{prefix}_Wave_{side}_{j}", pts, rads, mat_hair, parent=root)
        # Mechas traseiras suaves
        for k, ox in enumerate((-0.09, 0.0, 0.09)):
            pts = [
                (ox, 0.13, 0.10),
                (ox * 1.08, 0.16, -0.08),
                (ox * 1.04, 0.15, -0.24),
                (ox * 1.10, 0.17, -0.35),
            ]
            _add_strand(f"{prefix}_BackWave_{k}", pts, [0.054, 0.058, 0.050, 0.026], mat_hair, parent=root)

    elif variant == "coque_alto":
        add_sphere(f"{prefix}_Bun", (0.0, 0.075, 0.24), 0.092, mat_hair, scale=(1.05, 1.0, 0.92), sub=2, parent=root)
        for side in (-1, 1):
            pts = [(side * 0.13, 0.01, 0.14), (side * 0.16, -0.04, 0.03), (side * 0.15, -0.03, -0.07)]
            _add_strand(f"{prefix}_Wispy_{side}", pts, [0.024, 0.020, 0.010], mat_hair, parent=root)

    return root
