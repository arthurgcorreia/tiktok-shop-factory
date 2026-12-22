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


# ====================================================================
# character_v2 (22/12/2026) — personagem adulto articulado e coeso
# ====================================================================
def character_v2_mats(C, skin=(0.96, 0.75, 0.63), shirt=(0.18, 0.42, 0.78), pants=(0.18, 0.22, 0.30),
                      shoe=(0.95, 0.34, 0.24), hair=(0.17, 0.11, 0.08), accent=(0.95, 0.76, 0.24), grey=False):
    """Materiais táteis de character_v2 com pele SSS suave, sola branca, dentes e metal."""
    ct = getattr(C, 'clay_textured', C.clay)
    mt = getattr(C, 'metal_mat', lambda n, c, **kw: C.clay(n, c, rough=0.25))
    if grey:
        g = C.clay('v2_g_skin', (0.70, 0.70, 0.72), rough=0.84)
        d = C.clay('v2_g_dark', (0.35, 0.35, 0.38), rough=0.84)
        return dict(
            skin=g, shirt=C.clay('v2_g_shirt', (0.62, 0.62, 0.66), rough=0.82),
            shirt_dark=C.clay('v2_g_sdark', (0.48, 0.48, 0.52), rough=0.82),
            pants=d, shoe=d, sole=C.clay('v2_g_sole', (0.85, 0.85, 0.88), rough=0.7),
            hair=d, eye=C.clay('v2_eye', (0.98, 0.98, 0.99), rough=0.18, coat=0.4),
            pupil=C.clay('v2_pupil', (0.04, 0.04, 0.06), rough=0.12, coat=0.8),
            iris=C.clay('v2_g_iris', (0.42, 0.42, 0.44), rough=0.22),
            mouth=C.clay('v2_g_mouth', (0.40, 0.40, 0.42), rough=0.6),
            teeth=C.clay('v2_g_teeth', (0.88, 0.88, 0.90), rough=0.35),
            blush=g, accent=C.clay('v2_g_acc', (0.68, 0.68, 0.70), rough=0.45),
            metal=mt('v2_g_metal', (0.65, 0.66, 0.69), rough=0.32, metallic=0.6),
            belt=d,
        )
    s_dark = tuple(max(0.0, c * 0.78) for c in shirt)
    blush = (min(1.0, skin[0] * 1.02), max(0.0, skin[1] * 0.70), max(0.0, skin[2] * 0.72))
    return dict(
        skin=ct('v2_skin', skin, rough=0.68, bump_scale=30.0, bump_strength=0.03, sss=0.14),
        shirt=ct('v2_shirt', shirt, rough=0.80, bump_scale=36.0, bump_strength=0.05),
        shirt_dark=ct('v2_shirt_d', s_dark, rough=0.80, bump_scale=36.0, bump_strength=0.05),
        pants=ct('v2_pants', pants, rough=0.82, bump_scale=32.0, bump_strength=0.045),
        shoe=ct('v2_shoe', shoe, rough=0.58, bump_scale=28.0, bump_strength=0.03),
        sole=C.clay('v2_sole', (0.96, 0.96, 0.95), rough=0.60),
        hair=ct('v2_hair', hair, rough=0.86, bump_scale=24.0, bump_strength=0.07),
        eye=C.clay('v2_eye', (0.99, 0.99, 1.0), rough=0.14, coat=0.5),
        iris=C.clay('v2_iris', (0.24, 0.16, 0.11), rough=0.16, coat=0.6),
        pupil=C.clay('v2_pupil', (0.03, 0.03, 0.05), rough=0.10, coat=0.9),
        mouth=C.clay('v2_mouth', (0.56, 0.13, 0.16), rough=0.55),
        teeth=C.clay('v2_teeth', (0.97, 0.97, 0.95), rough=0.22, coat=0.35),
        blush=C.clay('v2_blush', blush, rough=0.78),
        accent=mt('v2_accent', accent, rough=0.28, metallic=0.65),
        metal=mt('v2_metal', (0.86, 0.88, 0.92), rough=0.18, metallic=0.90),
        belt=ct('v2_belt', (0.14, 0.10, 0.08), rough=0.52, bump_scale=28.0, bump_strength=0.03),
    )


