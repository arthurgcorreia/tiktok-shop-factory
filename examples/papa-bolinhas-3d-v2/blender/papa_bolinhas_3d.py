"""Cenas 3D do vídeo papa-bolinhas-3d-v2 (formato FORMATO_3D_PADRAO).
blender -b -P papa_bolinhas_3d.py -- <shot> [--test FRAME] [--res 720x1280] [--samples 16]
"""
import bpy, sys, math, random, os, json
sys.path.insert(0, '/workspace/tiktok-shop-pipeline/blender')
import importlib, clay3d as C
importlib.reload(C)
from mathutils import Vector

ROOT = '/workspace/tiktok-shop-videos/papa-bolinhas-3d-v2'
TL = json.load(open(ROOT + '/timeline.json'))
args = sys.argv[sys.argv.index('--') + 1:]
SHOT = args[0]
TEST = int(args[args.index('--test') + 1]) if '--test' in args else None
RES = tuple(int(v) for v in args[args.index('--res') + 1].split('x')) if '--res' in args else (720, 1280)
SAMPLES = int(args[args.index('--samples') + 1]) if '--samples' in args else 16
ENGINE = args[args.index('--engine') + 1] if '--engine' in args else 'BLENDER_EEVEE_NEXT'
SH = {s['id']: s for s in TL['shots']}
FPS = 30
def NF(): return SH[SHOT]['frames']
def lf(video_t):  # tempo do vídeo -> frame local do shot
    return max(1, round((video_t - SH[SHOT]['start']) * FPS) + 1)
P = C.PALETTE
random.seed(7)

# ------------------------------------------------------------------ materiais comuns
def vknit(name, color, s=9.0, axis='XY', strength=0.6):
    """tricô em 'V' (pontos de malha) procedural: colunas abauladas + chevrons."""
    m = C.clay(name, color, rough=0.9); nt = m.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sep.inputs[0])
    U = sep.outputs[axis[0]]; Vv = sep.outputs[axis[1]]
    def math(op, a, bb=None, v=None):
        x = n.new('ShaderNodeMath'); x.operation = op
        (l.new(a, x.inputs[0]) if not isinstance(a, (int, float)) else x.inputs[0].__setattr__('default_value', a))
        if bb is not None: (l.new(bb, x.inputs[1]) if not isinstance(bb, (int, float)) else x.inputs[1].__setattr__('default_value', bb))
        return x.outputs[0]
    fu = math('FRACT', math('MULTIPLY', U, s)); a = math('ABSOLUTE', math('SUBTRACT', fu, 0.5))
    col = math('SUBTRACT', 1.0, math('POWER', math('MULTIPLY', a, 2.0), 2.0))
    ph = math('MULTIPLY', math('ADD', math('MULTIPLY', Vv, s * 1.6), math('MULTIPLY', a, 2.2)), 3.14159)
    h = math('MULTIPLY', math('ADD', math('MULTIPLY', math('SINE', ph), 0.5), 0.5), col)
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = 0.02
    l.new(h, bump.inputs['Height']); l.new(bump.outputs['Normal'], b.inputs['Normal'])
    ramp = n.new('ShaderNodeMixRGB'); ramp.blend_type = 'MULTIPLY'; ramp.inputs[0].default_value = 0.25
    ramp.inputs[1].default_value = C.srgb(color); l.new(h, ramp.inputs[2]); l.new(ramp.outputs[0], b.inputs['Base Color'])
    return m

def mats():
    return dict(
        fabric=vknit('fabric', P['fabric'], s=7.0, axis='XY'),
        fabric_v=vknit('fabric_v', P['fabric'], s=6.0, axis='XZ'),
        fabric_s=C.knit_clay('fabric_s', P['fabric'], scale=2.2, strength=0.5),
        pill=C.clay('pill', P['pill'], rough=0.95),
        cap=C.clay('cap', (0.98, 0.62, 0.72), rough=0.8),
        device=C.clay('device', P['device'], rough=0.5, coat=0.3),
        device_dark=C.clay('device_dark', P['device_dark'], rough=0.6),
        copper=C.clay('copper', P['copper'], rough=0.35, emission=0.15),
        metal=C.clay('metal', P['metal'], rough=0.35),
        hole=C.clay('hole', (0.12, 0.12, 0.14), rough=0.9),
        blade=C.clay('blade', P['blade'], rough=0.25),
        skin=C.clay('skin', P['skin'], rough=0.7, sss=0.15),
        nail=C.clay('nail', (1.0, 0.85, 0.82), rough=0.4),
        chamber=C.clay('chamber', P['compartment'], rough=0.2, alpha=0.28),
        fiber=C.clay('fiber', (0.80, 0.74, 0.95), rough=0.9),
        floor=C.clay('floor', P['floor'], rough=0.95),
        glow=glow_mat((1.0, 0.25, 0.18), 3.0),
        crease=C.clay('crease', (0.82, 0.52, 0.42), rough=0.8),
    )

