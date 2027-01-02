"""clay_bonequinho_v1 — bonequinhos simples de massinha (elenco padrão 3D desde 30/12/2026, 15:21 BRT).

Porta diretamente as funções originais dos vídeos que deram certo:
- corda-pular-3d-v1: person(), jump_cycle() e living_room();
- ref-7705289827498904852-3d-v1 (Kokeshi): girl() e sua base articulada original;
- kit-dermachem-acido-salicilico-3d-v1: build_girl(), disponível como variante adicional.
Geometria, proporções e materiais originais. Os pivôs só acrescentam movimento aos braços.
Sem esqueleto, sem mocap, sem lip-sync. Mantém a massinha limpa, colorida e macia.

Uso:
    import sys; sys.path.append("library/3d/characters")
    import clay_bonequinho_v1 as BQ
    BQ.setup_bonequinho_scene(frames=90)
    p = BQ.build_bonequinho(variant="moca_cabelo_longo")
    BQ.animate_idle(p, 1, 90)
    BQ.animate_wave(p, "R", 30, 70)
"""
import math
import os
import random
import sys
import types

import bpy
from mathutils import Matrix, Vector

_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib", "blender")
if os.path.isdir(_LIB) and _LIB not in sys.path:
    sys.path.insert(0, _LIB)
import clay3d as C  # noqa: E402

