"""overlay_lib — camada 2D do FORMATO_3D_PADRAO (legenda 1-2 palavras, balões/pílulas, ícones, seta pro carrinho, selo de vendidos).
Desenha com Pillow por cima dos frames 3D (1080x1920). Reutilizável para qualquer produto.
"""
import math
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
def _first(*cands):
    for c in cands:
        if c and _os.path.isfile(c): return c
    return cands[-1]
# Fontes: repo assets/fonts (Baloo 2 no git; Noto Color Emoji baixada pelo setup) > variável de ambiente > sistema
_FONTS = [_os.path.join(_HERE, '..', '..', 'assets', 'fonts'), _os.path.join(_HERE, '..', 'fonts'), _os.path.join(_HERE, 'fonts')]
FONT = _first(_os.environ.get('TSF_FONT'), *[_os.path.join(d, 'Baloo2-VariableFont_wght.ttf') for d in _FONTS],
              '/usr/share/fonts/truetype/sand-box/google/Baloo 2/Baloo2-VariableFont_wght.ttf')
EMOJI = _first(_os.environ.get('TSF_EMOJI_FONT'), *[_os.path.join(d, 'NotoColorEmoji.ttf') for d in _FONTS],
               '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', '/usr/share/fonts/noto/NotoColorEmoji.ttf')
NAVY = (27, 34, 64, 255)
COLORS = {  # fundo, texto
    'blue': ((62, 155, 242, 255), (255, 255, 255, 255)), 'white': ((255, 255, 255, 255), NAVY),
    'red': ((242, 86, 75, 255), (255, 255, 255, 255)), 'yellow': ((255, 201, 60, 255), NAVY),
    'green': ((45, 190, 108, 255), (255, 255, 255, 255)), 'orange': ((255, 138, 40, 255), (255, 255, 255, 255)),
}
_fc = {}
def font(size, weight='ExtraBold'):
    k = (size, weight)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size)
        try: f.set_variation_by_name(weight)
        except Exception: pass
        _fc[k] = f
    return _fc[k]
_ec = {}
def emoji_img(ch, size):
    k = (ch, size)
    if k not in _ec:
        f = ImageFont.truetype(EMOJI, 109)
        im = Image.new('RGBA', (160, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((80, 80), ch, font=f, embedded_color=True, anchor='mm')
        bb = im.getbbox() or (0, 0, 160, 160); im = im.crop(bb)
        s = size / max(im.size); _ec[k] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return _ec[k]

def pop_scale(t, dur=0.22):
    """0 -> 1.12 -> 1 (ease) em dur segundos."""
    if t <= 0: return 0.0
    if t >= dur: return 1.0
    u = t / dur
    return (u / 0.65) * 1.12 if u < 0.65 else 1.12 - 0.12 * ((u - 0.65) / 0.35)

def _paste_scaled(base, layer, cx, cy, s):
    if s <= 0.01: return
    if abs(s - 1) > 1e-3:
        layer = layer.resize((max(1, int(layer.width * s)), max(1, int(layer.height * s))), Image.BICUBIC)
    base.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))