def glow_mat(color, strength):
    m = bpy.data.materials.new('glow'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; l = nt.links; n.clear()
    out = n.new('ShaderNodeOutputMaterial'); tc = n.new('ShaderNodeTexCoord'); gr = n.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    em = n.new('ShaderNodeEmission'); em.inputs[0].default_value = C.srgb(color); em.inputs[1].default_value = strength
    tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader'); pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
    l.new(tc.outputs['Object'], gr.inputs[0]); l.new(gr.outputs['Fac'], pw.inputs[0]); l.new(pw.outputs[0], mix.inputs[0])
    l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m

def glow_disc(M, loc, r, f_on=None, f_full=None, f_off=None, f_gone=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=2 * r, location=loc, rotation=rot); o = bpy.context.object; C.assign(o, M['glow']); o.visible_shadow = False
    if f_on is not None:
        C.key(o, 'scale', f_on, (0.001, 0.001, 0.001)); C.key(o, 'scale', f_full, (1, 1, 1), ease=True)
        if f_off is not None: C.key(o, 'scale', f_off, (1, 1, 1)); C.key(o, 'scale', f_gone, (0.001, 0.001, 0.001), ease=True)
    return o

def red_flash(loc, f0, f1, f2, energy=900, color=(1.0, 0.3, 0.2)):
    bpy.ops.object.light_add(type='POINT', location=loc); L = bpy.context.object; L.data.color = color; L.data.shadow_soft_size = 0.6
    for f, e in ((f0, 0), (f1, energy), (f2, 0)):
        L.data.energy = e; L.data.keyframe_insert('energy', frame=f)
    return L

# ------------------------------------------------------------------ modelos
def device(M, loc=(0, 0, 0), rot=(0, 0, 0), holes=True, open_bottom=True):
    """papa bolinhas estilizado (verde escuro, alça horizontal, botão cobre, tela de metal embaixo).
    Origem = centro da tela (embaixo). Devolve dict de partes."""
    bpy.ops.object.empty_add(location=loc, rotation=rot); root = bpy.context.object; root.name = 'device'
    parts = {'root': root}
    def par(o): o.parent = root; return o
    # anel do compartimento (aberto embaixo)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.0, depth=0.42, location=(0, 0, 0.27), end_fill_type='NOTHING')
    ring = bpy.context.object; s = ring.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.06; C.smooth(ring, sub=2, bevel=0.03); C.assign(ring, M['device_dark']); parts['ring'] = par(ring)
    # cabeça cônica
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=1.0, radius2=0.70, depth=0.95, location=(0, 0, 0.96), end_fill_type='NOTHING')
    head = bpy.context.object; s = head.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.06; C.smooth(head, sub=2, bevel=0.03); C.assign(head, M['device']); parts['head'] = par(head)
    top = C.cylinder(loc=(0, 0, 1.43), r=0.72, depth=0.08, mat=M['device'], bevel=0.04); parts['top'] = par(top)
    inner = C.cylinder(loc=(0, 0, 0.62), r=0.95, depth=0.04, mat=M['device_dark'], bevel=0.0, sub=0); parts['inner'] = par(inner)
    hub = C.cylinder(loc=(0, 0, 0.42), r=0.16, depth=0.36, mat=M['device_dark'], bevel=0.03); parts['hub'] = par(hub)
    # alça
    h = C.cube(loc=(1.05, 0, 1.62), scale=(1.75, 0.40, 0.22), mat=M['device'], bevel=0.18, sub=2); h.rotation_euler = (0, math.radians(-6), 0); parts['handle'] = par(h)
    b = C.cylinder(loc=(-0.15, 0, 1.86), r=0.15, depth=0.06, mat=M['copper'], bevel=0.02); b.rotation_euler = (0, math.radians(-6), 0); parts['button'] = par(b)
    # lâmina (3 pás) acima da tela
    bpy.ops.object.empty_add(location=(0, 0, 0.16)); bl = bpy.context.object; bl.name = 'blade'; bl.parent = root
    C.cylinder(loc=(0, 0, 0.16), r=0.14, depth=0.08, mat=M['metal'], bevel=0.02).parent = bl
    for i in range(3):
        a = i * 2 * math.pi / 3
        arm = C.cube(loc=(0.42 * math.cos(a), 0.42 * math.sin(a), 0.16), scale=(0.42, 0.07, 0.012), mat=M['blade'], bevel=0.01, sub=1)
        arm.rotation_euler = (math.radians(14), 0, a); arm.parent = bl
    for o in bl.children: o.location -= Vector((0, 0, 0.16))
    parts['blade'] = bl
    # tela de metal com furinhos
    bpy.ops.object.empty_add(location=(0, 0, 0)); sc_ = bpy.context.object; sc_.name = 'screen'; sc_.parent = root
    disc = C.cylinder(loc=(0, 0, 0.03), r=0.96, depth=0.05, mat=M['metal'], bevel=0.015, sub=1); disc.parent = sc_
    if holes:
        hole = C.cylinder(loc=(0, 0, 0.0), r=0.05, depth=0.012, mat=M['hole'], bevel=0, sub=0, verts=16)
        hole.parent = sc_; pts = [(0, 0)]
        for ring_i, n in ((1, 8), (2, 14), (3, 20), (4, 26), (5, 32)):
            rr = ring_i * 0.165
            pts += [(rr * math.cos(2 * math.pi * k / n + ring_i), rr * math.sin(2 * math.pi * k / n + ring_i)) for k in range(n)]
        hole.location = (pts[0][0], pts[0][1], 0.0)
        for (x, y) in pts[1:]:
            d = hole.copy(); bpy.context.collection.objects.link(d); d.location = (x, y, 0.0); d.parent = sc_
    parts['screen'] = sc_
    return parts

def scatter_pills(M, area, n, rmin, rmax, z=0.0, avoid=None, fuzz=False, seed=1):
    rnd = random.Random(seed); out = []
    (x0, x1), (y0, y1) = area
    for i in range(n):
        r = rnd.uniform(rmin, rmax)
        p = (rnd.uniform(x0, x1), rnd.uniform(y0, y1), z + r * 0.55)
        o = C.fuzzy_pill(p, r, M['pill'], seed=i); o.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
        if fuzz and i < 6: C.add_fuzz(o, count=40, length=r * 0.5, mat=M['fiber'])
        out.append(o)
    return out

def fabric_slab(M, size=(14, 14), z=0.0, mat=None, thick=0.3):
    o = C.cube(loc=(0, 0, z - thick / 2), scale=(size[0] / 2, size[1] / 2, thick / 2), mat=mat or M['fabric'], bevel=0.1, sub=0)
    return o

def yarn_block(M, x0=-6, x1=6, r=0.22, cap=None, mat=None, layers=2):
    """tecido em corte transversal: fios (cilindros) ao longo de Y, face cortada em y=0 com cor do miolo."""
    objs = []; sp = r * 1.9
    capm = cap or M['cap']
    for L in range(layers):
        z = -r - L * r * 1.65; off = (sp / 2) * (L % 2)
        x = x0 + off
        while x <= x1:
            bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=6, location=(x, 3, z), rotation=(math.radians(90), 0, 0))
            o = bpy.context.object; o.data.materials.append(mat or M['fabric_s']); o.data.materials.append(capm)
            for p in o.data.polygons:
                p.use_smooth = len(p.vertices) == 4
                if p.normal.z > 0.9: p.material_index = 1
            bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.03; bv.segments = 3; bv.limit_method = 'ANGLE'
            objs.append(o); x += sp
    return objs

def poly_fiber(npts, mat, radius=0.018, name='fib'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(npts - 1); sp.use_endpoint_u = True; sp.order_u = 4; sp.resolution_u = 6
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); cu.materials.append(mat)
    return o, sp

