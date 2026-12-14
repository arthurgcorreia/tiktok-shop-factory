"""Cenas 3D do vídeo extratora-wap-3d-v1 (FORMATO_3D_PADRAO, render v2 + eventos SFX v3).
blender -b -P extratora_3d.py -- <shot> --final [--samples N] [--threads N] [--range a b] [--nopersist] [--test F] [--res WxH] [--events-only]
"""
import bpy, sys, math, random, os, json
sys.path.insert(0, '/workspace/tiktok-shop-pipeline/blender')
import importlib, clay3d as C
importlib.reload(C)
from mathutils import Vector

ROOT = '/workspace/tiktok-shop-videos/extratora-wap-3d-v1'
TL = json.load(open(ROOT + '/timeline.json'))
args = sys.argv[sys.argv.index('--') + 1:]
SHOT = args[0]
TEST = int(args[args.index('--test') + 1]) if '--test' in args else None
RES = tuple(int(v) for v in args[args.index('--res') + 1].split('x')) if '--res' in args else (720, 1280)
SAMPLES = int(args[args.index('--samples') + 1]) if '--samples' in args else 6
SH = {s['id']: s for s in TL['shots']}
FPS = 30
def NF(): return SH[SHOT]['frames']
def T0(): return SH[SHOT]['start']
def lf(video_t):
    return max(1, round((video_t - T0()) * FPS) + 1)
EVENTS = []
def EV(typ, t, label, **kw):
    """registra evento visual (SFX v3). t = tempo do vídeo em s."""
    e = dict(type=typ, t=round(t, 3), label=label, shot=SHOT); e.update(kw); EVENTS.append(e)
def EVF(typ, f, label, **kw):
    EV(typ, T0() + (f - 1) / FPS, label, **kw)
random.seed(7)

# ------------------------------------------------------------------ materiais
def vknit(name, color, s=9.0, axis='XY', strength=0.5):
    m = C.clay(name, color, rough=0.9); nt = m.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sep.inputs[0])
    U = sep.outputs[axis[0]]; Vv = sep.outputs[axis[1]]
    def mth(op, a, bb=None):
        x = n.new('ShaderNodeMath'); x.operation = op
        (l.new(a, x.inputs[0]) if not isinstance(a, (int, float)) else x.inputs[0].__setattr__('default_value', a))
        if bb is not None: (l.new(bb, x.inputs[1]) if not isinstance(bb, (int, float)) else x.inputs[1].__setattr__('default_value', bb))
        return x.outputs[0]
    fu = mth('FRACT', mth('MULTIPLY', U, s)); a = mth('ABSOLUTE', mth('SUBTRACT', fu, 0.5))
    col = mth('SUBTRACT', 1.0, mth('POWER', mth('MULTIPLY', a, 2.0), 2.0))
    ph = mth('MULTIPLY', mth('ADD', mth('MULTIPLY', Vv, s * 1.6), mth('MULTIPLY', a, 2.2)), 3.14159)
    h = mth('MULTIPLY', mth('ADD', mth('MULTIPLY', mth('SINE', ph), 0.5), 0.5), col)
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = 0.02
    l.new(h, bump.inputs['Height']); l.new(bump.outputs['Normal'], b.inputs['Normal'])
    mix = n.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 0.22
    mix.inputs[1].default_value = C.srgb(color); l.new(h, mix.inputs[2]); l.new(mix.outputs[0], b.inputs['Base Color'])
    return m

def foam_mat(name='foam', color=(0.99, 0.84, 0.42), scale=9.0):
    m = C.clay(name, color, rough=0.95); nt = m.node_tree; n = nt.nodes; l = nt.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = scale
    l.new(tc.outputs['Object'], vo.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.12; ramp.color_ramp.elements[1].position = 0.35
    l.new(vo.outputs['Distance'], ramp.inputs[0])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.8; bump.inputs['Distance'].default_value = 0.05
    l.new(ramp.outputs[0], bump.inputs['Height']); l.new(bump.outputs['Normal'], b.inputs['Normal'])
    mix = n.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 0.35
    mix.inputs[1].default_value = C.srgb(color); l.new(ramp.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], b.inputs['Base Color'])
    return m

def glow_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; l = nt.links; n.clear()
    out = n.new('ShaderNodeOutputMaterial'); tc = n.new('ShaderNodeTexCoord'); gr = n.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    em = n.new('ShaderNodeEmission'); em.inputs[0].default_value = C.srgb(color); em.inputs[1].default_value = strength
    tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader'); pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
    mp = n.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (-1.0, -1.0, 0.0); mp.inputs['Scale'].default_value = (2.0, 2.0, 1.0)
    l.new(tc.outputs['UV'], mp.inputs['Vector']); l.new(mp.outputs['Vector'], gr.inputs[0]); l.new(gr.outputs['Fac'], pw.inputs[0]); l.new(pw.outputs[0], mix.inputs[0])
    l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m

def mats():
    return dict(
        fabric=vknit('fabric', (0.30, 0.62, 0.66), s=11.0),
        fabric_v=vknit('fabric_v', (0.30, 0.62, 0.66), s=8.0, axis='XZ'),
        fabric_plain=C.clay('fabric_plain', (0.30, 0.62, 0.66), rough=0.9),
        fiber=C.clay('fiber', (0.44, 0.76, 0.78), rough=0.9),
        foam=foam_mat(),
        foam_cut=foam_mat('foam_cut', (1.0, 0.74, 0.40), 7.0),
        dirt=C.clay('dirt', (0.40, 0.27, 0.15), rough=0.9),
        water_soak=C.clay('water_soak', (0.36, 0.70, 1.0), rough=0.15, alpha=0.55, coat=0.6, emission=0.1),
        dirty_soak=C.clay('dirty_soak', (0.55, 0.36, 0.17), rough=0.2, alpha=0.7, coat=0.6, emission=0.08),
        dust=C.clay('dust', (0.62, 0.60, 0.57), rough=0.95),
        sweat=C.clay('sweat', (0.98, 0.83, 0.30), rough=0.2, coat=0.8),
        grease=C.clay('grease', (0.78, 0.46, 0.16), rough=0.25, coat=0.7),
        water=C.clay('water', (0.36, 0.70, 1.0), rough=0.12, coat=1.0, emission=0.12),
        dirty=C.clay('dirty', (0.55, 0.36, 0.17), rough=0.15, coat=1.0, emission=0.12),
        body=C.clay('body', (0.17, 0.17, 0.20), rough=0.5, coat=0.2),
        grey=C.clay('grey', (0.48, 0.49, 0.53), rough=0.45),
        purple=C.clay('purple', (0.62, 0.22, 0.82), rough=0.4, coat=0.4),
        glass=C.clay('glass', (0.86, 0.92, 0.97), rough=0.1, alpha=0.12, coat=0.2),
        glass_thin=C.clay('glass_thin', (0.9, 0.95, 1.0), rough=0.05, alpha=0.06),
        backwall=C.clay('backwall', (0.93, 0.93, 0.96), rough=0.6),
        bristle=C.clay('bristle', (0.30, 0.30, 0.34), rough=0.6),
        metal=C.clay('metal', (0.80, 0.82, 0.86), rough=0.3),
        copper=C.clay('copper', (0.90, 0.55, 0.30), rough=0.35, emission=0.1),
        sofa=vknit('sofa', (0.30, 0.62, 0.66), s=5.0, axis='XZ', strength=0.35),
        sofa_top=vknit('sofa_top', (0.33, 0.66, 0.70), s=5.0, axis='XY', strength=0.35),
        wood=C.clay('wood', (0.55, 0.36, 0.22), rough=0.7),
        floor=C.clay('floor', (0.93, 0.82, 0.70), rough=0.95),
        cloth=C.clay('cloth', (0.98, 0.80, 0.25), rough=0.9),
        bucket=C.clay('bucket', (0.32, 0.55, 0.95), rough=0.5, coat=0.3),
        mold=C.clay('mold', (0.38, 0.62, 0.28), rough=0.9),
        white=C.clay('white', (0.96, 0.96, 0.97), rough=0.6),
        glow_red=glow_mat('glow_red', (1.0, 0.25, 0.15), 3.0),
        glow_blue=glow_mat('glow_blue', (0.4, 0.75, 1.0), 2.5),
        glow_green=glow_mat('glow_green', (0.35, 1.0, 0.5), 2.5),
    )

