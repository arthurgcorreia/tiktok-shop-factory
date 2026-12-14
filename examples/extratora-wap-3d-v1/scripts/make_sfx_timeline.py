# gera audio/sfx_timeline.json (SFX v3 padrao-v3) a partir de timeline.json + blender/events + overlay do compose.py
import json, sys, subprocess, os, glob
sys.argv = ['x']; sys.path.insert(0, os.path.dirname(__file__))
import compose as K
R = K.ROOT; A = R + '/audio'
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', A + '/vo.wav', '-af', 'adelay=%d|%d,apad=whole_dur=%.2f' % (K.OFF * 1000, K.OFF * 1000, K.DUR), '-ar', '48000', A + '/vo_offset.wav'], check=True)
words = [dict(text=w['text'], start=round(w['start'] + K.OFF, 3), end=round(w['end'] + K.OFF, 3)) for w in K.words]
cuts = sorted(K.TL['cuts'] + K.TL['innerCuts'])
ev = [dict(type='hook', t=0.05, levelDb=-3, source='ding no gancho (QA v2: +7 dB para medir -10 sob a voz)'),
      dict(type='reveal', t=22.40, levelDb=-4, source='sucção começa: água suja sobe (momento satisfatório)'),
      dict(type='reveal', t=42.83, levelDb=-4, source='produto real entra'),
      dict(type='proof', t=45.44, source='+5 mil vendidos'),
      dict(type='price', word='preço', source='tá com um preço bom'),
      dict(type='cta', t=53.75, source='EXTRATORA WAP AQUI + seta')]
vis = []
for c in K.TL['cuts']: vis.append(dict(type='transition', t=c, label='corte de cena'))
for f in sorted(glob.glob(R + '/blender/events/*.json')):
    for e in json.load(open(f)):
        e = dict(e); e['label'] = '%s: %s' % (e.pop('shot'), e.get('label'))
        if e['type'] == 'cut': e['type'] = 'transition'
        if e['type'] == 'transition' and any(abs(e['t'] - v['t']) < 0.05 and v['type'] == 'transition' for v in vis): continue
        vis.append(e)
vis.append(dict(type='text_pop', t=0.10, label='título "como funciona a extratora?"'))
for (t0, t1, txt, st, em, pos) in K.PILLS:
    if txt in ('EXTRATORA WAP AQUI', '+5 mil vendidos'): continue
    vis.append(dict(type='appear', t=t0, label='pílula: ' + txt))
for (t0, t1, e, kw, pos) in K.ICONS:
    vis.append(dict(type='appear', t=t0, label='ícone ' + e))
vis.append(dict(type='slide_in', t=K.ARROW_T0, label='seta pro canto inferior esquerdo'))
# trens: golpes repetidos do mesmo shot viram 1 evento (count/every) — trem conta 1 na densidade
strokes = [v for v in vis if v['type'] == 'stroke']; vis = [v for v in vis if v['type'] != 'stroke']
by = {}
for v in strokes: by.setdefault(v['label'].split(':')[0], []).append(v['t'])
for sh, ts in by.items():
    ts = sorted(ts); every = round((ts[-1] - ts[0]) / max(1, len(ts) - 1), 3) if len(ts) > 1 else 0.3
    vis.append(dict(type='stroke', t=ts[0], count=len(ts), every=max(0.07, every), label='%s: golpes repetidos (%d)' % (sh, len(ts))))
# eventos do mesmo tipo a < 0,12 s viram um só (mesmo momento visual)
vis.sort(key=lambda v: v['t']); merged = []
for v in vis:
    m = next((u for u in merged if u['type'] == v['type'] and abs(u['t'] - v['t']) < 0.12), None)
    if m: m['label'] += ' + ' + v['label']
    else: merged.append(v)
