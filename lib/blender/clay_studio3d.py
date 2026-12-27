"""clay_studio3d — núcleo técnico do padrão 3D v3 (diorama clay), extraído do vídeo
aprovado tapete-gelado-cachorro-3d-v1 (26/12/2026).

Qualidade que este módulo padroniza:
  Cycles + AgX Punchy, materiais PBR com subsurface/coat, primitivas suaves,
  câmera TRACK_TO com profundidade de campo, luz de 3 pontos por clima,
  foto original real do produto em plano, efeitos 3D (ondas, brilhos, setas).

Não modela o produto. Não constrói personagem humano. Personagem, cenário,
roteiro e composição continuam livres: o agente escolhe paleta, props e poses.
Uso: dentro do Blender 4.5 LTS. Caminhos de foto sempre relativos a ROOT.
"""
import math
import os

import bpy
import bmesh
from mathutils import Vector

# Perfil de cor do vídeo aprovado. O rodapé do template aplica isto depois do shot.
VIEW_TRANSFORM = "AgX"
VIEW_LOOK = "AgX - Punchy"
EXPOSURE = 0.15

# Moods de luz. Paleta e energia são o padrão; o agente pode passar cores próprias.
LIGHT_MOODS = {
    "hot": dict(
        world=(0.98, 0.72, 0.44), world_strength=0.85,
        key=((1.0, 0.84, 0.58), 420), fill=((0.98, 0.76, 0.52), 140), rim=((1.0, 0.65, 0.35), 180),
    ),
    "cool": dict(
        world=(0.72, 0.89, 1.0), world_strength=0.95,
        key=((0.90, 0.97, 1.0), 380), fill=((0.68, 0.88, 1.0), 170), rim=((0.55, 0.86, 1.0), 190),
    ),
    "studio": dict(
        world=(0.86, 0.92, 0.98), world_strength=0.90,
        key=((0.98, 0.97, 0.95), 400), fill=((0.76, 0.90, 1.0), 160), rim=((0.65, 0.88, 1.0), 180),
    ),
}


def srgb(c):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def apply_color_management(scene=None, exposure=EXPOSURE):
    scene = scene or bpy.context.scene
    scene.view_settings.view_transform = VIEW_TRANSFORM
    try:
        scene.view_settings.look = VIEW_LOOK
    except Exception:
        pass
    scene.view_settings.exposure = exposure
    return scene


def configure_cycles(scene=None, samples=6, res=(720, 1280), fps=30, frames=1):
    """Cycles no perfil do render aprovado: 720x1280, amostras do factory, OIDN."""
    scene = scene or bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 8
    scene.render.resolution_x, scene.render.resolution_y = int(res[0]), int(res[1])
    scene.render.resolution_percentage = 100
    scene.render.fps = int(fps)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.frame_start = 1
    scene.frame_end = max(1, int(frames))
    apply_color_management(scene)
    return scene