def _add_hair(C, head, mat, hair_style='short_wavy', seed=7):
    rnd = random.Random(seed)
    if hair_style in ('short_wavy', 'curly_fade'):
        n = 18 if hair_style == 'short_wavy' else 24
        for i in range(n):
            a = rnd.uniform(-0.25 * math.pi, 1.25 * math.pi)
            el = rnd.uniform(0.28, 1.38)
            r = rnd.uniform(0.14, 0.21)
            px = 0.39 * math.cos(el) * math.cos(a)
            py = 0.39 * math.cos(el) * math.sin(a) + 0.06
            pz = 0.39 * math.sin(el) + 0.08
            if py < -0.22 and pz < 0.22:
                continue
            _par(C.sphere((px, py, pz), r, mat, seg=14), head)
        # Franja estilizada no topo
        for ox, oz, rr in ((-0.14, 0.38, 0.15), (0.02, 0.43, 0.17), (0.17, 0.36, 0.14)):
            _par(C.sphere((ox, -0.18, oz), rr, mat, seg=14), head)
    elif hair_style == 'side_part':
        cap = _par(C.sphere((0.0, 0.04, 0.12), 0.41, mat, seg=20), head)
        cap.scale = (1.03, 0.98, 0.92)
        wave = _par(C.cube((0.05, -0.22, 0.36), (0.28, 0.14, 0.11), mat, bevel=0.09, sub=1), head)
        wave.rotation_euler = (0.0, math.radians(-10), math.radians(8))
    elif hair_style == 'bob':
        cap = _par(C.sphere((0.0, 0.06, 0.10), 0.45, mat, seg=22), head)
        cap.scale = (1.06, 1.04, 1.02)
        for sx in (-1, 1):
            side = _par(C.cube((sx * 0.36, 0.02, -0.06), (0.14, 0.26, 0.34), mat, bevel=0.10, sub=1), head)
            side.rotation_euler = (0.0, sx * math.radians(-6), 0.0)
        _par(C.cube((0.0, -0.24, 0.34), (0.30, 0.13, 0.10), mat, bevel=0.08, sub=1), head)
    elif hair_style == 'long_waves':
        cap = _par(C.sphere((0.0, 0.06, 0.10), 0.45, mat, seg=22), head)
        cap.scale = (1.06, 1.02, 0.96)
        back = _par(C.cube((0.0, 0.26, -0.34), (0.44, 0.18, 0.56), mat, bevel=0.14, sub=1), head)
        back.rotation_euler = (math.radians(8), 0.0, 0.0)
        for sx in (-1, 1):
            lock = _par(C.cylinder((sx * 0.37, 0.04, -0.26), r=0.15, r2=0.12, depth=0.68, mat=mat, bevel=0.05, sub=1, verts=16), head)
            lock.rotation_euler = (0.0, sx * math.radians(-5), 0.0)
            _par(C.sphere((sx * 0.36, 0.04, -0.58), 0.13, mat, seg=14), head)
        _par(C.sphere((-0.14, -0.24, 0.35), 0.15, mat, seg=14), head)
        _par(C.sphere((0.12, -0.25, 0.34), 0.16, mat, seg=14), head)
    elif hair_style == 'ponytail':
        cap = _par(C.sphere((0.0, 0.04, 0.10), 0.43, mat, seg=20), head)
        cap.scale = (1.03, 1.0, 0.96)
        tail = _par(C.cylinder((0.0, 0.48, -0.05), r=0.14, r2=0.07, depth=0.58, mat=mat, bevel=0.04, sub=1, verts=16), head)
        tail.rotation_euler = (math.radians(28), 0.0, 0.0)
        _par(C.sphere((0.0, 0.38, 0.20), 0.12, mat, seg=14), head)
    elif hair_style == 'bun':
        cap = _par(C.sphere((0.0, 0.04, 0.10), 0.43, mat, seg=20), head)
        cap.scale = (1.03, 1.0, 0.96)
        _par(C.sphere((0.0, 0.24, 0.50), 0.20, mat, seg=18), head)


