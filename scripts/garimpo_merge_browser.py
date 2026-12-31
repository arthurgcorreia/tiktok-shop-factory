#!/usr/bin/env python3
"""Junta as observações normais do TikTok web (com print) em referencias-do-dia.json.

Uso:
  python3 scripts/garimpo_merge_browser.py --out-dir <saida>
  python3 scripts/garimpo_merge_browser.py --out-dir <saida> --blocked

Lê por padrão <out-dir>/navegador.json. Nunca grava o histórico seen.json.
"""
import argparse
import datetime as dt
import importlib.util
import json
import os
import shutil
import sys

_spec = importlib.util.spec_from_file_location(
    "garimpo_videos_ia", os.path.join(os.path.dirname(os.path.abspath(__file__)), "garimpo_videos_ia.py"))
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)


def valid_image(path):
    if not path or not os.path.isfile(path):
        return False
    try:
        from PIL import Image
        with Image.open(path) as im:
            im.verify()
        return True
    except Exception:  # noqa: BLE001
        return False


def find_screenshot(value, out, input_path):
    if not value or not isinstance(value, str):
        return None
    options = [value] if os.path.isabs(value) else [
        os.path.join(out, value),
        os.path.join(os.path.dirname(os.path.abspath(input_path)), value),
    ]
    for p in options:
        if valid_image(p):
            return os.path.abspath(p)
    return None


def store_screenshot(path, out, vid):
    folder = os.path.join(out, "screenshots")
    os.makedirs(folder, exist_ok=True)
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        ext = ".png"
    dest = os.path.join(folder, vid + ext)
    if os.path.abspath(path) != os.path.abspath(dest):
        shutil.copyfile(path, dest)
    return os.path.relpath(dest, out)


