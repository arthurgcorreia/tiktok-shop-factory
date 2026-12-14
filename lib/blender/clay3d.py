"""clay3d — biblioteca reutilizável de cenas 3D estilo "massinha" (formato FORMATO_3D_PADRAO).
Uso: dentro do Blender (blender -b -P script.py -- args). Testado no Blender 4.5.17 LTS, Eevee Next (CPU/llvmpipe).
Tudo feito à mão em geometria procedural: nada de IA generativa.
"""
import bpy, math, random, os
from mathutils import Vector, Euler

PALETTE = {
    'sky_top': (0.42, 0.70, 0.98), 'sky_bottom': (0.80, 0.90, 1.0),
    'floor': (0.93, 0.80, 0.68), 'fabric': (0.62, 0.52, 0.86), 'fabric_dark': (0.42, 0.32, 0.70),
    'pill': (0.80, 0.73, 0.96), 'cap': (0.95, 0.45, 0.42), 'device': (0.07, 0.30, 0.20),
    'device_dark': (0.04, 0.17, 0.12), 'copper': (0.85, 0.50, 0.30), 'metal': (0.78, 0.80, 0.84),
    'blade': (0.92, 0.93, 0.96), 'skin': (0.96, 0.70, 0.56), 'red': (0.95, 0.25, 0.22),
    'green_ok': (0.25, 0.80, 0.45), 'white': (0.97, 0.97, 0.97), 'compartment': (0.75, 0.88, 0.85),
}

def srgb(c):
    """converte cor sRGB (0-1) para linear (Blender trabalha em linear)."""
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)

# ---------------------------------------------------------------- cena / render
def new_scene(frames, fps=30, res=(720, 1280), samples=16, engine='BLENDER_EEVEE_NEXT'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = 1, max(1, frames)
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.compression = 15
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    if engine == 'CYCLES':
        sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    else:
        e = sc.eevee
        e.taa_render_samples = samples
        try: e.use_shadows = True
        except Exception: pass
        try:
            e.use_raytracing = False
            e.shadow_resolution_scale = 1.0
        except Exception: pass
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    return sc

def sky_world(top=None, bottom=None, ambient=0.55):
    """fundo em gradiente (só para raios da câmera) + luz ambiente suave."""
    top = srgb(top or PALETTE['sky_top']); bottom = srgb(bottom or PALETTE['sky_bottom'])
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; n = nt.nodes; l = nt.links; n.clear()
    out = n.new('ShaderNodeOutputWorld'); tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ')
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = bottom; ramp.color_ramp.elements[1].color = top
    ramp.color_ramp.elements[0].position = 0.15; ramp.color_ramp.elements[1].position = 0.9
    bg_cam = n.new('ShaderNodeBackground'); bg_amb = n.new('ShaderNodeBackground')
    bg_amb.inputs[0].default_value = srgb((0.85, 0.90, 1.0)); bg_amb.inputs[1].default_value = ambient
    lp = n.new('ShaderNodeLightPath'); mix = n.new('ShaderNodeMixShader')
    l.new(tc.outputs['Window'], sep.inputs[0]); l.new(sep.outputs['Y'], ramp.inputs[0]); l.new(ramp.outputs[0], bg_cam.inputs[0])
    l.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); l.new(bg_amb.outputs[0], mix.inputs[1]); l.new(bg_cam.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    return w

def flat_world(color, ambient=0.6):
    w = bpy.data.worlds.new('flat'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; n = nt.nodes; l = nt.links; n.clear()
    out = n.new('ShaderNodeOutputWorld'); lp = n.new('ShaderNodeLightPath'); mix = n.new('ShaderNodeMixShader')
    a = n.new('ShaderNodeBackground'); a.inputs[0].default_value = srgb((0.9, 0.92, 1.0)); a.inputs[1].default_value = ambient
    b = n.new('ShaderNodeBackground'); b.inputs[0].default_value = srgb(color)
    l.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); l.new(a.outputs[0], mix.inputs[1]); l.new(b.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])

def studio_lights(target=(0, 0, 0), scale=1.0, key=900, fill=250, rim=500, sun_energy=1.0):
    """rig de estúdio macio: key grande (sombra suave), fill e rim."""
    t = Vector(target); objs = []
    for name, loc, energy, size in (('key', (4, -5, 7), key, 6), ('fill', (-6, -3, 3), fill, 8), ('rim', (-1, 6, 6), rim, 5)):
        bpy.ops.object.light_add(type='AREA', location=t + Vector(loc) * scale)
        L = bpy.context.object; L.name = name; L.data.energy = energy * scale * scale; L.data.size = size * scale
        L.data.color = (1, 0.97, 0.93) if name == 'key' else (0.92, 0.95, 1)
        d = t - L.location; L.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); objs.append(L)
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(35), math.radians(10), math.radians(30)))
    sun = bpy.context.object; sun.data.energy = sun_energy; sun.data.angle = math.radians(25); objs.append(sun)
    return objs