def character_v2(C, loc=(0, 0, 0), rotz=0.0, s=1.0, style='male_adult', hair='short_wavy',
                 shirt_color=None, pants_color=None, skin_color=None, hair_color=None,
                 shoe_color=None, accent_color=(0.95, 0.76, 0.24),
                 beard=False, glasses=False, watch=False, earrings=False, cap=False,
                 arm=0.35, grey=False, seed=7):
    """Personagem adulto articulado com juntas contínuas, mãos esculpidas, pálpebras, sobrancelhas e dentes.
    Pés em z=0, frente voltada para -Y, altura ~3.25*s.
    Retorna dict com root, torso, head, mouth, teeth, eyes, eyelids, brows, sh, el, wr, hands, hips, legs, mats."""
    is_fem = style == 'female_adult'
    if shirt_color is None:
        shirt_color = (0.86, 0.24, 0.36) if is_fem else (0.16, 0.38, 0.74)
    if pants_color is None:
        pants_color = (0.18, 0.20, 0.28) if is_fem else (0.18, 0.22, 0.32)
    if skin_color is None:
        skin_color = (0.96, 0.75, 0.63)
    if hair_color is None:
        hair_color = (0.17, 0.11, 0.08)
    if shoe_color is None:
        shoe_color = (0.92, 0.92, 0.95) if is_fem else (0.94, 0.34, 0.24)

    M = character_v2_mats(C, skin=skin_color, shirt=shirt_color, pants=pants_color,
                          shoe=shoe_color, hair=hair_color, accent=accent_color, grey=grey)
    root = _emp(loc, (0, 0, rotz)); root.scale = (s, s, s)

    # Quadris e pernas completas (nunca peão flutuando!)
    hips = _emp((0, 0, 1.15), parent=root)
    legs = {}
    leg_r = 0.125 if is_fem else 0.135
    for side, sx in (('L', -1), ('R', 1)):
        lg = _emp((sx * 0.175, 0, -0.02), parent=hips)
        _par(C.sphere((0, 0, 0), leg_r, M['pants'], seg=16), lg)
        _par(C.cylinder((0, 0, -0.52), r=leg_r * 0.94, r2=leg_r * 0.80, depth=0.92,
                        mat=M['skin'] if is_fem else M['pants'], bevel=0.03, sub=1, verts=20), lg)
        # Tênis detalhado: corpo + sola branca + biqueira
        _par(C.cube((0, -0.08, -1.03), (0.125, 0.22, 0.08), M['shoe'], bevel=0.045, sub=1), lg)
        _par(C.cube((0, -0.08, -1.10), (0.132, 0.23, 0.028), M['sole'], bevel=0.015, sub=0), lg)
        _par(C.sphere((0, -0.22, -1.04), 0.105, M['sole'], seg=14), lg)
        legs[side] = lg

    if is_fem:
        # Saia/vestido midi estruturado (sem fresta com o tronco)
        _par(C.cylinder((0, 0, 1.08), r=0.42, r2=0.33, depth=0.58, mat=M['shirt'], bevel=0.06, sub=1, verts=28), root)
        _par(C.cylinder((0, 0, 1.34), r=0.325, depth=0.075, mat=M['accent'], bevel=0.02, sub=0, verts=28), root)
    else:
        _par(C.cylinder((0, 0, 1.18), r=0.37, depth=0.38, mat=M['pants'], bevel=0.09, sub=1, verts=28), root)
        # Cinto com fivela metálica
        _par(C.cylinder((0, 0, 1.35), r=0.375, depth=0.065, mat=M['belt'], bevel=0.015, sub=0, verts=28), root)
        _par(C.cube((0, -0.37, 1.35), (0.065, 0.025, 0.042), M['metal'], bevel=0.008, sub=0), root)

    # Tronco articulado com gola/botões
    torso = _emp((0, 0, 1.36), parent=root)
    if is_fem:
        _par(C.cylinder((0, 0, 0.44), r=0.31, r2=0.35, depth=0.86, mat=M['shirt'], bevel=0.11, sub=1, verts=28), torso)
        # Colar elegante no decote
        col = _par(C.cube((0, -0.28, 0.80), (0.14, 0.04, 0.04), M['accent'], bevel=0.02, sub=0), torso)
        col.rotation_euler = (math.radians(20), 0, 0)
        _par(C.sphere((0, -0.31, 0.77), 0.036, M['accent'], seg=12), torso)
    else:
        _par(C.cylinder((0, 0, 0.47), r=0.35, r2=0.40, depth=0.92, mat=M['shirt'], bevel=0.12, sub=1, verts=28), torso)
        # Gola polo / camisa + 2 botões
        collar = _par(C.cylinder((0, 0, 0.91), r=0.17, depth=0.10, mat=M['shirt_dark'], bevel=0.025, sub=0, verts=24), torso)
        collar.scale = (1.1, 1.0, 1.0)
        for bz in (0.76, 0.64):
            _par(C.sphere((0, -0.385, bz), 0.026, M['sole'], seg=10), torso)

    # Pescoço contínuo
    _par(C.cylinder((0, 0, 1.00), r=0.105, depth=0.22, mat=M['skin'], bevel=0.025, sub=1, verts=20), torso)

    # Cabeça expressiva
    head = _emp((0, 0, 1.44), parent=torso)
    _par(C.sphere((0, 0, 0), 0.43, M['skin'], seg=32), head)
    # Orelhas laterais
    for sx in (-1, 1):
        ear = _par(C.sphere((sx * 0.415, 0.02, 0.0), 0.088, M['skin'], seg=16), head)
        ear.scale = (0.55, 0.85, 1.0)
        if earrings:
            _par(C.sphere((sx * 0.43, 0.01, -0.095), 0.036, M['accent'], seg=12), head)
    # Nariz arredondado e blush sutil
    nose = _par(C.sphere((0, -0.43, -0.025), 0.072, M['skin'], seg=16), head)
    nose.scale = (0.95, 1.12, 0.88)
    for sx in (-1, 1):
        bl = _par(C.sphere((sx * 0.23, -0.35, -0.06), 0.075, M['blush'], seg=12), head)
        bl.scale = (1.1, 0.25, 0.72)

    # Barba adulta opcional
    if beard:
        bmain = _par(C.sphere((0, -0.06, -0.17), 0.35, M['hair'], seg=20), head)
        bmain.scale = (1.02, 0.94, 0.78)
        _par(C.cube((0, -0.39, -0.12), (0.14, 0.045, 0.03), M['hair'], bevel=0.02, sub=0), head)

    # Cabelo + boné opcional
    if cap:
        _par(C.sphere((0, 0.02, 0.14), 0.44, M['shoe'], seg=22), head)
        visor = _par(C.cube((0, -0.36, 0.18), (0.28, 0.22, 0.035), M['shoe'], bevel=0.025, sub=1), head)
        visor.rotation_euler = (math.radians(-6), 0, 0)
        _par(C.sphere((0, 0.0, 0.56), 0.055, M['sole'], seg=10), head)
    else:
        _add_hair(C, head, M['hair'], hair_style=hair, seed=seed)

    # Olhos com íris, brilho e pálpebras animáveis
    eyes, eyelids, brows = [], {}, {}
    for side, sx in (('L', -1), ('R', 1)):
        _par(C.sphere((sx * 0.145, -0.35, 0.06), 0.098, M['eye'], seg=20), head)
        _par(C.sphere((sx * 0.145, -0.422, 0.06), 0.056, M['iris'], seg=14), head)
        pup = _par(C.sphere((sx * 0.145, -0.446, 0.06), 0.032, M['pupil'], seg=12), head)
        # Pontinho de brilho especular no olho
        _par(C.sphere((sx * 0.162, -0.468, 0.082), 0.015, M['eye'], seg=8), head)
        eyes.append(pup)
        # Pálpebra superior (escala Z pequena quando aberto; 1.0 quando piscando)
        lid = _par(C.cube((sx * 0.145, -0.385, 0.145), (0.095, 0.056, 0.088), M['skin'], bevel=0.035, sub=1), head)
        lid.scale = (1.0, 1.0, 0.12)
        eyelids[side] = lid
        # Sobrancelha articulada
        br = _par(C.cube((sx * 0.15, -0.39, 0.215), (0.085, 0.025, 0.022), M['hair'], bevel=0.012, sub=0), head)
        brows[side] = br

    if glasses:
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.115, minor_radius=0.015, location=(sx * 0.145, -0.455, 0.06),
                                             rotation=(math.radians(90), 0, 0))
            fr = bpy.context.object; C.assign(fr, M['metal']); C.smooth(fr, sub=1); _par(fr, head)
        _par(C.cube((0, -0.455, 0.075), (0.045, 0.012, 0.012), M['metal'], bevel=0.005, sub=0), head)

    # Boca + dentes visíveis
    mouth = _par(C.cube((0, -0.425, -0.175), (0.11, 0.032, 0.028), M['mouth'], bevel=0.022, sub=1), head)
    teeth = _par(C.cube((0, -0.440, -0.162), (0.082, 0.018, 0.018), M['teeth'], bevel=0.01, sub=0), head)
    teeth.scale = (0.001, 0.001, 0.001)

    # Braços contínuos com esferas de junta (ombro, cotovelo, punho) + mãos esculpidas com polegar e dedos
    sh_, el_, wr_, hands = {}, {}, {}, {}
    ra = 0.082 + 0.032 * arm
    rf = 0.068 + 0.042 * arm
    sx_off = 0.43 if is_fem else 0.48
    for side, sx in (('L', -1), ('R', 1)):
        p = _emp((sx * sx_off, 0, 0.80), parent=torso)
        # Manga curta / junta de ombro contínua
        _par(C.sphere((0, 0, 0), ra * 1.18, M['shirt'], seg=16), p)
        _par(C.cylinder((0, 0, -0.14), r=ra * 1.14, r2=ra * 1.04, depth=0.28, mat=M['shirt'], bevel=0.025, sub=1, verts=18), p)
        _par(C.cylinder((0, 0, -0.34), r=ra, depth=0.46, mat=M['skin'], bevel=0.025, sub=1, verts=18), p)
        e = _emp((0, 0, -0.58), parent=p)
        _par(C.sphere((0, 0, 0), rf * 1.02, M['skin'], seg=14), e)
        _par(C.cylinder((0, 0, -0.26), r=rf * 0.94, r2=rf * 0.80, depth=0.52, mat=M['skin'], bevel=0.025, sub=1, verts=18), e)
        if watch and side == 'L':
            _par(C.cylinder((0, 0, -0.45), r=rf * 0.95, depth=0.065, mat=M['metal'], bevel=0.012, sub=0, verts=18), e)
            _par(C.cube((0, -rf * 0.96, -0.45), (0.042, 0.018, 0.042), M['belt'], bevel=0.008, sub=0), e)
        w = _emp((0, 0, -0.54), parent=e)
        _par(C.sphere((0, 0, 0), rf * 0.78, M['skin'], seg=12), w)
        # Mão esculpida: palma + 4 dedos + polegar
        hnd = _emp((0, 0, -0.09), parent=w)
        _par(C.cube((0, 0, 0), (0.088, 0.052, 0.095), M['skin'], bevel=0.036, sub=1), hnd)
        for fi in range(4):
            fx = -0.058 + fi * 0.038
            _par(C.cylinder((fx, -0.01, -0.105), r=0.019, depth=0.095, mat=M['skin'], bevel=0.012, sub=0, verts=10), hnd)
        thumb = _par(C.cylinder((-sx * 0.092, -0.025, -0.02), r=0.023, depth=0.09, mat=M['skin'], bevel=0.012, sub=0, verts=10), hnd)
        thumb.rotation_euler = (math.radians(-18), sx * math.radians(38), 0)
        p.rotation_euler = (0, sx * -0.14, 0)
        sh_[side], el_[side], wr_[side], hands[side] = p, e, w, hnd

    return dict(root=root, torso=torso, head=head, mouth=mouth, teeth=teeth, eyes=eyes,
                eyelids=eyelids, brows=brows, sh=sh_, el=el_, wr=wr_, hands=hands,
                hips=hips, legs=legs, mats=M)


