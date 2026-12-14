"""Composição final do papa-bolinhas-3d-v2: frames 3D (Blender) + overlay 2D + áudio (voz, música, SFX padrao-v1).
python compose.py video | audio | still T [T...] | cover
"""
import sys, json, os, subprocess, math
sys.path.insert(0, '/workspace/tiktok-shop-pipeline/blender')
from PIL import Image, ImageFilter
import overlay_lib as O

ROOT = '/workspace/tiktok-shop-videos/papa-bolinhas-3d-v2'
PIPE = '/workspace/tiktok-shop-pipeline'
TL = json.load(open(ROOT + '/timeline.json'))
FPS = TL['fps']; OFF = TL['voOffset']; DUR = TL['duration']; NFR = round(DUR * FPS)

# ---------------- legendas (palavra a palavra, corrigidas)
FIX = {'papabolinhas?': 'papa bolinhas', 'papabolinhas': 'papa bolinhas', 'esvazi': 'esvazia', 'Toquem': 'toca em', 'tylsa': 'qual roupa'}
words = json.load(open(ROOT + '/audio/tx/transcript.json'))
caps = []
for i, w in enumerate(words):
    t = FIX.get(w['text'], w['text']).strip('.,!?:;').lower()
    if t == 'usb': t = 'USB'
    caps.append([w['start'] + OFF, (words[i + 1]['start'] + OFF) if i + 1 < len(words) else DUR - 0.5, t, w['end'] + OFF])
for c in caps:  # não segurar legenda em pausa longa
    c[1] = min(c[1], c[3] + 0.35)
caps = [c for c in caps if c[0] >= 2.1]

S1, S2 = (540, 330), (540, 448)
PILLS = [  # t0, t1, texto, estilo, emoji, posição
    (2.30, 4.15, 'bolinha na blusa', 'white', '🧶', S1),
    (4.20, 9.45, '1 · atrito', 'blue', '🔥', S1),
    (6.95, 8.15, 'fibras soltas', 'white', '🧵', S2),
    (8.15, 9.45, 'viram bolinha', 'white', '⚪', S2),
    (9.50, 12.40, '2 · telinha', 'blue', '🔘', S1),
    (11.00, 12.40, 'cheia de furinhos', 'white', None, S2),
    (12.45, 15.50, '3 · lâmina', 'blue', '🌀', S1),
    (14.40, 15.50, 'gira rápido', 'white', '⚡', S2),
    (15.55, 18.15, '4 · corta', 'blue', '✂️', S1),
    (17.80, 20.65, 'cortou', 'white', '✅', S2),
    (18.20, 20.65, '5 · compartimento', 'blue', '📦', S1),
    (20.70, 23.60, 'estraga o tecido?', 'orange', '🤔', S1),
    (23.65, 25.00, 'mito', 'red', '❌', S1),
    (25.00, 28.10, 'não estraga', 'green', '✅', S1),
    (26.30, 28.10, 'só corta o que tá pra fora', 'white', '✂️', S2),
    (28.15, 31.05, 'puxar com a mão', 'red', '❌', S1),
    (31.10, 34.25, 'arranca mais fibra', 'red', '❌', S1),
    (32.95, 34.25, 'volta pior', 'white', '😩', S2),
    (34.30, 39.85, 'dica', 'yellow', '💡', S1),
    (35.35, 36.50, 'estica a roupa', 'white', None, S2),
    (36.50, 37.50, 'passa de leve', 'white', None, S2),
    (37.60, 39.85, 'esvazia sempre', 'white', '🗑️', S2),
    (40.45, 42.90, 'sem fio', 'blue', '🔋', S1),
    (41.40, 42.90, 'recarrega no USB', 'white', '🔌', S2),
    (42.95, 43.55, 'liga', 'white', '✅', S1),
    (43.55, 44.95, 'passa', 'white', '✅', S1),
    (44.95, 45.85, 'lisinha', 'green', '✨', S1),
    (45.90, 48.40, '+30 mil vendidos', 'yellow', '🔥', S1),
    (47.65, 48.40, 'baratinho', 'green', '💵', S2),
    (48.45, 54.70, 'PAPA BOLINHAS AQUI', 'green', '👇', S1),
    (50.35, 54.70, 'comenta aí', 'white', '💬', S2),
]
ICONS = [  # t0, t1, emoji, kwargs, posição
    (6.95, 9.40, '🧶', {}, (860, 640)),
    (21.10, 23.55, '❓', {}, (540, 680)),
    (24.20, 26.20, '🧶', {'check': True}, (540, 690)),
    (30.05, 31.00, '🪒', {'cross': True}, (540, 690)),
    (34.35, 35.30, '💡', {}, (540, 690)),
]
STILLS = set()  # v2: proibido still com zoom; todo shot tem movimento real a 30 fps
TITLE = (0.0, 2.12, ['como funciona o', 'papa bolinhas?'])
ARROW_T0 = 48.65

def shot_frame(g):
    for s in TL['shots']:
        a = round(s['start'] * FPS); b = a + s['frames']
        if a <= g < b: return s['id'], g - a + 1
    s = TL['shots'][-1]; return s['id'], s['frames']

def base_frame(g):
    sid, lf = shot_frame(g)
    zoom = 1.0
    if sid in STILLS:  # shot de movimento simples: 1 still renderizado + push-in (zoom linear)
        sh = next(x for x in TL['shots'] if x['id'] == sid); zoom = 1.0 + 0.10 * (lf - 1) / max(1, sh['frames'] - 1); lf = 1
    for k in [lf - i for i in range(0, lf)] + [lf + i for i in range(1, 12)]:  # frames renderizados com passo: repete o anterior
        p = '%s/frames/%s/f_%04d.png' % (ROOT, sid, k)
        if os.path.exists(p): break
    im = Image.open(p).convert('RGB')
    if im.size != (1080, 1920):
        if zoom > 1.0:
            w, h = im.size; cw, ch = w / zoom, h / zoom; im = im.crop(((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2))
        im = im.resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=45, threshold=2))
    return im.convert('RGBA')

