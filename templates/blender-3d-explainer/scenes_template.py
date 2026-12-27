"""Cenas 3D do vídeo (replica a referência; Blender 4.5 + Cycles).
Gerado por 'factory blender <slug>' a partir de templates/blender-3d-explainer/scenes_template.py.
Qualidade técnica de referência: deliveries/tapete-gelado-cachorro-3d-v1 (não copie o visual).
Leia contracts/reference-blueprint.json antes de modelar.

Contrato (NÃO mude a interface; o render local, o RunPod e o factory dependem dela):
  blender -b -P <este>.py -- <shot> [--range A B] [--samples N] [--threads N] [--res WxH] [--nopersist]
                                    [--test FRAME] [--events-only] [--device CPU|GPU] [--gpu-type auto|OPTIX|CUDA|HIP|METAL|ONEAPI]
  - grava frames em <projeto>/frames/<shot>/f_NNNN.png (frame local do shot, 1..frames)
  - grava eventos visuais (SFX v3) em <projeto>/blender/events/<shot>.json via EV()/EVF()
  - caminhos SEMPRE relativos a ROOT (ROOT + '/assets/...'): funciona em Windows/macOS/Linux e no pod do RunPod
Proibido: imagem/vídeo de IA. Produto real só como foto original (assets/cutout/*.png).
Proibido: boneco procedural antigo, modelo stock/rigado e humano de blocos.
"""
import bpy, sys, math, random, os, json
from mathutils import Vector

