"""Cria um projeto de video MINUSCULO (2 shots) no mesmo formato do extratora-wap-3d-v1 (script com ROOT absoluto, sys.path para o
pipeline, asset recortado em assets/cutout) para testar empacotamento e render sem tocar nos projetos reais."""
import json, os, struct, zlib
PIPE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'lib', 'blender')

SCRIPT = r'''"""mini projeto de teste: blender -b -P mini_3d.py -- <shot> [--range a b] [--samples N] [--res WxH] [--threads N] [--nopersist]"""
import bpy, sys, math, os, json
sys.path.insert(0, __PIPE__)
import importlib, clay3d as C
importlib.reload(C)
ROOT = '__ROOT__'
TL = json.load(open(ROOT + '/timeline.json'))
args = sys.argv[sys.argv.index('--') + 1:]
SHOT = args[0]
RES = tuple(int(v) for v in args[args.index('--res') + 1].split('x')) if '--res' in args else (720, 1280)
SAMPLES = int(args[args.index('--samples') + 1]) if '--samples' in args else 6
SH = {s['id']: s for s in TL['shots']}
NF = SH[SHOT]['frames']
C.new_scene(NF, res=RES, samples=SAMPLES, engine='CYCLES'); C.sky_world(top=(0.6, 0.8, 1.0), bottom=(1, 1, 1), ambient=0.7); C.floor(color=(0.9, 0.9, 0.9))
m, img = C.image_cutout_mat('cut', ROOT + '/assets/cutout/tiny.png')
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 1.5), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.scale = (2, 2, 1); C.assign(o, m)
s = C.sphere((0, 0, 0.5), 0.5, C.clay('ball', (0.9, 0.3, 0.3)))
C.key(s, 'location', 1, (-1, 0, 0.5)); C.key(s, 'location', NF, (1, 0, 0.5))
C.studio_lights(target=(0, 0, 1))
cam, t = C.camera((0, -7, 2), (0, 0, 1), lens=40)
sc = bpy.context.scene
c = sc.cycles; c.samples = SAMPLES; c.use_denoising = True; c.device = 'CPU'; c.denoiser = 'OPENIMAGEDENOISE'
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.render.use_overwrite = False; sc.render.use_placeholder = False
if '--range' in args:
    i = args.index('--range'); sc.frame_start = int(args[i + 1]); sc.frame_end = min(sc.frame_end, int(args[i + 2]))
os.makedirs(ROOT + '/blender/events', exist_ok=True)
C.render(ROOT + '/frames/' + SHOT)
'''


def tiny_png(path):
    w = h = 8; raw = b''.join(b'\x00' + bytes([200, 60, 60, 255]) * w for _ in range(h))
    def ch(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))


def make(base, slug='mini-3d-v1', frames=(4, 3)):
    root = os.path.join(base, slug)
    os.makedirs(root + '/blender', exist_ok=True); os.makedirs(root + '/assets/cutout', exist_ok=True)
    tiny_png(root + '/assets/cutout/tiny.png')
    open(root + '/blender/mini_3d.py', 'w').write(SCRIPT.replace('__ROOT__', root).replace('__PIPE__', repr(PIPE)))
    json.dump({'fps': 30, 'shots': [{'id': 's01', 'frames': frames[0]}, {'id': 's02', 'frames': frames[1]}]}, open(root + '/timeline.json', 'w'))
    return root