def _apply_val(C, obj, path, val, frame=None):
    if frame is None:
        setattr(obj, path, val)
    else:
        C.key(obj, path, frame, val, ease=True)


def set_expression(C, ch, expr='neutral', frame=None):
    """Presets de expressão facial animáveis para character_v2."""
    presets = {
        'neutral':     ((1.0, 1.0, 0.85), (0.001, 0.001, 0.001), 0.12, (0.0, 0.0)),
        'happy':       ((1.35, 1.0, 1.35), (1.0, 1.0, 1.0), 0.10, (-0.12, 0.12)),
        'big_smile':   ((1.65, 1.0, 2.00), (1.25, 1.0, 1.35), 0.08, (-0.18, 0.18)),
        'shocked':     ((1.15, 1.0, 2.75), (0.95, 1.0, 0.70), 0.02, (-0.24, 0.24)),
        'embarrassed': ((1.40, 1.0, 0.65), (0.001, 0.001, 0.001), 0.22, (0.28, -0.28)),
        'disgusted':   ((1.25, 1.0, 0.80), (0.75, 1.0, 0.55), 0.36, (0.35, -0.35)),
        'effort':      ((1.75, 1.0, 0.90), (1.25, 1.0, 0.70), 0.32, (0.32, -0.32)),
        'smug':        ((1.30, 1.0, 1.05), (0.85, 1.0, 0.75), 0.24, (-0.28, 0.08)),
        'relieved':    ((1.45, 1.0, 1.45), (1.05, 1.0, 1.0), 0.38, (-0.08, 0.08)),
        'confused':    ((0.92, 1.0, 0.78), (0.001, 0.001, 0.001), 0.14, (0.30, -0.22)),
    }
    ms, ts, lid_z, (bl_r, br_r) = presets.get(expr, presets['neutral'])
    _apply_val(C, ch['mouth'], 'scale', ms, frame)
    _apply_val(C, ch['teeth'], 'scale', ts, frame)
    for sd in ('L', 'R'):
        _apply_val(C, ch['eyelids'][sd], 'scale', (1.0, 1.0, lid_z), frame)
    _apply_val(C, ch['brows']['L'], 'rotation_euler', (0.0, bl_r, 0.0), frame)
    _apply_val(C, ch['brows']['R'], 'rotation_euler', (0.0, br_r, 0.0), frame)