ROOT = os.environ.get('TSF_PROJECT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_lib():
    cands = [os.environ.get('TSF_BLENDER_LIB'), os.path.join(ROOT, '..', 'pipeline', 'blender')]  # pod do RunPod
    d = ROOT
    for _ in range(5):  # repo/lib/blender (work/<slug>/ fica dentro do repo)
        cands.append(os.path.join(d, 'lib', 'blender')); d = os.path.dirname(d)
    for c in cands:
        if c and os.path.isfile(os.path.join(c, 'clay3d.py')): return os.path.abspath(c)
    raise SystemExit('clay3d.py não encontrado: defina TSF_BLENDER_LIB=<repo>/lib/blender')


sys.path.insert(0, _find_lib())
import importlib, clay3d as C, scene_kit3d as SK, clay_studio3d as CS, diorama3d as DR, clay_actor3d as CA
importlib.reload(C); importlib.reload(SK); importlib.reload(CS); importlib.reload(DR); importlib.reload(CA)

TL = json.load(open(ROOT + '/timeline.json', encoding='utf-8'))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _opt(name, default=None, cast=str):
    return cast(args[args.index(name) + 1]) if name in args else default
SHOT = args[0]
TEST = _opt('--test', None, int)
RES = tuple(int(v) for v in _opt('--res', '720x1280').split('x'))
SAMPLES = _opt('--samples', 6, int)
DEVICE = _opt('--device', 'CPU')
SH = {s['id']: s for s in TL['shots']}
FPS = TL.get('fps', 30)
def NF(): return SH[SHOT]['frames'] if SHOT in SH else 1
def T0(): return SH[SHOT]['start'] if SHOT in SH else 0.0
def lf(video_t):
    """tempo do vídeo (s) -> frame local do shot"""
    return max(1, round((video_t - T0()) * FPS) + 1)
EVENTS = []
def EV(typ, t, label, **kw):
    """registra evento visual (SFX v3). t = tempo do vídeo em s. Tipos: zoom_in, zoom_out, camera_move, grow, shrink, appear,
    disappear, slide_in, slide_out, rotate, stroke, impact, particles, loop(dur=), counter(count=, every=), cut/transition."""
    e = dict(type=typ, t=round(t, 3), label=label, shot=SHOT); e.update(kw); EVENTS.append(e)
def EVF(typ, f, label, **kw):
    EV(typ, T0() + (f - 1) / FPS, label, **kw)
random.seed(7)

# ------------------------------------------------------------------ materiais (ajuste a paleta ao produto)
P = C.PALETTE
def mats():
    return dict(
        accent=C.clay('accent', (0.95, 0.55, 0.40), rough=0.8),
        base=C.clay('base', (0.80, 0.73, 0.96), rough=0.9),
        dark=C.clay('dark', (0.12, 0.12, 0.16), rough=0.9),
        white=C.clay('white', P['white'], rough=0.6),
        red=C.clay('red', P['red'], rough=0.7),
        ok=C.clay('ok', P['green_ok'], rough=0.7),
        water=C.clay('water', (0.55, 0.80, 1.0), rough=0.2, coat=1.0),
        dirt=C.clay('dirt', (0.55, 0.40, 0.25), rough=0.95),
        glow=glow_mat('glow', (1.0, 0.95, 0.6), 4.0),
    )

# ------------------------------------------------------------------ helpers genéricos (do extratora-wap-3d-v1)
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
    CS.apply_color_management()
    C.sky_world(*(sky or (None, None)))
    if floor: C.floor(color=floor_rgb or (0.93, 0.82, 0.70), z=fz)
    return M

def studio_shot(mood='studio'):
    """Abre o shot no perfil do vídeo aprovado: Cycles + AgX Punchy + luz de 3 pontos."""
    CS.clear_scene(samples=SAMPLES, res=RES, fps=FPS, frames=NF())
    CS.set_world_and_lights(mood)
    return CS

def diorama(mood='studio', furnished=True, **kw):
    CS.set_world_and_lights(mood)
    if furnished:
        return DR.build_furnished_diorama(mood=mood, frames=NF(), **kw)
    return DR.build_interior(mood=mood)

def actor(loc=(0, 0, 0), **kw):
    kw.setdefault('frames', NF())
    return CA.build_quadruped(loc=loc, **kw)

def real_product(path, width=1.1, loc=(0, 0, 0.01), rot=(0, 0, 0)):
    return CS.real_product_plane(path, width=width, loc=loc, rot=rot)

def hero_photo(path, width=0.96, loc=(0.0, 0.0, 0.66)):
    return CS.hero_photo_stage(path, width=width, loc=loc)

def cam_look(loc, target, lens=40.0, dof=None, fstop=4.0, label='câmera'):
    cam, tgt = CS.setup_camera(loc, target, lens=lens, dof_dist=dof, fstop=fstop)
    EVF('camera_move', 1, label)
    return cam, tgt

def camera(l0, t0, l1, t1, lens=40, f0=1, f1=None, label='câmera avança', typ='zoom_in', dof=None):
    cam, t = C.camera(l0, t0, lens=lens, dof=dof)
    f1 = f1 or NF()
    C.move(cam, f0, f1, l0, l1); C.move(t, f0, f1, t0, t1)
    EVF(typ, f0, label)
    return cam, t


def product_set(path, cam_moves, floor_rgb=(0.84, 0.80, 0.94), sky=((0.70, 0.60, 0.96), (0.96, 0.94, 1.0)), height=4.4, x=0.0, z_extra=1.2):
    C.new_scene(NF(), res=RES, samples=SAMPLES, engine='CYCLES'); C.sky_world(top=sky[0], bottom=sky[1], ambient=0.7)
    C.floor(color=floor_rgb)
    z0 = height / 2 + z_extra
    o = cutout_plane(path, height, (x, 0, z0))
    C.key(o, 'location', 1, (x, 0, z0)); C.key(o, 'location', NF() // 2, (x, 0, z0 + 0.14), ease=True); C.key(o, 'location', NF(), (x, 0, z0), ease=True)
    C.key(o, 'rotation_euler', 1, (math.radians(90), 0, math.radians(4))); C.key(o, 'rotation_euler', NF(), (math.radians(90), 0, math.radians(-4)))
    M = dict(dirt=C.clay('dirtbg', (0.75, 0.60, 0.95), rough=0.9), water=C.clay('waterbg', (0.55, 0.80, 1.0), rough=0.2, coat=1.0))  # bolhas do fundo animado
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


def hero_product_stage(path, cam_moves, accent=(0.18, 0.72, 0.94), dark=False, height=4.8, x=0.0, z_extra=0.92, extra_props_fn=None):
    """Palco 3D v2 recomendado para reveal do produto real (~75%), preenchendo os 3 terços verticais."""
    return SK.hero_product_stage(
        C, path, cam_moves, nf=NF(), accent=accent, dark=dark, height=height, x=x, z_extra=z_extra,
        res=RES, samples=SAMPLES, extra_props_fn=extra_props_fn, cutout_fn=cutout_plane, shadow_fn=soft_shadow,
    )


# ------------------------------------------------------------------ shots (um def sNN() por shot do timeline.json; s_cover() opcional para capa dedicada)
# @@SHOTS@@

# ------------------------------------------------------------------ execução (não mexer)
BUILD = {k: v for k, v in globals().items() if (k == 's_cover' or (k[:1] == 's' and k[1:].isdigit())) and callable(v)}
BUILD[SHOT]()
sc = bpy.context.scene
os.makedirs(ROOT + '/blender/events', exist_ok=True)
if SHOT != 's_cover':
    json.dump(EVENTS, open(ROOT + '/blender/events/%s.json' % SHOT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if '--events-only' in args: sys.exit(0)
os.makedirs(ROOT + '/blender/scenes', exist_ok=True)
if TEST is None and SHOT != 's_cover' and ('--range' not in args or int(args[args.index('--range') + 1]) == 1):
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/blender/scenes/%s.blend' % SHOT)
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = SAMPLES; c.use_denoising = True; c.device = 'CPU'
c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2
c.transmission_bounces = 2; c.transparent_max_bounces = 8; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
c.denoising_prefilter = 'ACCURATE'
CS.apply_color_management(sc)
if DEVICE.upper() == 'GPU':  # GPU local: OPTIX/CUDA (NVIDIA), HIP (AMD), METAL (Apple Silicon), ONEAPI (Intel)
    prefs = bpy.context.preferences.addons['cycles'].preferences
    want = _opt('--gpu-type', 'auto').upper()
    order = [want] if want != 'AUTO' else ['OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI']
    for t in order:
        try:
            prefs.compute_device_type = t; prefs.get_devices()
            devs = [d for d in prefs.devices if d.type == t]
            if devs:
                for d in prefs.devices: d.use = d.type == t
                c.device = 'GPU'; print('GPU:', t, [d.name for d in devs]); break
        except Exception:
            continue
    if c.device != 'GPU': print('aviso: nenhuma GPU compatível; renderizando na CPU')
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.resolution_percentage = 100; sc.frame_step = 1; sc.render.use_overwrite = False; sc.render.use_placeholder = False
sc.render.use_persistent_data = '--nopersist' not in args; sc.render.threads_mode = 'FIXED'
sc.render.threads = _opt('--threads', 4, int)
if '--range' in args:
    i = args.index('--range'); sc.frame_start = int(args[i + 1]); sc.frame_end = min(sc.frame_end, int(args[i + 2]))
if TEST:
    os.makedirs(ROOT + '/qa/test', exist_ok=True)
    sc.frame_set(min(TEST, NF())); sc.render.filepath = ROOT + '/qa/test/%s_%d.png' % (SHOT, TEST)
    bpy.ops.render.render(write_still=True)
else:
    C.render(ROOT + '/frames/' + SHOT)
