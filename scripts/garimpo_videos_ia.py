#!/usr/bin/env python3
"""Garimpo gratuito de vídeos IA do TikTok Shop Brasil (sem navegador, sem tokens de IA na coleta).

Fluxo (modo 100% grátis aprovado pelo Arthur em 25/12/2026):
  1. SoldTrack BR: https://soldtrack.io/top/videos (vídeos em alta com produto) +
     https://soldtrack.io/top e https://soldtrack.io/top/em-alta (ranking de produtos do dia).
  2. Radar de perfis IA/explicadores: config/radar_perfis_ia.json, últimos vídeos via
     yt-dlp --flat-playlist (timeout curto por perfil, falha silenciosa).
  3. Deduplica contra deliveries/*/deliverable.json e contra o histórico --seen-file.
  4. Capa + metadados de cada candidato via https://www.tiktok.com/oembed?url=... (paralelo).
     Quando o oEmbed não traz thumbnail_url, a capa vem do JSON público da própria página
     do vídeo ou da miniatura já devolvida pelo yt-dlp (continua 100% HTTP).
  5. Piso por curtidas (desde 31/12/2026, 13:43 BRT, pedido do Arthur): descarta todo candidato
     sem curtidas verificadas ou com curtidas que não sejam MAIORES que --min-likes (padrão
     10.000) ANTES de montar a grade, o candidates.json ou gravar o seen.json.
     Curtidas: yt-dlp do radar, JSON público da página, oEmbed e SoldTrack (quando houver).
     Views são apenas informativas. Descarta também ausência explícita de TikTok Shop e
     vídeos identificados como pessoas reais filmadas.
  6. Monta UMA grade numerada (grade.jpg) + candidates.json + referencias-do-dia.json.
     Na rotina, o agente olha a grade.jpg e confirma o carrinho laranja e a animação 3D/2D
     de cada candidato antes de produzir. Prints do navegador entram por
     scripts/garimpo_merge_browser.py.

Uso:
  python3 scripts/garimpo_videos_ia.py --out-dir <pasta-de-saida, ex.: garimpo-ia> --max-videos 20   # piso padrão: --min-likes 10000
  python3 scripts/garimpo_videos_ia.py --out-dir <pasta-de-saida, ex.: garimpo-ia> --mark-seen   # grava os candidatos da grade no histórico
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
SOLDTRACK = {
    "videos": "https://soldtrack.io/top/videos",
    "top": "https://soldtrack.io/top",
    "emAlta": "https://soldtrack.io/top/em-alta",
}
VIDEO_RE = re.compile(r"tiktok\.com/@([A-Za-z0-9._]+)/video/(\d{15,})")
MIN_LIKES_DEFAULT = 10000  # piso obrigatório (Arthur, 31/12/2026 13:43 BRT): mais de 10.000 curtidas verificadas
FORMAT_3D_RE = re.compile(
    r"\b(3d|3-d|blender|clay|massinha|diorama|cgi|render\s*3d|anima[cç][aã]o\s*3d)\b",
    re.I,
)
FORMAT_2D_RE = re.compile(
    r"\b(2d|infogr[aá]fico|motion\s*graphics|whiteboard|animado\s*2d)\b",
    re.I,
)
RADAR_LIMIT_DEFAULT = 30   # janela por perfil: os 3-5 uploads mais recentes ainda têm poucas views
RADAR_TIMEOUT_DEFAULT = 45
ID_RE = re.compile(r"(?:/video/|/v/|embed_product_id\"?\s*[:=]\s*\"?)(\d{15,})")


def log(msg):
    print("[garimpo] " + msg, file=sys.stderr, flush=True)


def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.7",
        "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def text_of(fragment):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment))).strip()


def parse_views(text):
    """'5,2 mi' -> 5200000, '859,2 mil' -> 859200."""
    if not text:
        return None
    # 'mil' antes de 'mi': senão "595,7 mil" casava só "mi" e virava 595,7 milhões.
    m = re.search(r"([\d.,]+)\s*(mil|mi|bi)?\b", text.replace("\xa0", " "))
    if not m:
        return None
    num = m.group(1)
    if "," in num:
        num = num.replace(".", "").replace(",", ".")
    elif num.count(".") >= 1 and len(num.split(".")[-1]) == 3:
        num = num.replace(".", "")
    try:
        val = float(num)
    except ValueError:
        return None
    mult = {"mil": 1e3, "mi": 1e6, "bi": 1e9}.get(m.group(2) or "", 1)
    return int(round(val * mult))


def split_product_price(text):
    text = text.replace("\xa0", " ").strip()
    m = re.search(r"\s·\s*(R\$\s*[\d.,]+)\s*$", text)
    if m:
        return text[: m.start()].strip(), m.group(1).replace("\xa0", " ")
    return text, None


# ---------------------------------------------------------------- SoldTrack
def fetch_soldtrack_videos():
    page = http_get(SOLDTRACK["videos"], timeout=25).decode("utf-8", "ignore")
    out = []
    likes_col = None
    for row in re.findall(r"<tr.*?</tr>", page, re.S):
        headers = [text_of(h).lower() for h in re.findall(r"<th.*?</th>", row, re.S)]
        if headers:
            likes_col = next((i for i, h in enumerate(headers) if h in ("curtidas", "likes", "curtir", "like")), None)
        m = VIDEO_RE.search(row)
        if not m:
            continue
        cells = re.findall(r"<td.*?</td>", row, re.S)
        rank = text_of(cells[0]) if cells else ""
        span = re.search(r"<span>(.*?)</span>", row, re.S)
        product, price = split_product_price(text_of(span.group(1))) if span else ("", None)
        published = text_of(cells[2]) if len(cells) > 2 else ""
        views_txt = text_of(cells[3]) if len(cells) > 3 else ""
        out.append({
            "source": "soldtrack-videos",
            "rank": int(rank) if rank.isdigit() else None,
            "videoUrl": "https://www.tiktok.com/@%s/video/%s" % (m.group(1), m.group(2)),
            "videoId": m.group(2),
            "creator": "@" + m.group(1),
            "product": product,
            "price": price,
            "published": published,
            "viewsText": views_txt,
            "views": parse_views(views_txt),
        })
        if likes_col is not None and len(cells) > likes_col:
            out[-1]["_soldtrackLikes"] = normalize_likes(text_of(cells[likes_col]))
    date = re.search(r"TikTok Shop Brasil · (\d{2}/\d{2}/\d{4})", page)
    return out, (date.group(1) if date else None)


def fetch_soldtrack_products(url):
    page = http_get(url, timeout=25).decode("utf-8", "ignore")
    tables = []
    for table in re.findall(r"<table.*?</table>", page, re.S):
        rows = re.findall(r"<tr.*?</tr>", table, re.S)
        if not rows:
            continue
        header = [text_of(c) for c in re.findall(r"<th.*?</th>", rows[0], re.S)]
        items = []
        for row in rows[1:]:
            cells = [text_of(c) for c in re.findall(r"<td.*?</td>", row, re.S)]
            if len(cells) < 3 or not cells[0].isdigit():
                continue
            items.append({"rank": int(cells[0]), "columns": cells[1:]})
        if items:
            tables.append({"header": header, "items": items})
    date = re.search(r"TikTok Shop Brasil · (\d{2}/\d{2}/\d{4})", page)
    return {"url": url, "date": date.group(1) if date else None, "tables": tables}


# ---------------------------------------------------------------- Radar
def load_radar(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    profiles = []
    for p in data.get("profiles", []):
        h = (p.get("handle") if isinstance(p, dict) else str(p)) or ""
        h = h.strip().lstrip("@")
        if h:
            profiles.append(h)
    return data, profiles


def radar_profile(handle, limit, timeout):
    exe = shutil.which("yt-dlp")
    if not exe:
        return handle, [], "yt-dlp ausente"
    cmd = [exe, "--flat-playlist", "--dump-json", "--playlist-end", str(limit),
           "--socket-timeout", "8", "--no-warnings", "https://www.tiktok.com/@" + handle]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return handle, [], "timeout"
    except Exception as exc:  # noqa: BLE001
        return handle, [], "erro: %s" % exc
    items = []
    for line in proc.stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        vid = str(d.get("id") or "")
        if not vid.isdigit():
            continue
        thumbs = {t.get("id"): t.get("url") for t in d.get("thumbnails") or [] if t.get("url")}
        ts = d.get("timestamp")
        items.append({
            "source": "radar",
            "videoUrl": "https://www.tiktok.com/@%s/video/%s" % (handle, vid),
            "videoId": vid,
            "creator": "@" + handle,
            "product": "",
            "price": None,
            "published": dt.datetime.fromtimestamp(ts).strftime("%d/%m") if ts else (d.get("upload_date") or ""),
            "timestamp": ts,
            "views": d.get("view_count"),
            "viewsText": fmt_views(d.get("view_count")),
            "likes": _count(d.get("like_count")),
            "likesVerified": _count(d.get("like_count")) is not None,
            "likesSource": "yt-dlp-radar" if _count(d.get("like_count")) is not None else None,
            "title": (d.get("description") or d.get("title") or "")[:160],
            "_thumb": thumbs.get("cover") or thumbs.get("originCover") or thumbs.get("dynamicCover"),
        })
    err = None if items else ("exit %s" % proc.returncode)
    return handle, items, err


def fmt_views(n):
    if n is None:
        return ""
    n = int(n)
    if n >= 1_000_000:
        return ("%.1f mi" % (n / 1e6)).replace(".", ",")
    if n >= 1_000:
        return ("%.1f mil" % (n / 1e3)).replace(".", ",")
    return str(n)


# ---------------------------------------------------------------- Piso por curtidas
VERIFIED_LIKE_SOURCES = {"pagina-publica", "yt-dlp-radar", "yt-dlp-video", "oembed", "soldtrack", "tiktok-web"}
_PAGE_STATE = {"blocked": False, "failures": 0}
_PAGE_LOCK = __import__("threading").Lock()


def normalize_views(value):
    """Converte views (int, float, '1234', '45,3 mil') em int; None/inválido -> None."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value) if value >= 0 and value != float("inf") and value == value else None
    text = str(value).strip()
    if not text:
        return None
    if text.isdigit():
        return int(text)
    return parse_views(text)