_cache = {}
def caption_layer(text, size=104):
    k = ('cap', text, size)
    if k in _cache: return _cache[k]
    f = font(size); sw = max(8, size // 9)
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    bb = d0.textbbox((0, 0), text, font=f, stroke_width=sw)
    w, h = bb[2] - bb[0] + 30, bb[3] - bb[1] + 40
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((w / 2 + 3, h / 2 + 7), text, font=f, anchor='mm', fill=(10, 14, 30, 120), stroke_width=sw, stroke_fill=(10, 14, 30, 120))
    d.text((w / 2, h / 2), text, font=f, anchor='mm', fill=(255, 255, 255, 255), stroke_width=sw, stroke_fill=NAVY)
    _cache[k] = im; return im

def pill_layer(text, style='blue', emoji=None, size=48):
    k = ('pill', text, style, emoji, size)
    if k in _cache: return _cache[k]
    bg, fg = COLORS[style]; f = font(size, 'ExtraBold')
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1))); bb = d0.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], size
    e = emoji_img(emoji, int(size * 0.95)) if emoji else None
    pad = int(size * 0.55); gap = int(size * 0.25) if e else 0
    w = tw + 2 * pad + (e.width + gap if e else 0); h = int(size * 1.55)
    im = Image.new('RGBA', (w + 12, h + 14), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 10, w + 6, h + 10), radius=h // 2, fill=(0, 0, 0, 45))
    d.rounded_rectangle((6, 4, w + 6, h + 4), radius=h // 2, fill=bg)
    d.text((6 + pad, 4 + h / 2), text, font=f, anchor='lm', fill=fg)
    if e: im.alpha_composite(e, (6 + pad + tw + gap, int(4 + h / 2 - e.height / 2)))
    _cache[k] = im; return im

def icon_layer(emoji, ring='blue', r=105, cross=False, check=False):
    k = ('icon', emoji, ring, r, cross, check)
    if k in _cache: return _cache[k]
    s = 2 * r + 30; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s / 2
    d.ellipse((c - r + 4, c - r + 10, c + r + 4, c + r + 10), fill=(0, 0, 0, 50))
    d.ellipse((c - r, c - r, c + r, c + r), fill=(255, 255, 255, 255), outline=NAVY, width=7)
    e = emoji_img(emoji, int(r * 1.15)); im.alpha_composite(e, (int(c - e.width / 2), int(c - e.height / 2)))
    if cross:
        col = COLORS['red'][0]; L = r * 0.62
        d.line((c - L, c - L, c + L, c + L), fill=col, width=22); d.line((c - L, c + L, c + L, c - L), fill=col, width=22)
    if check:
        col = COLORS['green'][0]
        d.line((c - r * 0.5, c + r * 0.05, c - r * 0.12, c + r * 0.45, c + r * 0.6, c - r * 0.45), fill=col, width=24, joint='curve')
    _cache[k] = im; return im

def title_layer(lines, size=96):
    k = ('title', tuple(lines), size)
    if k in _cache: return _cache[k]
    layers = [caption_layer(l, size) for l in lines]
    w = max(l.width for l in layers); h = sum(l.height for l in layers) - 30 * (len(layers) - 1)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); y = 0
    for l in layers: im.alpha_composite(l, ((w - l.width) // 2, y)); y += l.height - 30
    _cache[k] = im; return im

def draw_caption(base, text, t_in, y=1130):
    _paste_scaled(base, caption_layer(text), W / 2, y, pop_scale(t_in, 0.12) if t_in < 0.12 else 1.0)

def draw_pill(base, text, style, emoji, t_in, cx, cy, t_out=None):
    s = pop_scale(t_in)
    if t_out is not None and t_out < 0.15: s *= max(0, t_out / 0.15)
    _paste_scaled(base, pill_layer(text, style, emoji), cx, cy, s)

def draw_icon(base, emoji, t_in, cx, cy, **kw):
    _paste_scaled(base, icon_layer(emoji, **kw), cx, cy, pop_scale(t_in, 0.26))

def karaoke_chunks(words, max_words=3, max_chars=16):
    """Agrupa palavras da transcrição em blocos curtos (padrão do vídeo 3D aprovado)."""
    chunks, buf = [], []
    for w in words:
        txt = (w.get("word") or w.get("text") or "").strip()
        if not txt:
            continue
        item = dict(w)
        item["word"] = txt
        buf.append(item)
        end_punct = txt.endswith((".", "!", "?", ","))
        if len(buf) >= max_words or end_punct or sum(len(x["word"]) for x in buf) >= max_chars:
            chunks.append({"start": buf[0]["start"], "end": buf[-1]["end"] + 0.12, "words": buf[:]})
            buf = []
    if buf:
        chunks.append({"start": buf[0]["start"], "end": buf[-1]["end"] + 0.25, "words": buf[:]})
    return chunks


def draw_karaoke(base, chunks, t, y=1365, size=74):
    """Legendas 1–3 palavras, CAIXA ALTA, palavra atual em amarelo."""
    active = None
    for ch in chunks:
        if ch["start"] <= t <= ch["end"]:
            active = ch
            break
    if not active:
        return
    f = font(size)
    words = active["words"]
    texts = [w["word"].strip().upper() for w in words]
    gap = 22
    d0 = ImageDraw.Draw(base)
    widths = [d0.textbbox((0, 0), tx, font=f)[2] for tx in texts]
    total_w = sum(widths) + gap * max(0, len(texts) - 1)
    x = (W - total_w) // 2
    for idx, w in enumerate(words):
        tx = texts[idx]
        is_now = (w["start"] - 0.04) <= t <= (w["end"] + 0.08)
        fill = (255, 226, 56, 255) if is_now else (255, 255, 255, 255)
        d0.text((x + 3, y + 6), tx, font=f, fill=(0, 0, 0, 175), stroke_width=10, stroke_fill=(0, 0, 0, 175))
        d0.text((x, y), tx, font=f, fill=fill, stroke_width=10, stroke_fill=(14, 10, 8, 255))
        x += widths[idx] + gap


def draw_cart_badge(base, text, t_in, x0=64, y0=1520):
    """Pílula do CTA + bounce, no padrão do vídeo 3D aprovado."""
    if t_in < 0 or not text:
        return
    bounce = int(14 * math.sin(t_in * 7.5))
    f = font(46)
    d = ImageDraw.Draw(base)
    tw = d.textbbox((0, 0), text, font=f)[2]
    bw, bh = tw + 60, 84
    yy = y0 + bounce // 2
    d.rounded_rectangle((x0 + 4, yy + 8, x0 + bw + 4, yy + bh + 8), radius=24, fill=(0, 0, 0, 125))
    d.rounded_rectangle((x0, yy, x0 + bw, yy + bh), radius=24, fill=(255, 198, 32, 250), outline=(255, 255, 255, 255), width=5)
    d.text((x0 + 30, yy + 14), text, font=f, fill=(24, 16, 8, 255))


def draw_arrow(base, t_in, start=(800, 1180), end=(215, 1585), color=(255, 138, 40, 255)):
    """seta curva animada apontando pro canto inferior esquerdo (onde fica o produto/carrinho no TikTok)."""
    if t_in <= 0: return
    prog = min(1.0, t_in / 0.45); bob = 10 * math.sin(t_in * 7) if prog >= 1 else 0
    d = ImageDraw.Draw(base)
    ctrl = (start[0] - 40, end[1] + 40)
    pts = []
    n = 40
    for i in range(int(n * prog) + 1):
        u = i / n
        x = (1 - u) ** 2 * start[0] + 2 * (1 - u) * u * ctrl[0] + u * u * end[0]
        yy = (1 - u) ** 2 * start[1] + 2 * (1 - u) * u * ctrl[1] + u * u * end[1]
        pts.append((x - bob * 0.7, yy + bob * 0.7))
    if len(pts) > 1:
        d.line(pts, fill=NAVY, width=40, joint='curve'); d.line(pts, fill=color, width=24, joint='curve')
    if prog >= 1:
        (x1, y1), (x0, y0) = pts[-1], pts[-4]
        a = math.atan2(y1 - y0, x1 - x0); L = 62
        head = [(x1 + 18 * math.cos(a), y1 + 18 * math.sin(a)), (x1 - L * math.cos(a - 0.6), y1 - L * math.sin(a - 0.6)), (x1 - L * math.cos(a + 0.6), y1 - L * math.sin(a + 0.6))]
        d.polygon(head, fill=color, outline=NAVY, width=7)
        rr = 70 + 14 * (0.5 + 0.5 * math.sin(t_in * 6))
        cx, cy = end[0] - 25, end[1] + 30
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=color[:3] + (200,), width=9)