# ---------------------------------------------------------------- materiais
def clay(name, color, rough=0.72, sss=0.0, emission=0.0, alpha=1.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.35
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.3, 0.15, 0.1)
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emission:
        b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = emission
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: m.blend_method = 'BLEND'
    m.diffuse_color = srgb(color)
    return m

def knit_clay(name, color, scale=6.0, strength=0.5, rough=0.85):
    """massinha com nervuras de tricô (bump procedural)."""
    m = clay(name, color, rough=rough); nt = m.node_tree; n = nt.nodes; l = nt.links
    b = n['Principled BSDF']; tc = n.new('ShaderNodeTexCoord'); wave = n.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'; wave.bands_direction = 'X'; wave.inputs['Scale'].default_value = scale
    wave.inputs['Distortion'].default_value = 1.5; wave.inputs['Detail'].default_value = 1.0
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength
    l.new(tc.outputs['Object'], wave.inputs['Vector']); l.new(wave.outputs['Fac'], bump.inputs['Height']); l.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def image_cutout_mat(name, path, emission=1.0):
    """material de foto REAL recortada (PNG com alfa): cor fiel (emissão) + transparência."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; l = nt.links; n.clear()
    out = n.new('ShaderNodeOutputMaterial'); tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
    tex.interpolation = 'Cubic'
    em = n.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = emission
    tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader')
    l.new(tex.outputs['Color'], em.inputs['Color']); l.new(tex.outputs['Alpha'], mix.inputs[0])
    l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: m.blend_method = 'BLEND'
    return m, tex.image

def assign(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o

# ---------------------------------------------------------------- primitivas
def smooth(o, sub=2, bevel=None):
    if bevel:
        bm = o.modifiers.new('bevel', 'BEVEL'); bm.width = bevel; bm.segments = 4; bm.limit_method = 'ANGLE'
    if sub:
        s = o.modifiers.new('sub', 'SUBSURF'); s.levels = sub; s.render_levels = sub
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    for p in o.data.polygons: p.use_smooth = True
    return o

def cube(loc=(0, 0, 0), scale=(1, 1, 1), mat=None, bevel=0.1, sub=2, name='cube'):
    bpy.ops.mesh.primitive_cube_add(size=2, location=loc); o = bpy.context.object; o.name = name
    o.scale = scale; bpy.ops.object.transform_apply(scale=True)
    smooth(o, sub=sub, bevel=bevel)
    if mat: assign(o, mat)
    return o

def sphere(loc=(0, 0, 0), r=1, mat=None, seg=48, name='sphere'):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2); o = bpy.context.object; o.name = name
    smooth(o, sub=0)
    if mat: assign(o, mat)
    return o

def cylinder(loc=(0, 0, 0), r=1, depth=1, mat=None, r2=None, verts=64, bevel=0.05, sub=1, rot=(0, 0, 0), name='cyl'):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    smooth(o, sub=sub, bevel=bevel)
    if mat: assign(o, mat)
    return o

def floor(color=None, size=200, z=0.0, mat=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); o = bpy.context.object; o.name = 'floor'
    assign(o, mat or clay('floor', color or PALETTE['floor'], rough=0.9)); return o

def fuzzy_pill(loc=(0, 0, 0), r=0.25, mat=None, seed=0, name='pill'):
    """bolinha de tecido: esfera irregular, fosca (massinha)."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=loc); o = bpy.context.object; o.name = name
    tex = bpy.data.textures.new('pillnoise%d' % seed, 'CLOUDS'); tex.noise_scale = 0.35 * r / 0.25; tex.noise_depth = 2
    d = o.modifiers.new('disp', 'DISPLACE'); d.texture = tex; d.strength = r * 0.35; d.mid_level = 0.5
    d.texture_coords = 'OBJECT'
    smooth(o, sub=1)
    o.scale = (1, 1, 0.82)
    if mat: assign(o, mat)
    return o

def add_fuzz(o, count=120, length=0.08, mat=None):
    """fiapos de cabelo (partículas hair) sobre um objeto — dá textura de lã."""
    ps = o.modifiers.new('fuzz', 'PARTICLE_SYSTEM').particle_system; st = ps.settings
    st.type = 'HAIR'; st.count = count; st.hair_length = length; st.use_advanced_hair = True
    st.root_radius = 0.6; st.tip_radius = 0.1; st.radius_scale = 0.012
    st.child_type = 'NONE'; st.brownian_factor = 0.02
    if mat: o.data.materials.append(mat); st.material = len(o.data.materials)
    return ps

