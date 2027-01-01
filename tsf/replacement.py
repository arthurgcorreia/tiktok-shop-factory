"""Correspondência conservadora entre versões de uma entrega."""
import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,96}")
VERSION_RE = re.compile(r"(.+)-v([1-9][0-9]*)")
RETAINED = {
    "barbeador-3em1-3d-v1", "fronha-cetim-3d-v1", "projetor-hy320-3d-v2",
    "desodorante-cristal-2d-v1", "desodorante-cristal-2d-v2",
    "desodorante-cristal-2d-v3", "desodorante-cristal-2d-v4",
}


def valid_slug(value):
    return isinstance(value, str) and SLUG_RE.fullmatch(value) is not None


def read_json(path, default=None):
    if not os.path.isfile(path):
        return {} if default is None else default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def historical(repo=REPO):
    data = read_json(os.path.join(repo, "config", "deliveries_before_feedback_20270101.json"))
    return set(data.get("slugs") or [])


def norm(value):
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return " ".join(value.split())


def timestamp(value):
    try:
        s = str(value or "").strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone(timedelta(hours=-3)))
        return dt
    except (ValueError, TypeError):
        return None


def explicit_replacements(meta):
    """None = inferir pelo slug; [] = vídeo independente, não substituir nenhum."""
    if "replaces" not in meta:
        return None
    raw = meta["replaces"]
    values = [raw] if isinstance(raw, str) else raw
    if not isinstance(values, list) or any(not valid_slug(v) for v in values):
        raise ValueError("substituições em replaces devem ser uma lista de slugs válidos")
    if len(set(values)) != len(values):
        raise ValueError("replaces contém slugs repetidos")
    return values


def local_meta(repo, slug):
    base = os.path.join(repo, "deliveries", slug)
    d = read_json(os.path.join(base, "deliverable.json"))
    if not d:
        return None
    card = read_json(os.path.join(base, "card.json"))
    story = read_json(os.path.join(base, "contracts", "story.json"))
    return combine(d, card, story)


def combine(d, card, story):
    situation = story.get("situation") or {}
    out = {
        "productName": d.get("productName") or card.get("productName") or "",
        "referenceUrl": card.get("referenceUrl") or d.get("referenceUrl") or "",
        "premise": situation.get("premise", "") if isinstance(situation, dict) else "",
        "createdAt": d.get("createdAt") or "",
    }
    if "replaces" in d:
        out["replaces"] = d["replaces"]
    return out


def same(a, b):
    return bool(norm(a)) and norm(a) == norm(b)


def match(new, old, nm, om, newer_at=None, older_at=None):
    """Retorna (corresponde, motivo). Nunca casa por produto ou prefixo isolado."""
    if not valid_slug(new) or not valid_slug(old) or new == old:
        return False, "slugs inválidos ou iguais"
    if new in RETAINED or old in RETAINED:
        return False, "entrega retida"
    if not nm or not om:
        return False, "metadados ausentes"
    explicit = explicit_replacements(nm)
    a, b = VERSION_RE.fullmatch(new), VERSION_RE.fullmatch(old)
    family = bool(a and b and a.group(1) == b.group(1))
    if explicit is not None:
        if old not in explicit:
            return False, "não declarado em replaces"
    elif not (family and int(b.group(2)) < int(a.group(2))):
        return False, "não é versão anterior da mesma série"
    if family and int(b.group(2)) >= int(a.group(2)):
        return False, "a versão indicada não é anterior"

    nt = timestamp(newer_at or nm.get("createdAt"))
    ot = timestamp(older_at or om.get("createdAt"))
    if not nt or not ot or ot > nt:
        return False, "ordem cronológica ausente ou invertida"

    product = same(nm.get("productName"), om.get("productName"))
    if not product:
        return False, "produtos diferentes ou não identificados"
    if explicit is not None:
        return True, "substituição declarada em replaces"
    if same(nm.get("referenceUrl"), om.get("referenceUrl")):
        return True, "mesma série, mesmo produto e mesma referência"
    if same(nm.get("premise"), om.get("premise")):
        return True, "mesma série, mesmo produto e mesma história"
    return False, "sem confirmação de mesma referência ou história; declare replaces se for substituição"


def validate_replacements(repo, slug, meta):
    try:
        values = explicit_replacements(meta)
    except ValueError as e:
        return [str(e)]
    errors = []
    if values is None:
        return errors
    base = os.path.join(repo, "deliveries", slug)
    nm = combine(meta, read_json(os.path.join(base, "card.json")),
                 read_json(os.path.join(base, "contracts", "story.json")))
    for old in values:
        if old == slug:
            errors.append(f"{slug}: replaces não pode apontar para a própria entrega")
            continue
        om = local_meta(repo, old)
        if om is None:
            # Entrega antiga que existe só no app: conferida pelo script na hora de retirar.
            continue
        ok, why = match(slug, old, nm, om)
        if not ok:
            errors.append(f"{slug}: substituição inválida de {old}: {why}")
    return errors