def overlay(im, t):
    if TITLE[0] <= t < TITLE[1]:
        O._paste_scaled(im, O.title_layer(TITLE[2], 100), 540, 520, O.pop_scale(t - TITLE[0] + 0.05, 0.2))
    for (t0, t1, e, kw, pos) in ICONS:
        if t0 <= t < t1: O.draw_icon(im, e, t - t0, pos[0], pos[1], **kw)
    for (t0, t1, txt, st, em, pos) in PILLS:
        if t0 <= t < t1: O.draw_pill(im, txt, st, em, t - t0, pos[0], pos[1], t_out=t1 - t)
    if t >= ARROW_T0: O.draw_arrow(im, t - ARROW_T0)
    for (t0, t1, txt, _) in caps:
        if t0 <= t < t1: O.draw_caption(im, txt, t - t0); break
    return im

def video():
    out = ROOT + '/build-tmp/video_noaudio.mp4'; os.makedirs(os.path.dirname(out), exist_ok=True)
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for g in range(NFR):
        im = overlay(base_frame(g), g / FPS)
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); p.wait(); print('video ok', out)

def still(ts):
    os.makedirs(ROOT + '/qa/stills', exist_ok=True)
    for t in ts:
        g = min(NFR - 1, round(float(t) * FPS)); im = overlay(base_frame(g), g / FPS).convert('RGB')
        im.save('%s/qa/stills/t%05.2f.jpg' % (ROOT, g / FPS), quality=90)

# ---------------- áudio
SFX = PIPE + '/sound-library'
def sfx_events():
    ev = [(0.05, SFX + '/hook/hook-lampada-padrao-v1.wav', 0.40)]
    for c in TL['cuts']: ev.append((max(0, c - 0.12), SFX + '/transition/transition-swoosh-padrao-v1.wav', 0.25))
    last = -9
    for (t0, t1, txt, st, em, pos) in sorted(PILLS, key=lambda x: x[0]):
        if txt == 'PAPA BOLINHAS AQUI': continue
        if t0 - last >= 0.7 and all(abs(t0 - c) > 0.25 for c in TL['cuts']):
            ev.append((t0, SFX + '/cta/cta-plop-alt1.wav', 0.22)); last = t0
    for (t0, t1, e, kw, pos) in ICONS: ev.append((t0, SFX + '/cta/cta-plop-alt1.wav', 0.24))
    ev.append((17.80, SFX + '/reveal/reveal-sparkle-padrao-v1.wav', 0.40))
    ev.append((44.95, SFX + '/reveal/reveal-sparkle-padrao-v1.wav', 0.34))
    ev.append((47.65, SFX + '/notification/notification-chime-padrao-v1.wav', 0.32))
    ev.append((48.45, SFX + '/cta/cta-pop-click-padrao-v1.wav', 0.40))
    return sorted(ev)

def audio():
    ev = sfx_events(); tmp = ROOT + '/build-tmp'; os.makedirs(tmp, exist_ok=True)
    music = PIPE + '/music/lofi-bed-v1.mp3'
    inputs = ['-i', ROOT + '/audio/vo.wav', '-i', music, '-i', music]
    fc = ['[0:a]adelay=%d|%d,apad=whole_dur=%.2f[vo]' % (OFF * 1000, OFF * 1000, DUR),
          '[1:a][2:a]acrossfade=d=2.5,atrim=0:%.2f,volume=0.71,afade=t=in:d=1.2,afade=t=out:st=%.2f:d=1.8[mu]' % (DUR, DUR - 1.8)]
    labels = ['[vo]', '[mu]']
    for i, (t, f, v) in enumerate(ev):
        inputs += ['-i', f]; ms = int(t * 1000)
        fc.append('[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]' % (i + 3, v, ms, ms, i)); labels.append('[s%d]' % i)
    fc.append(''.join(labels) + 'amix=inputs=%d:normalize=0:duration=first,atrim=0:%.2f[mix]' % (len(labels), DUR))
    pre = tmp + '/mix_pre.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(fc), '-map', '[mix]', '-ar', '48000', pre], check=True)
    # master: ganho + limitador (voz tem pico alto; loudnorm linear ficava em -14,6) -> medido -14,2 LUFS, pico -1,6 dBFS
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', pre, '-af', 'volume=4.4dB,alimiter=limit=0.8:attack=2:release=60:level=false', '-ar', '48000', tmp + '/mix_final.wav'], check=True)
    json.dump([{'t': round(t, 2), 'file': os.path.relpath(f, PIPE), 'vol': v} for t, f, v in ev], open(ROOT + '/audio/sfx_events.json', 'w'), indent=1)
    print('audio ok', len(ev), 'sfx')

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'video': video()
    elif cmd == 'audio': audio()
    elif cmd == 'still': still(sys.argv[2:])
    elif cmd == 'cover':
        g = round(float(sys.argv[2]) * FPS); im = base_frame(g)
        O._paste_scaled(im, O.title_layer(['como funciona o', 'papa bolinhas?'], 112), 540, 560, 1.0)
        O._paste_scaled(im, O.pill_layer('+30 mil vendidos', 'yellow', '🔥', 50), 540, 300, 1.0)
        im.convert('RGB').save(ROOT + '/cover.jpg', quality=86, optimize=True, progressive=True); print('cover ok')
