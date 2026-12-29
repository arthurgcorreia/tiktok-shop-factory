"""Composição genérica: frames 3D (Blender) + overlay 2D (Pillow) -> build-tmp/video_noaudio.mp4, stills e capa.
Lê do projeto:
  timeline.json, overlay.json, audio/tx/transcript.json.
Padrão 3D v3 (desde 27/12/2026): legendas karaoke 1–3 palavras com a palavra atual em amarelo,
pílulas do overlay, selo do cartCta e seta para o carrinho. A capa prefere o render dedicado
frames/s_cover/ se existir (não é um frame cru do vídeo).
Uso: python compose.py <pasta-do-projeto> video | still T [T...] | cover [T]
"""
import json, os, subprocess, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender"))
from PIL import Image, ImageFilter, ImageDraw  # noqa: E402
import overlay_lib as O  # noqa: E402

ROOT = os.path.abspath(sys.argv[1])
FFMPEG = os.environ.get("FFMPEG_BIN") or "ffmpeg"
TL = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
OV = json.load(open(os.path.join(ROOT, "overlay.json"), encoding="utf-8"))
FPS = TL["fps"]; OFF = TL["voOffset"]; DUR = TL["duration"]; NFR = round(DUR * FPS)
W, H = 1080, 1920

FIX = OV.get("captionFixes", {}); SKIP = set(x.lower() for x in OV.get("captionSkip", []))
raw = json.load(open(os.path.join(ROOT, "audio", "tx", "transcript.json"), encoding="utf-8"))
words = [dict(w, text=FIX.get(w["text"], w["text"])) for w in raw]
CAPTION_STYLE = OV.get("captionStyle") or "karaoke"
caps = []
karaoke = []
norm_words = []
for k, w in enumerate(words):
    t = w["text"].strip(".,!?:;…\"'").lower()
    t = FIX.get(t, t)
    if not t or t in SKIP:
        continue
    start = w["start"] + OFF
    end = w["end"] + OFF
    nxt = (words[k + 1]["start"] + OFF) if k + 1 < len(words) else DUR - 0.5
    caps.append([start, nxt, t, end])
    norm_words.append({"word": t, "start": start, "end": end})
for c in caps:
    c[1] = min(c[1], c[3] + 0.35)
caption_start = 0.0 if CAPTION_STYLE == "single-white" else OV.get("captionStart", 0.0 if CAPTION_STYLE == "karaoke" else 2.75)
caps = [c for c in caps if c[0] >= caption_start]
karaoke = O.karaoke_chunks([w for w in norm_words if w["start"] >= caption_start])
PILLS = [tuple(p) for p in OV.get("pills", [])]
ICONS = [tuple(i) for i in OV.get("icons", [])]
TITLE = OV["title"]; ARROW_T0 = OV.get("arrowT0") or DUR - 4.0
CART = OV.get("cartCta") or ""


def shot_frame(g):
    for s in TL["shots"]:
        a = round(s["start"] * FPS); b = a + s["frames"]
        if a <= g < b: return s["id"], g - a + 1
    s = TL["shots"][-1]; return s["id"], s["frames"]


def _load_rgb(path):
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=45, threshold=2))
    return im.convert("RGBA")


def base_frame(g):
    sid, lf = shot_frame(g)
    p = None
    for k in [lf - i for i in range(0, lf)] + [lf + i for i in range(1, 12)]:
        q = os.path.join(ROOT, "frames", sid, "f_%04d.png" % k)
        if os.path.exists(q): p = q; break
    if p is None:
        raise SystemExit("frame ausente: %s local %d (rode 'factory render')" % (sid, lf))
    return _load_rgb(p)


def cover_base():
    dedicated = os.path.join(ROOT, "frames", "s_cover", "f_0001.png")
    if os.path.isfile(dedicated):
        return _load_rgb(dedicated)
    cv = OV.get("cover", {})
    g = round(float(cv.get("t", DUR * 0.4)) * FPS)
    return base_frame(g)