def key_fiber(sp, frame, pts):
    for p, c in zip(sp.points, pts):
        p.co = (c[0], c[1], c[2], 1.0); p.keyframe_insert('co', frame=frame)

def sweater(M, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    m = mat or M['fabric_v']
    bpy.ops.object.empty_add(location=loc, rotation=rot); root = bpy.context.object; root.name = 'sweater'
    t = C.cube(loc=(0, 0, 0), scale=(1.25, 0.34, 1.5), mat=m, bevel=0.32, sub=2); t.parent = root
    for sgn in (-1, 1):
        s = C.cylinder(loc=(sgn * 1.75, 0, 0.35), r=0.36, r2=0.30, depth=2.0, mat=m, bevel=0.1, sub=2)
        s.rotation_euler = (0, math.radians(sgn * 38), 0); s.parent = root
        cuff = C.cylinder(loc=(sgn * 2.38, 0, -0.45), r=0.32, depth=0.22, mat=M['fabric_s'], bevel=0.08, sub=2)
        cuff.rotation_euler = (0, math.radians(sgn * 38), 0); cuff.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.48, minor_radius=0.12, location=(0, 0, 1.45)); col = bpy.context.object
    C.smooth(col, sub=1); C.assign(col, M['fabric_s']); col.scale = (1, 0.55, 1); col.parent = root
    hem = C.cube(loc=(0, 0, -1.48), scale=(1.22, 0.36, 0.14), mat=M['fabric_s'], bevel=0.1, sub=2); hem.parent = root
    return root, t

def pills_on_front(M, root_loc, n, x_rng, z_rng, yfront, rmin=0.06, rmax=0.13, seed=3, rot_flat=False):
    rnd = random.Random(seed); out = []
    for i in range(n):
        r = rnd.uniform(rmin, rmax); x = rnd.uniform(*x_rng); z = rnd.uniform(*z_rng)
        o = C.fuzzy_pill((x, yfront - r * 0.4, z), r, M['pill'], seed=100 + i)
        out.append(o)
    return out

def vanish_when_passed(objs, path_fn, f0, f1, radius):
    for o in objs:
        p = Vector(o.location)
        for f in range(f0, f1 + 1):
            q = path_fn(f)
            if (Vector((q[0], q[1])) - Vector((p[0], p[1]))).length < radius:
                s = tuple(o.scale)
                C.key(o, 'scale', f, s); C.key(o, 'scale', f + 3, (0.001, 0.001, 0.001)); break

def cutout_plane(path, height, loc, rot=(math.radians(90), 0, 0), mirror=True):
    m, img = C.image_cutout_mat('cut', path)
    w = height * img.size[0] / img.size[1]
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.object
    o.scale = (-w if mirror else w, height, 1); C.assign(o, m); o.visible_shadow = False
    return o

def soft_shadow(loc, sx, sy, strength=0.35):
    m = bpy.data.materials.new('shadow'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; l = nt.links; n.clear()
    out = n.new('ShaderNodeOutputMaterial'); tc = n.new('ShaderNodeTexCoord'); gr = n.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0, 0, 0, 1); ramp.color_ramp.elements[1].color = (strength, strength, strength, 1)
    ramp.color_ramp.elements[1].position = 0.6
    em = n.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.05, 0.05, 0.08, 1); tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader')
    l.new(tc.outputs['Object'], gr.inputs[0]); l.new(gr.outputs['Fac'], ramp.inputs[0]); l.new(ramp.outputs[0], mix.inputs[0])
    l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    bpy.ops.mesh.primitive_plane_add(size=2, location=loc); o = bpy.context.object; o.scale = (sx, sy, 1); C.assign(o, m); o.visible_shadow = False
    return o

# ------------------------------------------------------------------ shots
def s01():  # gancho: close estranho do tecido cheio de bolinhas
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world()
    fabric_slab(M, size=(30, 30))
    scatter_pills(M, ((-2.2, 2.2), (-0.3, 6)), 70, 0.10, 0.28, fuzz=True, seed=2)
    hero = C.fuzzy_pill((0.05, 0.15, 0.24), 0.42, M['pill'], seed=99); C.add_fuzz(hero, 160, 0.14, M['fiber']); C.spin(hero, 1, NF(), 0.12)
    C.studio_lights(target=(0, 1, 0), scale=0.8)
    cam, t = C.camera((0.35, -2.7, 1.15), (0, 0.3, 0.15), lens=32, dof=2.8)
    C.move(cam, 1, NF(), (0.35, -2.7, 1.15), (0.1, -1.7, 0.8)); C.move(t, 1, NF(), (0, 0.3, 0.15), (0.0, 0.2, 0.2))

def s02():  # blusa com bolinhas, câmera abrindo
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world()
    C.floor(z=-2.6)
    root, torso = sweater(M, loc=(0, 0, 0))
    pills_on_front(M, (0, 0, 0), 55, (-1.05, 1.05), (-1.2, 1.2), -0.34, seed=4)
    C.studio_lights(target=(0, 0, 0), scale=1.0)
    cam, t = C.camera((0.5, -2.6, 0.7), (0.4, 0, 0.5), lens=40)
    C.move(cam, 1, NF(), (0.5, -2.6, 0.7), (0.0, -8.2, 0.5)); C.move(t, 1, NF(), (0.4, 0, 0.5), (0, 0, 0.0))
    C.key(root, 'rotation_euler', 1, (0, 0, math.radians(-8))); C.key(root, 'rotation_euler', NF(), (0, 0, math.radians(6)))

def s03():  # atrito: manga esfregando, fibrinhas soltando
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world()
    fabric_slab(M, size=(30, 30))
    sleeve = C.cylinder(loc=(0, 0.2, 0.32), r=0.32, depth=3.4, mat=C.knit_clay('slv', P['fabric_dark'], scale=5, strength=0.4), bevel=0.15, sub=2, rot=(0, math.radians(90), math.radians(15)))
    n = NF()
    for i, f in enumerate(range(1, n, 12)):
        x = -0.9 if i % 2 == 0 else 0.9
        C.key(sleeve, 'location', f, (x, 0.2, 0.32), ease=True)
    rnd = random.Random(5)
    for i in range(46):
        bx, by = rnd.uniform(-1.8, 1.8), rnd.uniform(-0.6, 1.2); h = rnd.uniform(0.15, 0.35)
        pts = [(bx, by, 0), (bx + rnd.uniform(-.1, .1), by + rnd.uniform(-.1, .1), h * 0.5), (bx + rnd.uniform(-.15, .15), by + rnd.uniform(-.15, .15), h)]
        o = C.fiber_tube(pts, radius=0.014, mat=M['fiber'])
        C.pop_in(o, frame=int(4 + i * (n - 12) / 46), dur=5, final=(1, 1, 1))
    C.studio_lights(target=(0, 0.3, 0), scale=0.8)
    cam, t = C.camera((2.6, -5.4, 2.9), (0, 0.3, 0.1), lens=42)
    C.move(cam, 1, n, (2.6, -5.4, 2.9), (2.0, -4.3, 2.2))

