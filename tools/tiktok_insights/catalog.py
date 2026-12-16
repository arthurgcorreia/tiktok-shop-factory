"""Junta deliveries/, examples/ e a lista do app. A lista do app não substitui um deliverable local."""
import json
import os
import urllib.request

from tools.tiktok_insights.paths import repo_root
from tools.tiktok_insights.timeline import load_context

APP_URL = "https://tiktok-shop-app-eta.vercel.app/api/deliverables"


def _read(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def local_projects(repo=None):
    repo = repo or repo_root()
    found = {}
    for folder in ("deliveries", "examples"):
        base = os.path.join(repo, folder)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name, "deliverable.json")
            data = _read(path)
            if not isinstance(data, dict):
                continue
            if name in found and folder != "deliveries":
                continue
            ctx = load_context(repo, name)
            found[name] = {
                "slug": name,
                "caption": data.get("caption") or "",
                "productName": data.get("productName") or "",
                "createdAt": data.get("createdAt") or "",
                "duration": ctx.get("duration"),
                "source": folder,
            }
    return found


def fetch_app_deliverables(url=None, timeout=20):
    url = url or os.environ.get("FACTORY_DELIVERABLES_URL") or APP_URL
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "tiktok-shop-factory-insights"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        payload = json.loads(res.read().decode("utf-8"))
    rows = payload.get("deliverables") if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        raise ValueError("resposta do app sem a lista deliverables")
    return rows


def load_app_rows(app_json=None, no_app=False):
    if app_json:
        payload = _read(app_json)
        if isinstance(payload, dict):
            return payload.get("deliverables") or [], None
        if isinstance(payload, list):
            return payload, None
        return [], "app-json inválido"
    if no_app:
        return [], None
    try:
        return fetch_app_deliverables(), None
    except Exception as exc:
        return [], "lista do app indisponível (%s)" % type(exc).__name__


def merge_projects(local, app_rows):
    projects = dict(local)
    for row in app_rows or []:
        if not isinstance(row, dict) or not row.get("id"):
            continue
        slug = str(row["id"])
        if slug in projects:
            projects[slug]["inApp"] = True
            if not projects[slug].get("caption"):
                projects[slug]["caption"] = row.get("caption") or ""
            continue
        projects[slug] = {
            "slug": slug,
            "caption": row.get("caption") or "",
            "productName": row.get("productName") or "",
            "createdAt": (row.get("createdAt") or "")[:10],
            "duration": None,
            "source": "app",
            "inApp": True,
        }
    return list(projects.values())