vis = merged
# push de câmera que começa junto com o corte = o mesmo momento visual (o whoosh do corte cobre os dois)
tr = [v['t'] for v in vis if v['type'] == 'transition']
vis = [v for v in vis if not (v['type'] in ('zoom_in', 'zoom_out', 'camera_move') and any(abs(v['t'] - c) < 0.12 for c in tr))]
# pílula do topo que entra junto com a troca de cena faz parte do corte (mesmo frame): o whoosh do corte cobre
vis = [v for v in vis if not (v['type'] == 'appear' and v['label'].startswith('pílula') and any(0 <= v['t'] - c < 0.12 for c in tr))]
# mesmo objeto/momento: textura contínua que começa junto com partículas/encolher do mesmo shot, giro junto com o surgimento
def same_moment(v, types):
    return any(u is not v and u['type'] in types and abs(u['t'] - v['t']) < 0.12 and u['label'].split(':')[0] == v['label'].split(':')[0] for u in vis)
vis = [v for v in vis if not (v['type'] == 'loop' and same_moment(v, ('particles', 'shrink'))) and not (v['type'] == 'rotate' and same_moment(v, ('grow',)))]
# eventos de objeto (slide/rotate/grow/appear de ícone) no MESMO frame de um corte = o mesmo momento visual: o whoosh do corte cobre
vis = [v for v in vis if not (v['type'] in ('slide_in', 'rotate', 'grow', 'appear', 'particles', 'impact') and any(abs(v['t'] - c) < 0.12 for c in tr) and v['label'].split(':')[0] != 'pílula')]
# vácuo: brilho junto com a pílula do mesmo instante
vis = [v for v in vis if not (v['type'] == 'grow' and 'brilho do vácuo' in v['label'])]
# legenda: text_pop só onde não há outro evento por perto (preenche respiros)
for (t0, t1, txt, _) in K.caps:
    if all(abs(t0 - v['t']) > 1.0 for v in vis):
        vis.append(dict(type='text_pop', t=round(t0, 3), label='legenda: ' + txt))
# ajustes de nível/tempo medidos pelo audio-qa (ouvido do pipeline): (t aprox, tipo, delta dB no nível padrão, deslocamento s)
DEF = dict(transition=-12, grow=-11, slide_in=-12, appear=-15, loop=-14, zoom_in=-11)
ADJ = [(6.167, 'transition', +11, 0), (13.067, 'transition', +7.3, 0), (29.767, 'transition', +8, 0), (33.75, 'transition', +4, 0), (55.85, 'transition', -2, 0), (36.133, 'transition', +5, 0), (31.817, 'transition', +3, +0.1),
       (15.9, 'slide_in', -4, 0), (12.7, 'appear', +8, 0), (43.3, 'appear', +6, 0), (55.85, 'appear', +12, 0), (36.2, 'loop', +6, 0)]
for (ta, ty, dd, sh_) in ADJ:
    m = [v for v in vis if v['type'] == ty and abs(v['t'] - ta) < 0.15]
    if not m: vis.append(dict(type=ty, t=ta + sh_, label='ajuste audio-qa', levelDb=DEF[ty] + dd)); continue
    m[0]['levelDb'] = DEF[ty] + dd; m[0]['t'] = round(m[0]['t'] + sh_, 3)
vis.append(dict(type='zoom_in', t=8.1, label='push (motion-scan)', levelDb=-4))
vis.append(dict(type='zoom_in', t=8.7, label='push (motion-scan)', levelDb=-17, file='transition/zoomin-windy-swoosh-ov6.wav'))
vis.append(dict(type='zoom_in', t=10.1, label='push (motion-scan)', levelDb=-1))
for (ta, ty, lv) in ((56.0, 'appear', -4),):
    if not any(v['type'] == ty and abs(v['t'] - ta) < 0.08 for v in vis): vis.append(dict(type=ty, t=ta, label='aparição (motion-scan)', levelDb=lv))
vis.sort(key=lambda v: v['t'])
tl = dict(fps=30, duration=K.DUR, sfxProfile='padrao-v3', voice=A + '/vo_offset.wav', words=words, cuts=K.TL['cuts'],
          events=sorted(ev, key=lambda e: e.get('t', 52.9)), visualEvents=vis)
json.dump(tl, open(A + '/sfx_timeline.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(ev), 'eventos semânticos;', len(vis), 'visualEvents', dict(Counter(v['type'] for v in vis)))