def fiber_bundle(M, base_x, top_z, C0, n=10, seed=1, length=0.45):
    rnd = random.Random(seed); fibs = []
    for i in range(n):
        o, sp = poly_fiber(10, M['fiber'], radius=0.02)
        bx = base_x + rnd.uniform(-0.55, 0.55); by = rnd.uniform(0.05, 0.6); ph = rnd.uniform(0, 6.28); wob = rnd.uniform(0.04, 0.09)
        def straight(s, bx=bx, by=by, ph=ph, wob=wob): return Vector((bx + wob * math.sin(ph + s * 7), by + wob * math.cos(ph + s * 5), top_z + length * s))
        def wound(s, bx=bx, by=by, ph=ph):
            base = Vector((bx, by, top_z)); w = min(1, max(0, (s - 0.25) / 0.75)); w = w * w * (3 - 2 * w)
            a = ph + s * 9; ball = Vector(C0) + 0.26 * Vector((math.cos(a), 0.6 * math.sin(a) + 0.1, 0.8 * math.sin(a * 0.7)))
            return base.lerp(Vector(C0), s) * (1 - w) + ball * w
        fibs.append((sp, straight, wound))
    return fibs

def anim_bundle(fibs, f0, f1, steps=8):
    for k in range(steps + 1):
        t = k / steps; te = t * t * (3 - 2 * t); f = round(f0 + (f1 - f0) * t)
        for sp, a, b in fibs:
            key_fiber(sp, f, [a(i / 9).lerp(b(i / 9), te) for i in range(10)])

def s04():  # corte transversal: fibras se enroscando e virando bolinha
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(); C.floor(z=-1.2)
    yarn_block(M, -7, 7)
    n = NF(); C0 = (0, 0.35, 0.62)
    fibs = fiber_bundle(M, 0, 0.0, C0, n=12, seed=3)
    for sp, a, b in fibs: key_fiber(sp, 1, [a(i / 9) for i in range(10)])
    anim_bundle(fibs, lf(6.9), lf(8.5))
    pill = C.fuzzy_pill(C0, 0.30, M['pill'], seed=5); C.pop_in(pill, lf(7.8), dur=10, final=(1, 1, 0.85)); C.add_fuzz(pill, 120, 0.1, M['fiber'])
    C.spin(pill, lf(7.8), n, 0.4)
    for x in (-2.2, 2.4):  # outras fibras soltas
        fb = fiber_bundle(M, x, 0.0, (x, 0.4, 0.4), n=5, seed=int(x * 10 + 50), length=0.3)
        for sp, a, b in fb: key_fiber(sp, 1, [a(i / 9) for i in range(10)])
    C.studio_lights(target=(0, 0, 0), scale=0.8)
    cam, t = C.camera((0.0, -6.0, 1.5), (0, 0.6, 0.0), lens=40)
    C.move(cam, 1, n, (0.0, -6.0, 1.5), (0.0, -3.6, 1.05)); C.move(t, 1, n, (0, 0.6, 0.0), (0, 0.6, 0.25))

def s05():  # o aparelho: telinha cheia de furinhos
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(); C.floor(z=-2.4)
    d = device(M, loc=(-0.7, 0, 0.2), rot=(math.radians(-68), 0, math.radians(-12)))
    n = NF()
    C.key(d['root'], 'rotation_euler', 1, (math.radians(-60), 0, math.radians(-32)))
    C.key(d['root'], 'rotation_euler', n, (math.radians(-74), 0, math.radians(10)))
    C.studio_lights(target=(0, 0, 0), scale=1.0)
    cam, t = C.camera((0.6, -7.0, 1.2), (0.4, 0, 0.5), lens=45)
    C.move(cam, 1, n, (0.6, -7.0, 1.2), (0.0, -5.4, 0.8)); C.move(t, 1, n, (0.4, 0, 0.5), (0.0, 0, 0.3))

def s06():  # tela sai, lâmina girando embaixo
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(); C.floor(z=-2.4)
    d = device(M, loc=(0.0, 0, 0.1), rot=(math.radians(-76), 0, math.radians(8)))
    n = NF(); sc_ = d['screen']
    C.key(sc_, 'location', 1, (0, 0, 0)); C.key(sc_, 'location', lf(13.0), (0, 0, 0))
    C.key(sc_, 'location', lf(13.7), (0.9, 0, -1.25), ease=True)
    C.spin(d['blade'], 1, n, 9)
    glow = C.cylinder(loc=(0, 0, 0.16), r=0.84, depth=0.005, mat=C.clay('blur', (0.95, 0.97, 1.0), alpha=0.18, rough=0.2), bevel=0, sub=0); glow.parent = d['root']
    C.studio_lights(target=(0, 0, 0), scale=1.0)
    cam, t = C.camera((0.3, -4.8, 0.6), (0.1, 0, 0.2), lens=45)
    C.move(cam, 1, n, (0.3, -4.8, 0.6), (0.0, -3.5, 0.35)); C.move(t, 1, n, (0.1, 0, 0.2), (0.0, 0, 0.1))

