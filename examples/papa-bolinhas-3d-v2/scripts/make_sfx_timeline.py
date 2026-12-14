# gera audio/sfx_timeline.json (formato do tools/sfx-place.py) a partir de timeline.json + pílulas/ícones do compose.py
import json, sys, subprocess, os
sys.argv = ['x']; sys.path.insert(0, os.path.dirname(__file__))
import compose as K
R = K.ROOT; A = R + '/audio'
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', A + '/vo.wav', '-af', 'adelay=%d|%d' % (K.OFF * 1000, K.OFF * 1000), '-ar', '48000', A + '/vo_offset.wav'], check=True)
m = K.PIPE + '/music/lofi-bed-v1.mp3'
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', m, '-i', m, '-filter_complex', '[0:a][1:a]acrossfade=d=2.5,atrim=0:%.2f' % K.DUR, '-ar', '48000', A + '/music_loop.wav'], check=True)
words = []
for w in json.load(open(A + '/tx/transcript.json')):
    t = K.FIX.get(w['text'], w['text'])
    words.append(dict(text=t, start=round(w['start'] + K.OFF, 3), end=round(w['end'] + K.OFF, 3)))
ev = [dict(type='hook', t=0.05, levelDb=-3, source='ding no gancho (QA: compensado +7 dB para medir -10 sob a voz)')]
ev += [dict(type='cut', t=c) for c in K.TL['cuts']]
for (t0, t1, txt, st, em, pos) in K.PILLS:
    if txt in ('PAPA BOLINHAS AQUI', '+30 mil vendidos'): continue
    ev.append(dict(type='popup', t=t0, source='pílula: ' + txt))
for (t0, t1, e, kw, pos) in K.ICONS: ev.append(dict(type='popup', t=t0, source='ícone ' + e, **({'levelDb': -7} if abs(t0 - 30.05) < 0.01 else {})))
ev += [dict(type='whir', t=12.80, source='lâmina girando'), dict(type='reveal', t=17.80, levelDb=-4, source='lâmina corta a bolinha (brilho/flash)'),
       dict(type='suction', t=18.50, source='fiapo sugado pro compartimento'), dict(type='squish', t=7.85, source='bolinha se forma'),
       dict(type='click', t=42.95, source='liga'), dict(type='reveal', t=44.95, source='blusa lisinha'),
       dict(type='proof', t=45.90, source='+30 mil vendidos'), dict(type='price', word='baratinho', source='tá baratinho'),
       dict(type='cta', t=48.45, source='PAPA BOLINHAS AQUI + seta')]
tl = dict(fps=30, duration=K.DUR, voice=A + '/vo_offset.wav', music=A + '/music_loop.wav', words=words, events=sorted(ev, key=lambda e: e.get('t', 47.7)))
json.dump(tl, open(A + '/sfx_timeline.json', 'w'), ensure_ascii=False, indent=1)
print(len(ev), 'eventos')
