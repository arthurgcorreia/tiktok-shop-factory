"""Importa curva de retenção (JSON do Studio, lote ou CSV) e roda o mesmo mapeamento da API.

Não entra na conta do TikTok. Não pede senha.
"""
import csv
import io
import json
import os
from datetime import datetime, timezone

from tools.tiktok_insights.catalog import load_app_rows, local_projects, merge_projects
from tools.tiktok_insights.curve import normalize_points
from tools.tiktok_insights.match import assign_posts
from tools.tiktok_insights.paths import analytics_dir, repo_root
from tools.tiktok_insights.reports import (
    baseline_markdown,
    learnings_markdown,
    parse_dt,
    summarize,
    video_markdown,
    write_status,
    _dump,
    _write,
)
from tools.tiktok_insights.timeline import load_context


def _full_watch(value, key_is_pct=False):
    if value is None or value == "":
        return None
    number = float(value)
    if key_is_pct or number > 1:
        return number / 100.0
    return number


def _curve_of(node):
    if isinstance(node, list):
        return node
    if not isinstance(node, dict):
        return []
    for key in ("curve", "video_view_retention", "retention", "points"):
        if node.get(key):
            return node[key]
    return []


def _post_from_mapping(slug_or_url, node):
    node = node if isinstance(node, dict) else {"curve": node}
    slug = node.get("slug") or node.get("slugGuess")
    share = node.get("shareUrl") or node.get("postUrl")
    if not slug and slug_or_url and not str(slug_or_url).startswith("http"):
        slug = slug_or_url
    if not share and slug_or_url and str(slug_or_url).startswith("http"):
        share = slug_or_url
    return _post_dict(node, slug=slug, share=share)


def _post_dict(node, slug=None, share=None):
    published = node.get("publishedAt") or node.get("postDate") or node.get("create_time")
    if isinstance(published, (int, float)) or (isinstance(published, str) and published.isdigit()):
        published = datetime.fromtimestamp(int(published), timezone.utc).isoformat()
    full_key = "fullWatchPct" if "fullWatchPct" in node else "full_video_watched_rate"
    return {
        "tiktokPostId": str(node.get("postId") or node.get("tiktokPostId") or node.get("item_id") or ""),
        "shareUrl": share or node.get("shareUrl") or node.get("postUrl") or node.get("share_url") or "",
        "publishedAt": published,
        "caption": node.get("caption") or "",
        "durationS": _float(node.get("durationS") if node.get("durationS") is not None else node.get("video_duration")),
        "views": _int(node.get("views") if node.get("views") is not None else node.get("video_views")),
        "avgWatch": _float(node.get("avgWatchTime") if node.get("avgWatchTime") is not None else node.get("average_time_watched")),
        "fullWatch": _full_watch(node.get(full_key) if full_key in node else node.get("fullWatch"), key_is_pct=("fullWatchPct" in node or "full_watch_pct" in node)),
        "retention": normalize_points(_curve_of(node)),
        "slugGuess": slug or node.get("slugGuess") or node.get("slug") or "",
        "impressionSources": node.get("impression_sources") or node.get("impressionSources") or [],
        "engagementLikes": node.get("engagement_likes") or node.get("engagementLikes") or [],
    }


def _float(value):
    if value is None or value == "":
        return None
    return float(value)


def _int(value):
    if value is None or value == "":
        return None
    return int(float(value))


def parse_json_document(payload):
    """Devolve (posts, not_found). Aceita o lote do Studio e os formatos genéricos."""
    if isinstance(payload, list):
        return [_post_from_mapping(None, item) for item in payload], []
    if not isinstance(payload, dict):
        raise ValueError("JSON de curva inválido")
    not_found = [str(s) for s in payload.get("notFound") or []]
    if isinstance(payload.get("posts"), list):
        return [_post_dict(item) for item in payload["posts"]], not_found
    if isinstance(payload.get("curves"), list):
        return [_post_from_mapping(None, item) for item in payload["curves"]], not_found
    if any(k in payload for k in ("curve", "video_view_retention", "retention", "caption", "postId")):
        return [_post_dict(payload)], not_found
    posts = []
    for key, node in payload.items():
        if key in {"source", "notFound", "readAt"}:
            continue
        posts.append(_post_from_mapping(key, node))
    if not posts:
        raise ValueError("nenhuma curva no JSON")
    return posts, not_found