def device_section(M, zp=0.42, chamber=True):
    """corte lateral do cabeçote: tela (com furos), lâmina girando, paredes, compartimento."""
    bpy.ops.object.empty_add(location=(0, 0, 0)); root = bpy.context.object; root.name = 'section'
    def par(o): o.parent = root; return o
    # tela = chapa perfurada (furos reais por boolean; a fileira da frente fica cortada ao meio no plano do corte)
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 1.2, zp)); plate = bpy.context.object; plate.scale = (2.1, 1.2, 0.045); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.15, depth=0.4, location=(-2.0, 0.0, zp)); hc = bpy.context.object
    a1 = hc.modifiers.new('ax', 'ARRAY'); a1.count = 9; a1.use_relative_offset = False; a1.use_constant_offset = True; a1.constant_offset_displace = (0.5, 0, 0)
    a2 = hc.modifiers.new('ay', 'ARRAY'); a2.count = 4; a2.use_relative_offset = False; a2.use_constant_offset = True; a2.constant_offset_displace = (0, 0.6, 0)
    bo = plate.modifiers.new('holes', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = hc; bo.solver = 'EXACT'
    bpy.context.view_layer.objects.active = plate; plate.select_set(True); bpy.ops.object.modifier_apply(modifier='holes')
    bpy.data.objects.remove(hc, do_unlink=True)
    bv = plate.modifiers.new('bv', 'BEVEL'); bv.width = 0.012; bv.segments = 2; bv.limit_method = 'ANGLE'
    C.assign(plate, M['metal']); par(plate)
    for sgn in (-1, 1):
        w = par(C.cube(loc=(sgn * 2.15, 1.2, zp + 0.95), scale=(0.09, 1.2, 1.0), mat=M['device'], bevel=0.05, sub=1)); w.rotation_euler = (0, math.radians(sgn * 10), 0)
    cap = par(C.cube(loc=(0, 1.2, zp + 2.0), scale=(2.0, 1.2, 0.1), mat=M['device'], bevel=0.05, sub=1))
    hub = par(C.cylinder(loc=(0, 1.3, zp + 1.1), r=0.16, depth=1.6, mat=M['device_dark'], bevel=0.03))
    bpy.ops.object.empty_add(location=(0, 1.3, zp + 0.16)); bl = bpy.context.object; bl.parent = root
    for i in range(3):
        a = i * 2 * math.pi / 3
        arm = C.cube(loc=(0.6 * math.cos(a), 0.6 * math.sin(a), 0), scale=(0.6, 0.09, 0.02), mat=M['blade'], bevel=0.015, sub=1); arm.rotation_euler = (math.radians(10), 0, a); arm.parent = bl
        arm.location = (0.6 * math.cos(a), 0.6 * math.sin(a), 0)
    if chamber:
        par(C.cube(loc=(0, 1.2, zp + 1.25), scale=(1.85, 1.15, 0.55), mat=M['chamber'], bevel=0.05, sub=0))
    return root, bl

def s07():  # bolinha entra no furo, lâmina corta, fiapo vai pro compartimento (shots 07+08)
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(); C.floor(z=-1.2)
    yarn_block(M, -7, 7)
    n = NF(); zp = 0.42
    root, bl = device_section(M, zp)
    C.key(root, 'location', 1, (0, 0, 1.0)); C.key(root, 'location', lf(16.0), (0, 0, 0.0), ease=True)
    C.spin(bl, 1, n, 22)
    pill = C.fuzzy_pill((0, 0.6, 0.26), 0.28, M['pill'], seed=11); C.add_fuzz(pill, 100, 0.08, M['fiber'])
    fcut = lf(17.78)
    C.key(pill, 'location', lf(16.1), (0, 0.6, 0.26)); C.key(pill, 'location', lf(16.9), (0, 0.6, 0.5), ease=True)
    C.key(pill, 'scale', lf(16.1), (1, 1, 0.82)); C.key(pill, 'scale', lf(16.9), (0.62, 0.8, 1.25), ease=True)
    C.key(pill, 'scale', fcut - 1, (0.62, 0.8, 1.25)); C.key(pill, 'scale', fcut, (0.001, 0.001, 0.001))
    red_flash((0, -0.4, zp + 0.55), fcut - 3, fcut + 1, fcut + 12, energy=700, color=(1.0, 0.35, 0.18))
    glow_disc(M, (0, 0.6, zp + 0.07), 0.7, fcut - 1, fcut + 2, fcut + 9, fcut + 16)
    stub = C.fuzzy_pill((0, 0.6, 0.12), 0.12, M['pill'], seed=12); C.pop_in(stub, fcut, dur=3, final=(1.4, 1.4, 0.6))
    C.key(stub, 'scale', fcut + 20, (1.4, 1.4, 0.6)); C.key(stub, 'scale', fcut + 30, (0.001, 0.001, 0.001))
    # fiapos (metaballs) voando pro compartimento e acumulando
    blob, add = C.metaball_blob('fluff', M['pill'], resolution=0.05, threshold=0.6)
    rnd = random.Random(21)
    starts = [fcut + i * 4 for i in range(28)]
    for i, f0 in enumerate(starts):
        e = add((0, 0.6, zp + 0.1), 0.001)
        C.key_meta(e, max(1, f0 - 1), co=(0, 0.6, zp + 0.1), r=0.001)
        C.key_meta(e, f0, co=(rnd.uniform(-0.1, 0.1), 0.6, zp + 0.15), r=0.22)
        tgt = (rnd.uniform(-1.4, 1.4), rnd.uniform(0.4, 1.0), zp + 0.85 + rnd.uniform(0, 0.15) + (i / len(starts)) * 0.45)
        mid = ((tgt[0]) * 0.5 + rnd.uniform(-.3, .3), 0.6, zp + 1.4)
        C.key_meta(e, f0 + 6, co=mid, r=0.26); C.key_meta(e, f0 + 12, co=tgt, r=0.30)
    C.studio_lights(target=(0, 0.6, 0.6), scale=0.9)
    cam, t = C.camera((0, -5.2, 1.6), (0, 0.6, 0.55), lens=38)
    C.move(cam, 1, lf(18.15), (0.4, -4.6, 1.3), (0.0, -3.4, 0.95)); C.move(t, 1, lf(18.15), (0, 0.6, 0.5), (0, 0.6, 0.55))
    # corte de câmera (shot 08): mais aberto, subindo junto com o fiapo
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'CONSTANT'
    f8 = lf(18.15)
    cam.location = (0.0, -3.4, 0.95); cam.keyframe_insert('location', frame=f8 - 1)
    t.location = (0, 0.6, 0.55); t.keyframe_insert('location', frame=f8 - 1)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    C.move(cam, f8, n, (-1.2, -5.6, 2.4), (-0.6, -4.4, 2.0)); C.move(t, f8, n, (0, 0.8, 1.0), (0, 0.8, 1.15))

def s09():  # pergunta: estraga o tecido?
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world()
    fabric_slab(M, size=(30, 30))
    scatter_pills(M, ((-3, 3), (-1.5, 4)), 60, 0.07, 0.16, seed=9)
    d = device(M, loc=(0.4, 0.6, 1.2), rot=(0, 0, math.radians(-25)), holes=False)
    n = NF()
    C.key(d['root'], 'location', 1, (0.5, 0.6, 1.4)); C.key(d['root'], 'location', n, (0.2, 0.6, 0.55))
    C.key(d['root'], 'rotation_euler', 1, (math.radians(4), math.radians(-6), math.radians(-35))); C.key(d['root'], 'rotation_euler', n, (0, 0, math.radians(-18)))
    C.studio_lights(target=(0, 0.5, 0), scale=1.0)
    cam, t = C.camera((-1.6, -5.4, 2.6), (0.2, 0.6, 0.6), lens=40)
    C.move(cam, 1, n, (-1.6, -5.4, 2.6), (-0.9, -4.2, 1.9))

def s10():  # mito: a lâmina fica atrás da tela, só pega o que tá pra fora
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(); C.floor(z=-1.2)
    n = NF()
    bpy.ops.object.empty_add(location=(0, 0, 0)); fab = bpy.context.object
    for o in yarn_block(M, -11, 11, cap=C.clay('capok', (0.55, 0.88, 0.62), rough=0.8)): o.parent = fab
    zp = 0.42
    root, bl = device_section(M, zp, chamber=True)
    C.spin(bl, 1, n, 30)
    pills = []
    for i, x in enumerate((-5.5, -3.6, -1.8, 0.5, 2.6, 4.4, 6.5, 8.6)):
        p = C.fuzzy_pill((x, 0.6, 0.2), 0.2, M['pill'], seed=30 + i); p.parent = fab; pills.append(p)
    C.key(fab, 'location', 1, (2.0, 0, 0)); C.key(fab, 'location', n, (-6.5, 0, 0))
    # bolinha some quando passa sob a lâmina (x mundo ~ 0)
    for p in pills:
        x = p.location.x
        for f in range(1, n + 1):
            fx = 2.0 + (-8.5) * (f - 1) / (n - 1)
            if x + fx < 0.05:
                C.key(p, 'scale', f, (1, 1, 0.82)); C.key(p, 'scale', f + 2, (1.1, 1.1, 0.25)); break
    C.studio_lights(target=(0, 0.6, 0.4), scale=0.9)
    cam, t = C.camera((0, -5.4, 1.2), (0, 0.6, 0.45), lens=38)
    C.move(cam, 1, n, (0, -5.4, 1.2), (0, -3.2, 0.75))

def s11():  # jeito errado: puxar com os dedos
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world()
    fabric_slab(M, size=(30, 30))
    scatter_pills(M, ((-2.5, 2.5), (0.6, 4)), 22, 0.07, 0.15, seed=12)
    n = NF(); pill = C.fuzzy_pill((0, 0, 0.18), 0.26, M['pill'], seed=40); C.add_fuzz(pill, 90, 0.08, M['fiber'])
    tent = C.sphere((0, 0, 0), 0.45, C.knit_clay('tent', P['fabric'], scale=7, strength=0.35)); tent.scale = (1, 1, 0.05)
    fp_ = lf(29.0); glow_disc(M, (0, 0, 0.015), 1.1, fp_, lf(30.6)); red_flash((0.4, -1.2, 0.9), fp_, lf(30.6), NF() + 30, energy=650)
    fingers = []
    for sgn in (-1, 1):
        bpy.ops.object.empty_add(location=(sgn * 0.9, 0, 2.2)); e = bpy.context.object
        f = C.cube(loc=(0, 0, 0.55), scale=(0.17, 0.19, 0.62), mat=M['skin'], bevel=0.17, sub=2); f.parent = e; f.location = (0, 0, 0.55)
        e.rotation_euler = (0, math.radians(sgn * 28), 0); fingers.append((sgn, e))
    fp = lf(29.0); fu = lf(30.6)
    for sgn, e in fingers:
        C.key(e, 'location', 1, (sgn * 0.9, 0, 2.4)); C.key(e, 'location', fp, (sgn * 0.33, 0, 0.30), ease=True)
        C.key(e, 'location', fu, (sgn * 0.30, 0, 1.0), ease=True); C.key(e, 'location', n, (sgn * 0.30, 0, 1.05))
    C.key(pill, 'location', fp, (0, 0, 0.18)); C.key(pill, 'location', fu, (0, 0, 0.9), ease=True); C.key(pill, 'location', n, (0, 0, 0.95))
    C.key(tent, 'scale', fp, (1, 1, 0.05)); C.key(tent, 'scale', fu, (0.7, 0.7, 0.75), ease=True); C.key(tent, 'scale', n, (0.7, 0.7, 0.8))
    rnd = random.Random(4)
    for i in range(9):
        o, sp = poly_fiber(6, M['fiber'], radius=0.016)
        bx, by = rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25)
        for f, top in ((1, 0.18), (fp, 0.18), (fu, 0.9), (n, 0.95)):
            key_fiber(sp, f, [(bx * (1 - s) + bx * 0.3 * s + 0.03 * math.sin(s * 9 + i), by * (1 - s) * 0.8, 0.02 + (top - 0.02) * s) for s in [k / 5 for k in range(6)]])
    C.studio_lights(target=(0, 0, 0.4), scale=0.8)
    cam, t = C.camera((1.4, -3.4, 1.5), (0, 0, 0.55), lens=40)
    C.move(cam, 1, n, (1.4, -3.4, 1.5), (0.8, -2.7, 1.2))