def set_pose(C, ch, pose='idle', frame=None):
    """Presets de pose corporal para character_v2."""
    poses = {
        'idle': dict(torso=(0, 0, 0), head=(0, 0, 0),
                     shL=(0, 0.14, 0), elL=(-12, 0, 0), shR=(0, -0.14, 0), elR=(-12, 0, 0)),
        'hold_front': dict(torso=(4, 0, 0), head=(0, 0, 0),
                           shL=(-60, 0, 18), elL=(-42, 0, 0), shR=(-60, 0, -18), elR=(-42, 0, 0)),
        'hold_right': dict(torso=(0, 0, -8), head=(0, 0, -6),
                           shL=(0, 0.16, 0), elL=(-14, 0, 0), shR=(-68, 0, -12), elR=(-48, 0, 0)),
        'hold_device_to_mouth': dict(torso=(4, 0, -4), head=(-6, 0, -6),
                                     shL=(0, 0.16, 0), elL=(-16, 0, 0), shR=(-78, 0, -24), elR=(-72, 0, 0)),
        'facepalm': dict(torso=(8, 0, 0), head=(14, 0, 0),
                         shL=(0, 0.16, 0), elL=(-18, 0, 0), shR=(-96, 0, -22), elR=(-92, 0, 0)),
        'shrug': dict(torso=(0, 0, 0), head=(0, 8, 0),
                      shL=(-18, 0.42, 16), elL=(-68, 0, 0), shR=(-18, -0.42, -16), elR=(-68, 0, 0)),
        'recoil': dict(torso=(-10, 0, 6), head=(-10, 0, 8),
                       shL=(-42, 0.25, 10), elL=(-58, 0, 0), shR=(-42, -0.25, -10), elR=(-58, 0, 0)),
        'lean_in': dict(torso=(12, 0, -4), head=(-4, 0, -4),
                        shL=(-22, 0.18, 6), elL=(-28, 0, 0), shR=(-22, -0.18, -6), elR=(-28, 0, 0)),
        'point_down': dict(torso=(4, 0, -6), head=(6, 0, -6),
                           shL=(-36, 0.28, 12), elL=(-18, 0, 0), shR=(-12, -0.22, 0), elR=(-24, 0, 0)),
        'celebrate': dict(torso=(-4, 0, 0), head=(-4, 0, 0),
                          shL=(-142, 0.35, 14), elL=(-24, 0, 0), shR=(-142, -0.35, -14), elR=(-24, 0, 0)),
        'thumbs_up': dict(torso=(0, 0, -4), head=(0, 0, 0),
                          shL=(0, 0.16, 0), elL=(-16, 0, 0), shR=(-62, -0.18, -10), elR=(-68, 0, 0)),
        'arms_crossed': dict(torso=(0, 0, 0), head=(0, 0, 0),
                             shL=(-52, 0.12, 34), elL=(-84, 0, 0), shR=(-52, -0.12, -34), elR=(-84, 0, 0)),
    }
    p = poses.get(pose, poses['idle'])
    rad = lambda t: tuple(math.radians(v) for v in t)
    _apply_val(C, ch['torso'], 'rotation_euler', rad(p['torso']), frame)
    _apply_val(C, ch['head'], 'rotation_euler', rad(p['head']), frame)
    _apply_val(C, ch['sh']['L'], 'rotation_euler', (math.radians(p['shL'][0]), p['shL'][1], math.radians(p['shL'][2])), frame)
    _apply_val(C, ch['el']['L'], 'rotation_euler', rad(p['elL']), frame)
    _apply_val(C, ch['sh']['R'], 'rotation_euler', (math.radians(p['shR'][0]), p['shR'][1], math.radians(p['shR'][2])), frame)
    _apply_val(C, ch['el']['R'], 'rotation_euler', rad(p['elR']), frame)


