"""character3d — personagem identificável em massinha 3D (regra desde 14/12/2026: todo vídeo tem um personagem
vivendo a dor exata de quem assiste, para a pessoa pensar "é eu!").

Uso no script de cenas (depois de importar clay3d como C):
    import character3d as P3
    M.update(P3.character_mats(C))
    p = P3.person(C, M, (0, 0, 0), arm=0.0)          # arm 0 = braço fininho ... 1 = braço forte
    p['sh']['R'].rotation_euler = (0, -1.35, 0)        # ombro direito levanta o braço de lado
    p['mouth'].scale = (1.6, 1, 0.6)                   # expressão (boca larga/fechada = esforço)
    P3.shake(C, p['root'], 6, 60)                      # tremedeira de esforço
Partes devolvidas: root, head, mouth, eyes, sh (ombros L/R), el (cotovelos L/R), fa (antebraços L/R).
Eixos: personagem de frente para -Y (câmera em -Y), pés em z=0, altura ~3,2. Ombro: rotation_euler.x negativo = braço para frente.
Exemplo aprovado: tiktok-shop-videos/hand-grip-3d-v1/blender/hand_grip_3d.py (o magrinho do pote de palmito).
Tudo geometria procedural (sem IA)."""
import bpy, math, random
from mathutils import Vector


def character_mats(C, grey=False):
    """materiais do personagem; grey=True gera a versão 'antes' (cinza) para comparações Dia 1 x Dia 30."""
    if grey:
        g = C.clay('g_skin', (0.70, 0.70, 0.72), rough=0.85); d = C.clay('g_dark', (0.35, 0.35, 0.37), rough=0.85)
        return dict(c_skin=g, c_tank=C.clay('g_tank', (0.85, 0.85, 0.86), rough=0.85), c_shorts=d, c_shoe=d, c_hair=d,
                    c_eye=C.clay('c_eye', (1, 1, 1), rough=0.3), c_pupil=C.clay('c_pupil', (0.05, 0.05, 0.06), rough=0.2, coat=0.6),
                    c_mouth=C.clay('c_mouth', (0.4, 0.4, 0.42), rough=0.6))
    return dict(c_skin=C.clay('c_skin', (0.98, 0.76, 0.66), rough=0.75, sss=0.15), c_tank=C.clay('c_tank', (0.97, 0.97, 0.95), rough=0.85),
                c_shorts=C.clay('c_shorts', (0.22, 0.42, 0.88), rough=0.8), c_shoe=C.clay('c_shoe', (0.95, 0.35, 0.25), rough=0.7),
                c_hair=C.clay('c_hair', (0.20, 0.12, 0.07), rough=0.9), c_eye=C.clay('c_eye', (1, 1, 1), rough=0.3),
                c_pupil=C.clay('c_pupil', (0.05, 0.05, 0.06), rough=0.2, coat=0.6), c_mouth=C.clay('c_mouth', (0.55, 0.12, 0.15), rough=0.6))


def _emp(loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    bpy.ops.object.empty_add(location=loc, rotation=rot); e = bpy.context.object
    if parent: e.parent = parent
    return e


def _par(o, p):
    o.parent = p; return o


def person(C, M, loc, arm=0.0, rotz=0.0, s=1.0, curly=True, seed=5):
    sk, tk, sh, hr, sho = M['c_skin'], M['c_tank'], M['c_shorts'], M['c_hair'], M['c_shoe']
    root = _emp(loc, (0, 0, rotz)); root.scale = (s, s, s)
    for sx in (-1, 1):
        _par(C.cylinder(loc=(sx * 0.17, 0, 0.55), r=0.10, depth=1.0, mat=sk, bevel=0.03, sub=1, verts=24), root)
        _par(C.cube(loc=(sx * 0.17, -0.06, 0.07), scale=(0.12, 0.2, 0.07), mat=sho, bevel=0.05, sub=1), root)
    _par(C.cylinder(loc=(0, 0, 1.18), r=0.36, depth=0.42, mat=sh, bevel=0.1, sub=1, verts=32), root)
    _par(C.cylinder(loc=(0, 0, 1.78), r=0.33, r2=0.37, depth=0.95, mat=tk, bevel=0.12, sub=1, verts=32), root)
    _par(C.cylinder(loc=(0, 0, 2.33), r=0.09, depth=0.2, mat=sk, bevel=0.02, sub=1, verts=16), root)
    head = _emp((0, 0, 2.78), parent=root)
    _par(C.sphere((0, 0, 0), 0.42, sk, seg=32), head)
    rnd = random.Random(seed)
    for i in range(22 if curly else 0):
        a = rnd.uniform(0, 2 * math.pi); el = rnd.uniform(0.15, 1.35)
        p = (0.40 * math.cos(el) * math.cos(a), 0.40 * math.cos(el) * math.sin(a) + 0.06, 0.40 * math.sin(el) + 0.06)
        if p[1] < -0.2 and p[2] < 0.25: continue
        _par(C.sphere(p, rnd.uniform(0.15, 0.21), hr, seg=16), head)
    eyes = []
    for sx in (-1, 1):
        _par(C.sphere((sx * 0.14, -0.35, 0.05), 0.095, M['c_eye'], seg=20), head)
        eyes.append(_par(C.sphere((sx * 0.14, -0.43, 0.05), 0.05, M['c_pupil'], seg=16), head))
        _par(C.cube(loc=(sx * 0.14, -0.38, 0.19), scale=(0.07, 0.02, 0.018), mat=hr, bevel=0.01, sub=0), head)
    mouth = _par(C.cube(loc=(0, -0.40, -0.17), scale=(0.09, 0.03, 0.025), mat=M['c_mouth'], bevel=0.02, sub=1), head)
    sh_, el_, fa_ = {}, {}, {}
    ra = 0.075 + 0.04 * arm; rf = 0.06 + 0.07 * arm
    for side, sx in (('L', -1), ('R', 1)):
        p = _emp((sx * 0.46, 0, 2.15), parent=root)
        _par(C.cylinder(loc=(0, 0, -0.3), r=ra, depth=0.62, mat=sk, bevel=0.03, sub=1, verts=24), p)
        e = _emp((0, 0, -0.62), parent=p)
        fa = _par(C.cylinder(loc=(0, 0, -0.3), r=rf * 0.75, r2=rf, depth=0.6, mat=sk, bevel=0.03, sub=1, verts=24), e)
        _par(C.sphere((0, 0, -0.66), 0.11, sk, seg=20), e)
        p.rotation_euler = (0, sx * -0.12, 0)
        sh_[side], el_[side], fa_[side] = p, e, fa
    return dict(root=root, head=head, mouth=mouth, sh=sh_, el=el_, fa=fa_, eyes=eyes)


def hold_front(p, inward=0.32, shoulder=-62, elbow=-38):
    """pose: as duas mãos juntas na frente do peito (segurando pote/objeto em y≈-1,12, z≈1,95)."""
    for sd, sx in (('L', -1), ('R', 1)):
        p['sh'][sd].rotation_euler = (math.radians(shoulder), 0, -sx * inward); p['el'][sd].rotation_euler = (math.radians(elbow), 0, 0)


def shake(C, o, f0, f1, amp=0.025, every=2):
    """tremedeira (esforço/frustração). Registre o som com EVF('loop', f0, ...)."""
    b = Vector(o.location); k = 0
    for f in range(f0, f1, every):
        C.key(o, 'location', f, (b.x + (amp if k % 2 else -amp), b.y, b.z + (amp * 0.4 if k % 3 == 0 else 0))); k += 1
    C.key(o, 'location', f1, tuple(b))