def s12():  # corte vermelho: arranca mais fibra, bolinha volta pior
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(top=(0.98, 0.55, 0.52), bottom=(1.0, 0.82, 0.78)); C.floor(color=(0.95, 0.62, 0.56), z=-1.2)
    yarn_block(M, -7, 7, cap=C.clay('capbad', (0.92, 0.30, 0.30), rough=0.8))
    n = NF(); rnd = random.Random(8)
    for k, x in enumerate((-1.8, -0.6, 0.7, 1.9)):
        C0 = (x, 0.4, 0.5 + rnd.uniform(0, 0.15))
        fibs = fiber_bundle(M, x, 0.0, C0, n=7, seed=60 + k, length=0.35)
        f0 = 2 + k * 14
        for sp, a, b in fibs: key_fiber(sp, 1, [Vector((a(0).x, a(0).y, 0.0))] * 10); key_fiber(sp, f0, [a(i / 9) for i in range(10)])
        anim_bundle(fibs, f0 + 6, f0 + 28, steps=5)
        p = C.fuzzy_pill(C0, 0.24, M['pill'], seed=70 + k); C.pop_in(p, f0 + 22, dur=8, final=(1, 1, 0.85))
    for k, x in enumerate((-1.8, -0.6, 0.7, 1.9)): glow_disc(M, (x, 0.4, 0.02), 0.8, 2 + k * 14 + 18, 2 + k * 14 + 30)
    bpy.ops.object.light_add(type='AREA', location=(0, -2, 3)); L = bpy.context.object; L.data.energy = 400; L.data.size = 4; L.data.color = (1, 0.35, 0.3)
    L.rotation_euler = (math.radians(35), 0, 0)
    C.studio_lights(target=(0, 0, 0), scale=0.8, key=700)
    cam, t = C.camera((0.0, -4.0, 1.2), (0, 0.6, 0.25), lens=36)
    C.move(cam, 1, n, (0.0, -4.0, 1.2), (0.0, -5.6, 1.7))