def animate_blink(C, ch, frames, dur=4):
    """Piscada natural das pálpebras em uma lista de frames."""
    for f in frames:
        for sd in ('L', 'R'):
            lid = ch['eyelids'][sd]
            C.key(lid, 'scale', max(1, f - 1), (1.0, 1.0, 0.12), ease=True)
            C.key(lid, 'scale', f + max(1, dur // 2), (1.0, 1.0, 0.98), ease=True)
            C.key(lid, 'scale', f + dur, (1.0, 1.0, 0.12), ease=True)


def animate_breathe(C, ch, f0, f1, amp=0.025, period=36):
    """Respiração sutil no tronco para o personagem nunca parecer estátua."""
    step = max(6, period // 2)
    k = 0
    for f in range(f0, f1 + 1, step):
        sz = 1.0 + amp if (k % 2 == 1) else 1.0
        C.key(ch['torso'], 'scale', f, (1.0, 1.0, sz), ease=True)
        k += 1


def animate_talk(C, ch, f0, f1, every=4):
    """Animação rítmica de boca/dentes falando."""
    k = 0
    for f in range(f0, f1, every):
        open_ = (k % 2 == 1)
        C.key(ch['mouth'], 'scale', f, (1.28 if open_ else 0.95, 1.0, 1.75 if open_ else 0.55), ease=True)
        C.key(ch['teeth'], 'scale', f, (1.0 if open_ else 0.001, 1.0 if open_ else 0.001, 0.95 if open_ else 0.001), ease=True)
        k += 1
    C.key(ch['mouth'], 'scale', f1, (1.0, 1.0, 0.85), ease=True)
    C.key(ch['teeth'], 'scale', f1, (0.001, 0.001, 0.001), ease=True)