def parse_csv(text, default_slug=None):
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV sem cabeçalho")
    fields = {name.strip().lower(): name for name in reader.fieldnames}
    def col(row, *names):
        for name in names:
            if name in fields and row.get(fields[name]) not in (None, ""):
                return row[fields[name]]
        return None
    grouped = {}
    order = []
    for row in reader:
        slug = col(row, "slug", "sluggest") or default_slug or ""
        share = col(row, "share_url", "shareurl", "posturl", "url") or ""
        key = slug or share
        if not key:
            raise ValueError("CSV precisa da coluna slug ou share_url (ou --slug)")
        if key not in grouped:
            grouped[key] = {"slug": slug, "shareUrl": share, "caption": col(row, "caption") or "",
                            "publishedAt": col(row, "published_at", "postdate"),
                            "views": col(row, "views", "video_views"),
                            "avgWatchTime": col(row, "avg_watch", "avgwatchtime", "average_time_watched"),
                            "fullWatchPct": col(row, "full_watch_pct", "fullwatchpct"),
                            "durationS": col(row, "duration", "durations", "video_duration"),
                            "postId": col(row, "post_id", "postid", "item_id"),
                            "curve": []}
            order.append(key)
        second = col(row, "second", "t")
        percentage = col(row, "percentage", "pct", "percent")
        if second is None or percentage is None:
            continue
        grouped[key]["curve"].append([float(second), float(percentage)])
        for field, dest in (("caption", "caption"), ("publishedAt", "publishedAt"), ("views", "views"),
                            ("avgWatchTime", "avgWatchTime"), ("fullWatchPct", "fullWatchPct"),
                            ("durationS", "durationS"), ("postId", "postId")):
            if not grouped[key].get(dest) and col(row, field):
                grouped[key][dest] = col(row, field)
    return [_post_dict(grouped[key], slug=grouped[key]["slug"], share=grouped[key]["shareUrl"]) for key in order]


def parse_path(path, default_slug=None):
    with open(path, encoding="utf-8") as handle:
        raw = handle.read()
    if path.lower().endswith(".csv"):
        return parse_csv(raw, default_slug=default_slug), []
    return parse_json_document(json.loads(raw))


def _age_hours(published, as_of):
    if not published or not as_of:
        return None
    return (as_of - published).total_seconds() / 3600.0


def choose_slot(published, as_of, forced=None):
    """Vídeo com menos de 7 dias vai para snapshot-48h. Com 7 dias ou mais, a curva atual é o snapshot-7d."""
    if forced in {"48h", "7d"}:
        age = _age_hours(published, as_of)
        return forced, bool(age is not None and age < 48 and forced == "48h")
    age = _age_hours(published, as_of)
    if age is None:
        return "48h", True
    if age >= 24 * 7:
        return "7d", False
    return "48h", age < 48


def _snapshot(post, slot, early, as_of, source):
    published = parse_dt(post.get("publishedAt"))
    age = _age_hours(published, as_of)
    reason = None
    if slot == "48h" and early:
        reason = "curva lida antes de completar 48 h; vale como snapshot de 48 h porque o vídeo ainda não tem 7 dias. O job não apaga esta curva. O snapshot de 7 dias fica para a próxima leitura."
    elif slot == "7d":
        reason = "vídeo com 7 dias ou mais: a curva atual foi gravada como snapshot de 7 dias."
    return {
        "slot": slot,
        "available": bool(post.get("retention")),
        "early": early,
        "ageHours": None if age is None else round(age, 2),
        "fetchedAt": as_of.astimezone(timezone.utc).replace(microsecond=0).isoformat() if as_of else None,
        "source": source,
        "publishedAt": None if published is None else published.isoformat(),
        "videoViews": post.get("views"),
        "averageTimeWatched": post.get("avgWatch"),
        "fullVideoWatchedRate": post.get("fullWatch"),
        "durationS": post.get("durationS"),
        "impressionSources": post.get("impressionSources") or [],
        "engagementLikes": post.get("engagementLikes") or [],
        "retention": post.get("retention") or [],
        "reason": reason,
    }