def s13():  # dica: estica a roupa e passa de leve (vista de cima)
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(); C.floor()
    slab = fabric_slab(M, size=(6, 9), z=0.05, thick=0.12)
    pills = scatter_pills(M, ((-2.7, 2.7), (-4.2, 4.2)), 260, 0.05, 0.11, z=0.05, seed=13)
    n = NF()
    d = device(M, loc=(0, 0, 0.1), holes=False)
    def path(f):
        t = (f - 1) / (n - 1); a = t * 2.4 * math.pi
        return (1.5 * math.sin(a) * (0.6 + 0.4 * t), -2.8 + 5.4 * t, 0.07)
    for f in range(1, n + 1, 3):
        d['root'].location = path(f); d['root'].keyframe_insert('location', frame=f)
        d['root'].rotation_euler = (0, 0, math.radians(-90 + 15 * math.sin(f * 0.1))); d['root'].keyframe_insert('rotation_euler', frame=f)
    vanish_when_passed(pills, path, 1, n, 0.95)
    for sx in (-3.05, 3.05):  # prendedores (tecido esticado)
        for sy in (-4.4, 4.4): C.sphere((sx, sy, 0.12), 0.16, C.clay('clip', (1.0, 0.78, 0.30)))
    C.studio_lights(target=(0, 0, 0), scale=1.3)
    cam, t = C.camera((0.6, -6.0, 11.5), (0, 0.2, 0), lens=38)
    C.move(cam, 1, n, (0.6, -6.0, 11.5), (0.0, -4.5, 10.0))

def s14():  # esvazia o compartimento
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(); C.floor(z=-1.5)
    d = device(M, loc=(0, 0, 0.6), rot=(0, 0, math.radians(-20)), holes=False)
    n = NF(); ring = d['ring']
    C.key(ring, 'location', 1, (0, 0, 0.27)); C.key(ring, 'location', lf(38.2), (0, 0, 0.27))
    C.key(ring, 'location', lf(38.8), (0, 0, -0.55), ease=True)
    C.key(ring, 'rotation_euler', lf(38.8), (0, 0, 0)); C.key(ring, 'rotation_euler', lf(39.3), (math.radians(18), 0, 0), ease=True)
    blob, add = C.metaball_blob('fluff2', M['pill'], resolution=0.05)
    rnd = random.Random(3)
    for i in range(16):
        e = add((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), 0.75 + rnd.uniform(0, 0.2)), 0.32)
        f0 = lf(38.8) + rnd.randint(0, 6)
        C.key_meta(e, 1, co=tuple(e.co), r=0.32); C.key_meta(e, f0, co=tuple(e.co))
        C.key_meta(e, f0 + 10, co=(e.co[0] * 1.6, e.co[1] * 1.6, -1.25 + rnd.uniform(0, 0.15)))
    C.studio_lights(target=(0, 0, 0), scale=1.0)
    cam, t = C.camera((1.4, -6.2, 1.6), (0, 0, 0.3), lens=40)
    C.move(cam, 1, n, (1.4, -6.2, 1.6), (0.8, -5.0, 1.0)); C.move(t, 1, n, (0, 0, 0.5), (0, 0, -0.1))

