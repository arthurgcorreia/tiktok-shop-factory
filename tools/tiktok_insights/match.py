"""Casa a legenda de um post com a legenda do deliverable. Não usa senha nem login."""
import os
import re
import unicodedata
from difflib import SequenceMatcher


def fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text


def caption_body(text):
    text = re.sub(r"#[\w\u00C0-\u017F]+", " ", str(text or ""))
    text = fold(text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def hashtags(text):
    return {fold(t) for t in re.findall(r"#[\w\u00C0-\u017F]+", str(text or ""))}


def score_caption(left, right):
    """1.0 quando o texto (sem hashtag) é o mesmo. Hashtag ausente num dos lados não pune."""
    a, b = caption_body(left), caption_body(right)
    if not a or not b:
        text = 0.0
    elif a == b:
        text = 1.0
    else:
        short, long = (a, b) if len(a) <= len(b) else (b, a)
        if long.startswith(short) and len(short) >= 20:
            text = 0.97
        else:
            text = SequenceMatcher(None, a, b).ratio()
    ha, hb = hashtags(left), hashtags(right)
    if not ha or not hb:
        return text
    jac = len(ha & hb) / len(ha | hb)
    return 0.8 * text + 0.2 * jac


def score_pair(project, post):
    score = score_caption(project.get("caption") or "", post.get("caption") or "")
    duration = project.get("duration")
    posted = post.get("durationS")
    if score >= 0.5 and duration and posted and abs(float(duration) - float(posted)) <= 3:
        score = min(1.0, score + 0.02)
    if project.get("slug") and project.get("slug") == post.get("slugGuess") and score >= 0.5:
        score = min(1.0, score + 0.02)
    return score


def load_override(analytics, repo, slug):
    for path in (
        os.path.join(analytics, slug, "override.json"),
        os.path.join(repo, "deliveries", slug, "post-override.json"),
    ):
        if not os.path.isfile(path):
            continue
        try:
            import json
            data = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and (data.get("tiktokPostId") or data.get("shareUrl")):
            data["_path"] = os.path.relpath(path, repo) if repo and path.startswith(repo) else path
            return data
    return None


def assign_posts(projects, posts, blocked_slugs=None):
    """Devolve uma lista alinhada a `posts`: status linked | ambiguous | unmatched."""
    blocked = set(blocked_slugs or [])
    candidates = [p for p in projects if p.get("slug") not in blocked]
    by_slug = {p["slug"]: p for p in candidates}
    scores = {}
    for i, post in enumerate(posts):
        for proj in candidates:
            scores[(i, proj["slug"])] = score_pair(proj, post)
    used_slugs, used_posts = set(), set()
    links = {}

    for i, post in enumerate(posts):
        forced = None
        guess = post.get("slugGuess")
        override = post.get("_override")
        if override and override.get("tiktokPostId") and str(override["tiktokPostId"]) == str(post.get("tiktokPostId")):
            if guess in by_slug:
                forced = by_slug[guess]
        if forced and forced["slug"] not in used_slugs:
            used_slugs.add(forced["slug"])
            used_posts.add(i)
            links[i] = {"status": "linked", "project": forced, "confidence": 1.0, "matchSource": "override"}

    while True:
        best = None
        for i, post in enumerate(posts):
            if i in used_posts:
                continue
            ranked = sorted(
                ((scores[(i, p["slug"])], p) for p in candidates if p["slug"] not in used_slugs),
                key=lambda item: -item[0],
            )
            if not ranked:
                continue
            score, proj = ranked[0]
            second = ranked[1][0] if len(ranked) > 1 else 0.0
            if score >= 0.72 and score - second >= 0.08 and (best is None or score > best[0]):
                best = (score, i, proj, second)
        if not best:
            break
        score, i, proj, second = best
        used_posts.add(i)
        used_slugs.add(proj["slug"])
        links[i] = {
            "status": "linked", "project": proj, "confidence": round(score, 4),
            "second": round(second, 4), "matchSource": "caption",
        }

    for i, post in enumerate(posts):
        if i in links:
            continue
        ranked = sorted(
            ((scores[(i, p["slug"])], p) for p in candidates if p["slug"] not in used_slugs),
            key=lambda item: -item[0],
        )
        score, proj = ranked[0] if ranked else (0.0, None)
        if score >= 0.55 and proj is not None:
            links[i] = {
                "status": "ambiguous", "project": proj, "confidence": round(score, 4),
                "matchSource": "ambiguous",
            }
        else:
            links[i] = {
                "status": "unmatched", "project": None, "confidence": round(score, 4),
                "matchSource": "slugGuess" if post.get("slugGuess") else "none",
            }
    return [links[i] for i in range(len(posts))]