def fiber_tube(points, radius=0.02, mat=None, name='fiber'):
    """fibra/fio como curva com espessura."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    if mat: cu.materials.append(mat)
    return o

def metaball_blob(name='blob', mat=None, resolution=0.08, threshold=0.6):
    """blob orgânico (fiapo/fluido) com metaballs: devolve (obj, função add_element)."""
    mb = bpy.data.metaballs.new(name); mb.resolution = resolution; mb.render_resolution = resolution; mb.threshold = threshold
    o = bpy.data.objects.new(name, mb); bpy.context.collection.objects.link(o)
    if mat: mb.materials.append(mat)
    def add(co, r=0.3):
        e = mb.elements.new(); e.co = co; e.radius = r; return e
    return o, add

def key_meta(e, frame, co=None, r=None):
    if co is not None: e.co = co; e.keyframe_insert('co', frame=frame)
    if r is not None: e.radius = r; e.keyframe_insert('radius', frame=frame)

# ---------------------------------------------------------------- corte transversal
def cross_section(objs, cutter_loc, cutter_size, cap_mat, hide=True):
    """Corta objetos com uma caixa (boolean exact) e pinta a face do corte com cap_mat (miolo visível)."""
    bpy.ops.mesh.primitive_cube_add(size=2, location=cutter_loc); c = bpy.context.object; c.name = 'cutter'
    c.scale = cutter_size; assign(c, cap_mat)
    for o in objs:
        m = o.modifiers.new('xsec', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c; m.solver = 'EXACT'
        try: m.material_mode = 'TRANSFER'
        except Exception: pass
    if hide: c.hide_render = True; c.display_type = 'WIRE'
    return c

# ---------------------------------------------------------------- câmera
def camera(loc, target, lens=50, dof=None):
    bpy.ops.object.camera_add(location=loc); cam = bpy.context.object; bpy.context.scene.camera = cam
    cam.data.lens = lens; cam.data.clip_start = 0.01; cam.data.clip_end = 500
    bpy.ops.object.empty_add(location=target); tgt = bpy.context.object; tgt.name = 'cam_target'
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    if dof:
        cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = dof
    return cam, tgt

def move(obj, f0, f1, loc0, loc1, ease=False):
    """movimento linear suave (padrão do formato) ou com ease."""
    pref = bpy.context.preferences.edit
    old = pref.keyframe_new_interpolation_type; pref.keyframe_new_interpolation_type = 'BEZIER' if ease else 'LINEAR'
    obj.location = loc0; obj.keyframe_insert('location', frame=f0)
    obj.location = loc1; obj.keyframe_insert('location', frame=f1)
    pref.keyframe_new_interpolation_type = old

def key(obj, path, frame, value, ease=False, index=-1):
    pref = bpy.context.preferences.edit
    old = pref.keyframe_new_interpolation_type; pref.keyframe_new_interpolation_type = 'BEZIER' if ease else 'LINEAR'
    setattr(obj, path, value); obj.keyframe_insert(path, frame=frame, index=index)
    pref.keyframe_new_interpolation_type = old

def orbit(cam, center, radius, height, a0, a1, f0, f1, steps=12):
    for i in range(steps + 1):
        t = i / steps; a = math.radians(a0 + (a1 - a0) * t); f = f0 + (f1 - f0) * t
        cam.location = (center[0] + radius * math.sin(a), center[1] - radius * math.cos(a), center[2] + height)
        cam.keyframe_insert('location', frame=round(f))

def pop_in(obj, frame, dur=6, final=None):
    """aparece com 'pop' (escala 0 -> 1.1 -> 1)."""
    s = Vector(final or obj.scale)
    key(obj, 'scale', frame - 1, (0.001, 0.001, 0.001)); key(obj, 'scale', frame, (0.001, 0.001, 0.001))
    key(obj, 'scale', frame + int(dur * 0.65), s * 1.12, ease=True); key(obj, 'scale', frame + dur, s, ease=True)

def spin(obj, f0, f1, turns, axis=2):
    r = list(obj.rotation_euler); key(obj, 'rotation_euler', f0, tuple(r))
    r[axis] += turns * 2 * math.pi; key(obj, 'rotation_euler', f1, tuple(r))

def render(outdir):
    os.makedirs(outdir, exist_ok=True)
    sc = bpy.context.scene; sc.render.filepath = os.path.join(outdir, 'f_')
    bpy.ops.render.render(animation=True)