# Início do código original: corda-pular-3d-v1: corda_pular_3d.py
def _load_corda():
    ROOM_SKY = ((0.62, 0.80, 0.98), (0.92, 0.96, 1.0))

    def emp(loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
        bpy.ops.object.empty_add(location=loc, rotation=rot); e = bpy.context.object
        if parent: e.parent = parent
        return e

    def par(o, p): o.parent = p; return o

    def seg(p0, p1, r, mat, parent=None, r2=None, verts=20):
        a, b = Vector(p0), Vector(p1); d = b - a
        o = C.cylinder(loc=tuple((a + b) / 2), r=r, r2=r2, depth=d.length, mat=mat, bevel=0.02, sub=1, verts=verts)
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
        if parent: o.parent = parent
        return o

    ARMS_ROPE = {'L': ((-0.66, 0.06, 1.80), (-0.80, -0.22, 1.72)), 'R': ((0.66, 0.06, 1.80), (0.80, -0.22, 1.72))}

    ARMS_DOWN = {'L': ((-0.55, 0.0, 1.55), (-0.60, -0.05, 0.98)), 'R': ((0.55, 0.0, 1.55), (0.60, -0.05, 0.98))}

    ARMS_KNEES = {'L': ((-0.58, -0.2, 1.75), (-0.30, -0.42, 1.05)), 'R': ((0.58, -0.2, 1.75), (0.30, -0.42, 1.05))}

    ARMS_UP = {'L': ((-0.80, 0.0, 2.65), (-0.95, -0.05, 3.25)), 'R': ((0.80, 0.0, 2.65), (0.95, -0.05, 3.25))}

    ARMS_CHEST = {'L': ((-0.70, 0.0, 1.85), (-0.30, -0.45, 2.05)), 'R': ((0.70, 0.0, 1.85), (0.30, -0.45, 2.05))}

    def person(M, loc, arms=None, grey=False, rotz=0.0, s=1.0, flip=False, band=True):
        sk = M['g_skin'] if grey else M['skin']; tk = M['g_tee'] if grey else M['tee']
        sh = M['g_dark'] if grey else M['shorts']; hr = M['g_dark'] if grey else M['hair']
        root = emp(loc, (0, 0, rotz)); root.scale = (s, s, s)
        body = emp((0, 0, 0), parent=root)
        feet = []
        for sx in (-1, 1):
            par(C.cylinder(loc=(sx * 0.18, 0, 0.58), r=0.11, depth=0.98, mat=sk, bevel=0.03, sub=1, verts=24), body)
            if flip:
                ft = par(C.cube(loc=(sx * 0.18, -0.08, 0.025), scale=(0.13, 0.24, 0.025), mat=M['flip'], bevel=0.02, sub=1), body)
            else:
                ft = par(C.cube(loc=(sx * 0.18, -0.07, 0.09), scale=(0.13, 0.22, 0.08), mat=M['g_dark'] if grey else M['shoe'], bevel=0.06, sub=1), body)
                par(C.cube(loc=(sx * 0.18, -0.07, 0.02), scale=(0.135, 0.225, 0.02), mat=M['g_dark'] if grey else M['sole'], bevel=0.01, sub=0), body)
            feet.append(ft)
        par(C.cylinder(loc=(0, 0, 1.2), r=0.37, depth=0.42, mat=sh, bevel=0.1, sub=1, verts=32), body)
        par(C.cylinder(loc=(0, 0, 1.8), r=0.36, r2=0.39, depth=0.95, mat=tk, bevel=0.12, sub=1, verts=32), body)
        par(C.cylinder(loc=(0, 0, 2.35), r=0.09, depth=0.2, mat=sk, bevel=0.02, sub=1, verts=16), body)
        head = emp((0, 0, 2.8), parent=body)
        par(C.sphere((0, 0, 0), 0.43, sk, seg=32), head)
        par(C.sphere((0, 0.04, 0.10), 0.43, hr, seg=32), head).scale = (1.02, 1.0, 0.82)
        if band:
            bpy.ops.mesh.primitive_torus_add(major_radius=0.43, minor_radius=0.055, location=(0, 0, 0.20)); t = bpy.context.object
            C.smooth(t, sub=1); C.assign(t, M['g_dark'] if grey else M['band']); t.parent = head
            par(C.cube(loc=(0.05, 0.47, 0.14), scale=(0.05, 0.05, 0.12), mat=M['g_dark'] if grey else M['band'], bevel=0.03, sub=1), head).rotation_euler = (0.4, 0, 0.2)
        eyes = []
        for sx in (-1, 1):
            par(C.sphere((sx * 0.15, -0.36, 0.02), 0.095, M['eye'], seg=20), head)
            eyes.append(par(C.sphere((sx * 0.15, -0.44, 0.02), 0.05, M['pupil'], seg=16), head))
            par(C.cube(loc=(sx * 0.15, -0.39, 0.15), scale=(0.07, 0.02, 0.018), mat=hr, bevel=0.01, sub=0), head)
        mouth = par(C.cube(loc=(0, -0.41, -0.18), scale=(0.09, 0.03, 0.025), mat=M['mouth'], bevel=0.02, sub=1), head)
        hands = {}
        A = arms or ARMS_DOWN
        for side, sx in (('L', -1), ('R', 1)):
            S = (sx * 0.44, 0, 2.18); E, Hd = A[side]
            seg(S, E, 0.085, sk, body); seg(E, Hd, 0.075, sk, body)
            par(C.sphere(E, 0.085, sk, seg=16), body)
            hands[side] = par(C.sphere(Hd, 0.11, sk, seg=20), body)
        return dict(root=root, body=body, head=head, mouth=mouth, eyes=eyes, hands=hands, feet=feet)

    def jump_cycle(P, rot, f0, f1, period=15, h=0.30, phase=0.0, rope=True, stop_at=None):
        """pula corda: a corda passa embaixo dos pés no ápice do pulo."""
        b = P['body']; f = f0
        while f <= f1:
            u = (f - f0) / period + phase
            if stop_at is not None and f >= stop_at: break
            C.key(b, 'location', f, (0, 0, h * math.cos(math.pi * u) ** 2))
            f += 1
        if rope:
            n = (min(f1, stop_at or f1) - f0) / period
            C.key(rot, 'rotation_euler', f0, (2 * math.pi * phase, 0, 0)); C.key(rot, 'rotation_euler', min(f1, stop_at or f1), (2 * math.pi * (phase + n), 0, 0))

    def living_room(M, x=0.0):
        C.cube(loc=(x, 3.2, 3.0), scale=(9, 0.2, 4), mat=M['wall'], bevel=0.02, sub=0)
        C.cube(loc=(x - 2.4, 3.0, 3.3), scale=(0.9, 0.06, 0.7), mat=M['frame_'], bevel=0.03, sub=0)
        C.cube(loc=(x - 2.4, 2.95, 3.3), scale=(0.8, 0.02, 0.6), mat=M['sky_w'], bevel=0.0, sub=0)
        C.cube(loc=(x + 2.6, 2.3, 0.45), scale=(1.3, 0.6, 0.45), mat=M['sofa'], bevel=0.15, sub=1)
        C.cube(loc=(x + 2.6, 2.8, 1.2), scale=(1.3, 0.2, 0.6), mat=M['sofa'], bevel=0.15, sub=1)
        C.cylinder(loc=(x - 2.9, 2.2, 0.35), r=0.32, r2=0.25, depth=0.7, mat=M['pot'], bevel=0.04, sub=1, verts=24)
        for i in range(5):
            a = i * 1.25; C.sphere((x - 2.9 + 0.25 * math.cos(a), 2.2 + 0.2 * math.sin(a), 1.0 + 0.15 * (i % 2)), 0.3, M['leaf'], seg=20)
        C.cylinder(loc=(x, 0.2, 0.012), r=1.8, depth=0.02, mat=M['rug'], bevel=0.0, sub=0, verts=48)
    return types.SimpleNamespace(ROOM_SKY=ROOM_SKY, emp=emp, par=par, seg=seg, ARMS_ROPE=ARMS_ROPE, ARMS_DOWN=ARMS_DOWN, ARMS_KNEES=ARMS_KNEES, ARMS_UP=ARMS_UP, ARMS_CHEST=ARMS_CHEST, person=person, jump_cycle=jump_cycle, living_room=living_room)

_CORDA = _load_corda()
# Fim do código original: corda-pular-3d-v1: corda_pular_3d.py

# Início do código original: Base articulada original usada no vídeo Kokeshi (somente o boneco simples)
def _load_base():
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
    return types.SimpleNamespace(character_mats=character_mats, _emp=_emp, _par=_par, person=person, hold_front=hold_front)

_BASE = _load_base()
# Fim do código original: Base articulada original usada no vídeo Kokeshi (somente o boneco simples)

# Início do código original: ref-7705289827498904852-3d-v1 (Kokeshi)
def _load_kokeshi():
    def par(o, p):
        o.parent = p; o.matrix_parent_inverse = Matrix.Identity(4); return o

    def lights(target=(0, 0, 1.5), key=600):
        C.studio_lights(target=target, scale=1.0, key=key)

    def girl(M, loc, mode='bad', rotz=0.0, s=1.0):
        p = P3.person(C, M, loc, arm=0.2, rotz=rotz, s=s, curly=False, seed=3)
        hd = p['head']; root = p['root']
        # cabelo longo escuro: touca + laterais + costas
        cap = par(C.sphere((0, 0.05, 0.08), 0.45, M['hair'], seg=32), hd); cap.scale = (1.02, 1.0, 0.95)
        for sx in (-1, 1):
            sd = par(C.sphere((sx * 0.40, 0.08, -0.28), 0.17, M['hair'], seg=20), hd); sd.scale = (0.8, 1.0, 2.4)
        bk = par(C.sphere((0, 0.30, -0.35), 0.30, M['hair'], seg=24), hd); bk.scale = (1.25, 0.7, 2.2)
        fr = par(C.sphere((0.0, -0.30, 0.33), 0.22, M['hair'], seg=20), hd); fr.scale = (1.8, 0.6, 0.45)
        # vestido
        dr = par(C.cylinder(loc=(0, 0, 1.45), r=0.52, r2=0.36, depth=1.25, mat=M['dress'], bevel=0.08, sub=1, verts=32), root)
        # nariz
        par(C.sphere((0, -0.42, -0.05), 0.06, M['skin_d'], seg=16), hd)
        circ = []; bags = []
        for sx in (-1, 1):
            c = par(C.sphere((sx * 0.15, -0.375, -0.035), 0.085, M['dark'], seg=20), hd); c.scale = (1.25, 0.28, 0.62)
            circ.append(c)
            b = par(C.sphere((sx * 0.15, -0.37, -0.10), 0.07, M['skin_d'], seg=16), hd); b.scale = (1.2, 0.45, 0.55)
            bags.append(b)
            ch = par(C.sphere((sx * 0.27, -0.31, -0.12), 0.07, M['blush'], seg=16), hd); ch.scale = (1.1, 0.35, 0.7)
        p['circles'] = circ; p['bags'] = bags
        if mode == 'bad':
            p['mouth'].scale = (0.9, 1, 0.7); p['mouth'].rotation_euler = (0, math.radians(180), 0)
        if mode == 'red':
            for c in circ: c.scale = (1.35, 0.3, 0.8)
            for sx in (-1, 1):
                r = par(C.sphere((sx * 0.15, -0.37, -0.03), 0.11, M['irrit'], seg=16), hd); r.scale = (1.3, 0.25, 0.8)
        if mode == 'good':
            for c in circ: c.scale = (1.1, 0.18, 0.35)
            for b in bags: b.scale = (1.0, 0.25, 0.35)
            p['mouth'].hide_render = True
            for i in range(9):
                x = -0.10 + i * 0.025
                par(C.sphere((x, -0.405, -0.19 + 4.5 * x * x), 0.022, M['c_mouth'], seg=12), hd).scale = (1.2, 0.6, 1)
        return p
    return types.SimpleNamespace(par=par, lights=lights, girl=girl)

_KOKESHI = _load_kokeshi()
# Fim do código original: ref-7705289827498904852-3d-v1 (Kokeshi)

# Início do código original: kit-dermachem-acido-salicilico-3d-v1
def _load_dermachem():
    def mats():
        return dict(
            skin=C.clay('skin', (0.94, 0.74, 0.62), rough=0.72, sss=0.18),
            skin_nose=C.clay('skin_nose', (0.93, 0.71, 0.59), rough=0.68, sss=0.20),
            hair=C.clay('hair', (0.18, 0.10, 0.06), rough=0.82),
            shirt=C.clay('shirt', (0.50, 0.30, 0.76), rough=0.85),
            eye_w=C.clay('eye_w', (0.99, 0.99, 0.99), rough=0.18),
            eye_b=C.clay('eye_b', (0.04, 0.04, 0.05), rough=0.12, coat=0.85),
            lip=C.clay('lip', (0.86, 0.44, 0.48), rough=0.55),
            blackhead=C.clay('blackhead', (0.07, 0.06, 0.06), rough=0.45),
            foam=C.clay('foam', (0.97, 0.98, 1.0), rough=0.35, coat=0.4),
            ring_red=C.clay('ring_red', (0.96, 0.18, 0.18), rough=0.35, emission=1.4),
            x_red=C.clay('x_red', (0.95, 0.16, 0.16), rough=0.38, coat=0.35),
            dirt_brown=C.clay('dirt_brown', (0.36, 0.22, 0.12), rough=0.88),
            epidermis=C.clay('epidermis', (0.95, 0.74, 0.64), rough=0.76, sss=0.14),
            dermis=C.clay('dermis', (0.92, 0.56, 0.56), rough=0.80, sss=0.12),
            fat=C.clay('fat', (0.95, 0.80, 0.34), rough=0.78),
            vein_r=C.clay('vein_r', (0.88, 0.16, 0.18), rough=0.45),
            vein_b=C.clay('vein_b', (0.18, 0.40, 0.88), rough=0.45),
            oil=C.clay('oil', (0.96, 0.78, 0.18), rough=0.22, coat=0.75, emission=0.25),
            dead_skin=C.clay('dead_skin', (0.86, 0.74, 0.60), rough=0.90),
            inflam=C.clay('inflam', (1.0, 0.20, 0.12), rough=0.30, emission=2.4),
            acid=C.clay('acid', (0.22, 0.82, 0.98), rough=0.15, coat=0.90, emission=0.45),
            pimple=C.clay('pimple', (0.94, 0.16, 0.20), rough=0.35, emission=0.55),
            pimple_tip=C.clay('pimple_tip', (0.98, 0.92, 0.65), rough=0.40, emission=0.30),
            podium=C.clay('podium', (0.96, 0.97, 0.96), rough=0.45, coat=0.25),
            green_d=C.clay('green_d', (0.14, 0.64, 0.22), rough=0.42, coat=0.35),
            green_l=C.clay('green_l', (0.48, 0.86, 0.22), rough=0.42, coat=0.35),
            green_glow=C.clay('green_glow', (0.28, 0.92, 0.36), rough=0.25, emission=1.6),
            amber=C.clay('amber', (0.42, 0.16, 0.04), rough=0.18, coat=0.85),
            black_cap=C.clay('black_cap', (0.08, 0.08, 0.09), rough=0.35, coat=0.45),
            white=C.clay('white', (0.97, 0.97, 0.97), rough=0.55),
            gold=C.clay('gold', (1.0, 0.84, 0.20), rough=0.22, emission=1.8),
            rand_1=C.clay('rand_1', (0.68, 0.50, 0.84), rough=0.65),
            rand_2=C.clay('rand_2', (0.42, 0.54, 0.66), rough=0.65),
            rand_3=C.clay('rand_3', (0.90, 0.54, 0.66), rough=0.65),
            rand_4=C.clay('rand_4', (0.48, 0.76, 0.74), rough=0.65),
            rand_5=C.clay('rand_5', (0.92, 0.72, 0.38), rough=0.65),
        )

    def _emp(loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
        bpy.ops.object.empty_add(location=loc, rotation=rot)
        e = bpy.context.object
        if parent:
            e.parent = parent
        return e

    def _par(o, p):
        o.parent = p
        return o

    def build_girl(M, loc=(0, 0, 0), rotz=0.0, mood='worried', blackheads=True, scale=1.0, pimple=False):
        """Personagem feminina adulta em massinha 3D fiel à referência ZSGgfR49t:
        rosto ovalado suave, pescoço fino, cabelo liso castanho com franja curva suave,
        olhos pequenos e simples, blusa roxa e nariz compacto com a silhueta sutil da referência.
        """
        root = _emp(loc, (0, 0, rotz))
        root.scale = (scale, scale, scale)

        # Tronco / blusa roxa arredondada
        torso = _par(C.sphere((0, 0.05, 1.02), 0.72, M['shirt'], seg=36, name='torso'), root)
        torso.scale = (1.16, 0.70, 1.06)
        # Pescoço fino alongado (como na referência)
        _par(C.cylinder((0, 0.0, 1.88), r=0.125, depth=0.64, mat=M['skin'], bevel=0.03, sub=1, verts=28, name='neck'), root)

        # Braços
        sh = {}
        for side, sx in (('L', -1), ('R', 1)):
            p = _emp((sx * 0.70, 0.0, 1.48), parent=root)
            _par(C.cylinder((0, 0, -0.14), r=0.16, depth=0.34, mat=M['shirt'], bevel=0.05, sub=1, verts=24), p)
            _par(C.cylinder((0, 0, -0.50), r=0.095, depth=0.58, mat=M['skin'], bevel=0.03, sub=1, verts=24), p)
            _par(C.sphere((0, 0, -0.82), 0.12, M['skin'], seg=20), p)
            p.rotation_euler = (0, sx * -0.22, 0)
            sh[side] = p

        # Cabeça ovalada suave (como na referência)
        head = _emp((0, 0, 2.54), parent=root)
        skull = _par(C.sphere((0, 0, 0), 0.56, M['skin'], seg=40, name='head_mesh'), head)
        skull.scale = (0.86, 0.86, 1.12)

        # Cabelo longo castanho liso + franja curva limpa na testa (fiel à referência)
        cap = _par(C.sphere((0, 0.08, 0.24), 0.55, M['hair'], seg=40, name='hair_cap'), head)
        cap.scale = (0.94, 0.92, 0.95)
        # Faixa de franja suave contornando o topo da testa
        fringe = _par(C.cylinder((0, -0.16, 0.42), r=0.45, r2=0.42, depth=0.22, mat=M['hair'], bevel=0.06, sub=1, verts=32,
                                 rot=(math.radians(16), 0, 0), name='hair_fringe'), head)
        fringe.scale = (0.98, 0.72, 1.0)
        for sx in (-1, 1):
            side_h = _par(C.cylinder((sx * 0.49, 0.08, -0.45), r=0.17, r2=0.13, depth=1.42, mat=M['hair'], bevel=0.05, sub=1, verts=24,
                                     rot=(0, sx * math.radians(-4), 0)), head)
            side_h.scale = (0.68, 1.02, 1.0)
        back_h = _par(C.cylinder((0, 0.34, -0.44), r=0.46, r2=0.42, depth=1.42, mat=M['hair'], bevel=0.08, sub=1, verts=28), head)
        back_h.scale = (1.08, 0.52, 1.0)

        # Olhos pequenos e simples (fiel à referência!)
        pupils = []
        brows = []
        for sx in (-1, 1):
            _par(C.sphere((sx * 0.175, -0.445, 0.10), 0.060, M['eye_w'], seg=22), head)
            pup = _par(C.sphere((sx * 0.175, -0.498, 0.10), 0.027, M['eye_b'], seg=16), head)
            pupils.append(pup)
            if mood == 'angry':
                bz, brot = 0.22, (0, sx * math.radians(18), 0)
            elif mood == 'happy':
                bz, brot = 0.24, (0, sx * math.radians(-6), 0)
            elif mood == 'scared':
                bz, brot = 0.25, (0, sx * math.radians(-14), 0)
            else:
                bz, brot = 0.22, (0, sx * math.radians(-5), 0)
            br = _par(C.cube((sx * 0.175, -0.46, bz), scale=(0.062, 0.015, 0.013), mat=M['hair'], bevel=0.006, sub=1), head)
            br.rotation_euler = brot
            brows.append(br)

        # ------------------------------------------------------------------
        # NARIZ FIEL À REFERÊNCIA ZSGgfR49t (hook_005/007/009):
        # Projeção clara para fora do rosto em 3/4 e perfil, ponte saindo em diagonal,
        # ponta arredondada com volume evidente e duas abas/narinas arredondadas na base.
        # ------------------------------------------------------------------
        nose = _emp((0, -0.455, -0.045), parent=head)
        bridge = _par(C.cylinder((0, -0.072, 0.030), r=0.042, r2=0.028, depth=0.20, mat=M['skin_nose'], bevel=0.016, sub=2, verts=28,
                                 rot=(math.radians(-38), 0, 0), name='nose_bridge'), nose)
        tip = _par(C.sphere((0, -0.162, -0.045), 0.068, M['skin_nose'], seg=28, name='nose_tip'), nose)
        tip.scale = (1.02, 1.18, 0.95)
        for sx in (-1, 1):
            wing = _par(C.sphere((sx * 0.068, -0.100, -0.066), 0.047, M['skin_nose'], seg=24, name=f'nose_wing_{sx}'), nose)
            wing.scale = (1.04, 0.98, 0.90)

        # Cravinhos pretos nítidos na ponta projetada e abas do nariz
        bh_objs = []
        if blackheads:
            bh_coords = [
                (0.0, -0.240, -0.036, 0.010),
                (-0.028, -0.232, -0.048, 0.0095),
                (0.028, -0.232, -0.046, 0.0095),
                (-0.012, -0.235, -0.064, 0.009),
                (0.016, -0.235, -0.065, 0.0085),
                (-0.078, -0.145, -0.066, 0.0095),
                (0.078, -0.145, -0.066, 0.0095),
                (-0.056, -0.155, -0.052, 0.0085),
                (0.058, -0.155, -0.054, 0.0085),
            ]
            for bx, by, bz, br in bh_coords:
                bh_objs.append(_par(C.sphere((bx, by, bz), br, M['blackhead'], seg=10), nose))

        # Boca pequena e delicada (como na referência)
        if mood == 'happy':
            mouth = _par(C.cube((0, -0.465, -0.255), scale=(0.082, 0.022, 0.020), mat=M['lip'], bevel=0.016, sub=1), head)
        elif mood == 'angry':
            mouth = _par(C.sphere((0, -0.465, -0.265), 0.052, M['lip'], seg=18), head)
            mouth.scale = (1.10, 0.55, 0.80)
        elif mood == 'scared':
            mouth = _par(C.sphere((0, -0.465, -0.265), 0.048, M['lip'], seg=18), head)
            mouth.scale = (0.85, 0.55, 1.15)
        else:
            mouth = _par(C.cube((0, -0.465, -0.255), scale=(0.062, 0.020, 0.016), mat=M['lip'], bevel=0.014, sub=1), head)

        pimple_obj = None
        if pimple:
            pimple_obj = _emp((-0.24, -0.41, -0.14), parent=head)
            _par(C.sphere((0, 0, 0), 0.062, M['pimple'], seg=20), pimple_obj)
            _par(C.sphere((0, -0.050, 0), 0.024, M['pimple_tip'], seg=14), pimple_obj)

        return dict(root=root, head=head, nose=nose, sh=sh, pupils=pupils, brows=brows, mouth=mouth, bh=bh_objs, pimple=pimple_obj)
    return types.SimpleNamespace(mats=mats, _emp=_emp, _par=_par, build_girl=build_girl)

_DERMACHEM = _load_dermachem()
# Fim do código original: kit-dermachem-acido-salicilico-3d-v1


P3 = _BASE


SKIN_TONES = {
    "clara": (0.98, 0.76, 0.66),
    "media": (0.93, 0.70, 0.55),
    "morena": (0.72, 0.48, 0.34),
    "negra": (0.42, 0.26, 0.18),
}

HAIR_STYLES = ("short", "long", "bun", "curly", "cap", "headband", "beanie", "none")
BEARD_STYLES = ("none", "stubble", "full", "mustache")
OUTFITS = ("tee_shorts", "dress", "hoodie", "tank")

VARIANTS = {
    "esportista_faixa_vermelha": dict(hair="headband", outfit="tee_shorts", skin="clara", base="corda",
        colors=dict(shirt=(0.25, 0.55, 0.92), bottom=(0.16, 0.16, 0.20),
                    hair=(0.12, 0.08, 0.06), accent=(0.92, 0.16, 0.18))),
    "moca_cabelo_longo": dict(hair="long", outfit="dress", skin="clara", base="kokeshi",
        colors=dict(shirt=(0.95, 0.55, 0.70), bottom=(0.22, 0.42, 0.88),
                    hair=(0.12, 0.08, 0.07), accent=(0.95, 0.35, 0.25),
                    shoes=(0.95, 0.35, 0.25)), blush=True),
    "moca_coque": dict(hair="bun", outfit="hoodie", skin="media", base="corda",
        colors=dict(shirt=(0.50, 0.30, 0.76), bottom=(0.22, 0.42, 0.88),
                    hair=(0.18, 0.10, 0.06), accent=(0.98, 0.80, 0.30)), blush=True),
    "rapaz_barba_bone": dict(hair="cap", beard="full", outfit="tee_shorts", skin="morena", base="corda",
        colors=dict(shirt=(0.20, 0.62, 0.55), bottom=(0.18, 0.22, 0.32),
                    hair=(0.12, 0.08, 0.06), accent=(0.96, 0.68, 0.20))),
    "senhor_gorro_barba": dict(hair="beanie", beard="stubble", outfit="hoodie", skin="clara", base="corda",
        colors=dict(shirt=(0.90, 0.42, 0.32), bottom=(0.25, 0.25, 0.30),
                    hair=(0.48, 0.43, 0.40), accent=(0.30, 0.40, 0.70))),
    "rapaz_cacheado": dict(hair="curly", outfit="tank", skin="negra", base="curly",
        colors=dict(shirt=(0.97, 0.97, 0.95), bottom=(0.22, 0.42, 0.88),
                    hair=(0.08, 0.06, 0.05), accent=(0.95, 0.35, 0.25),
                    shoes=(0.95, 0.35, 0.25))),
    "moca_dermachem": dict(hair="long", outfit="tee_shorts", skin="media", base="dermachem",
        colors=dict(shirt=(0.50, 0.30, 0.76), bottom=(0.50, 0.30, 0.76),
                    hair=(0.18, 0.10, 0.06), accent=(0.95, 0.55, 0.70))),
}

# Ângulos em graus para o lado direito (+X); o lado esquerdo é espelhado.
ARM_POSES = ("down", "rope", "up", "chest", "hips", "wave", "point")


def _emp(name, loc=(0, 0, 0), parent=None):
    e = _CORDA.emp(loc, parent=parent)
    e.name = name
    e.empty_display_size = 0.1
    return e


def _par(o, p):
    o.parent = p
    return o


def _remove(objects):
    for o in objects:
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)


def _capture(fn):
    before = {o.session_uid for o in bpy.data.objects}
    result = fn()
    created = sorted((o for o in bpy.data.objects if o.session_uid not in before), key=lambda o: o.session_uid)
    return result, created


def _mat_is(o, *mats):
    return o.type == "MESH" and any(m in mats for m in o.data.materials)


def _attach(child, parent):
    bpy.context.view_layer.update()
    world = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = Matrix.Identity(4)
    child.matrix_basis = parent.matrix_world.inverted() @ world
    bpy.context.view_layer.update()


def _surface(R, x, z):
    return -math.sqrt(max(0.0001, R * R - x * x - z * z))


def _beard(head, R, mat, full=True):
    """Casca fina acompanhando o queixo e a mandíbula; olhos, nariz e boca ficam livres."""
    cols, rows = 64, 18
    limit = 1.52
    verts, faces = [], []

    def top_at(a):
        t = abs(a) / limit
        # Centro abaixo da boca; laterais sobem pela mandíbula sem chegar às bochechas altas.
        points = [(0.0, -0.565), (0.20, -0.55), (0.34, -0.43), (0.53, -0.30),
                  (0.76, -0.19), (0.88, -0.20), (1.0, -0.82)]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if t <= x1:
                u = (t - x0) / (x1 - x0)
                u = u * u * (3 - 2 * u)
                return y0 + (y1 - y0) * u
        return points[-1][1]

    thickness = 0.027 if full else 0.008
    for j in range(rows):
        v = j / rows
        for i in range(cols + 1):
            a = -limit + 2 * limit * i / cols
            top = math.asin(top_at(a))
            lat = top + (-math.pi / 2 - top) * v
            edge = min(1.0, v / 0.16)
            side = min(1.0, (limit - abs(a)) / 0.22)
            off = -0.003 + (thickness + 0.003) * math.sin(edge * math.pi / 2) * math.sin(side * math.pi / 2)
            rr = R + off
            verts.append((rr * math.cos(lat) * math.sin(a), -rr * math.cos(lat) * math.cos(a), rr * math.sin(lat)))
    for j in range(rows - 1):
        for i in range(cols):
            a = j * (cols + 1) + i
            b = a + cols + 1
            faces.append((a, b, b + 1, a + 1))
    pole = len(verts)
    verts.append((0, 0, -(R + thickness)))
    last = (rows - 1) * (cols + 1)
    for i in range(cols):
        faces.append((last + i, pole, last + i + 1))
    me = bpy.data.meshes.new("bonequinho_barba")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new("bonequinho_barba", me)
    bpy.context.collection.objects.link(o)
    C.assign(o, mat)
    for f in me.polygons:
        f.use_smooth = True
    o.parent = head
    return o


def _upper_shell(head, R, mat, front=0.23, back=-0.02, thickness=0.025, height=1.0, name="bonequinho_bone"):
    """Casca lisa para boné/gorro, com borda suave acima das sobrancelhas."""
    cols, rows = 64, 16
    verts, faces = [], []
    for j in range(rows):
        v = j / rows
        for i in range(cols):
            a = -math.pi + 2 * math.pi * i / cols
            # a=0: frente (-Y)
            blend = (1 - math.cos(a)) / 2
            z0 = (front + (back - front) * blend) / R
            z0 = max(-0.9, min(0.9, z0))
            lat0 = math.asin(z0)
            lat = lat0 + (math.pi / 2 - lat0) * v
            rr = R + (0.002 if j == 0 else thickness)
            verts.append((rr * math.cos(lat) * math.sin(a), -rr * math.cos(lat) * math.cos(a),
                          rr * math.sin(lat) * height))
    for j in range(rows - 1):
        for i in range(cols):
            a = j * cols + i
            b = j * cols + (i + 1) % cols
            faces.append((a, b, b + cols, a + cols))
    pole = len(verts)
    verts.append((0, 0, (R + thickness) * height))
    last = (rows - 1) * cols
    for i in range(cols):
        faces.append((last + i, last + (i + 1) % cols, pole))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    C.assign(o, mat)
    for f in me.polygons:
        f.use_smooth = True
    o.parent = head
    return o


def _long_hair(head, hr, k=1.0):
    # Mesmas peças de _KOKESHI.girl(), para outras variantes que escolham cabelo longo.
    def sphere(loc, r, seg, scale):
        o = _par(C.sphere(tuple(c * k for c in loc), r * k, hr, seg=seg), head)
        o.scale = scale
        return o
    sphere((0, 0.05, 0.08), 0.45, 32, (1.02, 1.0, 0.95))
    for sx in (-1, 1):
        sphere((sx * 0.40, 0.08, -0.28), 0.17, 20, (0.8, 1.0, 2.4))
    sphere((0, 0.30, -0.35), 0.30, 24, (1.25, 0.7, 2.2))
    sphere((0.0, -0.30, 0.33), 0.22, 20, (1.8, 0.6, 0.45))


def _add_hair(head, hair, M, R):
    hr = M["hair"]
    if hair in ("short", "headband"):
        _par(C.sphere((0, 0.04, 0.10), R, hr, seg=32), head).scale = (1.02, 1.0, 0.82)
    elif hair == "long":
        _long_hair(head, hr, R / 0.42)
    elif hair == "bun":
        _par(C.sphere((0, 0.04, 0.10), R + 0.01, hr, seg=32), head).scale = (1.02, 1.0, 0.85)
        _par(C.sphere((0, 0.30, 0.43), 0.18, hr, seg=32), head)
    elif hair == "curly":
        rnd = random.Random(5)
        k = R / 0.42
        for i in range(22):
            a = rnd.uniform(0, 2 * math.pi)
            el = rnd.uniform(0.15, 1.35)
            p = (0.40 * math.cos(el) * math.cos(a), 0.40 * math.cos(el) * math.sin(a) + 0.06, 0.40 * math.sin(el) + 0.06)
            if p[1] < -0.2 and p[2] < 0.25:
                continue
            _par(C.sphere(tuple(c * k for c in p), rnd.uniform(0.15, 0.21) * k, hr, seg=16), head)
    elif hair in ("cap", "beanie"):
        # Cabelo curto original por baixo do chapéu.
        _par(C.sphere((0, 0.04, 0.10), R, hr, seg=32), head).scale = (1.02, 1.0, 0.82)
        if hair == "cap":
            _upper_shell(head, R + 0.025, M["accent"], front=0.245, back=0.02, thickness=0.025)
            brim = _par(C.sphere((0, -0.43 * R / 0.43, 0.235), 1.0, M["accent"], seg=32), head)
            brim.scale = (0.32, 0.24, 0.035)
        else:
            _upper_shell(head, R + 0.025, M["accent"], front=0.235, back=0.00, thickness=0.035,
                         height=1.10, name="bonequinho_gorro")
            # Dobra arredondada acompanhando a mesma borda.
            _hat_band(head, R + 0.035, M["accent"])
            _par(C.sphere((0, 0, R * 1.10 + 0.09), 0.095, M["shirt"], seg=24), head)
    if hair == "headband":
        k = R / 0.43
        bpy.ops.mesh.primitive_torus_add(major_radius=0.43 * k, minor_radius=0.055 * k, location=(0, 0, 0.20 * k))
        t = bpy.context.object
        C.smooth(t, sub=1)
        C.assign(t, M["accent"])
        t.parent = head
        _par(C.cube(loc=(0.05, 0.47, 0.14), scale=(0.05, 0.05, 0.12), mat=M["accent"], bevel=0.03, sub=1), head).rotation_euler = (0.4, 0, 0.2)


def _hat_band(head, R, mat):
    pts = []
    for i in range(33):
        a = -math.pi + 2 * math.pi * i / 32
        z = 0.235 + (0.0 - 0.235) * (1 - math.cos(a)) / 2
        rr = math.sqrt(max(0.01, R * R - z * z))
        pts.append((rr * math.sin(a), -rr * math.cos(a), z))
    return _par(C.fiber_tube(pts, radius=0.045, mat=mat, name="bonequinho_dobra_gorro"), head)

def build_bonequinho(loc=(0, 0, 0), rotz=0.0, scale=1.0, variant="esportista_faixa_vermelha",
                     name="bonequinho", hair=None, beard=None, outfit=None, skin=None,
                     colors=None, blush=None, expression="neutral", pose="down", dark_circles=False):
    """Monta o bonequinho original parametrizado. Devolve dict com pivôs animáveis."""
    if variant not in VARIANTS:
        raise ValueError("variante desconhecida: %s" % variant)
    v = VARIANTS[variant]
    base = v["base"]
    hair = hair or v.get("hair", "short")
    beard = beard or v.get("beard", "none")
    outfit = outfit or v.get("outfit", "tee_shorts")
    for value, allowed, label in ((hair, HAIR_STYLES, "hair"), (beard, BEARD_STYLES, "beard"),
                                  (outfit, OUTFITS, "outfit"), (pose, ARM_POSES, "pose")):
        if value not in allowed:
            raise ValueError("%s desconhecido: %s" % (label, value))
    skin_arg = skin
    skin = skin or v.get("skin", "clara")
    blush = v.get("blush", False) if blush is None else blush
    cols = dict(v.get("colors", {}))
    cols.update(colors or {})
    skin_rgb = tuple(SKIN_TONES[skin] if isinstance(skin, str) else skin)
    tag = name

    if base == "dermachem":
        return _build_dermachem(loc, rotz, scale, variant, name, hair, beard, outfit,
                                skin_arg, colors, blush, expression, pose, v)

    M = dict(
        skin=C.clay(tag + "_skin", skin_rgb, rough=0.75, sss=0.15),
        shirt=C.clay(tag + "_shirt", tuple(cols["shirt"]), rough=0.85),
        bottom=C.clay(tag + "_bottom", tuple(cols["bottom"]), rough=0.8),
        hair=C.clay(tag + "_hair", tuple(cols["hair"]), rough=0.85 if base == "kokeshi" else 0.9),
        accent=C.clay(tag + "_accent", tuple(cols["accent"]), rough=0.7),
        shoe=C.clay(tag + "_shoe", tuple(cols.get("shoes", (0.97, 0.97, 0.98))),
                    rough=0.7 if base != "corda" else 0.6),
        sole=C.clay(tag + "_sole", (0.92, 0.25, 0.22), rough=0.6),
        eye=C.clay(tag + "_eye", (1, 1, 1), rough=0.3),
        pupil=C.clay(tag + "_pupil", (0.05, 0.05, 0.06), rough=0.2, coat=0.6),
        mouth=C.clay(tag + "_mouth", (0.55, 0.12, 0.15), rough=0.6),
        blush=C.clay(tag + "_blush", (0.98, 0.58, 0.58), rough=0.8),
    )
    hair_rgb = tuple(cols["hair"])
    M["beard"] = M["hair"]
    if beard == "stubble":
        M["beard"] = C.clay(tag + "_stubble", tuple(s * 0.55 + h * 0.45 for s, h in zip(skin_rgb, hair_rgb)), rough=0.85)
    M["skin_d"] = C.clay(tag + "_skin_d", (0.90, 0.66, 0.55) if skin == "clara" else tuple(c * f for c, f in zip(skin_rgb, (0.92, 0.87, 0.83))),
                         rough=0.75, sss=0.15)

    if base == "corda":
        orig = dict(M, tee=M["shirt"], shorts=M["bottom"], band=M["accent"])
        keep_hair = hair in ("short", "headband")
        original_band = hair == "headband"
        p0, created = _capture(lambda: _CORDA.person(orig, loc, rotz=rotz, s=scale, band=original_band))
        root, body, head, mouth = p0["root"], p0["body"], p0["head"], p0["mouth"]
        R = 0.43
        body_meshes = [o for o in created if o.parent == body and o.type == "MESH"]
        # Ordem original: 2 x (perna, sapato, sola), bermuda, camiseta, pescoço, depois 2 x 4 peças de braço.
        shorts, torso = body_meshes[6], body_meshes[7]
        arm_parts = body_meshes[9:17]
        head_meshes = [o for o in created if o.parent == head]
        skull = head_meshes[0]
        hair_objects = [o for o in head_meshes[1:] if _mat_is(o, M["hair"], M["accent"])]
        eyes = [o for o in head_meshes if _mat_is(o, M["eye"])]
        pupils = p0["eyes"]
        brows = [o for o in head_meshes if _mat_is(o, M["hair"]) and abs(o.location.z - 0.15) < 0.001]
        hair_objects = [o for o in hair_objects if o not in brows]
        shoulders, elbows, hands = {}, {}, {}
        for idx, (side, sx) in enumerate((("L", -1), ("R", 1))):
            S = Vector((sx * 0.44, 0, 2.18))
            E, H = (Vector(q) for q in _CORDA.ARMS_DOWN[side])
            upper, fore, elbow_ball, hand = arm_parts[idx * 4:idx * 4 + 4]
            sh = _emp(tag + "_shoulder_" + side, S, body)
            q1, q2 = _solve(S, E, H)
            sh.rotation_euler = q1
            el = _emp(tag + "_elbow_" + side, (0, 0, -(E - S).length), sh)
            el.rotation_euler = q2
            _attach(upper, sh)
            for o in (elbow_ball, fore, hand):
                _attach(o, el)
            shoulders[side], elbows[side], hands[side] = sh, el, hand
    else:
        brow_mat = M["hair"]
        if base == "kokeshi" and not (colors and "hair" in colors):
            # No Kokeshi original, as sobrancelhas são o castanho da base e o cabelo é mais escuro.
            brow_mat = C.clay(tag + "_brow", (0.20, 0.12, 0.07), rough=0.9)
        orig = dict(M,
                    c_skin=M["skin"], c_tank=M["shirt"], c_shorts=M["bottom"],
                    c_hair=brow_mat, c_shoe=M["shoe"], c_eye=M["eye"],
                    c_pupil=M["pupil"], c_mouth=M["mouth"], dress=M["shirt"])
        if base == "kokeshi":
            if outfit == "dress":
                # Original Kokeshi: blusa branca aparecendo acima do vestido rosa.
                M["top"] = C.clay(tag + "_top", tuple((colors or {}).get("top", (0.97, 0.97, 0.95))), rough=0.85)
                orig["c_tank"] = M["top"]
            M["shirt"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8 if outfit == "dress" else 0.85
            orig["dark"] = C.clay(tag + "_dark", (0.36, 0.22, 0.46), rough=0.8)
            p0, created = _capture(lambda: _KOKESHI.girl(orig, loc, mode="neutral", rotz=rotz, s=scale))
        else:
            p0, created = _capture(lambda: _BASE.person(C, orig, loc, arm=0.0, rotz=rotz, s=scale, curly=True, seed=5))
        root, head, mouth = p0["root"], p0["head"], p0["mouth"]
        body = _emp(tag + "_body", (0, 0, 0), root)
        for ch in list(root.children):
            if ch != body:
                ch.parent = body
        R = 0.42
        body_meshes = [o for o in created if o.parent == body and o.type == "MESH"]
        shorts, torso = body_meshes[4], body_meshes[5]
        head_meshes = [o for o in created if o.parent == head]
        skull = head_meshes[0]
        pupils = p0["eyes"]
        eyes = [o for o in head_meshes if _mat_is(o, M["eye"])]
        brows = [o for o in head_meshes if _mat_is(o, brow_mat) and abs(o.location.z - 0.19) < 0.001]
        hair_objects = [o for o in head_meshes if _mat_is(o, M["hair"], brow_mat) and o not in brows]
        keep_hair = (base == "kokeshi" and hair == "long") or (base == "curly" and hair == "curly")
        shoulders, elbows = dict(p0["sh"]), dict(p0["el"])
        hands = {}
        for side in ("L", "R"):
            shoulders[side].name = tag + "_shoulder_" + side
            elbows[side].name = tag + "_elbow_" + side
            hands[side] = next(o for o in elbows[side].children if o != p0["fa"][side])
        dresses = [o for o in body_meshes if o not in (shorts, torso) and _mat_is(o, M["shirt"])]
        if base == "kokeshi":
            if outfit != "dress":
                _remove(dresses)
            if not dark_circles:
                _remove(p0["circles"] + p0["bags"])
            if not blush:
                _remove([o for o in head_meshes if _mat_is(o, M["blush"])])
        elif outfit == "dress":
            _add_dress(body, M, shorts, torso)

    if base == "corda" and outfit == "dress":
        _add_dress(body, M, shorts, torso)

    root.name = "char_" + tag
    root["clay_bonequinho"] = True
    body.name = tag + "_body"
    head.name = tag + "_head"

    if outfit == "hoodie":
        hood = _par(C.sphere((0, 0.25, head.location.z - 0.55), 0.30, M["shirt"], seg=24), body)
        hood.scale = (1.20, 0.65, 0.55)
        for side in ("L", "R"):
            for o in list(shoulders[side].children) + list(elbows[side].children):
                if o.type == "MESH" and o != hands[side] and _mat_is(o, M["skin"]):
                    C.assign(o, M["shirt"])
        pocket = _par(C.cube(loc=(0, -0.345, 1.57), scale=(0.21, 0.035, 0.12), mat=M["shirt"], bevel=0.03, sub=1), body)

    if not keep_hair:
        _remove(hair_objects)
        _add_hair(head, hair, M, R)

    k = R / 0.43
    if blush and base != "kokeshi":
        kk = R / 0.42
        for sx in (-1, 1):
            ch = _par(C.sphere((sx * 0.27 * kk, -0.31 * kk, -0.12 * kk), 0.07 * kk, M["blush"], seg=16), head)
            ch.scale = (1.1, 0.35, 0.7)

    beard_objects = []
    if beard in ("stubble", "full"):
        beard_objects.append(_beard(head, R, M["beard"], full=beard == "full"))
    if beard in ("full", "mustache"):
        for sx in (-1, 1):
            x, z = sx * 0.060 * k, -0.119 * k
            m = _par(C.sphere((x, _surface(R, x, z) - 0.002, z), 1.0, M["beard"], seg=24), head)
            m.scale = (0.077 * k, 0.023 * k, 0.026 * k)
            m.rotation_euler = (0, sx * math.radians(-9), -sx * 0.13)
            beard_objects.append(m)

    smile = []
    for i in range(9):
        x = -0.10 + i * 0.025
        kk = R / 0.42
        z = (-0.19 + 4.5 * x * x) * kk
        xx = x * kk
        # Mantém o sorriso original Kokeshi; na cabeça da corda, acompanha a superfície equivalente.
        yy = -0.405 if base in ("kokeshi", "curly") else min(-0.405, _surface(R, xx, z) - 0.006)
        o = _par(C.sphere((xx, yy, z), 0.022 * kk, M["mouth"], seg=12), head)
        o.scale = (1.2, 0.6, 1)
        o.hide_render = True
        o.hide_viewport = True
        smile.append(o)

    # As pálpebras são pivôs de controle: piscar fecha os olhos originais sem acrescentar peças no rosto.
    lids = []
    for idx, (eye, pupil) in enumerate(zip(eyes, pupils)):
        lid = _emp(tag + "_blink_" + str(idx), tuple(eye.location), head)
        eye_loc, pupil_loc = eye.location.copy(), pupil.location.copy()
        eye.parent = lid
        pupil.parent = lid
        eye.location = (0, 0, 0)
        pupil.location = pupil_loc - eye_loc
        lids.append(lid)

    p = dict(root=root, body=body, head=head, skull=skull, mouth=mouth, smile=smile,
             eyes=eyes, pupils=pupils, brows=brows, lids=lids,
             shoulders=shoulders, elbows=elbows, hands=hands, beard=beard_objects,
             variant=variant, base=base, materials=M)
    p["rest"] = {side: (tuple(shoulders[side].rotation_euler), tuple(elbows[side].rotation_euler)) for side in ("L", "R")}
    p["mouth_base"] = tuple(mouth.scale)
    set_pose(p, pose)
    set_expression(p, expression)
    _attach_skeletal_armature(p)
    return p


def _add_dress(body, M, shorts, torso):
    _remove([shorts, torso])
    M["shirt"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    return _par(C.cylinder(loc=(0, 0, 1.45), r=0.52, r2=0.36, depth=1.25, mat=M["shirt"],
                           bevel=0.08, sub=1, verts=32), body)

def _build_dermachem(loc, rotz, scale, variant, name, hair, beard, outfit, skin, colors, blush, expression, pose, v):
    """Busto original do Dermachem, sem os detalhes específicos de cravos e espinhas."""
    if hair != v["hair"] or beard != "none" or outfit != v["outfit"]:
        raise ValueError("moca_dermachem preserva o cabelo e a blusa originais; use outra variante para trocar essas peças")
    orig = _DERMACHEM.mats()
    if colors:
        for key, target in (("shirt", "shirt"), ("hair", "hair")):
            if key in colors:
                C_mat = orig[target]
                c = C.srgb(tuple(colors[key]))
                C_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
                C_mat.diffuse_color = c
    if skin is not None:
        rgb = tuple(SKIN_TONES[skin] if isinstance(skin, str) else skin)
        for key in ("skin", "skin_nose"):
            c = C.srgb(rgb)
            orig[key].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
            orig[key].diffuse_color = c
    mood = {"smile": "happy", "surprised": "scared"}.get(expression, "worried")
    d = _DERMACHEM.build_girl(orig, loc=loc, rotz=rotz, mood=mood, blackheads=False, scale=scale, pimple=False)
    root, head = d["root"], d["head"]
    root.name = "char_" + name
    root["clay_bonequinho"] = True
    body = _emp(name + "_body", (0, 0, 0), root)
    for ch in list(root.children):
        if ch != body:
            ch.parent = body
    # O busto original flutua; apoia a base arredondada no chão sem mudar suas proporções.
    torso_bottom = 1.02 - 0.72 * 1.06
    for ch in list(body.children):
        ch.location.z -= torso_bottom
    shoulders = dict(d["sh"])
    elbows, hands = {}, {}
    for side in ("L", "R"):
        elbows[side] = _emp(name + "_elbow_" + side, (0, 0, -0.34), shoulders[side])
        parts = sorted((o for o in shoulders[side].children if o.type == "MESH"), key=lambda o: o.location.z, reverse=True)
        # Manga, antebraço e mão originais.
        for o in parts[1:]:
            o.parent = elbows[side]
            o.location.z += 0.34
        hands[side] = parts[-1]
    eyes = [o for o in head.children if _mat_is(o, orig["eye_w"])]
    eyes.sort(key=lambda o: o.location.x)
    lids = []
    for idx, (eye, pupil) in enumerate(zip(eyes, d["pupils"])):
        lid = _emp(name + "_blink_" + str(idx), tuple(eye.location), head)
        pupil_loc = pupil.location.copy()
        eye_loc = eye.location.copy()
        eye.parent = lid
        pupil.parent = lid
        eye.location = (0, 0, 0)
        pupil.location = pupil_loc - eye_loc
        lids.append(lid)
    if blush:
        blush_mat = C.clay(name + "_blush", (0.98, 0.58, 0.58), rough=0.8)
        for sx in (-1, 1):
            ch = _par(C.sphere((sx * 0.30, -0.385, -0.08), 0.07, blush_mat, seg=16), head)
            ch.scale = (1.1, 0.35, 0.7)
    p = dict(root=root, body=body, head=head, skull=next(o for o in head.children if o.name.startswith("head_mesh")),
             mouth=d["mouth"], smile=[], eyes=eyes, pupils=d["pupils"], brows=d["brows"], lids=lids,
             shoulders=shoulders, elbows=elbows, hands=hands, beard=[], variant=variant, base="dermachem",
             materials=orig)
    p["rest"] = {side: (tuple(shoulders[side].rotation_euler), (0, 0, 0)) for side in ("L", "R")}
    p["mouth_base"] = tuple(d["mouth"].scale)
    set_pose(p, pose)
    set_expression(p, expression)
    _attach_skeletal_armature(p)
    return p


def _solve(S, E, H):
    down = Vector((0, 0, -1))
    d1 = (Vector(E) - Vector(S)).normalized()
    d2 = (Vector(H) - Vector(E)).normalized()
    q1 = down.rotation_difference(d1)
    q2 = down.rotation_difference(q1.inverted() @ d2)
    return tuple(q1.to_euler("XYZ")), tuple(q2.to_euler("XYZ"))


_TARGET_ARMS = {
    "rope": _CORDA.ARMS_ROPE,
    "up": _CORDA.ARMS_UP,
    "chest": _CORDA.ARMS_CHEST,
    "hips": {"L": ((-0.76, 0.02, 1.70), (-0.53, -0.20, 1.30)),
             "R": ((0.76, 0.02, 1.70), (0.53, -0.20, 1.30))},
    "point": {"L": ((-0.52, -0.63, 2.20), (-0.55, -1.20, 2.25)),
              "R": ((0.52, -0.63, 2.20), (0.55, -1.20, 2.25))},
}


def _arm_pose(p, side, pose):
    if pose not in ARM_POSES:
        raise ValueError("pose desconhecida: %s" % pose)
    if pose == "down":
        return p["rest"][side]
    sx = -1 if side == "L" else 1
    if pose == "wave":
        # Braço aberto para fora; antebraço e mão ficam ao lado da cabeça.
        if p["base"] == "dermachem":
            # O braço original do Dermachem gira inteiro no ombro.
            return ((math.radians(-8), -sx * math.radians(118), 0.0), (0.0, 0.0, 0.0))
        return ((math.radians(-8), -sx * math.radians(64), 0.0),
                (0.0, -sx * math.radians(60), 0.0))
    if p["base"] == "dermachem":
        angles = {
            "rope": (-20, -40), "up": (0, -140), "chest": (-65, -12),
            "hips": (0, -35), "point": (-85, -8),
        }
        x, y = angles[pose]
        return ((math.radians(x), sx * math.radians(y), 0.0), (0.0, 0.0, 0.0))
    S = Vector((-0.44 if side == "L" else 0.44, 0, 2.18))
    E, H = _TARGET_ARMS[pose][side]
    return _solve(S, E, H)



def _bind_to_bone(obj, arm_obj, bone_name):
    """Parenteia objeto a um osso preservando exatamente a posição mundial."""
    from mathutils import Matrix
    bpy.context.view_layer.update()
    wmat = obj.matrix_world.copy()
    pb = arm_obj.pose.bones[bone_name]
    tail_mat = arm_obj.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.length, 0.0))
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = tail_mat.inverted()
    obj.matrix_world = wmat


def _attach_skeletal_armature(p):
    """Adiciona uma Armature real (spine, chest, neck, head, jaw, braços e pernas) ao bonequinho."""
    if p.get("armature") is not None:
        return p
    root = p["root"]
    tag = root.name
    bpy.context.view_layer.update()
    inv_root = root.matrix_world.inverted()

    def _local(obj):
        return inv_root @ obj.matrix_world.translation

    head_pt = _local(p["head"])
    mouth_pt = _local(p["mouth"])
    sh_pts = {s: _local(p["shoulders"][s]) for s in ("L", "R")}
    el_pts = {s: _local(p["elbows"][s]) for s in ("L", "R")}
    hd_pts = {s: _local(p["hands"][s]) for s in ("L", "R")}

    arm_data = bpy.data.armatures.new(tag + "_armature")
    arm_obj = bpy.data.objects.new(tag + "_rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    arm_obj.parent = root
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)
    arm_obj.scale = (1.0, 1.0, 1.0)
    arm_obj["clay_bonequinho"] = True
    arm_obj["living_being"] = True
    arm_obj["skeletal_rig"] = True
    arm_obj["component_id"] = "char_clay_bonequinho_v1"

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def _bone(name, head, tail, parent=None, connect=False):
        b = eb.new(name)
        b.head = Vector(head)
        tv = Vector(tail)
        if (tv - b.head).length < 0.04:
            tv = b.head + Vector((0.0, 0.0, 0.12))
        b.tail = tv
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    hz = max(1.6, float(head_pt.z))
    sh_z = max(1.1, min(hz - 0.15, float(sh_pts["L"].z)))
    _bone("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.20))
    _bone("pelvis", (0.0, 0.0, min(0.85, sh_z * 0.45)), (0.0, 0.0, sh_z * 0.62), "root")
    _bone("spine", (0.0, 0.0, sh_z * 0.62), (0.0, 0.0, sh_z * 0.84), "pelvis", True)
    _bone("chest", (0.0, 0.0, sh_z * 0.84), (0.0, 0.0, sh_z + 0.06), "spine", True)
    _bone("neck", (0.0, 0.0, sh_z + 0.06), (head_pt.x, head_pt.y, hz), "chest", True)
    _bone("head", (head_pt.x, head_pt.y, hz), (head_pt.x, head_pt.y, hz + 0.48), "neck", True)
    _bone("jaw", mouth_pt, mouth_pt + Vector((0.0, -0.14, -0.04)), "head")

    for s, sx in (("L", -1.0), ("R", 1.0)):
        _bone(f"shoulder_{s}", (0.0, 0.0, sh_z), sh_pts[s], "chest")
        _bone(f"upper_arm_{s}", sh_pts[s], el_pts[s], f"shoulder_{s}", True)
        _bone(f"forearm_{s}", el_pts[s], hd_pts[s], f"upper_arm_{s}", True)
        _bone(f"hand_{s}", hd_pts[s], hd_pts[s] + Vector((0.0, 0.0, -0.18)), f"forearm_{s}", True)
        _bone(f"thigh_{s}", (sx * 0.16, 0.0, min(0.85, sh_z * 0.45)), (sx * 0.16, 0.0, 0.45), "pelvis")
        _bone(f"shin_{s}", (sx * 0.16, 0.0, 0.45), (sx * 0.16, 0.0, 0.08), f"thigh_{s}", True)
        _bone(f"foot_{s}", (sx * 0.16, 0.0, 0.08), (sx * 0.16, -0.16, 0.04), f"shin_{s}", True)

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

    # Parenteia os controles originais aos ossos mantendo posição mundial exata
    _bind_to_bone(p["body"], arm_obj, "spine")
    _bind_to_bone(p["head"], arm_obj, "head")
    _bind_to_bone(p["mouth"], arm_obj, "jaw")
    for s in ("L", "R"):
        _bind_to_bone(p["shoulders"][s], arm_obj, f"upper_arm_{s}")
        _bind_to_bone(p["elbows"][s], arm_obj, f"forearm_{s}")

    p["armature"] = arm_obj
    p["rig"] = arm_obj
    return p


def _key_bone(p, bone_name, prop, frame, value):
    arm = p.get("armature")
    if arm is None or bone_name not in arm.pose.bones:
        return
    pb = arm.pose.bones[bone_name]
    if prop == "rotation_euler":
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = value
    elif prop == "location":
        pb.location = value
    elif prop == "scale":
        pb.scale = value
    pb.keyframe_insert(prop, frame=int(frame))
    _ease(arm)


def set_pose(p, pose="down", frame=None):
    for side in ("L", "R"):
        sh_rot, el_rot = _arm_pose(p, side, pose)
        for obj, val in ((p["shoulders"][side], sh_rot), (p["elbows"][side], el_rot)):
            obj.rotation_euler = val
            if frame is not None:
                obj.keyframe_insert("rotation_euler", frame=frame)


def set_expression(p, expr="neutral", frame=None):
    m = p["mouth"]
    table = {
        "neutral": (1.0, 1, 1.0),
        "smile": (1.5, 1, 1.2),
        "tired": (1.5, 1, 2.6),
        "surprised": (1.1, 1, 3.2),
        "sad": (0.9, 1, 0.7),
    }
    if expr not in table:
        raise ValueError("expressão desconhecida: %s" % expr)
    base = p.get("mouth_base", (1, 1, 1))
    sc = table[expr]
    m.scale = tuple(a * b for a, b in zip(base, sc))
    m.rotation_euler = (0, 0, 0)
    curved = expr == "smile" and bool(p.get("smile"))
    states = [(m, curved)] + [(o, not curved) for o in p.get("smile", [])]
    for o, hidden in states:
        o.hide_render = hidden
        o.hide_viewport = hidden
        if frame is not None:
            o.keyframe_insert("hide_render", frame=frame)
            o.keyframe_insert("hide_viewport", frame=frame)
    if frame is not None:
        m.keyframe_insert("scale", frame=frame)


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
            if fc.data_path in ("hide_render", "hide_viewport"):
                kp.interpolation = "CONSTANT"
            else:
                kp.interpolation = "BEZIER"
                kp.easing = "AUTO"


def _key(obj, path, frame, value, index=-1):
    if index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)
    _ease(obj)


def animate_idle(p, f0, f1, period=48, amp=0.018):
    """Respiração esquelética suave em cadeia (spine -> chest -> head -> shoulders)."""
    arm = p.get("armature")
    if arm is None:
        return
    f = f0
    k = 0
    step = max(6, period // 2)
    while f <= f1:
        up = (k % 2 == 1)
        s = 1.0 + (amp if up else 0.0)
        _key_bone(p, "spine", "scale", f, (1.0, 1.0, s))
        _key_bone(p, "chest", "rotation_euler", f, (math.radians(-1.8 if up else 0.6), 0.0, math.radians(1.2 if up else -1.2)))
        ft = min(f1, f + 3)
        _key_bone(p, "head", "rotation_euler", ft, (math.radians(1.4 if up else -0.5), 0.0, math.radians(-1.0 if up else 1.0)))
        for side, sx in (("L", -1.0), ("R", 1.0)):
            _key_bone(p, f"shoulder_{side}", "rotation_euler", min(f1, f + 2), (0.0, 0.0, math.radians(sx * (2.0 if up else 0.0))))
        f += step
        k += 1
    _key_bone(p, "spine", "scale", f1, (1.0, 1.0, 1.0))


def animate_blink(p, frames, dur=4):
    for f in frames:
        for lid in p["lids"]:
            _key(lid, "scale", f, (1.0, 1.0, 1.0))
            _key(lid, "scale", f + dur // 2, (1.0, 1.0, 0.08))
            _key(lid, "scale", f + dur, (1.0, 1.0, 1.0))


def animate_head_turn(p, f0, f1, yaw_deg=12.0, pitch_deg=0.0):
    """Vira pescoço e cabeça com follow-through via Armature."""
    mid = (f0 + f1) // 2
    _key_bone(p, "neck", "rotation_euler", f0, (0.0, 0.0, 0.0))
    _key_bone(p, "neck", "rotation_euler", mid, (math.radians(pitch_deg * 0.35), 0.0, math.radians(yaw_deg * 0.35)))
    _key_bone(p, "neck", "rotation_euler", f1, (0.0, 0.0, 0.0))
    _key_bone(p, "head", "rotation_euler", f0, (0.0, 0.0, 0.0))
    _key_bone(p, "head", "rotation_euler", min(f1, mid + 2), (math.radians(pitch_deg * 0.65), 0.0, math.radians(yaw_deg * 0.65)))
    _key_bone(p, "head", "rotation_euler", f1, (0.0, 0.0, 0.0))


def animate_nod(p, f0, f1, pitch_deg=10.0):
    mid = (f0 + f1) // 2
    _key_bone(p, "neck", "rotation_euler", f0, (0.0, 0.0, 0.0))
    _key_bone(p, "neck", "rotation_euler", mid, (math.radians(pitch_deg * 0.35), 0.0, 0.0))
    _key_bone(p, "neck", "rotation_euler", f1, (0.0, 0.0, 0.0))
    _key_bone(p, "head", "rotation_euler", f0, (0.0, 0.0, 0.0))
    _key_bone(p, "head", "rotation_euler", min(f1, mid + 2), (math.radians(pitch_deg * 0.65), 0.0, 0.0))
    _key_bone(p, "head", "rotation_euler", f1, (0.0, 0.0, 0.0))


def animate_wave(p, side, f0, f1, cycles=2, amp_deg=14.0):
    """Aceno esquelético para fora do corpo com ombro, braço, antebraço e tronco."""
    sx = -1.0 if side == "L" else 1.0
    rise = f0 + max(6, (f1 - f0) // 4)
    fall = f1 - max(6, (f1 - f0) // 4)
    _key_bone(p, "chest", "rotation_euler", f0, (0.0, 0.0, 0.0))
    _key_bone(p, "chest", "rotation_euler", rise, (0.0, math.radians(-sx * 4.0), math.radians(-sx * 5.0)))
    _key_bone(p, "chest", "rotation_euler", f1, (0.0, 0.0, 0.0))

    _key_bone(p, f"shoulder_{side}", "rotation_euler", f0, (0.0, 0.0, 0.0))
    _key_bone(p, f"shoulder_{side}", "rotation_euler", rise, (0.0, 0.0, math.radians(-sx * 16.0)))
    _key_bone(p, f"shoulder_{side}", "rotation_euler", fall, (0.0, 0.0, math.radians(-sx * 16.0)))
    _key_bone(p, f"shoulder_{side}", "rotation_euler", f1, (0.0, 0.0, 0.0))

    _key_bone(p, f"upper_arm_{side}", "rotation_euler", f0, (0.0, 0.0, 0.0))
    _key_bone(p, f"upper_arm_{side}", "rotation_euler", rise, (math.radians(-10.0), 0.0, math.radians(-sx * 68.0)))
    _key_bone(p, f"upper_arm_{side}", "rotation_euler", fall, (math.radians(-10.0), 0.0, math.radians(-sx * 68.0)))
    _key_bone(p, f"upper_arm_{side}", "rotation_euler", f1, (0.0, 0.0, 0.0))

    _key_bone(p, f"forearm_{side}", "rotation_euler", f0, (0.0, 0.0, 0.0))
    n = max(1, cycles * 2)
    amp = min(abs(amp_deg), 20.0)
    for i in range(n + 1):
        f = rise + int((fall - rise) * i / n)
        a = amp * (1.0 if i % 2 else -1.0) if 0 < i < n else 0.0
        _key_bone(p, f"forearm_{side}", "rotation_euler", f, (0.0, 0.0, math.radians(-sx * (54.0 + a))))
    _key_bone(p, f"forearm_{side}", "rotation_euler", f1, (0.0, 0.0, 0.0))


def animate_arm_to(p, side, f0, f1, pose="point"):
    """Move o braço para uma pose expressiva via ossos da Armature com acompanhamento do tronco."""
    sx = -1.0 if side == "L" else 1.0
    presets = {
        "down": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "point": ((0.0, 0.0, -sx * 10.0), (-62.0, 0.0, -sx * 18.0), (-24.0, 0.0, 0.0)),
        "up": ((0.0, 0.0, -sx * 18.0), (-14.0, 0.0, -sx * 125.0), (0.0, 0.0, -sx * 16.0)),
        "chest": ((0.0, 0.0, sx * 6.0), (-42.0, 0.0, sx * 18.0), (-48.0, 0.0, sx * 24.0)),
        "hips": ((0.0, 0.0, -sx * 8.0), (10.0, 0.0, -sx * 36.0), (16.0, 0.0, sx * 48.0)),
        "wave": ((0.0, 0.0, -sx * 16.0), (-10.0, 0.0, -sx * 68.0), (0.0, 0.0, -sx * 54.0)),
        "rope": ((0.0, 0.0, -sx * 6.0), (-24.0, 0.0, -sx * 28.0), (-36.0, 0.0, 0.0)),
    }
    sh_d, ua_d, fa_d = presets.get(pose, presets["point"])
    for bname, deg in ((f"shoulder_{side}", sh_d), (f"upper_arm_{side}", ua_d), (f"forearm_{side}", fa_d)):
        pb = p["armature"].pose.bones[bname]
        _key_bone(p, bname, "rotation_euler", f0, tuple(pb.rotation_euler))
        _key_bone(p, bname, "rotation_euler", f1, tuple(math.radians(a) for a in deg))
    _key_bone(p, "chest", "rotation_euler", f0, tuple(p["armature"].pose.bones["chest"].rotation_euler))
    _key_bone(p, "chest", "rotation_euler", f1, (math.radians(-3.0 if pose != "down" else 0.0), 0.0, math.radians(-sx * 6.0 if pose != "down" else 0.0)))


def animate_hop(p, f0, f1, height=0.22, period=18):
    """Salto esquelético com antecipação na pelve, braços e follow-through na cabeça."""
    for f in range(f0, f1 + 1, max(3, period // 4)):
        ph = (f - f0) * (2.0 * math.pi / max(6, period))
        hop = max(0.0, math.sin(ph))
        antic = min(0.0, math.sin(ph))
        _key_bone(p, "pelvis", "location", f, (0.0, 0.0, height * hop + 0.05 * antic))
        _key_bone(p, "spine", "rotation_euler", f, (math.radians(-5.0 * hop + 6.0 * antic), 0.0, 0.0))
        _key_bone(p, "head", "rotation_euler", min(f1, f + 2), (math.radians(-6.0 * hop + 4.0 * antic), 0.0, 0.0))
        for side, sx in (("L", -1.0), ("R", 1.0)):
            _key_bone(p, f"upper_arm_{side}", "rotation_euler", f, (0.0, 0.0, math.radians(-sx * (18.0 + 48.0 * hop))))


def animate_shout_desperate(p, f0, f1):
    """Atuação de CTA gritado/assustado/desesperado via Armature (mãos erguidas, tronco inclinado, boca aberta)."""
    set_expression(p, "neutral", frame=f0)
    m = p["mouth"]
    base = p.get("mouth_base", (1, 1, 1))
    _key(m, "scale", f0, (base[0] * 0.65, base[1], base[2] * 1.35))
    span = max(12, f1 - f0)
    hit = f0 + max(5, span // 6)
    _key_bone(p, "pelvis", "location", f0, (0.0, 0.0, 0.0))
    _key_bone(p, "pelvis", "location", hit, (0.0, -0.06, 0.04))
    _key_bone(p, "spine", "rotation_euler", f0, (0.0, 0.0, 0.0))
    _key_bone(p, "spine", "rotation_euler", hit, (math.radians(14.0), 0.0, 0.0))
    _key_bone(p, "chest", "rotation_euler", hit, (math.radians(10.0), 0.0, 0.0))
    _key_bone(p, "neck", "rotation_euler", hit, (math.radians(-10.0), 0.0, 0.0))
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _key_bone(p, f"shoulder_{side}", "rotation_euler", f0, (0.0, 0.0, 0.0))
        _key_bone(p, f"shoulder_{side}", "rotation_euler", hit, (0.0, 0.0, math.radians(-sx * 22.0)))
        _key_bone(p, f"upper_arm_{side}", "rotation_euler", f0, (0.0, 0.0, 0.0))
        _key_bone(p, f"upper_arm_{side}", "rotation_euler", hit, (math.radians(-45.0), 0.0, math.radians(-sx * 95.0)))
        _key_bone(p, f"forearm_{side}", "rotation_euler", f0, (0.0, 0.0, 0.0))
        _key_bone(p, f"forearm_{side}", "rotation_euler", hit, (math.radians(-30.0), 0.0, math.radians(-sx * 38.0)))
    for f in range(hit, f1 + 1, 6):
        ph = math.sin((f - hit) * 0.9)
        _key_bone(p, "head", "rotation_euler", f, (math.radians(-8.0 + 7.0 * ph), math.radians(5.0 * ph), math.radians(6.0 * math.cos((f - hit) * 0.6))))
        _key_bone(p, "jaw", "rotation_euler", f, (math.radians(5.0 + 6.0 * abs(ph)), 0.0, 0.0))
        _key_bone(p, "chest", "rotation_euler", f, (math.radians(10.0 + 4.0 * ph), 0.0, math.radians(3.5 * ph)))
        for side, sx in (("L", -1.0), ("R", 1.0)):
            _key_bone(p, f"forearm_{side}", "rotation_euler", f, (math.radians(-30.0 + 10.0 * ph), 0.0, math.radians(-sx * (38.0 + 12.0 * ph))))


def animate_pop_in(p, frame, dur=6):
    """Entrada original: escala pequena até a escala final, com easing."""
    r = p["root"]
    final = tuple(r.scale)
    r.scale = (0.001, 0.001, 0.001)
    C.key(r, "scale", max(1, frame - 1), (0.001, 0.001, 0.001))
    C.key(r, "scale", frame + dur, final, ease=True)


def setup_bonequinho_lighting(target=(0, 0, 1.6), scale=1.0):
    """Cor e luz originais: Cycles, transformação Standard e três áreas + sol macio."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 1
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.denoising_prefilter = "ACCURATE"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    C.sky_world(*_CORDA.ROOM_SKY)
    return C.studio_lights(target=target, scale=scale)


def build_bonequinho_living_room(x=0.0):
    """Sala original colorida da corda-pular, em massinha limpa."""
    M = dict(
        wall=C.clay("wall", (0.72, 0.86, 0.98), rough=0.9),
        sofa=C.clay("sofa", (0.20, 0.62, 0.66), rough=0.9),
        rug=C.clay("rug", (0.98, 0.80, 0.30), rough=0.95),
        pot=C.clay("pot", (0.92, 0.45, 0.30), rough=0.8),
        leaf=C.clay("leaf", (0.25, 0.68, 0.38), rough=0.85),
        frame_=C.clay("frame_", (0.98, 0.98, 0.97), rough=0.6),
        sky_w=C.clay("sky_w", (0.55, 0.80, 1.0), rough=0.6, emission=0.6),
    )
    C.floor(color=(0.86, 0.66, 0.46), z=0.0)
    _CORDA.living_room(M, x=x)
    return M


def setup_bonequinho_scene(frames=90, fps=30, res=(720, 1280), samples=6, living_room=True,
                           target=(0, 0, 1.6), light_scale=1.0):
    """Cria uma cena nova com o visual original. No RunPod, o executor seleciona a GPU."""
    sc = C.new_scene(frames, fps=fps, res=res, samples=samples, engine="CYCLES")
    setup_bonequinho_lighting(target=target, scale=light_scale)
    if living_room:
        build_bonequinho_living_room()
    return sc
