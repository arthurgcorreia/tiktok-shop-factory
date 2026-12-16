"""Curva de retenção: normaliza, interpola e mapeia cada segundo na cena."""
import re

MOMENT_NEEDLES = {
    "hook": ["gancho", "primeiro frame", "primeiro segundo"],
    "character": ["personagem", "boneco"],
    "product": ["produto", "revelação", "revelacao"],
    "cta": ["cta", "seta", "coment"],
}
MOMENT_LABELS = {
    "hook": "gancho (0–2 s)",
    "character": "entrada do personagem",
    "product": "revelação do produto",
    "cta": "CTA / final",
}


def normalize_points(raw):
    """Aceita [[segundo, percentual], ...] ou [{second, percentage}]. Percentual vira fração 0–1."""
    points = []
    for item in raw or []:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            second, pct = item[0], item[1]
        elif isinstance(item, dict):
            second = item.get("second", item.get("t"))
            pct = item.get("percentage", item.get("pct"))
        else:
            continue
        if second is None or pct is None:
            continue
        points.append((float(second), float(pct)))
    points.sort()
    if not points:
        return []
    scale = 100.0 if max(pct for _, pct in points) > 1.5 else 1.0
    out = []
    for second, pct in points:
        frac = pct / scale
        if out and abs(out[-1]["second"] - second) < 1e-6:
            out[-1]["percentage"] = frac
        else:
            out.append({"second": second, "percentage": frac})
    return out


def at(points, t):
    if not points:
        return None
    if t <= points[0]["second"]:
        return points[0]["percentage"]
    if t >= points[-1]["second"]:
        return points[-1]["percentage"]
    for left, right in zip(points, points[1:]):
        if left["second"] <= t <= right["second"]:
            span = right["second"] - left["second"] or 1.0
            weight = (t - left["second"]) / span
            return left["percentage"] * (1 - weight) + right["percentage"] * weight
    return points[-1]["percentage"]


def segment_drops(points):
    drops = []
    for left, right in zip(points, points[1:]):
        dt = right["second"] - left["second"]
        if dt <= 0:
            continue
        drop = left["percentage"] - right["percentage"]
        drops.append({
            "fromS": left["second"],
            "toS": right["second"],
            "drop": drop,
            "perSecond": drop / dt,
            "fromPct": left["percentage"],
            "toPct": right["percentage"],
        })
    return drops


def _shot_at(shots, t):
    if not shots:
        return None
    for shot in shots:
        start, end = float(shot.get("start") or 0), float(shot.get("end") or 0)
        if start <= t < end:
            return shot
    last = shots[-1]
    if abs(float(last.get("end") or 0) - t) < 1e-6:
        return last
    return None


def _first(shots, pred):
    for shot in shots or []:
        if pred(shot):
            return shot
    return None


def moment_windows(ctx, duration):
    shots = (ctx or {}).get("shots") or []
    dur = float(duration or 0)
    windows = [("hook", "gancho (0–2 s)", 0.0, min(2.0, dur) if dur else 2.0)]
    character = _first(shots, lambda s: s.get("kind") == "character" or re.search(r"personagem|boneco", s.get("desc") or "", re.I))
    if character:
        windows.append(("character", "entrada do personagem", float(character["start"]), float(character["end"])))
    elif dur:
        windows.append(("character", "entrada do personagem", min(3.0, dur), min(6.0, dur)))
    reveal = (ctx or {}).get("productRevealT")
    if reveal is None:
        product = _first(shots, lambda s: s.get("kind") == "product" or re.search(r"produto real|foto real", s.get("desc") or "", re.I))
        if product:
            reveal = float(product["start"])
    if reveal is not None and dur:
        windows.append(("product", "revelação do produto", float(reveal), min(dur, float(reveal) + 3)))
    cta = _first(shots, lambda s: s.get("kind") == "cta" or re.search(r"\bCTA\b|seta", s.get("desc") or ""))
    if cta:
        windows.append(("cta", "CTA / final", float(cta["start"]), float(cta["end"])))
    elif dur:
        windows.append(("cta", "CTA / final", max(0.0, dur - 6), dur))
    return windows


def moment_for_time(windows, t):
    for item in windows:
        if item[2] <= t < item[3] or abs(t - item[2]) < 1e-6:
            return item[0]
    return "other"


def nearby_events(events, t, window=1.5, limit=4):
    ranked = sorted(events or [], key=lambda e: abs(float(e.get("t") or 0) - t))
    out = []
    for event in ranked:
        if abs(float(event.get("t") or 0) - t) > window:
            continue
        out.append({"t": round(float(event["t"]), 2), "type": event.get("type") or "", "label": event.get("label") or ""})
        if len(out) >= limit:
            break
    return out


def scene_rows(shots, points):
    rows = []
    for shot in shots or []:
        start, end = float(shot.get("start") or 0), float(shot.get("end") or 0)
        a, b = at(points, start), at(points, end)
        if a is None or b is None:
            continue
        rows.append({
            "id": shot.get("id"),
            "desc": shot.get("desc") or "",
            "kind": shot.get("kind"),
            "start": start,
            "end": end,
            "atStart": a,
            "atEnd": b,
            "drop": a - b,
        })
    return rows


def first_scene_text(ctx):
    shots = (ctx or {}).get("shots") or []
    if shots:
        shot = shots[0]
        desc = (shot.get("desc") or "").strip()
        if desc:
            return "%s: %s" % (shot.get("id") or "s01", desc)
    note = (ctx or {}).get("hookNote") or ""
    return note.strip()


def analyze(points, ctx, duration, events=None):
    points = points or []
    dur = float(duration or (points[-1]["second"] if points else 0) or 0)
    windows = moment_windows(ctx, dur)
    moments = []
    for mid, label, start, end in windows:
        a, b = at(points, start), at(points, end)
        shot = _shot_at((ctx or {}).get("shots") or [], start + 0.05)
        moments.append({
            "id": mid,
            "label": label,
            "start": start,
            "end": end,
            "atStart": a,
            "atEnd": b,
            "drop": None if a is None or b is None else a - b,
            "sceneId": None if not shot else shot.get("id"),
            "sceneDesc": "" if not shot else (shot.get("desc") or ""),
        })
    drops = [d for d in segment_drops(points) if d["drop"] > 0.01]
    drops.sort(key=lambda d: -d["drop"])
    top = []
    for drop in drops[:3]:
        shot = _shot_at((ctx or {}).get("shots") or [], drop["fromS"])
        top.append(dict(drop, **{
            "sceneId": None if not shot else shot.get("id"),
            "sceneDesc": "" if not shot else (shot.get("desc") or ""),
            "moment": moment_for_time(windows, drop["fromS"]),
            "events": nearby_events(events, drop["toS"]),
        }))
    at1 = at(points, 1)
    at0 = at(points, 0)
    return {
        "duration": dur,
        "at1": at1,
        "at2": at(points, 2),
        "at3": at(points, 3),
        "dropAt1": None if at0 is None or at1 is None else at0 - at1,
        "moments": moments,
        "topDrops": top,
        "scenes": scene_rows((ctx or {}).get("shots") or [], points),
        "firstScene": first_scene_text(ctx),
        "hasTimeline": bool((ctx or {}).get("shots")),
    }