REAL_CLIPS = OV.get("realClips", [])
CLIP_FILES = {c["frames"]: sorted(glob.glob(os.path.join(ROOT, c["frames"], "f_*.jpg"))) for c in REAL_CLIPS}

def overlay(im, t):
    for c in REAL_CLIPS:
        if c["t0"] <= t < c["t1"]:
            fs = CLIP_FILES[c["frames"]]
            if not fs:
                raise SystemExit("frames do vídeo real ausentes: " + c["frames"])
            i = min(len(fs) - 1, int((t - c["t0"]) * c.get("fps", FPS)))
            clip = Image.open(fs[i]).convert("RGBA")
            # Gravação real dentro de uma moldura arredondada, mantendo a praia ao redor.
            if c.get("crop"):
                x0,y0,x1,y1=c["crop"]
                clip=clip.crop((round(x0*clip.width),round(y0*clip.height),round(x1*clip.width),round(y1*clip.height)))
            cw, ch = 900, 1500
            # Mostra a gravação inteira; o fundo preenchido evita cortar o produto.
            bg_ratio=max(cw/clip.width,ch/clip.height)
            bg=clip.resize((round(clip.width*bg_ratio),round(clip.height*bg_ratio)),Image.BILINEAR)
            bl=(bg.width-cw)//2;bt=(bg.height-ch)//2
            bg=bg.crop((bl,bt,bl+cw,bt+ch)).filter(ImageFilter.GaussianBlur(28))
            fg_ratio=min(cw/clip.width,ch/clip.height)
            fg=clip.resize((round(clip.width*fg_ratio),round(clip.height*fg_ratio)),Image.LANCZOS)
            bg.paste(fg,((cw-fg.width)//2,(ch-fg.height)//2))
            clip=bg
            u = min(1.0, (t - c["t0"]) / .16)
            scale = .88 + .12 * u
            nw, nh = round(cw * scale), round(ch * scale)
            clip = clip.resize((nw, nh), Image.LANCZOS)
            mask = Image.new("L", (nw, nh), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, nw-1, nh-1), radius=48, fill=255)
            x, y = (W-nw)//2, 215+(ch-nh)//2
            border = Image.new("RGBA", (W, H), (0,0,0,0))
            ImageDraw.Draw(border).rounded_rectangle((x-10,y-10,x+nw+9,y+nh+9), radius=58, fill=(255,255,255,255))
            im.alpha_composite(border)
            clip.putalpha(mask)
            im.alpha_composite(clip,(x,y))
    if OV.get("endTitle"):
        et = OV["endTitle"]
        if t >= et["t0"]:
            d = ImageDraw.Draw(im)
            size = 118
            while d.textlength(et["text"],font=O.font(size)) > 960: size -= 2
            d.text((540,360),et["text"],font=O.font(size),anchor="mm",fill="white",stroke_width=11,stroke_fill=(25,25,25,255))
            d.text((540,465),et["subtitle"],font=O.font(48),anchor="mm",fill="white",stroke_width=7,stroke_fill=(25,25,25,255))

    if TITLE["lines"] and TITLE["t0"] <= t < TITLE["t1"]:
        O._paste_scaled(im, O.title_layer(TITLE["lines"], 100), 540, 520, O.pop_scale(t - TITLE["t0"] + 0.05, 0.2))
    for (t0, t1, e, kw, pos) in ICONS:
        if t0 <= t < t1: O.draw_icon(im, e, t - t0, pos[0], pos[1], **kw)
    for (t0, t1, txt, st, em, pos) in PILLS:
        if t0 <= t < t1: O.draw_pill(im, txt, st, em, t - t0, pos[0], pos[1], t_out=t1 - t)
    if t >= ARROW_T0:
        if CART:
            O.draw_cart_badge(im, CART, t - ARROW_T0, *OV.get("cartPosition", []))
        _ak = {}
        if OV.get("arrowStart"): _ak["start"] = tuple(OV["arrowStart"])
        if OV.get("arrowEnd"): _ak["end"] = tuple(OV["arrowEnd"])
        if OV.get("simpleArrow"):
            d=ImageDraw.Draw(im)
            bob=int(__import__("math").sin((t-ARROW_T0)*7)*10)
            x=930; y=1370+bob
            pts=[(x,y),(x,y+115)]
            d.line(pts,fill=(15,15,15,255),width=42)
            d.polygon([(x-53,y+100),(x+53,y+100),(x,y+174)],fill=(15,15,15,255))
            d.line(pts,fill=(255,198,32,255),width=25)
            d.polygon([(x-35,y+107),(x+35,y+107),(x,y+151)],fill=(255,198,32,255))
        else:
            O.draw_arrow(im, t - ARROW_T0, **_ak)
    if CAPTION_STYLE == "single-white":
        active = next((c for c in caps if c[0] <= t < c[1]), None)
        if active is None and caps and t < caps[0][0]:
            active = caps[0]
        if active:
            txt = active[2]
            size = 112
            d = ImageDraw.Draw(im)
            while size > 48 and d.textlength(txt, font=O.font(size)) > 940:
                size -= 4
            y = OV.get("captionY", 960)
            for clip_info in REAL_CLIPS:
                if clip_info["t0"] <= t < clip_info["t1"]:
                    y = clip_info.get("captionY", y)
            d.text((540,y+6),txt,font=O.font(size),anchor="mm",fill=(0,0,0,100),stroke_width=10,stroke_fill=(0,0,0,100))
            d.text((540,y),txt,font=O.font(size),anchor="mm",fill=(255,255,255,255),stroke_width=10,stroke_fill=(15,15,15,255))
    elif CAPTION_STYLE == "karaoke":
        O.draw_karaoke(im, karaoke, t, y=OV.get("captionY", 1365))
    else:
        for (t0, t1, txt, _) in caps:
            if t0 <= t < t1: O.draw_caption(im, txt, t - t0); break
    return im


def video():
    out = os.path.join(ROOT, "build-tmp", "video_noaudio.mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
    p = subprocess.Popen([FFMPEG, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for g in range(NFR):
        im = overlay(base_frame(g), g / FPS)
        p.stdin.write(im.convert("RGB").tobytes())
        if g % 300 == 0: print("compose %d/%d" % (g, NFR), flush=True)
    p.stdin.close(); p.wait(); print("video ok", out)


def still(ts):
    d = os.path.join(ROOT, "qa", "stills"); os.makedirs(d, exist_ok=True)
    for t in ts:
        g = min(NFR - 1, round(float(t) * FPS)); im = overlay(base_frame(g), g / FPS).convert("RGB")
        im.save(os.path.join(d, "t%05.2f.jpg" % (g / FPS)), quality=90)


def cover(t=None):
    cv = OV.get("cover", {})
    if t is not None and not os.path.isfile(os.path.join(ROOT, "frames", "s_cover", "f_0001.png")):
        g = round(float(t) * FPS); im = base_frame(g)
    else:
        im = cover_base()
    # Título no topo, fora do rosto: o vídeo aprovado deixou a faixa superior livre.
    O._paste_scaled(im, O.title_layer(cv.get("titleLines") or TITLE["lines"], 112), 540, 280, 1.0)
    pill = cv.get("pill")
    if pill and pill.get("text"):
        O._paste_scaled(im, O.pill_layer(pill["text"], pill.get("style", "yellow"), pill.get("emoji"), 50), 540, 430, 1.0)
    out = os.path.join(ROOT, "cover.jpg")
    for q in (86, 80, 72, 64):
        im.convert("RGB").save(out, quality=q, optimize=True, progressive=True)
        if os.path.getsize(out) <= 300 * 1024: break
    print("cover ok", out)


if __name__ == "__main__":
    cmd = sys.argv[2]
    if cmd == "video": video()
    elif cmd == "still": still(sys.argv[3:])
    elif cmd == "cover": cover(sys.argv[3] if len(sys.argv) > 3 else None)