def merge(out, input_path, deliveries=None, seen_file=None, include_seen=False, include_delivered=False):
    out = os.path.abspath(out)
    daily_path = os.path.join(out, g.DAILY_FILE)
    with open(daily_path, encoding="utf-8") as fh:
        daily = json.load(fh)
    with open(input_path, encoding="utf-8") as fh:
        browser = json.load(fh)
    if isinstance(browser, list):
        observations = browser
    elif isinstance(browser, dict):
        if browser.get("blocked") is True and not browser.get("observations"):
            return mark_blocked(out, daily)
        observations = browser.get("observations")
    else:
        observations = None
    if not isinstance(observations, list):
        raise ValueError("arquivo do navegador precisa conter uma lista 'observations'")

    min_likes = max(g.MIN_LIKES_DEFAULT, int(daily.get("minLikes") or g.MIN_LIKES_DEFAULT))
    refs = {str(r["videoId"]): r for r in daily.get("references", [])}
    rejected = {str(r["videoId"]): r for r in daily.get("rejected", [])}
    seen = g.load_seen(seen_file or os.path.join(out, "seen.json"))
    has_new = any(
        isinstance(o, dict) and (m := g.VIDEO_RE.search(str(o.get("url") or ""))) and m.group(2) not in refs
        for o in observations)
    delivered = set()
    if has_new and not include_delivered:
        delivered, _ = g.delivered_ids(deliveries or os.path.join(g.REPO, "deliveries"),
                                       os.path.join(out, "short_links_cache.json"))

    confirmed, dropped = 0, 0
    for obs in observations:
        if not isinstance(obs, dict):
            dropped += 1
            g.log("observação inválida ignorada")
            continue
        url = str(obs.get("url") or "")
        m = g.VIDEO_RE.search(url)
        if not m:
            dropped += 1
            g.log("URL do TikTok inválida ignorada: %s" % url)
            continue
        vid = m.group(2)
        canonical = "https://www.tiktok.com/@%s/video/%s" % (m.group(1), vid)
        old = refs.get(vid)
        likes = g.normalize_likes(obs.get("likes"))
        fmt = str(obs.get("format") or "").strip().lower()
        shot = find_screenshot(obs.get("screenshot"), out, input_path)
        reason = None
        if obs.get("orangeCart") is not True:
            reason = "carrinho laranja do TikTok Shop não confirmado"
        elif fmt not in ("3d", "2d"):
            reason = "não é animação 3D ou 2D confirmada (formato: %s)" % (fmt or "desconhecido")
        elif likes is None:
            reason = "curtidas não verificadas"
        elif likes <= min_likes:
            reason = "curtidas não são maiores que %d" % min_likes
        elif not shot:
            reason = "print ausente ou imagem inválida"
        elif old is None and not include_delivered and vid in delivered:
            reason = "referência já entregue"
        elif old is None and not include_seen and vid in seen:
            reason = "referência já vista"

        if reason:
            refs.pop(vid, None)
            rejected[vid] = {"videoId": vid, "url": canonical, "reason": reason, "source": "tiktok-web"}
            dropped += 1
            continue

        shot_rel = store_screenshot(shot, out, vid)
        entry = dict(old) if old else {
            "rank": 0, "n": None, "videoId": vid, "url": canonical,
            "creator": "@" + m.group(1), "product": "", "views": None,
            "cover": None, "sources": [],
        }
        # O print é a observação visual mais recente e prevalece sobre a coleta automática.
        entry.update({
            "likes": likes,
            "likesVerified": True,
            "likesSource": "tiktok-web",
            "format": fmt,
            "orangeCart": True,
            "screenshot": shot_rel,
            "status": "confirmado",
        })
        if obs.get("product"):
            entry["product"] = str(obs["product"])
        if obs.get("views") is not None:
            entry["views"] = g.normalize_likes(obs.get("views"))
        if not entry.get("cover") or not os.path.isfile(os.path.join(out, entry["cover"])):
            from PIL import Image
            os.makedirs(os.path.join(out, "covers"), exist_ok=True)
            cover_rel = os.path.join("covers", vid + ".jpg")
            with Image.open(os.path.join(out, shot_rel)) as im:
                im.convert("RGB").save(os.path.join(out, cover_rel), "JPEG", quality=88)
            entry["cover"] = cover_rel
        sources = list(entry.get("sources") or [])
        if "tiktok-web" not in sources:
            sources.append("tiktok-web")
        entry["sources"] = sources
        refs[vid] = entry
        rejected.pop(vid, None)
        confirmed += 1

    daily["references"] = g.sort_daily(list(refs.values()))
    daily["rejected"] = list(rejected.values())
    daily["browser"] = {
        "status": "bloqueado_parcial" if isinstance(browser, dict) and browser.get("blocked") is True else "ok",
        "updatedAt": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "confirmed": confirmed,
        "rejected": dropped,
    }
    g.write_json_file(daily_path, daily)
    return daily


def mark_blocked(out, daily=None):
    daily_path = os.path.join(out, g.DAILY_FILE)
    if daily is None:
        with open(daily_path, encoding="utf-8") as fh:
            daily = json.load(fh)
    daily["browser"] = {
        "status": "bloqueado",
        "updatedAt": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "fallback": "garimpo gratuito mantido sem alterações",
    }
    g.write_json_file(daily_path, daily)
    return daily


def main(argv=None):
    ap = argparse.ArgumentParser(description="Junta prints e observações do TikTok web às referências do dia")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--input", default=None, help="padrão: <out-dir>/navegador.json")
    ap.add_argument("--deliveries", default=os.path.join(g.REPO, "deliveries"))
    ap.add_argument("--seen-file", default=None, help="histórico somente leitura; padrão: <out-dir>/seen.json")
    ap.add_argument("--include-seen", action="store_true")
    ap.add_argument("--include-delivered", action="store_true")
    ap.add_argument("--blocked", action="store_true", help="registra bloqueio e mantém o garimpo gratuito")
    args = ap.parse_args(argv)
    out = os.path.abspath(args.out_dir)
    try:
        if args.blocked:
            daily = mark_blocked(out)
        else:
            daily = merge(out, args.input or os.path.join(out, g.BROWSER_FILE), args.deliveries,
                          args.seen_file, args.include_seen, args.include_delivered)
    except (OSError, ValueError) as exc:
        g.log("ERRO ao juntar resultados do navegador: %s" % exc)
        return 1
    print(json.dumps({"dailyReferences": os.path.join(out, g.DAILY_FILE),
                      "references": len(daily["references"]), "browser": daily.get("browser")},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