def _post_json(post, link):
    project = (link or {}).get("project") or {}
    return {
        "tiktokPostId": post.get("tiktokPostId") or "",
        "shareUrl": post.get("shareUrl") or "",
        "publishedAt": post.get("publishedAt"),
        "caption": post.get("caption") or "",
        "matchConfidence": link.get("confidence"),
        "matchSource": link.get("matchSource"),
        "slug": project.get("slug") or post.get("slugGuess") or "",
        "slugGuess": post.get("slugGuess") or "",
        "account": "@farodeprodutos",
    }


def load_saved_views(analytics, repo):
    """Relê snapshots já gravados para remontar BASELINE/LEARNINGS."""
    summaries = []
    if not os.path.isdir(analytics):
        return summaries
    for slug in sorted(os.listdir(analytics)):
        folder = os.path.join(analytics, slug)
        if not os.path.isdir(folder):
            continue
        snapshot = None
        for name in ("snapshot-7d.json", "snapshot-48h.json"):
            path = os.path.join(folder, name)
            if not os.path.isfile(path):
                continue
            try:
                data = json.load(open(path, encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if data.get("available") and data.get("retention"):
                snapshot = data
                break
        if not snapshot:
            continue
        post = {}
        post_path = os.path.join(folder, "post.json")
        if os.path.isfile(post_path):
            try:
                post = json.load(open(post_path, encoding="utf-8"))
            except (OSError, ValueError):
                post = {}
        ctx = load_context(repo, slug)
        summaries.append(summarize(slug, post, snapshot, ctx))
    return summaries


def write_video(analytics, repo, slug, post, link, snapshot):
    folder = os.path.join(analytics, slug)
    os.makedirs(folder, exist_ok=True)
    post_doc = _post_json(post, link)
    if post.get("publishedAt"):
        published = parse_dt(post["publishedAt"])
        post_doc["publishedAt"] = None if published is None else published.isoformat()
    _dump(os.path.join(folder, "post.json"), post_doc)
    _dump(os.path.join(folder, "snapshot-%s.json" % snapshot["slot"]), snapshot)
    if snapshot["slot"] == "7d" and not os.path.isfile(os.path.join(folder, "snapshot-48h.json")):
        _dump(os.path.join(folder, "snapshot-48h.json"), {
            "slot": "48h", "available": False, "early": False,
            "reason": "a janela de 48 h já tinha passado quando a curva foi lida; a curva atual está em snapshot-7d.json",
            "retention": [],
        })
    ctx = load_context(repo, slug)
    summary = summarize(slug, post_doc, snapshot, ctx)
    _write(os.path.join(folder, "insights.md"), video_markdown(summary))
    _dump(os.path.join(folder, "insights.json"), summary)
    return summary


def write_aggregates(analytics, repo, summaries, pending, source, as_of):
    generated = as_of.astimezone(timezone.utc).replace(microsecond=0).isoformat() if as_of else datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    learnings_md, rules, recurring = learnings_markdown(summaries, pending, generated)
    _write(os.path.join(analytics, "BASELINE.md"), baseline_markdown(summaries, pending, generated, source))
    _write(os.path.join(analytics, "LEARNINGS.md"), learnings_md)
    _dump(os.path.join(analytics, "baseline.json"), {
        "generatedAt": generated,
        "source": source,
        "videos": [
            {
                "slug": s["slug"], "postId": s.get("postId"), "at1": s.get("at1"), "at2": s.get("at2"),
                "at3": s.get("at3"), "dropAt1": s.get("dropAt1"), "avgWatch": s.get("avgWatch"),
                "views": s.get("views"), "topDrop": (s.get("topDrops") or [None])[0],
            }
            for s in summaries
        ],
        "pending": pending,
    })
    _dump(os.path.join(analytics, "learnings.json"), {
        "generatedAt": generated,
        "videosWithCurve": len(summaries),
        "rules": rules,
        "recurring": recurring,
        "pending": [p["slug"] for p in pending],
    })
    _dump(os.path.join(analytics, "catalog.json"), {
        "generatedAt": generated,
        "linked": [{"slug": s["slug"], "tiktokPostId": s.get("postId"), "matchConfidence": s.get("matchConfidence"), "matchSource": s.get("matchSource")} for s in summaries],
        "pending": pending,
    })


def pending_rows(projects, linked_slugs, not_found):
    rows = []
    seen = set()
    for slug in not_found:
        if slug in linked_slugs or slug in seen:
            continue
        seen.add(slug)
        rows.append({"slug": slug, "status": "sem_post", "reason": "entrega ainda não postada; a rotina diária tenta de novo"})
    for project in projects:
        slug = project["slug"]
        if slug in linked_slugs or slug in seen:
            continue
        seen.add(slug)
        rows.append({"slug": slug, "status": "sem_curva", "reason": "sem post casado nesta leitura; a rotina diária tenta de novo"})
    rows.sort(key=lambda item: item["slug"])
    return rows


def import_document(posts, not_found, source, as_of=None, app_json=None, no_app=False, forced_slot=None, repo=None, analytics=None):
    repo = repo or repo_root()
    analytics = analytics or analytics_dir()
    as_of = as_of or datetime.now(timezone.utc)
    app_rows, app_error = load_app_rows(app_json=app_json, no_app=no_app)
    projects = merge_projects(local_projects(repo), app_rows)
    links = assign_posts(projects, posts, blocked_slugs=not_found)
    summaries = []
    linked_slugs = set()
    ambiguous = []
    for post, link in zip(posts, links):
        project = link.get("project")
        if link["status"] == "linked" and project:
            slug = project["slug"]
        elif post.get("slugGuess") and post["slugGuess"] not in set(not_found):
            slug = post["slugGuess"]
            if link["status"] != "linked":
                link = dict(link, matchSource="slugGuess", project={"slug": slug})
        else:
            ambiguous.append({"caption": post.get("caption"), "status": link["status"], "confidence": link.get("confidence")})
            continue
        published = parse_dt(post.get("publishedAt"))
        slot, early = choose_slot(published, as_of, forced_slot if forced_slot and forced_slot != "auto" else None)
        snapshot = _snapshot(post, slot, early, as_of, source)
        if not snapshot["available"]:
            ambiguous.append({"slug": slug, "status": "curva_vazia"})
            continue
        summaries.append(write_video(analytics, repo, slug, post, link, snapshot))
        linked_slugs.add(slug)
    pending = pending_rows(projects, linked_slugs, not_found)
    write_aggregates(analytics, repo, load_saved_views(analytics, repo) or summaries, pending, source, as_of)
    detail = "Curvas gravadas: %d. Pendentes: %d." % (len(linked_slugs), len(pending))
    if app_error:
        detail += " " + app_error + "."
    if ambiguous:
        detail += " Sem pasta: %d." % len(ambiguous)
    write_status(
        analytics,
        "baseline importado; API ainda opcional",
        detail + "\n\nO job diário preenche o snapshot de 7 dias e casa o que ainda não tem post. "
        "Sem TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN e TIKTOK_BUSINESS_ID ele só registra que está aguardando credenciais/aprovação da API e não apaga estas curvas.",
    )
    return {"linked": sorted(linked_slugs), "pending": pending, "ambiguous": ambiguous, "appError": app_error}


def import_path(path, **kwargs):
    posts, not_found = parse_path(path, default_slug=kwargs.pop("default_slug", None))
    source = kwargs.pop("source", None) or os.path.basename(path)
    return import_document(posts, not_found, source, **kwargs)