def clear_scene(samples=6, res=(720, 1280), fps=30, frames=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return configure_cycles(bpy.context.scene, samples=samples, res=res, fps=fps, frames=frames)


def mat_pbr(name, color, rough=0.45, metal=0.0, coat=0.0, subsurf=0.0,
            emission=None, em_strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = srgb(color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if subsurf > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurf
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if emission is not None and em_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = srgb(emission)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    return m


def mat_image_card(name, img_path, emit_strength=0.35, rough=0.35, alpha_blend=True):
    """Material de foto original. O produto nunca é geometria: só pixels da foto."""
    if not img_path or not os.path.isfile(img_path):
        raise FileNotFoundError("foto original do produto ausente: %s" % img_path)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(img_path, check_existing=True)
    try:
        img.pack()
    except Exception:
        pass
    tex.image = img
    tex.extension = "CLIP"
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    if alpha_blend:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m, img


def mat_tile_floor(name, tile_col, grout_col, scale=2.2):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.30
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.15
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, 1.0)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Color1"].default_value = srgb(tile_col)
    brick.inputs["Color2"].default_value = srgb(tuple(max(0, v - 0.03) for v in tile_col))
    brick.inputs["Mortar"].default_value = srgb(grout_col)
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.025
    brick.inputs["Mortar Smooth"].default_value = 0.1
    brick.inputs["Brick Width"].default_value = 0.5
    brick.inputs["Row Height"].default_value = 0.5
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def set_smooth(obj, sub=2, bevel=None):
    if bevel:
        bm = obj.modifiers.new("Bevel", "BEVEL")
        bm.width = bevel
        bm.segments = 3
        bm.limit_method = "ANGLE"
    if sub:
        sd = obj.modifiers.new("Subsurf", "SUBSURF")
        sd.levels = sub
        sd.render_levels = sub
    if getattr(obj.data, "polygons", None):
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


def add_box(name, loc, scale, mat, rot=(0, 0, 0), sub=0, bevel=0.02, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    set_smooth(o, sub=sub, bevel=bevel)
    assign(o, mat)
    if parent:
        o.parent = parent
    return o


def add_sphere(name, loc, radius, mat, scale=(1, 1, 1), rot=(0, 0, 0), seg=32, sub=1, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(8, seg // 2), radius=radius, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    set_smooth(o, sub=sub, bevel=None)
    assign(o, mat)
    if parent:
        o.parent = parent
    return o


def add_cyl(name, loc, r, depth, mat, rot=(0, 0, 0), verts=32, bevel=0.01, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    set_smooth(o, sub=0, bevel=bevel)
    assign(o, mat)
    if parent:
        o.parent = parent
    return o


def add_capsule(name, loc, r, length, mat, rot=(0, 0, 0), sub=2, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=r, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    bm = bmesh.new()
    bm.from_mesh(o.data)
    half = max(0.0, length * 0.5 - r)
    for v in bm.verts:
        if v.co.x > 0:
            v.co.x += half
        elif v.co.x < 0:
            v.co.x -= half
    bm.to_mesh(o.data)
    bm.free()
    set_smooth(o, sub=sub, bevel=None)
    assign(o, mat)
    if parent:
        o.parent = parent
    return o


def add_image_plane(name, img_path, width, loc, rot=(0, 0, 0), emit=0.35, rough=0.35, parent=None):
    """Plano com a foto original. Use para produto, TV, quadro, mapa — nunca para redesenhar o produto."""
    mat, img = mat_image_card("mat_" + name, img_path, emit_strength=emit, rough=rough, alpha_blend=True)
    w_px, h_px = img.size[0], img.size[1]
    aspect = (h_px / float(w_px)) if w_px > 0 else 1.0
    height = width * aspect
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = (width, height, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(o, mat)
    if parent:
        o.parent = parent
    return o


def add_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    e.rotation_euler = rot
    if parent:
        e.parent = parent
    return e


def key(obj, prop, frame, val=None):
    if val is not None:
        setattr(obj, prop, val)
    obj.keyframe_insert(data_path=prop, frame=frame)


def smooth_fcurves(obj):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"


def set_world_and_lights(mood="studio", palette=None):
    """Luz de 3 pontos + mundo colorido. mood: hot | cool | studio. palette sobrescreve cores."""
    scene = bpy.context.scene
    spec = dict(LIGHT_MOODS.get(mood) or LIGHT_MOODS["studio"])
    if palette:
        spec.update(palette)
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb(spec["world"])
    bg.inputs["Strength"].default_value = spec["world_strength"]

    def _area(loc, energy, color, size, rot):
        bpy.ops.object.light_add(type="AREA", location=loc)
        lamp = bpy.context.object
        lamp.data.energy = energy
        lamp.data.color = color
        lamp.data.size = size
        lamp.rotation_euler = rot
        return lamp

    key_col, key_e = spec["key"]
    fill_col, fill_e = spec["fill"]
    rim_col, rim_e = spec["rim"]
    _area((-2.4, -2.2, 3.3), key_e, key_col, 2.4, (math.radians(48), math.radians(-18), math.radians(-38)))
    _area((2.6, -2.6, 2.5), fill_e, fill_col, 3.0, (math.radians(58), math.radians(15), math.radians(38)))
    _area((0.2, 2.2, 3.0), rim_e, rim_col, 2.2, (math.radians(-45), 0, 0))
    return scene


def setup_camera(loc, target, lens=44.0, dof_dist=None, fstop=4.0):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    cam.data.clip_end = 100.0
    bpy.context.scene.camera = cam
    tgt = add_empty("CamTarget", loc=target)
    c = cam.constraints.new("TRACK_TO")
    c.target = tgt
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    if dof_dist is not None:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = dof_dist
        cam.data.dof.aperture_fstop = fstop
    return cam, tgt


def move_camera(cam, tgt, keys, ev=None, label="câmera"):
    """keys: lista de (frame, loc_cam, loc_alvo). Sempre registre o movimento com EV/EVF."""
    for i, (frame, loc, target) in enumerate(keys):
        key(cam, "location", frame, loc)
        if tgt is not None and target is not None:
            key(tgt, "location", frame, target)
        if ev and i == 0:
            ev("camera_move", frame, label)
    smooth_fcurves(cam)
    if tgt is not None:
        smooth_fcurves(tgt)
    return cam, tgt


def add_heat_waves(center, count=3, height=0.45, frames=30):
    m_heat = mat_pbr("HeatWave", (1.0, 0.48, 0.14), rough=0.3, emission=(1.0, 0.42, 0.10), em_strength=1.6, alpha=0.65)
    grp = add_empty("HeatWaves", loc=center)
    nf = max(1, int(frames))
    for i in range(count):
        ox = (i - (count - 1) * 0.5) * 0.14
        curve_data = bpy.data.curves.new("HeatCurve_%d" % i, type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.bevel_depth = 0.014
        curve_data.bevel_resolution = 3
        spl = curve_data.splines.new("NURBS")
        pts = 7
        spl.points.add(pts - 1)
        for k in range(pts):
            t = k / float(pts - 1)
            spl.points[k].co = (ox + math.sin(t * math.pi * 2.5 + i) * 0.045, 0, t * height, 1)
        obj = bpy.data.objects.new("HeatWave_%d" % i, curve_data)
        bpy.context.collection.objects.link(obj)
        assign(obj, m_heat)
        obj.parent = grp
        for f in range(1, nf + 1, 10):
            obj.location = (0, 0, 0.05 * math.sin(f * 0.25 + i))
            obj.keyframe_insert("location", frame=f)
        smooth_fcurves(obj)
    return grp


def add_sparkles(center, count=8, radius=0.55, frames=30, color=(0.55, 0.94, 1.0)):
    m_ice = mat_pbr("Sparkle", color, rough=0.1, emission=color, em_strength=2.6)
    grp = add_empty("Sparkles", loc=center)
    nf = max(1, int(frames))
    for i in range(count):
        ang = i * (2 * math.pi / count) + 0.3
        r = radius * (0.55 + 0.45 * ((i * 37) % 10) / 10.0)
        sx, sy = math.cos(ang) * r, math.sin(ang) * r
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.022, location=(sx, sy, 0.06))
        sp = bpy.context.object
        sp.name = "Sparkle_%d" % i
        sp.scale = (1.0, 1.0, 1.8)
        assign(sp, m_ice)
        sp.parent = grp
        for f in range(1, nf + 1, 12):
            phase = ((f / 45.0) + i * 0.17) % 1.0
            sp.location = (sx, sy, 0.04 + phase * 0.42)
            sc = math.sin(phase * math.pi) * 1.15
            sp.scale = (sc, sc, sc * 1.6)
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("scale", frame=f)
        smooth_fcurves(sp)
    return grp


def add_thermal_arrow(name, start, end, color_warm=True, frames=30):
    col = (1.0, 0.42, 0.12) if color_warm else (0.18, 0.82, 1.0)
    m = mat_pbr("Arrow_" + name, col, rough=0.25, emission=col, em_strength=1.5)
    v0, v1 = Vector(start), Vector(end)
    dv = v1 - v0
    length = dv.length
    mid = (v0 + v1) * 0.5
    q = dv.normalized().to_track_quat("Z", "Y")
    grp = add_empty(name, loc=mid, rot=q.to_euler())
    add_cyl(name + "_shaft", (0, 0, -0.05), 0.024, max(0.05, length - 0.12), m, bevel=0.005, parent=grp)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.065, radius2=0.0, depth=0.14, location=(0, 0, length * 0.5 - 0.05))
    cone = bpy.context.object
    cone.name = name + "_head"
    set_smooth(cone, sub=0)
    assign(cone, m)
    cone.parent = grp
    nf = max(1, int(frames))
    for f in range(1, nf + 1, 10):
        off = 0.06 * math.sin(f * 0.35)
        grp.location = mid + dv.normalized() * off
        grp.keyframe_insert("location", frame=f)
    smooth_fcurves(grp)
    return grp


def real_product_plane(img_path, width, loc, rot=(0, 0, 0), emit=0.22, name="RealProductPhoto"):
    """Única forma permitida de mostrar o produto: foto original real em plano."""
    return add_image_plane(name, img_path, width=width, loc=loc, rot=rot, emit=emit, rough=0.28)


def hero_photo_stage(img_path, width=0.96, loc=(0.0, 0.0, 0.66), pedestal=True):
    """Palco do reveal: pedestal + foto original. Sem modelar o produto."""
    if pedestal:
        m_ped = mat_pbr("Pedestal", (0.90, 0.97, 1.0), rough=0.22, emission=(0.45, 0.85, 1.0), em_strength=0.35)
        add_cyl("HeroPedestal", (loc[0], loc[1], 0.03), 0.75, 0.06, m_ped, verts=48, bevel=0.015)
    return real_product_plane(img_path, width=width, loc=loc, rot=(math.radians(86), 0, 0), emit=0.50, name="HeroProductReal")
