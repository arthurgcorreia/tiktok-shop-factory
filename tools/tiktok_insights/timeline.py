"""Acha timeline/cena de um slug e grava o plano que a retenção precisa."""
import json
import os
import shutil

PLAN_REL = (
    ("audio", "out", "plan.json"),
    ("audio", "plan.json"),
    ("audio", "mix", "plan.json"),
)


def _read(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def _events(plan):
    if not isinstance(plan, dict):
        return []
    cov = plan.get("coverage")
    items = cov.get("coverage") if isinstance(cov, dict) else cov if isinstance(cov, list) else None
    items = items if items is not None else plan.get("events") or []
    out = []
    for event in items:
        if isinstance(event, dict) and event.get("t") is not None:
            out.append({"t": float(event["t"]), "type": event.get("type") or "", "label": event.get("label") or ""})
    return out


def _hook_note(deliverable):
    if not isinstance(deliverable, dict):
        return ""
    notes = deliverable.get("prerenderNotes")
    if isinstance(notes, str):
        return notes
    if isinstance(notes, dict):
        for key in ("hookHowItWorks2s", "hookRealPain2s", "relatableCharacter"):
            if notes.get(key):
                return str(notes[key])
    return ""


def project_roots(repo, slug):
    work = os.environ.get("TSF_WORK_DIR") or os.path.join(repo, "work")
    return [
        os.path.join(repo, "deliveries", slug),
        os.path.join(repo, "examples", slug),
        os.path.join(work, slug),
    ]


def load_context(repo, slug):
    """Timeline + nota de gancho. Entregas sem timeline ainda mapeiam os momentos pelo relógio."""
    deliverable = None
    timeline = None
    events = []
    for root in project_roots(repo, slug):
        if deliverable is None:
            deliverable = _read(os.path.join(root, "deliverable.json"))
        if timeline is None:
            timeline = _read(os.path.join(root, "timeline.json")) or _read(os.path.join(root, "scene-plan.json"))
        if not events:
            for rel in PLAN_REL:
                events = _events(_read(os.path.join(root, *rel)))
                if events:
                    break
    shots = []
    if isinstance(timeline, dict):
        shots = list(timeline.get("shots") or [])
    reveal = None
    if isinstance(timeline, dict) and timeline.get("productRevealT") is not None:
        reveal = float(timeline["productRevealT"])
    duration = None
    if isinstance(timeline, dict) and timeline.get("duration"):
        duration = float(timeline["duration"])
    if reveal is None and isinstance(deliverable, dict) and deliverable.get("productRevealPct") and duration:
        reveal = float(deliverable["productRevealPct"]) * duration
    return {
        "slug": slug,
        "deliverable": deliverable if isinstance(deliverable, dict) else None,
        "caption": "" if not isinstance(deliverable, dict) else (deliverable.get("caption") or ""),
        "shots": shots,
        "duration": duration,
        "productRevealT": reveal,
        "events": events,
        "hookNote": _hook_note(deliverable),
        "productRevealPct": None if not isinstance(deliverable, dict) else deliverable.get("productRevealPct"),
    }


def write_scene_plan(project_root, timeline, overlay=None):
    """Grava scene-plan.json ao lado da timeline (o que a retenção precisa, sem vídeo)."""
    if not isinstance(timeline, dict):
        return None
    reveal = None
    pct = None
    if isinstance(overlay, dict):
        if overlay.get("productRevealT") is not None:
            reveal = overlay["productRevealT"]
        pct = overlay.get("productRevealPct")
    plan = {
        "fps": timeline.get("fps"),
        "duration": timeline.get("duration"),
        "productRevealT": reveal,
        "productRevealPct": pct,
        "cuts": timeline.get("cuts") or [],
        "shots": [
            {"id": s.get("id"), "start": s.get("start"), "end": s.get("end"), "kind": s.get("kind"), "desc": s.get("desc") or ""}
            for s in timeline.get("shots") or []
        ],
    }
    path = os.path.join(project_root, "scene-plan.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(plan, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, path)
    return path


def archive_for_delivery(project_root, slug, repo):
    """Copia timeline e scene-plan para deliveries/<slug>/ (só JSON)."""
    dest = os.path.join(repo, "deliveries", slug)
    copied = []
    for name in ("timeline.json", "scene-plan.json"):
        src = os.path.join(project_root, name)
        if not os.path.isfile(src):
            continue
        os.makedirs(dest, exist_ok=True)
        shutil.copy2(src, os.path.join(dest, name))
        copied.append(name)
    return copied