def normalize_likes(value):
    """Curtidas exatas ou exibidas pelo TikTok: 12000, '12.5K', '12,5 mil', '1,2M'. None se inválido."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float):
        return int(value) if 0 <= value < float("inf") and value.is_integer() else None
    text = str(value).replace("\xa0", " ").strip().lower()
    text = re.sub(r"\s*(curtidas|curtida|likes|like)$", "", text).strip()
    m = re.fullmatch(r"(\d[\d.,]*)\s*(mil|mi|bi|k|m|b)?", text)
    if not m:
        return None
    num, suffix = m.group(1), m.group(2)
    try:
        if suffix:
            if "," in num and "." in num:
                return None
            if num.count(",") + num.count(".") > 1:
                return None
            val = float(num.replace(",", ".")) * {
                "mil": 1e3, "k": 1e3, "mi": 1e6, "m": 1e6, "bi": 1e9, "b": 1e9}[suffix]
        else:
            if re.fullmatch(r"\d+", num):
                val = int(num)
            elif re.fullmatch(r"\d{1,3}([.,]\d{3})+", num):
                seps = set(re.findall(r"[.,]", num))
                if len(seps) != 1:
                    return None
                val = int(re.sub(r"[.,]", "", num))
            else:
                return None
    except ValueError:
        return None
    return int(round(val))


def passes_min_likes(cand, min_likes=MIN_LIKES_DEFAULT):
    """True só com curtidas verificadas ESTRITAMENTE acima de min_likes."""
    likes = normalize_likes(cand.get("likes"))
    return (cand.get("likesVerified") is True
            and cand.get("likesSource") in VERIFIED_LIKE_SOURCES
            and likes is not None and likes > int(min_likes))


def _count(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def parse_video_page(page, video_id):
    """Extrai só os dados do vídeo pedido; nunca usa estatísticas de vídeos recomendados."""
    video_id = str(video_id)
    found = {}

    def walk(node):
        if found:
            return
        if isinstance(node, dict):
            if str(node.get("id") or "") == video_id and (
                    isinstance(node.get("stats"), dict) or isinstance(node.get("statsV2"), dict)):
                found.update(node)
                return
            for v in node.values():
                walk(v)
                if found:
                    return
        elif isinstance(node, list):
            for v in node:
                walk(v)
                if found:
                    return

    for m in re.finditer(r"<script[^>]*>(.*?)<\/script>", page or "", re.S):
        body = m.group(1).strip()
        if not body.startswith("{") or video_id not in body:
            continue
        try:
            walk(json.loads(body))
        except ValueError:
            continue
        if found:
            break
    if not found:
        return {}
    out = {}
    for key in ("statsV2", "stats"):
        st = found.get(key) or {}
        if not isinstance(st, dict):
            continue
        if out.get("likes") is None and _count(st.get("diggCount")) is not None:
            out["likes"] = _count(st.get("diggCount"))
        if out.get("views") is None and _count(st.get("playCount")) is not None:
            out["views"] = _count(st.get("playCount"))
    if "isECVideo" in found:
        ec = found.get("isECVideo")
        if ec in (1, "1", True):
            out["shop"] = True
        elif ec in (0, "0", False):
            out["shop"] = False
    if found.get("desc"):
        out["title"] = str(found["desc"])[:160]
    video = found.get("video") or {}
    if isinstance(video, dict):
        cover = video.get("originCover") or video.get("cover") or video.get("dynamicCover")
        if isinstance(cover, str) and cover.startswith("http"):
            out["cover"] = cover
    return out


def page_metadata(cand, timeout=12, tries=2):
    import time
    for attempt in range(tries):
        if _PAGE_STATE["blocked"]:
            return {}
        page = ""
        try:
            page = http_get(cand["videoUrl"], timeout=timeout).decode("utf-8", "ignore")
        except urllib.error.HTTPError as exc:
            if exc.code in (404, 410):
                return {}
        except Exception:  # noqa: BLE001
            pass
        data = parse_video_page(page, cand["videoId"])
        if data:
            with _PAGE_LOCK:
                _PAGE_STATE["failures"] = 0
            if data.get("cover"):
                cand.setdefault("_pageCover", data["cover"])
            return data
        with _PAGE_LOCK:
            _PAGE_STATE["failures"] += 1
            if _PAGE_STATE["failures"] >= 4 and not _PAGE_STATE["blocked"]:
                _PAGE_STATE["blocked"] = True
                log("página pública do TikTok não devolveu dados (bloqueio ou limite); seguindo com as outras fontes gratuitas")
        if attempt + 1 < tries and not _PAGE_STATE["blocked"]:
            time.sleep(0.8 + attempt)
    return {}


def ytdlp_likes(cand, timeout=25):
    exe = shutil.which("yt-dlp")
    if not exe:
        return {}
    try:
        proc = subprocess.run([exe, "--skip-download", "--dump-json", "--no-warnings", "--socket-timeout", "10",
                               cand["videoUrl"]], capture_output=True, text=True, timeout=timeout)
        d = json.loads(proc.stdout or "{}")
    except Exception:  # noqa: BLE001
        return {}
    if not isinstance(d, dict) or str(d.get("id") or "") != str(cand["videoId"]):
        return {}
    return {"likes": _count(d.get("like_count")), "views": _count(d.get("view_count")),
            "title": str(d.get("description") or d.get("title") or "")[:160]}


def set_likes(cand, likes, source):
    n = _count(likes)
    cand["likes"] = n
    cand["likesVerified"] = n is not None and source in VERIFIED_LIKE_SOURCES
    cand["likesSource"] = source if cand["likesVerified"] else None


def apply_page_metadata(cand, data):
    if not data:
        return
    if data.get("likes") is not None:
        set_likes(cand, data["likes"], "pagina-publica")
    if normalize_views(cand.get("views")) is None and data.get("views") is not None:
        cand["views"] = data["views"]
        cand["viewsText"] = fmt_views(data["views"])
    if data.get("title") and not cand.get("title"):
        cand["title"] = data["title"]
    if "shop" in data:
        cand["shopSignal"] = data["shop"]
        cand["shopSource"] = "pagina-publica:isECVideo"
    cand["_pageChecked"] = True


def fetch_likes(cand):
    """Curtidas de um candidato, com fallback entre fontes gratuitas. Não infere curtidas a partir de views."""
    if cand.get("source") == "soldtrack-videos" and cand.get("product"):
        cand["shopSignal"] = True
        cand["shopSource"] = "soldtrack"
    if cand.get("likesVerified") and _count(cand.get("likes")) is not None:
        return cand  # like_count do radar yt-dlp; candidatos selecionados são reconferidos depois

    initial_shop = (cand.get("shopSignal"), cand.get("shopSource"))
    data = page_metadata(cand)
    apply_page_metadata(cand, data)
    if initial_shop[0] is True and data.get("shop") is not True:
        # SoldTrack lista o vídeo junto com o produto vendido.
        cand["shopSignal"], cand["shopSource"] = initial_shop
    if data.get("likes") is not None:
        return cand

    set_likes(cand, None, None)
    try:
        oe = oembed(cand["videoUrl"])
        if isinstance(oe, dict):
            cand["_oembed"] = oe
            if not oe.get("embed_product_id") or str(oe["embed_product_id"]) == str(cand["videoId"]):
                for key in ("like_count", "likes", "diggCount"):
                    n = _count(oe.get(key))
                    if n is not None:
                        set_likes(cand, n, "oembed")
                        return cand
    except Exception:  # noqa: BLE001
        pass

    n = _count(cand.get("_soldtrackLikes"))
    if n is not None:
        set_likes(cand, n, "soldtrack")
        return cand

    yd = ytdlp_likes(cand)
    if yd.get("likes") is not None:
        set_likes(cand, yd["likes"], "yt-dlp-video")
        if cand.get("views") is None and yd.get("views") is not None:
            cand["views"] = yd["views"]
            cand["viewsText"] = fmt_views(yd["views"])
        if yd.get("title") and not cand.get("title"):
            cand["title"] = yd["title"]
    return cand


def fetch_all_likes(cands, workers=8):
    with cf.ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        return list(ex.map(fetch_likes, cands))


def recheck_selected(cands):
    """Reconfere na página pública os candidatos que vão para a grade (curtidas e TikTok Shop)."""
    def one(c):
        if c.get("_pageChecked"):
            return c
        data = page_metadata(c, tries=1)
        sold = c.get("source") == "soldtrack-videos" and bool(c.get("product"))
        apply_page_metadata(c, data)
        if sold and (not data or data.get("shop") is not True):
            c["shopSignal"], c["shopSource"] = True, "soldtrack"
        c.setdefault("shopSignal", None)
        return c
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        return list(ex.map(one, cands))


FORMAT_LIVE_RE = re.compile(
    r"\b(live[ -]?action|pessoas? reais?|pessoa real|filmagens? reais?|filmagem real)\b", re.I)


def format_hint(cand):
    blob = " ".join(str(cand.get(k) or "") for k in ("title", "product", "caption", "desc", "creator"))
    if FORMAT_LIVE_RE.search(blob):
        return "live_action"
    if FORMAT_3D_RE.search(blob) or re.search(r"#(?:anima[cç][aã]o3d|3danima\w*|animacao3d|bonecos?3d)\b", blob, re.I):
        return "3d"
    if FORMAT_2D_RE.search(blob) or re.search(r"#(?:anima[cç][aã]o2d|2danima\w*)\b", blob, re.I):
        return "2d"
    return "unknown"


def content_rejection(cand):
    if cand.get("shopSignal") is False:
        return "semTikTokShop"
    fmt = cand.get("formatHint") or format_hint(cand)
    if fmt == "live_action" or FORMAT_LIVE_RE.search(str(cand.get("title") or "")):
        return "pessoasReais"
    return None


def rank_candidates(cands, prefer_format="3d"):
    """Piso já aplicado. 3D primeiro no padrão; curtidas desempatam."""
    prefer = (prefer_format or "3d").lower()
    for c in cands:
        c["formatHint"] = c.get("formatHint") or format_hint(c)

    def key(c):
        hint = c.get("formatHint") or "unknown"
        pri = 0 if hint == prefer else (1 if hint == "unknown" else 2)
        if prefer == "any":
            pri = 0
        return (pri, -(normalize_likes(c.get("likes")) or 0))

    return sorted(cands, key=key)


def apply_viral_floor(cands, min_likes=MIN_LIKES_DEFAULT):
    """Mantém só curtidas verificadas > min_likes e ordena por curtidas decrescentes."""
    kept, dropped = [], {"curtidasDesconhecidas": 0, "abaixoDoPiso": 0, "semTikTokShop": 0, "pessoasReais": 0}
    for c in cands:
        c["views"] = normalize_views(c.get("views"))
        if c["views"] is not None and not c.get("viewsText"):
            c["viewsText"] = fmt_views(c["views"])
        likes = normalize_likes(c.get("likes"))
        if c.get("likesVerified") is not True or likes is None or c.get("likesSource") not in VERIFIED_LIKE_SOURCES:
            dropped["curtidasDesconhecidas"] += 1
            continue
        c["likes"] = likes
        if likes <= int(min_likes):
            dropped["abaixoDoPiso"] += 1
            continue
        c["formatHint"] = format_hint(c)
        reason = content_rejection(c)
        if reason:
            dropped[reason] += 1
            continue
        kept.append(c)
    kept.sort(key=lambda c: c["likes"], reverse=True)
    return kept, dropped


def fmt_floor(min_likes):
    min_likes = int(min_likes)
    if min_likes >= 1000 and min_likes % 1000 == 0:
        return "> %d mil curtidas" % (min_likes // 1000)
    return "> %d curtidas" % min_likes


# ---------------------------------------------------------------- Referências do dia
DAILY_FILE = "referencias-do-dia.json"
BROWSER_FILE = "navegador.json"


def write_json_file(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def sort_daily(refs):
    """3D primeiro; confirmados visualmente antes dos pendentes dentro do mesmo grupo; depois curtidas."""
    def key(r):
        fmt = r.get("format") or "unknown"
        pri = 0 if fmt == "3d" else (1 if fmt == "2d" else 2)
        return (pri, 0 if r.get("status") == "confirmado" else 1, -(normalize_likes(r.get("likes")) or 0))
    out = sorted(refs, key=key)
    for i, r in enumerate(out):
        r["rank"] = i + 1
    return out


def daily_entry(c):
    return {
        "rank": 0,
        "n": c.get("n"),
        "videoId": c["videoId"],
        "url": c["videoUrl"],
        "creator": c.get("creator") or "",
        "product": c.get("product") or "",
        "likes": c.get("likes"),
        "likesVerified": c.get("likesVerified") is True,
        "likesSource": c.get("likesSource"),
        "views": c.get("views"),
        "format": c.get("formatHint") or "unknown",
        "cover": c.get("coverFile"),
        "screenshot": None,
        "orangeCart": None,
        "shopSignal": c.get("shopSignal"),
        "shopSource": c.get("shopSource"),
        "status": "pendente_revisao_visual",
        "sources": [c.get("source") or "garimpo"],
    }


def write_daily(out, started, min_likes, final):
    path = os.path.join(out, DAILY_FILE)
    data = {
        "generatedAt": started.isoformat(timespec="seconds"),
        "minLikes": min_likes,
        "rule": "carrinho laranja do TikTok Shop + curtidas verificadas > %d + animação 3D ou 2D" % min_likes,
        "references": sort_daily([daily_entry(c) for c in final]),
        "rejected": [],
    }
    write_json_file(path, data)
    return path


# ---------------------------------------------------------------- Dedup
def resolve_short(code, timeout=10):
    url = "https://vt.tiktok.com/%s/" % code
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final = resp.geturl()
    except urllib.error.HTTPError as exc:
        final = exc.geturl() or ""
    except Exception:  # noqa: BLE001
        return None
    m = ID_RE.search(final or "")
    return m.group(1) if m else None


def delivered_ids(deliveries_dir, cache_path=None):
    """IDs de vídeos já entregues/recriados: links completos, campos videoId e links curtos vt.tiktok.com (resolvidos por HTTP, com cache)."""
    ids, shorts = set(), set()
    files = glob.glob(os.path.join(deliveries_dir, "*", "deliverable.json"))
    files += glob.glob(os.path.join(deliveries_dir, "*", "card.json"))
    for path in files:
        try:
            body = open(path, encoding="utf-8").read()
        except OSError:
            continue
        ids.update(ID_RE.findall(body))
        ids.update(m[1] for m in VIDEO_RE.findall(body))
        ids.update(re.findall(r'"videoId"\s*:\s*"(\d{15,})"', body))
        shorts.update(re.findall(r"vt\.tiktok\.com/([A-Za-z0-9]+)", body))
        slug = os.path.basename(os.path.dirname(path))
        m = re.match(r"ref-(\d{15,})", slug)
        if m:
            ids.add(m.group(1))
    cache = {}
    if cache_path and os.path.isfile(cache_path):
        try:
            cache = json.load(open(cache_path, encoding="utf-8"))
        except (OSError, ValueError):
            cache = {}
    todo = [c for c in sorted(shorts) if not cache.get(c)]
    if todo:
        with cf.ThreadPoolExecutor(max_workers=6) as ex:
            for code, vid in zip(todo, ex.map(resolve_short, todo)):
                if vid:
                    cache[code] = vid
    if cache_path:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
            with open(cache_path, "w", encoding="utf-8") as fh:
                json.dump(cache, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass
    ids.update(v for c, v in cache.items() if c in shorts and v)
    return ids, shorts


def load_seen(path):
    if not path or not os.path.isfile(path):
        return {}
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if isinstance(data, list):
        return {str(x): None for x in data}
    return {str(k): v for k, v in (data.get("seen") or data).items()}


def save_seen(path, seen, candidates):
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    for c in candidates:
        seen[c["videoId"]] = {"url": c["videoUrl"], "creator": c["creator"], "markedAt": now}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"seen": seen}, fh, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- Capas
def oembed(url, timeout=10):
    api = "https://www.tiktok.com/oembed?url=" + urllib.parse.quote(url, safe="")
    return json.loads(http_get(api, timeout=timeout).decode("utf-8", "ignore"))


def cover_from_page(url, timeout=12, tries=3):
    import time
    page = ""
    for attempt in range(tries):
        try:
            page = http_get(url, timeout=timeout).decode("utf-8", "ignore")
        except Exception:  # noqa: BLE001
            page = ""
        if '"originCover":"' in page or '"cover":"' in page:
            break
        time.sleep(1.0 + attempt)
    for key in ("originCover", "cover", "dynamicCover"):
        m = re.search(r'"%s":"(https:[^"]+)"' % key, page)
        if m:
            try:
                return json.loads('"%s"' % m.group(1))
            except ValueError:
                return m.group(1).replace("\\u002F", "/")
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', page)
    return html.unescape(m.group(1)) if m else None


def enrich(cand):
    """oEmbed (obrigatório) + capa. Nunca levanta exceção."""
    info = {"oembedOk": False}
    try:
        oe = cand.get("_oembed") or oembed(cand["videoUrl"])
        info["oembedOk"] = True
        if oe.get("thumbnail_url"):
            info["thumb"] = oe["thumbnail_url"]
            info["thumbSource"] = "oembed"
        if oe.get("author_unique_id"):
            info["creator"] = "@" + oe["author_unique_id"]
        if oe.get("title"):
            info["title"] = oe["title"][:160]
    except Exception as exc:  # noqa: BLE001
        info["oembedError"] = type(exc).__name__
    if not info.get("thumb") and cand.get("_thumb"):
        info["thumb"] = cand["_thumb"]
        info["thumbSource"] = "yt-dlp"
    if not info.get("thumb") and cand.get("_pageCover"):
        info["thumb"] = cand["_pageCover"]
        info["thumbSource"] = "pagina-publica"
    if not info.get("thumb") and not _PAGE_STATE["blocked"]:
        try:
            t = cover_from_page(cand["videoUrl"])
            if t:
                info["thumb"] = t
                info["thumbSource"] = "pagina-publica"
        except Exception as exc:  # noqa: BLE001
            info["pageError"] = type(exc).__name__
    return info


def cover_from_ytdlp(url, timeout=25):
    exe = shutil.which("yt-dlp")
    if not exe:
        return None, {}
    try:
        proc = subprocess.run([exe, "--skip-download", "--dump-json", "--no-warnings", "--socket-timeout", "10", url],
                              capture_output=True, text=True, timeout=timeout)
        d = json.loads(proc.stdout or "{}")
    except Exception:  # noqa: BLE001
        return None, {}
    thumbs = {t.get("id"): t.get("url") for t in d.get("thumbnails") or [] if t.get("url")}
    meta = {"title": (d.get("description") or d.get("title") or "")[:160], "views": d.get("view_count")}
    return thumbs.get("originCover") or thumbs.get("cover") or thumbs.get("dynamicCover") or d.get("thumbnail"), meta


def download_image(url, dest, timeout=15, tries=3):
    import io
    import time
    from PIL import Image
    last = None
    for attempt in range(tries):
        try:
            data = http_get(url, timeout=timeout)
            im = Image.open(io.BytesIO(data))
            im.load()
            with open(dest, "wb") as fh:
                fh.write(data)
            return dest
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(0.8 * (attempt + 1))
    raise last


# ---------------------------------------------------------------- Grade
def font(size, bold=True):
    from PIL import ImageFont
    names = ["DejaVuSans-Bold.ttf", "DejaVuSans.ttf"] if bold else ["DejaVuSans.ttf"]
    for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/truetype/liberation/",
                 "C:/Windows/Fonts/", "/Library/Fonts/"):
        for n in names:
            p = os.path.join(base, n)
            if os.path.isfile(p):
                return ImageFont.truetype(p, size)
    for n in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def fit_text(draw, text, max_w, size, bold=True, min_size=15):
    while size > min_size:
        f = font(size, bold)
        if draw.textlength(text, font=f) <= max_w:
            return text, f
        size -= 1
    f = font(min_size, bold)
    t = text
    while t and draw.textlength(t + "…", font=f) > max_w:
        t = t[:-1]
    return (t + "…") if t != text else text, f


def wrap_lines(draw, text, f, max_w, max_lines):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=f) <= max_w:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = w
        if len(lines) == max_lines:
            break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if not lines:
        lines = [text]
    used = " ".join(lines)
    if len(used) < len(" ".join(words)):
        last = lines[-1]
        while last and draw.textlength(last + "…", font=f) > max_w:
            last = last[:-1]
        lines[-1] = last.rstrip() + "…"
    # palavra única maior que a célula
    fixed = []
    for ln in lines:
        while ln and draw.textlength(ln, font=f) > max_w:
            ln = ln[:-2].rstrip("…") + "…"
        fixed.append(ln)
    return fixed


def build_grid(cands, covers_dir, out_path, cols=5, cw=270, ch=480, min_likes=MIN_LIKES_DEFAULT):
    from PIL import Image, ImageDraw
    n = len(cands)
    cols = max(1, min(cols, n)) if n else 1
    rows = (n + cols - 1) // cols if n else 1
    gap, pad, head = 14, 18, 64
    W = pad * 2 + cols * cw + (cols - 1) * gap
    H = head + pad + rows * ch + (rows - 1) * gap + pad
    canvas = Image.new("RGB", (W, H), (18, 20, 26))
    draw = ImageDraw.Draw(canvas)
    title = "Garimpo TikTok Shop BR · %s · %d candidatos · piso viral %s · prioridade 3D · marque os #NN" % (
        dt.datetime.now().strftime("%d/%m/%Y %H:%M"), n, fmt_floor(min_likes))
    t, f = fit_text(draw, title, W - 2 * pad, 26)
    draw.text((pad, 18), t, font=f, fill=(255, 255, 255))
    bar_h = 124
    for i, c in enumerate(cands):
        r, col = divmod(i, cols)
        x = pad + col * (cw + gap)
        y = head + pad + r * (ch + gap)
        img_h = ch - bar_h
        cell = Image.new("RGB", (cw, img_h), (40, 44, 54))
        path = os.path.join(covers_dir, c["videoId"] + ".jpg")
        if os.path.isfile(path):
            try:
                im = Image.open(path).convert("RGB")
                scale = max(cw / im.width, img_h / im.height)
                im = im.resize((max(cw, int(im.width * scale + 0.5)), max(img_h, int(im.height * scale + 0.5))), Image.LANCZOS)
                left = (im.width - cw) // 2
                top = (im.height - img_h) // 2
                cell = im.crop((left, top, left + cw, top + img_h))
            except Exception:  # noqa: BLE001
                pass
        canvas.paste(cell, (x, y))
        d = ImageDraw.Draw(canvas)
        # selo grande #NN
        label = "#%02d" % (i + 1)
        bf = font(40)
        tw = d.textlength(label, font=bf)
        d.rounded_rectangle((x + 8, y + 8, x + 8 + tw + 24, y + 62), radius=12, fill=(255, 214, 0), outline=(0, 0, 0), width=3)
        d.text((x + 20, y + 11), label, font=bf, fill=(0, 0, 0))
        # barra escura
        by = y + img_h
        d.rectangle((x, by, x + cw, y + ch), fill=(10, 11, 15))
        src_tag = "SoldTrack" if c["source"] == "soldtrack-videos" else "Radar"
        line1 = c["creator"]
        reserved = int(d.textlength(src_tag, font=font(16))) + 22
        l1, f1 = fit_text(d, line1, cw - 20 - reserved, 24)
        d.text((x + 10, by + 6), l1, font=f1, fill=(255, 255, 255))
        tagf = font(16)
        tagw = d.textlength(src_tag, font=tagf)
        d.rounded_rectangle((x + cw - tagw - 18, by + 9, x + cw - 6, by + 31), radius=6,
                            fill=(34, 120, 220) if src_tag == "SoldTrack" else (150, 70, 200))
        d.text((x + cw - tagw - 12, by + 11), src_tag, font=tagf, fill=(255, 255, 255))
        views = ("%s views" % c["viewsText"]) if c.get("viewsText") else "views n/d"
        likes = normalize_likes(c.get("likes"))
        metrics = "%s curtidas · %s" % (fmt_views(likes) if likes is not None else "?", views)
        l2, f2 = fit_text(d, metrics, cw - 20, 20, bold=False, min_size=11)
        d.text((x + 10, by + 36), l2, font=f2, fill=(190, 196, 210))
        prod = c.get("product") or c.get("title") or ""
        prod = re.sub(r"#\S+", "", prod).strip() or "(sem descrição)"
        f3 = font(18, False)
        lines = wrap_lines(d, prod, f3, cw - 20, 2)
        for j, ln in enumerate(lines):
            d.text((x + 10, by + 64 + j * 24), ln, font=f3, fill=(255, 214, 0))
    canvas.save(out_path, "JPEG", quality=88, optimize=True)
    return out_path


def check_url(url, min_likes=MIN_LIKES_DEFAULT):
    m = VIDEO_RE.search(url)
    if not m:
        short = re.search(r"https://(?:vt|vm)\.tiktok\.com/([A-Za-z0-9]+)", url)
        if short:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=12) as resp:
                    final_url = resp.geturl()
                m = VIDEO_RE.search(final_url)
            except Exception:  # noqa: BLE001
                m = None
    if not m:
        print(json.dumps({"url": url, "likesVerified": False, "approvedByLikes": False,
                          "error": "use o link completo https://www.tiktok.com/@criador/video/ID"}, ensure_ascii=False))
        return 2
    c = {"videoUrl": "https://www.tiktok.com/@%s/video/%s" % (m.group(1), m.group(2)),
         "videoId": m.group(2), "creator": "@" + m.group(1), "source": "manual", "views": None}
    fetch_likes(c)
    c["formatHint"] = format_hint(c)
    ok = passes_min_likes(c, min_likes) and not content_rejection(c)
    out = {k: c.get(k) for k in ("videoUrl", "creator", "likes", "likesVerified", "likesSource",
                                "views", "shopSignal", "shopSource", "formatHint")}
    out["approvedByLikes"] = passes_min_likes(c, min_likes)
    out["usable"] = ok
    out["note"] = "Confirme visualmente o carrinho laranja e a animação 3D ou 2D antes de produzir."
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if ok else 2


# ---------------------------------------------------------------- Main
def main():
    ap = argparse.ArgumentParser(description="Garimpo gratuito de vídeos IA do TikTok Shop Brasil")
    ap.add_argument("--out-dir", default=os.environ.get("GARIMPO_OUT_DIR", "garimpo-ia"))
    ap.add_argument("--max-videos", type=int, default=20)
    ap.add_argument("--min-likes", type=int, default=MIN_LIKES_DEFAULT,
                    help="piso obrigatório: só curtidas verificadas MAIORES que este valor (padrão 10000; não pode ser menor)")
    ap.add_argument("--min-views", type=int, default=None, help=argparse.SUPPRESS)
    ap.add_argument("--radar-limit", type=int, default=None,
                    help="vídeos coletados por perfil do radar (padrão %d; ignora videosPerProfile menor do config)" % RADAR_LIMIT_DEFAULT)
    ap.add_argument("--radar", default=os.path.join(REPO, "config", "radar_perfis_ia.json"))
    ap.add_argument("--deliveries", default=os.path.join(REPO, "deliveries"))
    ap.add_argument("--seen-file", default=None, help="padrão: <out-dir>/seen.json")
    ap.add_argument("--mark-seen", action="store_true", help="grava os candidatos da grade no histórico --seen-file")
    ap.add_argument("--mark-seen-only", action="store_true", help="só marca como vistos os candidatos do candidates.json já gerado em --out-dir, sem coletar de novo")
    ap.add_argument("--include-seen", action="store_true", help="não remove candidatos já vistos")
    ap.add_argument("--include-delivered", action="store_true", help="não remove vídeos já entregues")
    ap.add_argument("--profile-limit", type=int, default=None, help="vídeos por perfil (padrão: radar_perfis_ia.json)")
    ap.add_argument("--profile-timeout", type=int, default=None)
    ap.add_argument("--radar-workers", type=int, default=6)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--skip-radar", action="store_true")
    ap.add_argument("--check-url", default=None, help="só confere as curtidas de um link do TikTok; não grava arquivos")
    ap.add_argument("--prefer-format", choices=["3d", "2d", "any"], default="3d",
                    help="prioriza referências 3D virais (padrão desde 28/12/2026); 2d ou any desliga a prioridade")
    args = ap.parse_args()

    out = os.path.abspath(args.out_dir)
    if not args.seen_file:
        args.seen_file = os.path.join(out, "seen.json")
    if args.min_likes < MIN_LIKES_DEFAULT:
        ap.error("--min-likes não pode ser menor que %d" % MIN_LIKES_DEFAULT)
    if args.min_views is not None:
        log("aviso: --min-views foi descontinuado e ignorado; views são informativas. Use --min-likes.")
    if args.check_url:
        return check_url(args.check_url, args.min_likes)
    if args.mark_seen_only:
        prev = json.load(open(os.path.join(out, "candidates.json"), encoding="utf-8"))
        prev_c = list(prev.get("candidates", []))
        daily = os.path.join(out, DAILY_FILE)
        rejected = set()
        if os.path.isfile(daily):
            with open(daily, encoding="utf-8") as fh:
                dd = json.load(fh)
            rejected = {str(r.get("videoId")) for r in dd.get("rejected", [])}
            known = {str(c.get("videoId")) for c in prev_c}
            for r in dd.get("references", []):
                if str(r.get("videoId")) not in known:
                    prev_c.append(dict(r, videoUrl=r["url"]))
        ok_c = [c for c in prev_c if passes_min_likes(c, args.min_likes) and str(c.get("videoId")) not in rejected]
        if len(ok_c) != len(prev_c):
            log("piso %s: %d candidato(s) descartados NÃO gravados no histórico" % (fmt_floor(args.min_likes), len(prev_c) - len(ok_c)))
        save_seen(args.seen_file, load_seen(args.seen_file), ok_c)
        log("histórico atualizado: %s" % args.seen_file)
        return 0
    covers = os.path.join(out, "covers")
    os.makedirs(covers, exist_ok=True)
    started = dt.datetime.now().astimezone()

    # 1. SoldTrack
    st_videos, st_date = [], None
    rankings = {"collectedAt": started.isoformat(timespec="seconds"), "soldtrackVideosDate": None}
    try:
        st_videos, st_date = fetch_soldtrack_videos()
        rankings["soldtrackVideosDate"] = st_date
    except Exception as exc:  # noqa: BLE001
        log("SoldTrack vídeos falhou: %s" % exc)
    rankings["videos"] = st_videos
    for key in ("top", "emAlta"):
        try:
            rankings[key] = fetch_soldtrack_products(SOLDTRACK[key])
        except Exception as exc:  # noqa: BLE001
            rankings[key] = {"url": SOLDTRACK[key], "error": str(exc)}
    with open(os.path.join(out, "soldtrack_rankings.json"), "w", encoding="utf-8") as fh:
        json.dump(rankings, fh, ensure_ascii=False, indent=2)
    log("SoldTrack: %d vídeos em alta (dados de %s)" % (len(st_videos), st_date))

    # 2. Radar
    radar_items, radar_status = [], {}
    profiles = []
    if not args.skip_radar:
        try:
            cfg, profiles = load_radar(args.radar)
        except Exception as exc:  # noqa: BLE001
            cfg = {}
            log("radar indisponível: %s" % exc)
        # Janela larga por perfil (padrão 30): os uploads mais recentes ainda têm poucas views e o piso
        # viral precisa enxergar os vídeos que já viralizaram no perfil.
        limit = args.radar_limit or args.profile_limit or max(RADAR_LIMIT_DEFAULT, int(cfg.get("videosPerProfile") or 0))
        timeout = args.profile_timeout or max(RADAR_TIMEOUT_DEFAULT, int(cfg.get("profileTimeoutSeconds") or 0))
        with cf.ThreadPoolExecutor(max_workers=max(1, args.radar_workers)) as ex:
            futs = [ex.submit(radar_profile, h, limit, timeout) for h in profiles]
            for fu in futs:
                h, items, err = fu.result()
                radar_status[h] = {"videos": len(items), "error": err}
                radar_items.extend(items)
        ok = sum(1 for v in radar_status.values() if v["videos"])
        log("Radar: %d perfis, %d responderam, %d vídeos" % (len(profiles), ok, len(radar_items)))

    # 3. Dedup
    done_ids, _shorts = delivered_ids(args.deliveries, os.path.join(out, "short_links_cache.json"))
    seen = load_seen(args.seen_file)
    pool, seen_ids = [], {}
    skipped = {"duplicado": 0, "entregue": 0, "visto": 0}
    radar_sorted = sorted(radar_items, key=lambda c: normalize_likes(c.get("likes")) or -1, reverse=True)
    for c in list(st_videos) + radar_sorted:
        if c["videoId"] in seen_ids:
            skipped["duplicado"] += 1
            first = seen_ids[c["videoId"]]
            if c.get("source") == "radar" and first is not None:
                if c.get("likesVerified") and not first.get("likesVerified"):
                    set_likes(first, c["likes"], "yt-dlp-radar")
                for key in ("_thumb", "title"):
                    if c.get(key) and not first.get(key):
                        first[key] = c[key]
            continue
        seen_ids[c["videoId"]] = None
        if not args.include_delivered and c["videoId"] in done_ids:
            skipped["entregue"] += 1
            continue
        if not args.include_seen and c["videoId"] in seen:
            skipped["visto"] += 1
            continue
        seen_ids[c["videoId"]] = c
        pool.append(c)

    # 3b. Piso por curtidas verificadas. Acontece ANTES de capas, grade.jpg, candidates.json e seen.json.
    for c in pool:
        c["views"] = normalize_views(c.get("views"))
    fetch_all_likes(pool)
    total_checked = len(pool)
    verified_by_source = {}
    for c in pool:
        if c.get("likesVerified") and c.get("likes") is not None:
            src = c.get("likesSource")
            verified_by_source[src] = verified_by_source.get(src, 0) + 1
    pool, dropped = apply_viral_floor(pool, args.min_likes)
    skipped.update(dropped)
    log("Piso %s: %d aprovados de %d verificados (curtidas verificadas: %d; abaixo do piso ou igual: %d; curtidas desconhecidas: %d; sem TikTok Shop: %d; pessoas reais: %d)" % (
        fmt_floor(args.min_likes), len(pool), total_checked, sum(verified_by_source.values()),
        dropped["abaixoDoPiso"], dropped["curtidasDesconhecidas"], dropped["semTikTokShop"], dropped["pessoasReais"]))
    if not pool:
        log("NENHUM candidato passou do piso %s. Pare e avise: é proibido produzir a partir de referência flopada." % fmt_floor(args.min_likes))

    order = rank_candidates(pool, args.prefer_format)

    # 4. oEmbed + capas (paralelo), em lotes, até completar --max-videos (quem não tem capa é trocado pelo próximo)
    final, no_cover = [], []
    pos = 0
    rechecked_out = 0
    while len(final) < args.max_videos and pos < len(order):
        batch = order[pos: pos + (args.max_videos - len(final))]
        pos += len(batch)
        recheck_selected(batch)
        with cf.ThreadPoolExecutor(max_workers=8) as ex:
            infos = list(ex.map(enrich, batch))
        for c, info in zip(batch, infos):
            c = dict(c)
            c.update({k: v for k, v in info.items() if k not in ("thumb",)})
            if not c.get("title") and info.get("title"):
                c["title"] = info["title"]
            c["formatHint"] = format_hint(c)
            reason = content_rejection(c)
            if not passes_min_likes(c, args.min_likes):
                reason = "abaixoDoPiso" if c.get("likesVerified") else "curtidasDesconhecidas"
            if reason:
                log("descartado na reconferência (%s): %s" % (reason, c["videoUrl"]))
                skipped[reason] = skipped.get(reason, 0) + 1
                rechecked_out += 1
                continue
            if not info.get("oembedOk"):
                log("oEmbed falhou para %s (segue com fallback de capa)" % c["videoUrl"])
            dest = os.path.join(covers, c["videoId"] + ".jpg")
            ok = False
            for url in [info.get("thumb"), c.get("_thumb")]:
                if not url:
                    continue
                try:
                    download_image(url, dest)
                    ok = True
                    break
                except Exception:  # noqa: BLE001
                    continue
            if not ok and not _PAGE_STATE["blocked"]:
                for _ in range(2):
                    try:
                        url = cover_from_page(c["videoUrl"])
                        if url:
                            download_image(url, dest)
                            ok = True
                            c["thumbSource"] = "pagina-publica"
                            break
                    except Exception:  # noqa: BLE001
                        pass
            if not ok:
                url, meta = cover_from_ytdlp(c["videoUrl"])
                if url:
                    try:
                        download_image(url, dest)
                        ok = True
                        c["thumbSource"] = "yt-dlp-video"
                    except Exception:  # noqa: BLE001
                        pass
                if meta.get("title") and not c.get("title"):
                    c["title"] = meta["title"]
            if not ok:
                log("sem capa, ignorado: %s" % c["videoUrl"])
                no_cover.append(c["videoUrl"])
                continue
            c["coverFile"] = os.path.relpath(dest, out)
            c.pop("_thumb", None)
            final.append(c)
    skipped["semCapa"] = len(no_cover)

    final = rank_candidates(final, args.prefer_format)
    final = [{k: v for k, v in c.items() if not k.startswith("_")} for c in final]
    for i, c in enumerate(final):
        c["n"] = "#%02d" % (i + 1)
    final = [{"n": c.pop("n"), **c} for c in final]

    # 5. grade
    grid = os.path.join(out, "grade.jpg")
    if not final and os.path.isfile(grid):
        os.remove(grid)
    if final:
        build_grid(final, covers, grid, cols=args.cols, min_likes=args.min_likes)
    # trava final: nada abaixo do piso chega ao candidates.json nem ao seen.json
    leaked = [c["videoUrl"] for c in final if (not passes_min_likes(c, args.min_likes) or content_rejection(c))]
    if leaked:
        log("ERRO: candidato abaixo do piso viral escapou do filtro: %s" % ", ".join(leaked))
        final = [c for c in final if passes_min_likes(c, args.min_likes) and not content_rejection(c)]
        for i, c in enumerate(final):
            c["n"] = "#%02d" % (i + 1)
        if final:
            build_grid(final, covers, grid, cols=args.cols, min_likes=args.min_likes)
    result = {
        "generatedAt": started.isoformat(timespec="seconds"),
        "minLikes": args.min_likes,
        "viralFloor": fmt_floor(args.min_likes),
        "preferFormat": args.prefer_format,
        "grid": grid if final else None,
        "counts": {
            "soldtrackVideos": len(st_videos),
            "radarProfiles": len(profiles),
            "radarProfilesOk": sum(1 for v in radar_status.values() if v["videos"]),
            "radarVideos": len(radar_items),
            "checkedForLikes": total_checked,
            "likesVerified": sum(verified_by_source.values()),
            "likesVerifiedBySource": verified_by_source,
            "viralApproved": len(pool) - rechecked_out,
            "candidatesInGrid": len(final),
            "fromSoldtrackInGrid": sum(1 for c in final if c["source"] == "soldtrack-videos"),
            "fromRadarInGrid": sum(1 for c in final if c["source"] == "radar"),
            "skipped": skipped,
            "deliveredIdsKnown": len(done_ids),
            "seenKnown": len(seen),
        },
        "radarStatus": radar_status,
        "candidates": final,
    }
    daily_path = os.path.join(out, DAILY_FILE)
    result["dailyReferences"] = daily_path
    cand_path = os.path.join(out, "candidates.json")
    write_daily(out, started, args.min_likes, final)
    with open(cand_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    if args.mark_seen:
        save_seen(args.seen_file, seen, final)
        log("histórico atualizado: %s" % args.seen_file)
    print(json.dumps({"grid": result["grid"], "candidates": cand_path, "dailyReferences": daily_path, "minLikes": args.min_likes, "counts": result["counts"]}, ensure_ascii=False, indent=2))
    return 0 if final else 2


if __name__ == "__main__":
    sys.exit(main())