def product_set(path, cam_moves, floor_rgb=(0.74, 0.77, 0.83), sky=((0.80, 0.88, 0.98), (0.97, 0.97, 0.98)), height=4.4, x=0.6):
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); C.sky_world(top=sky[0], bottom=sky[1], ambient=0.7)
    C.floor(color=floor_rgb)
    o = cutout_plane(path, height, (x, 0, height / 2 + 1.6))
    z0 = height / 2 + 1.6
    C.key(o, 'location', 1, (x, 0, z0)); C.key(o, 'location', NF() // 2, (x, 0, z0 + 0.14), ease=True); C.key(o, 'location', NF(), (x, 0, z0), ease=True)
    C.key(o, 'rotation_euler', 1, (math.radians(90), 0, math.radians(3))); C.key(o, 'rotation_euler', NF(), (math.radians(90), 0, math.radians(-3)))
    rnd = random.Random(31); pm = C.clay('pillbg', (0.84, 0.78, 0.98), rough=0.95)
    for i in range(10):  # fundo 3D animado: bolinhas flutuando e girando
        p = C.fuzzy_pill((rnd.uniform(-3.8, 3.8), rnd.uniform(3, 8), rnd.uniform(0.6, 6.5)), rnd.uniform(0.2, 0.45), pm, seed=300 + i)
        l0 = tuple(p.location); C.key(p, 'location', 1, l0); C.key(p, 'location', NF(), (l0[0] + rnd.uniform(-0.4, 0.4), l0[1], l0[2] + rnd.uniform(0.5, 1.2)))
        C.spin(p, 1, NF(), rnd.uniform(0.2, 0.5), axis=rnd.randint(0, 2))
    soft_shadow((x + 0.3, 0.1, 0.01), height * 0.32, 0.5, 0.35)
    C.studio_lights(target=(0, 0, 1), scale=1.0, key=500)
    (l0, t0), (l1, t1) = cam_moves
    cam, t = C.camera(l0, t0, lens=66)
    C.move(cam, 1, NF(), l0, l1); C.move(t, 1, NF(), t0, t1)
    return o, cam, t

def s15():
    o, cam, t = product_set(ROOT + '/assets/cutout/g3.png', (((0.15, -11.2, 2.7), (0.1, 0, 2.6)), ((0.0, -10.4, 2.7), (0.0, 0, 2.65))))
    C.key(o, 'rotation_euler', 1, (math.radians(90), 0, math.radians(4))); C.key(o, 'rotation_euler', NF(), (math.radians(90), 0, math.radians(-4)))

def s16():  # como usar: liga, passa, blusa lisinha (vista de cima)
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine=ENGINE); M = mats(); C.sky_world(); C.floor(color=(0.55, 0.72, 0.92))
    root, torso = sweater(M, loc=(0, 0, 0.36), rot=(math.radians(-90), 0, 0))
    rnd = random.Random(16); pills = []
    for i in range(110):
        r = rnd.uniform(0.05, 0.11); x = rnd.uniform(-1.05, 1.05); y = rnd.uniform(-1.25, 1.25)
        pills.append(C.fuzzy_pill((x, y, 0.72 + r * 0.3), r, M['pill'], seed=200 + i))
    n = NF(); d = device(M, loc=(-2.8, -0.2, 0.75), rot=(0, 0, math.radians(-90)), holes=False); d['root'].scale = (0.42, 0.42, 0.42)
    def path(f):
        t = min(1, max(0, (f - lf(43.3)) / (lf(45.4) - lf(43.3))))
        if t <= 0: return (-2.2, -1.3, 0.74)
        col = min(2, int(t * 3)); u = t * 3 - col; y = -1.35 + 2.7 * (u if col % 2 == 0 else 1 - u)
        return (-0.75 + 0.75 * col, y, 0.74)
    for f in range(1, n + 1, 2):
        p = path(f); d['root'].location = p; d['root'].keyframe_insert('location', frame=f)
    vanish_when_passed(pills, path, lf(43.3), n, 0.48)
    # botão "liga" brilha
    C.key(d['button'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', 1, 0.15)
    C.studio_lights(target=(0, 0, 0), scale=1.2)
    cam, t = C.camera((0.3, -3.0, 9.6), (0, 0.1, 0.5), lens=38)
    C.move(cam, 1, n, (0.3, -3.0, 9.6), (0.0, -2.2, 8.6))

def s17():
    product_set(ROOT + '/assets/cutout/g3.png', (((-0.3, -10.0, 2.2), (0.0, 0, 2.75)), ((0.0, -10.9, 2.8), (0.0, 0, 2.6))), floor_rgb=(0.76, 0.72, 0.86), sky=((0.72, 0.66, 0.95), (0.95, 0.93, 1.0)))

def s18():  # CTA: produto real + seta (seta e textos no overlay)
    o, cam, t = product_set(ROOT + '/assets/cutout/g3.png', (((0.0, -10.9, 2.6), (0.0, 0, 2.6)), ((0.0, -10.4, 2.6), (0.0, 0, 2.6))), floor_rgb=(0.72, 0.82, 0.76), sky=((0.62, 0.86, 0.75), (0.95, 0.98, 0.96)), x=0.6)
    n = NF()
    C.key(o, 'location', 1, (0.6, 0, 3.8)); C.key(o, 'location', n // 2, (0.6, 0, 3.95), ease=True); C.key(o, 'location', n, (0.6, 0, 3.8), ease=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'CONSTANT'
    f2 = lf(51.2)
    cam.location = (0.0, -10.4, 2.6); cam.keyframe_insert('location', frame=f2 - 1)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    C.move(cam, f2, n, (0.25, -9.2, 2.9), (0.25, -8.8, 2.9))

BUILD = dict(s01=s01, s02=s02, s03=s03, s04=s04, s05=s05, s06=s06, s07=s07, s09=s09, s10=s10, s11=s11, s12=s12, s13=s13, s14=s14, s15=s15, s16=s16, s17=s17, s18=s18)
BUILD[SHOT]()
sc = bpy.context.scene
os.makedirs(ROOT + '/blender/scenes', exist_ok=True)
if '--range' not in args or int(args[args.index('--range') + 1]) == 1:
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/blender/scenes/%s.blend' % SHOT)
if '--final' in args:  # v2: Cycles CPU, 720x1280, 30 fps (passo 1), retomável (não sobrescreve frames prontos)
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = int(args[args.index('--samples') + 1]) if '--samples' in args else 6; c.use_denoising = True; c.device = 'CPU'
    c.use_adaptive_sampling = True; c.adaptive_threshold = 0.04; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1
    c.transmission_bounces = 2; c.transparent_max_bounces = 6; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'ACCURATE'
    sc.render.resolution_percentage = 100; sc.frame_step = 1; sc.render.use_overwrite = False; sc.render.use_placeholder = False
    sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(args[args.index('--threads') + 1]) if '--threads' in args else 4
    if '--nopersist' in args: sc.render.use_persistent_data = False; sc.cycles.use_adaptive_sampling = True
    if '--range' in args:
        i = args.index('--range'); sc.frame_start = int(args[i + 1]); sc.frame_end = min(sc.frame_end, int(args[i + 2]))
if '--fast' in args:  # modo entrega rápida: Cycles CPU 4 amostras + OIDN, 540x960, 15 fps (frames pares repetidos na composição)
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = 3; c.use_denoising = True; c.device = 'CPU'
    c.use_adaptive_sampling = True; c.adaptive_threshold = 0.05; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1
    c.transmission_bounces = 2; c.transparent_max_bounces = 4; c.denoiser = 'OPENIMAGEDENOISE'
    sc.render.resolution_percentage = 75; sc.frame_step = int(args[args.index('--step') + 1]) if '--step' in args else 2
    if '--still' in args: sc.frame_end = 1
    sc.render.use_overwrite = False; sc.render.use_persistent_data = True
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
if TEST:
    sc.frame_set(min(TEST, sc.frame_end)); sc.render.filepath = ROOT + '/qa/test/%s.png' % SHOT
    bpy.ops.render.render(write_still=True)
else:
    C.render(ROOT + '/frames/' + SHOT)
