"""Composição do extratora-wap-3d-v1: frames 3D (Blender/Cycles) + overlay 2D (Pillow).
python compose.py video | still T [T...] | cover T
"""
import sys, json, os, subprocess
sys.path.insert(0, '/workspace/tiktok-shop-pipeline/blender')
from PIL import Image, ImageFilter
import overlay_lib as O

ROOT = '/workspace/tiktok-shop-videos/extratora-wap-3d-v1'
PIPE = '/workspace/tiktok-shop-pipeline'
TL = json.load(open(ROOT + '/timeline.json'))
FPS = TL['fps']; OFF = TL['voOffset']; DUR = TL['duration']; NFR = round(DUR * FPS)

# ---------------- legendas (palavra a palavra, corrigidas para o que a voz fala)
FIX = {'esfra': 'esfrega', 'vácu': 'vácuo', 'VAP,': 'wap', 'VAP': 'wap', 'extrator': 'extratora', 'Toca': 'toca'}
raw = json.load(open(ROOT + '/audio/tx/transcript.json'))
words = []
i = 0
while i < len(raw):
    w = dict(raw[i]); t = FIX.get(w['text'], w['text'])
    nxt = raw[i + 1]['text'] if i + 1 < len(raw) else ''
    if t == 'para' and nxt in ('o', 'a'):
        t = 'pro' if nxt == 'o' else 'pra'; w['end'] = raw[i + 1]['end']; i += 1
    elif t == 'extratora' and nxt == 'a':
        w['end'] = raw[i + 1]['end']; i += 1
    w['text'] = t; words.append(w); i += 1
caps = []
for k, w in enumerate(words):
    t = w['text'].strip('.,!?:;').lower()
    if t == 'w3': t = 'W3'
    if t == 'wap': t = 'WAP'
    if t == '1450': t = '1450 W'
    if t == 'watts': continue
    nxt = (words[k + 1]['start'] + OFF) if k + 1 < len(words) else DUR - 0.5
    caps.append([w['start'] + OFF, nxt, t, w['end'] + OFF])
for c in caps: c[1] = min(c[1], c[3] + 0.35)
caps = [c for c in caps if c[0] >= 2.75]

S1, S2 = (540, 330), (540, 448)
PILLS = [  # t0, t1, texto, estilo, emoji, posição
    (2.85, 4.20, 'olha por dentro', 'white', '🛋️', S1),
    (4.30, 7.95, '1 · sujeira presa', 'blue', '🦠', S1),
    (5.83, 6.47, 'poeira', 'white', None, S2),
    (6.47, 7.19, 'suor', 'white', '💦', S2),
    (7.19, 7.95, 'gordura', 'white', '🍟', S2),
    (8.00, 9.65, 'pano só espalha', 'red', '❌', S1),
    (9.72, 11.55, '3 em 1', 'yellow', '✨', S1),
    (11.62, 14.70, '1 · borrifa', 'blue', '💧', S1),
    (12.75, 14.70, 'água + detergente', 'white', '⬇️', S2),
    (14.76, 17.55, '2 · esfrega', 'blue', '🧽', S1),
    (16.45, 17.55, 'solta a sujeira', 'white', None, S2),
    (17.62, 18.95, 'o segredo', 'yellow', '🤫', S1),
    (19.62, 22.40, 'motor 1450 W', 'blue', '⚡', S1),
    (21.50, 22.40, 'faz vácuo', 'white', '🌀', S2),
    (22.47, 25.90, '3 · puxa', 'blue', '💪', S1),
    (24.85, 25.90, 'tanque separado', 'white', '🗑️', S2),
    (25.95, 27.50, 'olha a cor!', 'orange', '😱', S1),
    (27.58, 29.75, 'dá mofo?', 'orange', '🤔', S1),
    (29.80, 30.55, 'mito', 'red', '❌', S1),
    (30.55, 33.75, 'não dá mofo', 'green', '✅', S1),
    (32.30, 33.75, 'fica só úmido', 'white', '💧', S2),
    (33.82, 36.15, 'jeito errado', 'red', '❌', S1),
    (35.00, 36.15, 'pano e balde', 'white', '🪣', S2),
    (36.22, 38.95, 'sujeira desce', 'red', '⬇️', S1),
    (38.10, 38.95, 'e fica lá', 'white', '😩', S2),
    (39.00, 42.80, 'dica', 'yellow', '💡', S1),
    (40.55, 41.55, 'só sucção', 'white', None, S2),
    (41.55, 42.80, 'bem devagar', 'white', '🐢', S2),
    (43.25, 45.45, 'Spot Cleaner W3', 'white', '✨', S1),
    (45.52, 47.85, '+5 mil vendidos', 'yellow', '🔥', S1),
    (46.95, 47.85, 'em 30 dias', 'white', None, S2),
    (47.85, 48.80, '1 · enche', 'blue', '💧', S1),
    (48.80, 49.60, '2 · borrifa', 'blue', '💦', S1),
    (49.60, 50.40, '3 · esfrega', 'blue', '🧽', S1),
    (50.40, 50.90, '4 · puxa', 'blue', '💪', S1),
    (51.00, 52.80, 'bico se limpa sozinho', 'green', '✨', S1),
    (52.85, 53.75, 'preço bom', 'green', '💵', S1),
    (53.75, 59.10, 'EXTRATORA WAP AQUI', 'green', '👇', S1),
    (55.85, 59.10, 'qual sofá você limparia?', 'white', '💬', S2),
]
ICONS = [  # t0, t1, emoji, kwargs, posição
    (8.30, 9.60, '🧽', {'cross': True}, (540, 690)),
    (26.35, 27.45, '🤢', {}, (860, 640)),
    (28.05, 29.70, '❓', {}, (540, 680)),
    (32.40, 33.70, '🛋️', {'check': True}, (540, 690)),
    (34.40, 36.10, '🪣', {'cross': True}, (540, 690)),
    (39.05, 40.50, '💡', {}, (540, 690)),
]
TITLE = (0.0, 2.75, ['como funciona a', 'extratora?'])
ARROW_T0 = 53.90

def shot_frame(g):
    for s in TL['shots']:
        a = round(s['start'] * FPS); b = a + s['frames']
        if a <= g < b: return s['id'], g - a + 1
    s = TL['shots'][-1]; return s['id'], s['frames']

def base_frame(g):
    sid, lf = shot_frame(g)
    p = None
    for k in [lf - i for i in range(0, lf)] + [lf + i for i in range(1, 12)]:
        q = '%s/frames/%s/f_%04d.png' % (ROOT, sid, k)
        if os.path.exists(q): p = q; break
    im = Image.open(p).convert('RGB')
    if im.size != (1080, 1920):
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

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'video': video()
    elif cmd == 'still': still(sys.argv[2:])
    elif cmd == 'cover':
        g = round(float(sys.argv[2]) * FPS); im = base_frame(g)
        O._paste_scaled(im, O.title_layer(['como funciona a', 'extratora?'], 112), 540, 560, 1.0)
        O._paste_scaled(im, O.pill_layer('+5 mil vendidos', 'yellow', '🔥', 50), 540, 300, 1.0)
        im.convert('RGB').save(ROOT + '/cover.jpg', quality=86, optimize=True, progressive=True); print('cover ok')