# ------------------------------------------------------------------ helpers
def lump(loc, r, mat, seed=0, sq=1.0):
    o = C.fuzzy_pill(loc, r, mat, seed=seed); o.scale = (1, 1, sq); return o

def drop(loc, r, mat):
    o = C.sphere(loc, r, mat, seg=24); return o

def pop(o, f, label, dur=6, final=None, typ='appear'):
    fin = tuple(final) if final else tuple(o.scale)
    C.key(o, 'scale', max(1, f - 1), (0.001, 0.001, 0.001)); C.key(o, 'scale', f + dur, fin, ease=True)
    if label: EVF(typ, f, label)

def vanish(o, f, label=None, dur=5):
    s = tuple(o.scale); C.key(o, 'scale', f, s); C.key(o, 'scale', f + dur, (0.001, 0.001, 0.001), ease=True)
    if label: EVF('disappear', f, label)

def cam_hold_cut(cam, t, f, loc, tloc):
    """corte seco de câmera dentro do shot (frame f)."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'CONSTANT'
    cam.keyframe_insert('location', frame=f - 1); t.keyframe_insert('location', frame=f - 1)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

def glow_disc(M, key, loc, r, f_on, f_full, f_off=None, f_gone=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=2 * r, location=loc, rotation=rot); o = bpy.context.object; C.assign(o, M[key]); o.visible_shadow = False
    C.key(o, 'scale', f_on, (0.001, 0.001, 0.001)); C.key(o, 'scale', f_full, (1, 1, 1), ease=True)
    if f_off is not None: C.key(o, 'scale', f_off, (1, 1, 1)); C.key(o, 'scale', f_gone, (0.001, 0.001, 0.001), ease=True)
    return o

def flash(loc, f0, f1, f2, energy=800, color=(1.0, 0.3, 0.2)):
    bpy.ops.object.light_add(type='POINT', location=loc); L = bpy.context.object; L.data.color = color; L.data.shadow_soft_size = 0.6
    for f, e in ((f0, 0), (f1, energy), (f2, 0)):
        L.data.energy = e; L.data.keyframe_insert('energy', frame=f)
    return L

def liquid(x, y, zb, sx, sy, mat, bevel=0.04):
    """caixa de líquido com origem na base: anima scale z (altura = 2*sz)."""
    bpy.ops.mesh.primitive_cube_add(size=2, location=(x, y, zb)); o = bpy.context.object
    for v in o.data.vertices: v.co.z += 1.0
    o.scale = (sx, sy, 0.5)
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    C.assign(o, mat); return o

def fiber_row(M, x0, x1, y0, y1, n, h=(0.35, 0.6), z=0.0, r=0.03, seed=1, mat=None):
    rnd = random.Random(seed); out = []
    for i in range(n):
        bx, by = rnd.uniform(x0, x1), rnd.uniform(y0, y1); hh = rnd.uniform(*h)
        pts = [(bx, by, z - 0.05), (bx + rnd.uniform(-.05, .05), by + rnd.uniform(-.05, .05), z + hh * 0.5), (bx + rnd.uniform(-.1, .1), by + rnd.uniform(-.1, .1), z + hh)]
        out.append(C.fiber_tube(pts, radius=r, mat=mat or M['fiber']))
    return out

def cushion_section(M, x0=-4, x1=4, depth=2.4, top=0.0, fab=0.18, foam_h=1.7, fibers=True, seed=3):
    """assento em corte: face cortada em y=0 (cor de miolo), tecido em cima, espuma embaixo."""
    objs = []
    fb = C.cube(loc=((x0 + x1) / 2, depth / 2, top - fab / 2), scale=((x1 - x0) / 2, depth / 2, fab / 2), mat=M['fabric'], bevel=0.04, sub=0); objs.append(fb)
    fo = C.cube(loc=((x0 + x1) / 2, depth / 2, top - fab - foam_h / 2), scale=((x1 - x0) / 2, depth / 2, foam_h / 2), mat=M['foam'], bevel=0.04, sub=0); objs.append(fo)
    fc = C.cube(loc=((x0 + x1) / 2, -0.005, top - fab - foam_h / 2), scale=((x1 - x0) / 2, 0.01, foam_h / 2 - 0.02), mat=M['foam_cut'], bevel=0.0, sub=0); objs.append(fc)
    if fibers: objs += fiber_row(M, x0, x1, 0.05, depth * 0.7, int((x1 - x0) * 14), h=(0.18, 0.34), z=top, r=0.026, seed=seed)
    return objs

def particles_in(M, kind, x0, x1, z0, z1, n, f0, f1, label, seed=5, y=-0.03, r=(0.05, 0.11)):
    rnd = random.Random(seed); out = []
    mat = M[kind]
    for i in range(n):
        p = (rnd.uniform(x0, x1), y + rnd.uniform(0, 0.06), rnd.uniform(z0, z1))
        rr = rnd.uniform(*r)
        o = drop(p, rr, mat) if kind in ('sweat', 'water', 'dirty') else lump(p, rr, mat, seed=seed * 50 + i)
        f = int(f0 + (f1 - f0) * i / max(1, n - 1)); pop(o, f, None, dur=5)
        out.append(o)
    EVF('appear', f0, label)
    return out

# ------------------------------------------------------------------ modelos
def sofa(M, loc=(0, 0, 0), rotz=0):
    bpy.ops.object.empty_add(location=loc, rotation=(0, 0, math.radians(rotz))); root = bpy.context.object
    def par(o): o.parent = root; return o
    par(C.cube(loc=(0, 0, 0.45), scale=(1.9, 0.85, 0.28), mat=M['sofa'], bevel=0.18, sub=2))
    seats = []
    for sx in (-0.92, 0.92):
        seats.append(par(C.cube(loc=(sx, -0.08, 0.86), scale=(0.88, 0.74, 0.16), mat=M['sofa_top'], bevel=0.14, sub=2)))
        par(C.cube(loc=(sx, 0.62, 1.42), scale=(0.86, 0.2, 0.5), mat=M['sofa'], bevel=0.18, sub=2))
    for ax in (-2.05, 2.05):
        par(C.cube(loc=(ax, 0, 0.92), scale=(0.2, 0.85, 0.5), mat=M['sofa'], bevel=0.18, sub=2))
    for lx in (-1.7, 1.7):
        for ly in (-0.6, 0.6): par(C.cylinder(loc=(lx, ly, 0.08), r=0.07, depth=0.16, mat=M['wood'], bevel=0.02))
    return root, seats

def extractor(M, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, level=0.0):
    """Spot Cleaner estilizada: base escura, tanque transparente (água suja), tampa roxa com alça, mangueira e bico."""
    bpy.ops.object.empty_add(location=loc, rotation=rot); root = bpy.context.object; root.scale = (scale,) * 3
    P = {'root': root}
    def par(o): o.parent = root; return o
    par(C.cube(loc=(0, 0, 0.42), scale=(1.15, 0.78, 0.42), mat=M['body'], bevel=0.22, sub=2))
    par(C.cube(loc=(0, -0.79, 0.42), scale=(0.75, 0.03, 0.18), mat=M['grey'], bevel=0.03, sub=1))
    par(C.cube(loc=(0, 0, 0.06), scale=(1.18, 0.81, 0.07), mat=M['grey'], bevel=0.05, sub=1))
    tank = par(C.cube(loc=(0.05, -0.05, 1.18), scale=(1.0, 0.66, 0.36), mat=M['glass'], bevel=0.12, sub=1)); P['tank'] = tank
    lq = liquid(0.05, -0.05, 0.86, 0.93, 0.59, M['dirty']); lq.parent = root; lq.scale = (0.93, 0.59, max(0.001, level)); P['liquid'] = lq
    par(C.cube(loc=(0.05, -0.05, 1.6), scale=(1.06, 0.72, 0.09), mat=M['purple'], bevel=0.08, sub=2))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.11, location=(0.05, -0.05, 1.68), rotation=(math.radians(90), 0, 0))
    h = bpy.context.object; C.smooth(h, sub=1); C.assign(h, M['purple']); h.scale = (1.0, 1.0, 0.75); par(h)
    cut = par(C.cube(loc=(0.05, -0.05, 1.38), scale=(0.9, 0.3, 0.3), mat=M['purple'], bevel=0.02, sub=0)); cut.hide_render = True
    bo = h.modifiers.new('cut', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cut
    clean = par(C.cube(loc=(-0.95, 0.2, 1.05), scale=(0.22, 0.42, 0.55), mat=M['glass'], bevel=0.08, sub=1))
    lc = liquid(-0.95, 0.2, 0.52, 0.18, 0.37, M['water']); lc.parent = root; lc.scale = (0.18, 0.37, 0.42); P['clean'] = lc
    # mangueira (curva) até o bico
    cu = bpy.data.curves.new('hose', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.07; cu.bevel_resolution = 4
    sp = cu.splines.new('BEZIER'); pts = [(1.1, 0.0, 0.7), (1.7, -0.3, 0.3), (1.6, -1.2, 0.12), (0.7, -1.5, 0.12)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts): bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ho = bpy.data.objects.new('hose', cu); bpy.context.collection.objects.link(ho); cu.materials.append(M['grey']); par(ho)
    noz = par(C.cube(loc=(0.15, -1.5, 0.14), scale=(0.55, 0.12, 0.1), mat=M['purple'], bevel=0.08, sub=2)); noz.rotation_euler = (0, 0, math.radians(8))
    head = par(C.cube(loc=(-0.45, -1.58, 0.18), scale=(0.16, 0.26, 0.15), mat=M['grey'], bevel=0.07, sub=2)); P['nozzle'] = head
    return P

def hand_tool(M, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """bico manual: cabo roxo, cabeça cinza com janela transparente e escova."""
    bpy.ops.object.empty_add(location=loc, rotation=rot); root = bpy.context.object; root.scale = (scale,) * 3
    def par(o): o.parent = root; return o
    par(C.cube(loc=(0, 0, 1.25), scale=(0.16, 0.16, 0.9), mat=M['purple'], bevel=0.12, sub=2))
    par(C.cube(loc=(0, 0, 0.25), scale=(0.62, 0.3, 0.22), mat=M['grey'], bevel=0.1, sub=2))
    par(C.cube(loc=(0, -0.31, 0.25), scale=(0.5, 0.02, 0.15), mat=M['glass'], bevel=0.02, sub=0))
    for i in range(14):
        x = -0.5 + i * (1.0 / 13)
        par(C.cube(loc=(x, 0.12, 0.0), scale=(0.025, 0.12, 0.08), mat=M['bristle'], bevel=0.02, sub=0))
    return root

def nozzle_section(M, x=0.0, z0=0.06, w=0.9, height=3.2):
    """corte do bico sobre o tecido: canal de sucção (vidro na frente), paredes cinza, ponta do spray à esquerda."""
    bpy.ops.object.empty_add(location=(x, 0, 0)); root = bpy.context.object
    def par(o): o.parent = root; return o
    for sgn in (-1, 1):
        par(C.cube(loc=(sgn * (w / 2 + 0.09), 0.6, z0 + height / 2), scale=(0.09, 0.6, height / 2), mat=M['grey'], bevel=0.04, sub=1))
    par(C.cube(loc=(0, 1.22, z0 + height / 2), scale=(w / 2 + 0.18, 0.04, height / 2), mat=M['backwall'], bevel=0.02, sub=0))
    par(C.cube(loc=(0, -0.02, z0 + height / 2), scale=(w / 2, 0.015, height / 2), mat=M['glass_thin'], bevel=0.0, sub=0))
    par(C.cube(loc=(0, 0.6, z0 + height + 0.2), scale=(w / 2 + 0.25, 0.65, 0.22), mat=M['purple'], bevel=0.1, sub=2))
    tip = par(C.cylinder(loc=(-(w / 2 + 0.38), 0.4, z0 + 0.55), r=0.09, depth=0.7, mat=M['metal'], bevel=0.02))
    for i in range(10):
        bx = -w / 2 + 0.05 + i * (w - 0.1) / 9
        par(C.cube(loc=(bx, 0.85, z0 + 0.12), scale=(0.022, 0.2, 0.14), mat=M['bristle'], bevel=0.015, sub=0))
    return root

def fan(M, loc, r=0.9, blades=7):
    bpy.ops.object.empty_add(location=loc, rotation=(math.radians(90), 0, 0)); e = bpy.context.object
    hub = C.cylinder(loc=(0, 0, 0), r=r * 0.25, depth=0.3, mat=M['metal'], bevel=0.04); hub.parent = e; hub.location = (0, 0, 0)
    for i in range(blades):
        a = i * 2 * math.pi / blades
        b = C.cube(loc=(0, 0, 0), scale=(r * 0.42, 0.13, 0.03), mat=M['white'], bevel=0.03, sub=1); b.parent = e
        b.location = (r * 0.55 * math.cos(a), r * 0.55 * math.sin(a), 0); b.rotation_euler = (math.radians(25), 0, a)
    return e

def arrow3d(M, loc, rot, mat, s=1.0):
    bpy.ops.object.empty_add(location=loc, rotation=rot); e = bpy.context.object; e.scale = (s,) * 3
    sh = C.cylinder(loc=(0, 0, 0), r=0.08, depth=0.6, mat=mat, bevel=0.02); sh.parent = e; sh.location = (0, 0, 0)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.2, depth=0.35, location=(0, 0, 0.45)); c = bpy.context.object; C.assign(c, mat); C.smooth(c, sub=1); c.parent = e; c.location = (0, 0, 0.45)
    return e

def cutout_plane(path, height, loc, rot=(math.radians(90), 0, 0)):
    m, img = C.image_cutout_mat('cut', path)
    w = height * img.size[0] / img.size[1]
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.object
    o.scale = (w, height, 1); C.assign(o, m); o.visible_shadow = False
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

def scene(sky=None, floor=True, floor_rgb=None, fz=0.0):
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine='CYCLES'); M = mats()
    C.sky_world(*(sky or (None, None)))
    if floor: C.floor(color=floor_rgb or (0.93, 0.82, 0.70), z=fz)
    return M

def camera(l0, t0, l1, t1, lens=40, f0=1, f1=None, label='câmera avança', typ='zoom_in', dof=None):
    cam, t = C.camera(l0, t0, lens=lens, dof=dof)
    f1 = f1 or NF()
    C.move(cam, f0, f1, l0, l1); C.move(t, f0, f1, t0, t1)
    EVF(typ, f0, label)
    return cam, t

# ------------------------------------------------------------------ shots
def s01():  # gancho: macro estranho das fibras com sujeira
    M = scene(sky=((0.55, 0.78, 0.98), (0.88, 0.94, 1.0)), floor=False)
    C.cube(loc=(0, 3, -0.15), scale=(12, 12, 0.15), mat=M['fabric'], bevel=0.02, sub=0)
    fiber_row(M, -2.5, 2.5, -1.0, 6.0, 380, h=(0.5, 1.1), z=0.0, r=0.035, seed=11)
    rnd = random.Random(2); lumps = []
    for i in range(34):
        r = rnd.uniform(0.08, 0.2); p = (rnd.uniform(-1.8, 1.8), rnd.uniform(-0.5, 4.5), rnd.uniform(0.05, 0.6))
        k = rnd.choice(['dirt', 'dirt', 'dust', 'grease'])
        lumps.append(lump(p, r, M[k], seed=i))
    hero = lump((0.05, 0.4, 0.45), 0.34, M['dirt'], seed=99); C.spin(hero, 1, NF(), 0.15)
    pop(hero, 1, None, dur=8, final=(1, 1, 1))
    C.key(hero, 'scale', 30, (1, 1, 1)); C.key(hero, 'scale', 40, (1.25, 1.25, 1.25), ease=True); EVF('grow', 30, 'sujeira cresce')
    C.studio_lights(target=(0, 1, 0.3), scale=0.8)
    camera((0.3, -2.4, 0.75), (0.05, 0.6, 0.45), (0.1, -1.4, 0.6), (0.05, 0.4, 0.45), lens=30, label='push macro fibras', dof=2.0)

def s02():  # sofá manchado, zoom no assento
    M = scene(floor_rgb=(0.93, 0.82, 0.70))
    root, seats = sofa(M)
    rnd = random.Random(4)
    for i in range(7):
        x = rnd.uniform(-1.6, 1.6); y = rnd.uniform(-0.6, 0.4)
        s = C.sphere((x, y, 1.02), rnd.uniform(0.12, 0.26), M['dirt'], seg=32); s.scale = (1, 0.8, 0.06)
        pop(s, 4 + i * 3, 'mancha aparece' if i == 0 else None, dur=4, final=(1, 0.8, 0.06))
    C.studio_lights(target=(0, 0, 0.8), scale=1.1)
    camera((0.0, -7.5, 3.0), (0, 0, 0.9), (0.6, -3.2, 1.9), (0.6, -0.1, 0.95), lens=40, label='zoom no assento')

def s03():  # corte do assento: poeira, suor, gordura (corte de câmera 6.15)
    M = scene(floor=True, fz=-2.6)
    cushion_section(M, -5, 5, seed=4)
    particles_in(M, 'dust', -2.0, 2.0, -0.25, -0.8, 14, lf(5.83), lf(6.2), 'poeira aparece', seed=5)
    particles_in(M, 'sweat', -2.0, 2.0, -0.4, -1.2, 12, lf(6.47), lf(6.95), 'suor aparece', seed=6)
    particles_in(M, 'grease', -2.0, 2.0, -0.3, -1.4, 10, lf(7.19), lf(7.6), 'gordura aparece', seed=7, r=(0.07, 0.14))
    fdirt = fiber_row(M, -1.5, 1.5, 0.05, 0.5, 0, seed=1)
    for i, x in enumerate((-1.2, -0.3, 0.6, 1.4)):
        o = lump((x, 0.25, 0.12), 0.1, M['dirt'], seed=60 + i)
    C.studio_lights(target=(0, 0.4, -0.6), scale=0.9)
    cam, t = camera((0.0, -6.2, 0.4), (0, 0.6, -0.7), (0.0, -5.0, 0.2), (0, 0.6, -0.7), lens=38, f1=lf(6.15), label='corte do assento')
    f = lf(6.15); cam_hold_cut(cam, t, f, None, None)
    C.move(cam, f, NF(), (1.0, -3.2, -0.2), (0.6, -2.5, -0.35)); C.move(t, f, NF(), (0.3, 0.4, -0.75), (0.2, 0.4, -0.75))
    EVF('cut', f, 'corte de câmera no miolo'); EVF('zoom_in', f, 'aproxima do miolo')

def s04():  # pano espalha a mancha
    M = scene(floor=False)
    C.cube(loc=(0, 0, -0.2), scale=(8, 8, 0.2), mat=M['sofa_top'], bevel=0.02, sub=0)
    st = C.sphere((0, 0, 0.0), 0.5, M['dirt'], seg=48); st.scale = (1, 1, 0.04)
    cl = C.cube(loc=(0, 0, 0.25), scale=(0.7, 0.55, 0.12), mat=M['cloth'], bevel=0.11, sub=2)
    n = NF(); xs = (-0.9, 0.9)
    for i, f in enumerate(range(1, n, 9)):
        C.key(cl, 'location', f, (xs[i % 2], 0.1 * (i % 3), 0.22), ease=True)
        if i: EVF('stroke', f, 'pano esfrega')
    C.key(st, 'scale', 1, (1, 1, 0.04)); C.key(st, 'scale', n, (3.4, 2.3, 0.04)); EVF('grow', 1, 'mancha espalha')
    glow_disc(M, 'glow_red', (0, 0, 0.03), 2.3, 8, 30)
    C.studio_lights(target=(0, 0, 0), scale=0.9)
    camera((0.6, -4.8, 4.2), (0, 0.1, 0), (0.2, -4.0, 3.6), (0, 0, 0), lens=36, label='câmera desce')

def s05():  # a extratora entra girando
    M = scene(sky=((0.66, 0.58, 0.95), (0.95, 0.93, 1.0)), floor_rgb=(0.86, 0.82, 0.95))
    P = extractor(M, loc=(0, 0, 0), level=0.12)
    r = P['root']; n = NF()
    C.key(r, 'scale', 1, (0.001,) * 3); C.key(r, 'scale', 9, (1.08,) * 3, ease=True); C.key(r, 'scale', 14, (1, 1, 1), ease=True)
    EVF('grow', 1, 'extratora surge')
    C.key(r, 'rotation_euler', 1, (0, 0, math.radians(-160))); C.key(r, 'rotation_euler', 18, (0, 0, math.radians(-20)), ease=True); C.key(r, 'rotation_euler', n, (0, 0, math.radians(10)))
    EVF('rotate', 1, 'extratora gira')
    EVF('impact', 13, 'extratora assenta')
    C.studio_lights(target=(0, 0, 0.9), scale=1.0)
    camera((0.6, -6.6, 2.2), (0, -0.3, 0.9), (0.2, -5.6, 1.9), (0, -0.3, 0.95), lens=40, label='câmera aproxima')

def s06():  # 1 borrifa: jato desce nas fibras (corte de câmera em 13.1)
    M = scene(floor=True, fz=-2.6)
    cushion_section(M, -5, 5, seed=8)
    particles_in(M, 'dirt', -2.2, 2.2, -0.3, -1.3, 14, 1, 2, None and 'x', seed=9) if False else None
    rnd = random.Random(9)
    for i in range(16): lump((rnd.uniform(-2.2, 2.2), -0.02 + rnd.uniform(0, .05), rnd.uniform(-0.3, -1.3)), rnd.uniform(0.05, 0.1), M['dirt'], seed=200 + i)
    tip = C.cylinder(loc=(-0.2, 0.4, 2.0), r=0.12, depth=0.8, mat=M['metal'], bevel=0.03); C.cylinder(loc=(-0.2, 0.4, 2.6), r=0.22, depth=0.5, mat=M['purple'], bevel=0.06)
    fs = lf(12.6)
    blob, add = C.metaball_blob('spray', M['water'], resolution=0.06, threshold=0.6)
    for i in range(36):
        f0 = fs + i * 2; xx = -0.2 + rnd.uniform(-0.9, 0.9) * min(1, i / 10 + 0.3)
        e = add((-0.2, 0.4, 1.55), 0.001)
        C.key_meta(e, max(1, f0 - 1), co=(-0.2, 0.4, 1.55), r=0.001)
        C.key_meta(e, f0, co=(-0.2, 0.4, 1.5), r=0.12)
        C.key_meta(e, f0 + 8, co=(xx, 0.0, 0.1), r=0.16)
        C.key_meta(e, f0 + 22, co=(xx * 1.1, 0.0, -0.3 - rnd.uniform(0, 1.0)), r=0.2)
    EVF('particles', fs, 'jato de água sai'); EVF('loop', fs, 'água escorrendo', dur=2.0)
    glow_disc(M, 'glow_blue', (-0.2, 0.0, -0.6), 1.4, fs + 20, fs + 40, rot=(math.radians(90), 0, 0))
    C.studio_lights(target=(0, 0.4, 0.0), scale=0.9)
    cam, t = camera((0.0, -6.8, 1.6), (0, 0.5, 0.3), (0.0, -5.6, 1.2), (0, 0.5, 0.1), lens=38, f1=lf(13.1), label='abre no bico')
    f = lf(13.1); cam_hold_cut(cam, t, f, None, None)
    C.move(cam, f, NF(), (0.6, -3.6, -0.1), (0.3, -2.9, -0.3)); C.move(t, f, NF(), (0.0, 0.4, -0.5), (0.0, 0.4, -0.6))
    EVF('cut', f, 'corte: água no fundo'); EVF('zoom_in', f, 'aproxima da espuma')

def s07():  # 2 escova esfrega e solta a sujeira
    M = scene(floor=True, fz=-2.6)
    cushion_section(M, -5, 5, seed=12)
    bpy.ops.object.empty_add(location=(0, 0.5, 0.25)); br = bpy.context.object
    head = C.cube(loc=(0, 0.5, 0.75), scale=(1.1, 0.5, 0.25), mat=M['grey'], bevel=0.12, sub=2); head.parent = br; head.location = (0, 0, 0.5)
    for i in range(18):
        b = C.cube(loc=(0, 0, 0), scale=(0.03, 0.3, 0.16), mat=M['bristle'], bevel=0.02, sub=0); b.parent = br; b.location = (-1.0 + i * 2.0 / 17, 0, 0.1)
    n = NF()
    for i, f in enumerate(range(1, n, 8)):
        C.key(br, 'location', f, ((-0.6, 0.6)[i % 2], 0.5, 0.25), ease=True)
        EVF('stroke', f, 'escova esfrega') if i else None
    rnd = random.Random(13); fl = lf(15.9)
    for i in range(18):
        x = rnd.uniform(-2.4, 2.4); z = rnd.uniform(-0.2, -0.9)
        o = lump((x, 0.0, z), rnd.uniform(0.06, 0.11), M['dirt'], seed=300 + i)
        f0 = fl + i * 2
        C.key(o, 'location', f0, (x, 0.0, z)); C.key(o, 'location', f0 + 14, (x * 0.8, 0.2, 0.25 + rnd.uniform(0, 0.35)), ease=True)
    EVF('slide_in', fl, 'sujeira se solta e sobe')
    C.studio_lights(target=(0, 0.4, 0.0), scale=0.9)
    camera((1.2, -6.0, 1.4), (0, 0.4, -0.1), (0.4, -4.8, 0.9), (0, 0.4, -0.2), lens=38, label='câmera escova')

def s08():  # o segredo: câmera entra na máquina
    M = scene(sky=((0.40, 0.42, 0.62), (0.75, 0.75, 0.88)), floor_rgb=(0.80, 0.78, 0.90))
    P = extractor(M, loc=(0, 0, 0), level=0.12)
    C.studio_lights(target=(0, 0, 0.6), scale=1.0)
    camera((0.6, -5.6, 1.4), (0, 0, 0.7), (0.05, -3.3, 0.7), (0, 0, 0.6), lens=40, label='mergulha na máquina')

def s09():  # motor 1450 W: hélice e vácuo (corte do corpo)
    M = scene(sky=((0.62, 0.55, 0.95), (0.94, 0.92, 1.0)), floor=True, fz=-1.6)
    C.cube(loc=(0, 1.2, 0.0), scale=(2.3, 1.2, 1.55), mat=M['body'], bevel=0.25, sub=1)
    C.cube(loc=(0, -0.01, 0.0), scale=(2.1, 0.02, 1.35), mat=M['grey'], bevel=0.02, sub=0)
    C.cylinder(loc=(0, -0.05, 0.1), r=1.05, depth=0.12, mat=M['metal'], bevel=0.03, rot=(math.radians(90), 0, 0))
    C.cylinder(loc=(0, 0.25, 0.1), r=0.55, depth=0.9, mat=M['copper'], bevel=0.05, rot=(math.radians(90), 0, 0))
    f = fan(M, (0, -0.25, 0.1), r=0.95)
    n = NF(); C.key(f, 'rotation_euler', 1, (math.radians(90), 0, 0)); C.key(f, 'rotation_euler', n, (math.radians(90), 0, math.radians(360 * 9)))
    try:
        for fc in f.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'QUAD'
    except Exception: pass
    EVF('rotate', 1, 'hélice acelera')
    arrs = []
    for i, (x, z) in enumerate(((-1.6, 1.3), (0, 1.5), (1.6, 1.3))):
        a = arrow3d(M, (x, -0.4, z), (0, 0, 0), M['glow_blue'] if False else M['water'], s=0.9); arrs.append(a)
        f0 = lf(19.9) + i * 4; pop(a, f0, 'seta de ar' if i == 0 else None, dur=6, final=(0.9, 0.9, 0.9))
        C.key(a, 'location', f0, (x, -0.4, z)); C.key(a, 'location', n, (x * 1.2, -0.4, z + 0.9))
    fv = lf(21.5); glow_disc(M, 'glow_blue', (0, -0.3, 0.1), 1.3, fv, fv + 10, rot=(math.radians(90), 0, 0)); EVF('grow', fv, 'brilho do vácuo')
    C.studio_lights(target=(0, 0, 0.1), scale=1.0)
    camera((0.5, -6.2, 0.9), (0, 0, 0.2), (0.0, -4.6, 0.6), (0, 0, 0.3), lens=40, label='aproxima do motor')

def s10():  # 3 puxa: água suja sobe pelo bico (satisfatório)
    M = scene(floor=True, fz=-2.6)
    cushion_section(M, -5, 5, seed=15)
    ns = nozzle_section(M, 0.0, z0=0.06, w=1.2, height=3.4)
    C.key(ns, 'location', 1, (0, 0, 1.2)); C.key(ns, 'location', 9, (0, 0, 0), ease=True); EVF('slide_in', 1, 'bico desce'); EVF('impact', 9, 'bico encosta')
    blob, add = C.metaball_blob('suck', M['dirty'], resolution=0.06, threshold=0.6)
    rnd = random.Random(16); fs = lf(22.45)
    for i in range(80):
        f0 = fs + i
        x0 = rnd.uniform(-2.2, 2.2); z0 = rnd.uniform(-0.2, -1.2)
        e = add((x0, 0.0, z0), 0.16)
        C.key_meta(e, 1, co=(x0, 0.0, z0), r=0.16); C.key_meta(e, f0, co=(x0, 0.0, z0), r=0.16)
        C.key_meta(e, f0 + 10, co=(rnd.uniform(-0.3, 0.3), 0.12, 0.15), r=0.2)
        C.key_meta(e, f0 + 22, co=(rnd.uniform(-0.2, 0.2), 0.3, 1.8), r=0.24)
        C.key_meta(e, f0 + 32, co=(rnd.uniform(-0.2, 0.2), 0.3, 3.4), r=0.22)
        C.key_meta(e, f0 + 34, co=(0, 0.3, 3.5), r=0.001)
    EVF('loop', fs, 'água suja subindo', dur=3.0); EVF('particles', fs, 'sucção começa')
    glow_disc(M, 'glow_blue', (0, 1.15, 1.5), 0.55, fs, fs + 12, rot=(math.radians(90), 0, 0))
    C.studio_lights(target=(0, 0.4, 0.6), scale=1.0)
    camera((0.0, -6.4, 1.1), (0, 0.4, 0.8), (0.0, -5.0, 0.8), (0, 0.4, 0.6), lens=36, label='câmera no bico')

def s11():  # tanque de água suja enchendo
    M = scene(sky=((0.62, 0.86, 0.75), (0.95, 0.98, 0.96)), floor_rgb=(0.80, 0.90, 0.84))
    P = extractor(M, loc=(0, 0, 0), rot=(0, 0, math.radians(-14)), level=0.05)
    lq = P['liquid']; n = NF()
    C.key(lq, 'scale', 1, (0.93, 0.59, 0.05)); C.key(lq, 'scale', n, (0.93, 0.59, 0.34)); EVF('grow', 1, 'água suja sobe no tanque')
    rnd = random.Random(3)
    for i in range(10):
        b = C.sphere((rnd.uniform(-0.6, 0.6), -0.2, 0.95), 0.05, M['white'], seg=16)
        f0 = 2 + i * 4; C.key(b, 'location', f0, (b.location.x, -0.2, 0.95)); C.key(b, 'location', f0 + 18, (b.location.x, -0.2, 1.5))
        pop(b, f0, 'bolhas' if i == 0 else None, dur=3, final=(1, 1, 1))
    C.studio_lights(target=(0, 0, 1.1), scale=0.9)
    camera((0.7, -4.6, 1.4), (0, 0, 1.05), (0.3, -3.8, 1.25), (0, 0, 1.1), lens=38, label='close do tanque')

def s12():  # mito: dá mofo?
    M = scene(sky=((0.55, 0.62, 0.72), (0.86, 0.88, 0.92)), floor_rgb=(0.86, 0.84, 0.80))
    root, seats = sofa(M)
    rnd = random.Random(12)
    for i in range(16):
        s = lump((rnd.uniform(-1.7, 1.7), rnd.uniform(-0.7, 0.4), 1.03), rnd.uniform(0.05, 0.12), M['mold'], seed=400 + i, sq=0.5)
        pop(s, 6 + i * 2, 'esporo de mofo' if i % 4 == 0 else None, dur=4, final=(1, 1, 0.5))
    for i in range(6):
        d = drop((rnd.uniform(-1.6, 1.6), rnd.uniform(-0.6, 0.3), 1.6), 0.07, M['water'])
        f0 = 3 + i * 6; C.key(d, 'location', f0, tuple(d.location)); C.key(d, 'location', f0 + 10, (d.location.x, d.location.y, 1.04))
        vanish(d, f0 + 10)
    C.studio_lights(target=(0, 0, 0.8), scale=1.0)
    camera((-1.2, -6.0, 2.8), (0, 0, 0.9), (-0.6, -4.6, 2.3), (0, 0, 0.95), lens=40, label='câmera desconfia')

def s13():  # mito derrubado: água puxada, tecido só úmido (corte 31.8)
    M = scene(floor=True, fz=-2.6)
    cushion_section(M, -5, 5, seed=18)
    wl = liquid(0, -0.06, -1.88, 4.9, 0.05, M['water_soak'], bevel=0.02)
    n = NF(); fd = lf(30.3)
    C.key(wl, 'scale', 1, (4.9, 0.05, 0.75)); C.key(wl, 'scale', fd, (4.9, 0.05, 0.75)); C.key(wl, 'scale', lf(31.7), (4.9, 0.05, 0.02), ease=True)
    EVF('shrink', fd, 'água desce')
    ns = nozzle_section(M, 0.0, z0=0.06, w=1.2, height=2.6)
    blob, add = C.metaball_blob('up', M['water'], resolution=0.07, threshold=0.6)
    rnd = random.Random(19)
    for i in range(24):
        f0 = fd + i * 2; x0 = rnd.uniform(-2, 2)
        e = add((x0, 0.0, -1.0), 0.001)
        C.key_meta(e, max(1, f0 - 1), co=(x0, 0.0, -1.0), r=0.001); C.key_meta(e, f0, co=(x0, 0.0, -0.9), r=0.15)
        C.key_meta(e, f0 + 12, co=(rnd.uniform(-.3, .3), 0.3, 0.3), r=0.18); C.key_meta(e, f0 + 26, co=(0, 0.3, 2.7), r=0.001)
    EVF('loop', fd, 'água sendo puxada', dur=1.4)
    fc = lf(31.8)
    for i in range(14):
        d = drop((rnd.uniform(-2.5, 2.5), 0.0, rnd.uniform(-0.05, -0.15)), 0.05, M['water']); pop(d, fc + 4 + i, None, dur=4, final=(1, 1, 1))
    gd = glow_disc(M, 'glow_green', (0, -0.05, -0.9), 1.8, fc + 6, fc + 20, rot=(math.radians(90), 0, 0)); EVF('grow', fc + 6, 'brilho verde ok')
    C.studio_lights(target=(0, 0.4, -0.4), scale=0.9)
    cam, t = camera((0.0, -7.4, 0.6), (0, 0.5, -0.3), (0.0, -6.4, 0.5), (0, 0.5, -0.3), lens=36, f1=fc, label='corte: água no assento')
    cam_hold_cut(cam, t, fc, None, None)
    C.move(cam, fc, n, (1.2, -3.8, 0.4), (0.7, -3.0, 0.2)); C.move(t, fc, n, (0.2, 0.3, -0.2), (0.1, 0.3, -0.25))
    EVF('cut', fc, 'corte: tecido úmido'); EVF('zoom_in', fc, 'aproxima do tecido')

def s14():  # jeito errado: pano e balde
    M = scene(sky=((0.98, 0.62, 0.55), (1.0, 0.92, 0.88)), floor_rgb=(0.95, 0.82, 0.76))
    C.cube(loc=(0.5, 0, 0.35), scale=(2.4, 1.4, 0.35), mat=M['sofa_top'], bevel=0.25, sub=2)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.6, depth=1.0, location=(-2.9, -0.4, 0.5), end_fill_type='TRIFAN'); bk = bpy.context.object
    s = bk.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.05; C.smooth(bk, sub=1); C.assign(bk, M['bucket'])
    C.cylinder(loc=(-2.9, -0.4, 0.82), r=0.55, depth=0.04, mat=M['dirty'], bevel=0.0, sub=0)
    cl = C.cube(loc=(0.5, -0.1, 0.8), scale=(0.6, 0.45, 0.12), mat=M['cloth'], bevel=0.1, sub=2)
    n = NF()
    C.key(cl, 'location', 1, (-2.9, -0.4, 1.4)); C.key(cl, 'location', 12, (0.0, -0.1, 0.8), ease=True); EVF('slide_in', 1, 'pano sai do balde')
    for i, f in enumerate(range(14, n, 8)):
        C.key(cl, 'location', f, ((0.0, 1.2)[i % 2], -0.1, 0.8), ease=True); EVF('stroke', f, 'esfrega')
    st = C.sphere((0.6, -0.1, 0.71), 0.6, M['dirty'], seg=48); st.scale = (1, 1, 0.03)
    C.key(st, 'scale', 14, (0.5, 0.5, 0.03)); C.key(st, 'scale', n, (2.2, 1.4, 0.03)); EVF('grow', 14, 'mancha molhada cresce')
    flash((0.6, -1.8, 1.6), 10, 22, n + 20, energy=700); EVF('impact', 10, 'flash vermelho')
    C.studio_lights(target=(-0.8, 0, 0.6), scale=1.0)
    camera((-1.4, -6.4, 2.5), (-1.1, 0, 0.5), (-1.1, -5.4, 2.1), (-0.9, 0, 0.5), lens=34, label='câmera no erro')

def s15():  # erro em corte: água suja desce e empoça
    M = scene(floor=True, fz=-2.6)
    cushion_section(M, -5, 5, seed=21)
    blob, add = C.metaball_blob('seep', M['dirty'], resolution=0.07, threshold=0.6)
    rnd = random.Random(22); n = NF()
    for i in range(30):
        f0 = 2 + i * 2; x0 = rnd.uniform(-1.8, 1.8)
        e = add((x0, 0.0, 0.2), 0.001)
        C.key_meta(e, max(1, f0 - 1), co=(x0, 0.0, 0.25), r=0.001); C.key_meta(e, f0, co=(x0, 0.0, 0.15), r=0.16)
        C.key_meta(e, f0 + 20, co=(x0 * 1.05, 0.0, -0.9), r=0.2); C.key_meta(e, f0 + 40, co=(x0 * 1.1, 0.0, -1.65), r=0.26)
    EV('loop', T0() + 1 / 30, 'água suja descendo', dur=2.4)
    pool = liquid(0, -0.06, -1.88, 2.6, 0.05, M['dirty_soak'], bevel=0.02); C.key(pool, 'scale', lf(36.9), (2.6, 0.05, 0.01)); C.key(pool, 'scale', n, (2.6, 0.05, 0.22)); EV('grow', T0() + (lf(36.9) - 1) / 30, 'poça cresce')
    glow_disc(M, 'glow_red', (0, -0.05, -1.4), 1.8, lf(37.6), lf(38.0), rot=(math.radians(90), 0, 0)); flash((0, -1.5, -0.8), lf(37.5), lf(37.9), n + 10, energy=500)
    EV('impact', T0() + (lf(37.6) - 1) / 30, 'alerta vermelho')
    C.studio_lights(target=(0, 0.4, -0.6), scale=0.9)
    camera((0.0, -6.4, 0.5), (0, 0.4, -0.6), (0.0, -5.0, 0.0), (0, 0.4, -0.9), lens=36, label='desce com a água')

def s16():  # dica: passa devagar só com sucção (corte 39.95)
    M = scene(sky=((1.0, 0.86, 0.45), (1.0, 0.97, 0.88)), floor_rgb=(0.98, 0.90, 0.70))
    C.cube(loc=(0, 0, 0.3), scale=(2.6, 1.6, 0.3), mat=M['sofa_top'], bevel=0.25, sub=2)
    wet = C.cube(loc=(0, 0, 0.605), scale=(2.3, 1.3, 0.005), mat=C.clay('wet', (0.18, 0.44, 0.50), rough=0.25, coat=0.6), bevel=0.0, sub=0)
    clean = C.cube(loc=(-2.3, 0, 0.612), scale=(0.001, 0.42, 0.005), mat=C.clay('dry', (0.62, 0.90, 0.90), rough=0.9, emission=0.08), bevel=0.0, sub=0)
    tool = hand_tool(M, loc=(-2.3, -0.0, 0.62), rot=(0, math.radians(0), math.radians(90)), scale=0.75)
    n = NF(); fa = lf(40.4); fb = lf(42.6)
    C.key(tool, 'location', 1, (-2.3, 0, 1.6)); C.key(tool, 'location', 10, (-2.3, 0, 0.62), ease=True); EVF('slide_in', 1, 'bico desce'); EVF('impact', 10, 'bico encosta')
    C.key(tool, 'location', fa, (-2.3, 0, 0.62)); C.key(tool, 'location', fb, (2.2, 0, 0.62)); EV('camera_move', T0() + (fa - 1) / 30, 'bico desliza devagar')
    C.key(clean, 'location', fa, (-2.3, 0, 0.612)); C.key(clean, 'location', fb, (-0.05, 0, 0.612)); C.key(clean, 'scale', fa, (0.001, 0.42, 0.005)); C.key(clean, 'scale', fb, (2.25, 0.42, 0.005))
    C.studio_lights(target=(0, 0, 0.6), scale=1.0)
    cam, t = camera((-2.0, -3.0, 1.6), (-2.3, 0, 0.7), (-1.8, -2.5, 1.4), (-2.3, 0, 0.7), lens=38, f1=lf(39.95), label='close do bico')
    fc = lf(39.95); cam_hold_cut(cam, t, fc, None, None)
    C.move(cam, fc, n, (0.0, -1.2, 7.4), (0.0, -0.9, 6.6)); C.move(t, fc, n, (0, 0, 0.6), (0.2, 0, 0.6))
    EVF('cut', fc, 'corte vista de cima'); EVF('zoom_in', fc, 'desce de cima')

def product_set(path, cam_moves, floor_rgb=(0.84, 0.80, 0.94), sky=((0.70, 0.60, 0.96), (0.96, 0.94, 1.0)), height=4.4, x=0.0, z_extra=1.2):
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine='CYCLES'); C.sky_world(top=sky[0], bottom=sky[1], ambient=0.7)
    C.floor(color=floor_rgb)
    z0 = height / 2 + z_extra
    o = cutout_plane(path, height, (x, 0, z0))
    C.key(o, 'location', 1, (x, 0, z0)); C.key(o, 'location', NF() // 2, (x, 0, z0 + 0.14), ease=True); C.key(o, 'location', NF(), (x, 0, z0), ease=True)
    C.key(o, 'rotation_euler', 1, (math.radians(90), 0, math.radians(4))); C.key(o, 'rotation_euler', NF(), (math.radians(90), 0, math.radians(-4)))
    M = dict(dirt=C.clay('dirtbg', (0.75, 0.60, 0.95), rough=0.9), water=C.clay('waterbg', (0.55, 0.80, 1.0), rough=0.2, coat=1.0))
    rnd = random.Random(31)
    for i in range(12):  # fundo animado: gotas e bolhas flutuando
        p = (rnd.uniform(-4.2, 4.2), rnd.uniform(3, 8), rnd.uniform(0.6, 7.0))
        b = C.sphere(p, rnd.uniform(0.18, 0.4), M['water'] if i % 2 else M['dirt'], seg=32)
        l0 = tuple(b.location); C.key(b, 'location', 1, l0); C.key(b, 'location', NF(), (l0[0] + rnd.uniform(-0.4, 0.4), l0[1], l0[2] + rnd.uniform(0.5, 1.2)))
    soft_shadow((x + 0.1, 0.1, 0.01), height * 0.36, 0.55, 0.35)
    C.studio_lights(target=(0, 0, 1), scale=1.0, key=500)
    (l0, t0), (l1, t1) = cam_moves
    cam, t = C.camera(l0, t0, lens=62)
    C.move(cam, 1, NF(), l0, l1); C.move(t, 1, NF(), t0, t1)
    return o, cam, t

def s17():  # PRODUTO REAL entra
    o, cam, t = product_set(ROOT + '/assets/cutout/w3_01_cut.png', (((0.3, -12.5, 3.4), (0.0, 0, 3.3)), ((0.0, -11.0, 3.4), (0.0, 0, 3.4))), height=3.9)
    s0 = tuple(o.scale); C.key(o, 'scale', 1, (0.001, 0.001, 0.001)); C.key(o, 'scale', 9, (s0[0] * 1.06, s0[1] * 1.06, 1), ease=True); C.key(o, 'scale', 14, (s0[0], s0[1], 1), ease=True)
    EVF('grow', 1, 'produto real surge'); EVF('zoom_in', 1, 'câmera aproxima do produto')

def s18():  # produto real 2º ângulo + prova social
    o, cam, t = product_set(ROOT + '/assets/cutout/w3_13_cut.png', (((-0.4, -11.2, 3.4), (0.0, 0, 3.6)), ((0.2, -12.0, 3.5), (0.0, 0, 3.5))), height=4.9, floor_rgb=(0.95, 0.88, 0.70), sky=((1.0, 0.82, 0.45), (1.0, 0.96, 0.88)))
    EVF('zoom_out', 1, 'câmera afasta do produto'); EVF('slide_in', 1, 'produto desliza')
    C.key(o, 'location', 1, (-1.2, 0, 3.65)); C.key(o, 'location', 10, (0.0, 0, 3.65), ease=True)

def s19():  # como usar: enche, borrifa, esfrega, puxa (3D)
    M = scene(sky=((0.55, 0.78, 0.98), (0.92, 0.96, 1.0)), floor_rgb=(0.80, 0.88, 0.96))
    P = extractor(M, loc=(-1.4, 1.2, 0), rot=(0, 0, math.radians(-20)), scale=0.8, level=0.02)
    lc = P['clean']; C.key(lc, 'scale', 1, (0.18, 0.37, 0.02)); C.key(lc, 'scale', lf(48.8), (0.18, 0.37, 0.42), ease=True); EVF('grow', 1, 'tanque enche')
    C.cube(loc=(1.4, -0.6, 0.3), scale=(1.6, 1.1, 0.3), mat=M['sofa_top'], bevel=0.22, sub=2)
    tool = hand_tool(M, loc=(0.6, -0.6, 0.62), rot=(0, 0, math.radians(90)), scale=0.55)
    n = NF(); fsp = lf(48.85); fesf = lf(49.6); fpx = lf(50.4)
    rnd = random.Random(5); drops = []
    for i in range(10):
        d = drop((0.6 + rnd.uniform(-0.3, 0.6), -0.6 + rnd.uniform(-0.4, 0.4), 0.64), 0.05, M['water']); pop(d, fsp + i, None, dur=4, final=(1, 1, 0.4)); drops.append(d)
    EV('particles', T0() + (fsp - 1) / 30, 'borrifa')
    for i, f in enumerate(range(fesf, fpx, 5)):
        C.key(tool, 'location', f, ((0.6, 1.6)[i % 2], -0.6, 0.62), ease=True); EV('stroke', T0() + (f - 1) / 30, 'esfrega')
    for d in drops: vanish(d, fpx + 2)
    EV('disappear', T0() + (fpx + 1) / 30, 'puxa a água'); C.key(tool, 'location', fpx, (1.6, -0.6, 0.62)); C.key(tool, 'location', n, (2.2, -0.6, 0.62))
    C.studio_lights(target=(0, 0, 0.5), scale=1.1)
    camera((0.4, -5.0, 4.0), (0.1, 0, 0.4), (0.2, -4.2, 3.4), (0.3, -0.2, 0.4), lens=36, label='câmera alta')

def s20():  # bico se limpa sozinho
    M = scene(sky=((0.55, 0.85, 0.95), (0.92, 0.98, 1.0)), floor_rgb=(0.84, 0.94, 0.96))
    tool = hand_tool(M, loc=(0, 0, 0.9), rot=(math.radians(-18), 0, 0), scale=1.1)
    C.spin(tool, 1, NF(), 0.12); EVF('rotate', 1, 'bico gira')
    blob, add = C.metaball_blob('clean', M['water'], resolution=0.05, threshold=0.6)
    rnd = random.Random(8); fw = 6
    for i in range(26):
        f0 = fw + i * 2; x0 = rnd.uniform(-0.4, 0.4)
        e = add((x0, -0.36, 1.05), 0.001)
        C.key_meta(e, max(1, f0 - 1), co=(x0, -0.36, 1.05), r=0.001); C.key_meta(e, f0, co=(x0, -0.36, 1.08), r=0.1)
        C.key_meta(e, f0 + 14, co=(x0 * 0.3, -0.3, 2.6), r=0.12); C.key_meta(e, f0 + 16, co=(0, -0.3, 2.7), r=0.001)
    EV('loop', T0() + (fw - 1) / 30, 'água limpa passa no bico', dur=1.6)
    sp = C.sphere((0.45, -0.6, 1.35), 0.12, M['white'], seg=24); pop(sp, 30, 'brilho de limpo', dur=5, final=(1, 1, 1), typ='particles')
    C.studio_lights(target=(0, 0, 1.2), scale=0.9)
    camera((0.5, -3.6, 1.6), (0, 0, 1.3), (0.2, -2.9, 1.5), (0, 0, 1.4), lens=40, label='close no bico')

def s21():  # CTA: produto real (corte 55.85)
    o, cam, t = product_set(ROOT + '/assets/cutout/w3_07_cut.png', (((0.0, -13.0, 3.2), (0.0, 0, 2.6)), ((0.0, -12.2, 3.2), (0.0, 0, 2.6))), height=3.4, z_extra=1.6, floor_rgb=(0.80, 0.90, 0.84), sky=((0.62, 0.86, 0.75), (0.95, 0.98, 0.96)))
    EVF('zoom_in', 1, 'câmera no produto CTA')
    n = NF(); f2 = lf(55.85)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'CONSTANT'
    cam.location = (0.0, -13.0 + 0.8 * (f2 - 1) / n, 3.2); cam.keyframe_insert('location', frame=f2 - 1)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    C.move(cam, f2, n, (0.8, -11.2, 3.4), (0.8, -10.6, 3.4))
    EV('cut', T0() + (f2 - 1) / 30, 'corte CTA'); EV('zoom_in', T0() + (f2 - 1) / 30, 'aproxima CTA')

BUILD = {k: v for k, v in globals().items() if k[:1] == 's' and k[1:].isdigit()}
BUILD[SHOT]()
sc = bpy.context.scene
os.makedirs(ROOT + '/blender/events', exist_ok=True)
json.dump(EVENTS, open(ROOT + '/blender/events/%s.json' % SHOT, 'w'), ensure_ascii=False, indent=1)
if '--events-only' in args: sys.exit(0)
os.makedirs(ROOT + '/blender/scenes', exist_ok=True)
if TEST is None and ('--range' not in args or int(args[args.index('--range') + 1]) == 1):
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/blender/scenes/%s.blend' % SHOT)
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = SAMPLES; c.use_denoising = True; c.device = 'CPU'
c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1
c.transmission_bounces = 2; c.transparent_max_bounces = 8; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
c.denoising_prefilter = 'ACCURATE'
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = 100; sc.frame_step = 1; sc.render.use_overwrite = False; sc.render.use_placeholder = False
sc.render.use_persistent_data = '--nopersist' not in args; sc.render.threads_mode = 'FIXED'
sc.render.threads = int(args[args.index('--threads') + 1]) if '--threads' in args else 4
if '--range' in args:
    i = args.index('--range'); sc.frame_start = int(args[i + 1]); sc.frame_end = min(sc.frame_end, int(args[i + 2]))
if TEST:
    sc.frame_set(min(TEST, NF())); sc.render.filepath = ROOT + '/qa/test/%s_%d.png' % (SHOT, TEST)
    bpy.ops.render.render(write_still=True)
else:
    C.render(ROOT + '/frames/' + SHOT)
