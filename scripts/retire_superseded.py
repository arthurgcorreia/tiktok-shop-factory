#!/usr/bin/env python3
"""Retira da lista pronta as versões anteriores de uma entrega já verificada no app.

Uso:
  python scripts/retire_superseded.py --all
  python scripts/retire_superseded.py --slug produto-3d-v2 --apply
  python scripts/retire_superseded.py --workflow --before <sha> --apply

Sem --apply, apenas mostra o que faria. Não apaga arquivos e não grava feedback.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)
from tsf.replacement import (
    RETAINED, combine, VERSION_RE, explicit_replacements, historical, local_meta,
    match, read_json, timestamp, valid_slug,
)

APP = "https://tiktok-shop-app-eta.vercel.app"
RAW = "https://raw.githubusercontent.com/arthurgcorreia/tiktok-shop-factory"


class Pending(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, base=APP):
        self.base = base.rstrip("/")

    def request(self, path, method="GET", data=None, auth=False):
        headers = {"User-Agent": "tiktok-shop-factory", "Cache-Control": "no-cache"}
        if auth:
            token = os.environ.get("FACTORY_QUEUE_TOKEN")
            if not token:
                raise RuntimeError("FACTORY_QUEUE_TOKEN ausente no ambiente")
            headers["Authorization"] = "Bearer " + token
        body = None
        if data is not None:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=body, headers=headers, method=method)
        opener = urllib.request.build_opener(NoRedirect())
        with opener.open(req, timeout=60) as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status} em {path}")
            return r.read()

    def json(self, path, **kw):
        return json.loads(self.request(path, **kw))

    def deliveries(self):
        return {x["id"]: x for x in self.json("/api/deliverables?status=todos")["deliverables"]}

    def get(self, slug):
        return self.json("/api/deliverables/" + urllib.parse.quote(slug, safe=""))["deliverable"]

    def feedback(self):
        return {x["slug"]: x for x in self.json("/api/feedback", auth=True)["feedback"]}

    def retire(self, slug):
        # PATCH altera somente o status. /review gravaria feedback como se fosse do Arthur.
        self.json("/api/deliverables/" + urllib.parse.quote(slug, safe=""),
                  method="PATCH", data={"status": "descartado"})

    def remote_meta(self, slug, item):
        url = urllib.parse.urlsplit(str(item.get("videoUrl") or ""))
        ref = urllib.parse.parse_qs(url.query).get("ref", [""])[0]
        if len(ref) != 40 or any(c not in "0123456789abcdef" for c in ref):
            return None

        def fetch(name, required=False):
            try:
                req = urllib.request.Request(f"{RAW}/{ref}/deliveries/{slug}/{name}",
                                             headers={"User-Agent": "tiktok-shop-factory"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                if e.code == 404 and not required:
                    return {}
                raise
        d = fetch("deliverable.json", required=False)
        if not d:
            return None
        return combine(d, fetch("card.json"), fetch("contracts/story.json"))


def local_hash(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return os.path.getsize(path), h.hexdigest()


def verify_live(repo, client, slug, entries, attempts=1, delay=0):
    entry = entries.get(slug)
    if not entry:
        raise Pending(f"{slug}: ausente de deliveries/index.json")
    last = ""
    for i in range(max(1, attempts)):
        try:
            item = client.get(slug)
            if item.get("id") != slug:
                raise Pending(f"{slug}: resposta do app não corresponde à entrega")
            if item.get("status") not in ("pronto", "postado"):
                raise Pending(f"{slug}: versão nova não está disponível (status {item.get('status')})")
            for kind, field, default in (("video", "videoFile", "video-web.mp4"),
                                         ("cover", "coverFile", "cover.jpg")):
                path = os.path.join(repo, "deliveries", slug, entry.get(field) or default)
                expected = local_hash(path)
                indexed = (entry.get(kind + "Bytes"), entry.get(kind + "Sha1"))
                if expected != indexed:
                    raise Pending(f"{slug}: {kind} local diverge do índice")
                url = item.get(kind + "Url") or ""
                parsed = urllib.parse.urlsplit(url)
                if parsed.scheme or parsed.netloc or not parsed.path.startswith(
                        "/api/media/" + slug + "/"):
                    raise Pending(f"{slug}: URL de {kind} inesperada")
                content = client.request(url)
                actual = (len(content), hashlib.sha1(content).hexdigest())
                if actual != expected:
                    raise Pending(f"{slug}: {kind} no app ainda não corresponde à entrega")
            ref = entry.get("referenceUrl")
            if ref and item.get("referenceUrl") != ref:
                raise Pending(f"{slug}: referenceUrl no app diverge")
            return item
        except (Pending, urllib.error.URLError, OSError, ValueError, KeyError) as e:
            last = str(e)
            if i + 1 < attempts:
                time.sleep(delay)
    raise Pending(last or f"{slug}: não verificado")


def run(repo, client, slugs, apply=False, attempts=1, delay=0, log=print):
    index = read_json(os.path.join(repo, "deliveries", "index.json"))
    entries = {x["id"]: x for x in index.get("deliverables", [])}
    live = client.deliveries()
    failures = []
    retired = []
    cache = {}

    def meta(slug):
        if slug not in cache:
            value = local_meta(repo, slug)
            if value is None and slug in live:
                value = client.remote_meta(slug, live[slug])
            cache[slug] = value
        return cache[slug]

    # Versões mais recentes primeiro; um item já retirado não é alterado novamente.
    ordered = sorted(set(slugs), key=lambda s: (str(entries.get(s, {}).get("createdAt", "")), s), reverse=True)
    for new in ordered:
        if not valid_slug(new):
            raise ValueError(f"slug inválido: {new!r}")
        if new in RETAINED:
            continue
        if new not in entries:
            continue
        try:
            nm = meta(new)
            if not nm:
                continue
            explicit = explicit_replacements(nm)
            candidates = []
            for old, item in live.items():
                if old == new or old in RETAINED or item.get("status") != "pronto":
                    continue
                # Evita consultas remotas para vídeos sem relação.
                if explicit is not None:
                    if old not in explicit:
                        continue
                else:
                    a, b = VERSION_RE.fullmatch(new), VERSION_RE.fullmatch(old)
                    if not (a and b and a.group(1) == b.group(1)
                            and int(b.group(2)) < int(a.group(2))):
                        continue
                om = meta(old)
                ok, why = match(
                    new, old, nm, om,
                    newer_at=entries[new].get("createdAt"),
                    older_at=(entries.get(old) or item).get("createdAt"),
                )
                if ok:
                    candidates.append((old, why))
                else:
                    log(f"mantido: {old}; não substituído por {new} ({why})")
            if not candidates:
                continue
            if live.get(new, {}).get("status") == "descartado":
                log(f"mantidas versões anteriores: {new} foi descartado pelo Arthur")
                continue

            verify_live(repo, client, new, entries, attempts=attempts, delay=delay)
            for old, why in candidates:
                current_old = client.get(old)
                if current_old.get("status") != "pronto":
                    log(f"mantido: {old} (status {current_old.get('status')})")
                    continue
                current_new = client.get(new)
                if current_new.get("status") not in ("pronto", "postado"):
                    raise Pending(f"{new}: versão nova deixou de estar disponível")
                feedback = client.feedback().get(old)
                if feedback and feedback.get("status") == "pronto":
                    ft = timestamp(feedback.get("updatedAt"))
                    nt = timestamp(entries[new].get("createdAt"))
                    # O Arthur restaurou manualmente a versão antiga depois da nova entrega.
                    restored_later = ft and nt and ft >= nt
                    if restored_later:
                        log(f"mantido: {old} (restaurado pelo Arthur depois de {new})")
                        continue
                if not apply:
                    log(f"retiraria: {old} -> {new} ({why})")
                    continue
                client.retire(old)
                final = None
                for i in range(max(1, attempts)):
                    final = client.get(old).get("status")
                    if final == "descartado":
                        break
                    if i + 1 < attempts:
                        time.sleep(delay)
                if final != "descartado":
                    raise RuntimeError(f"{old}: retirada não confirmada (status {final})")
                live[old]["status"] = "descartado"
                retired.append((old, new))
                log(f"retirada automática: {old} substituído por {new}; arquivos e feedback preservados")
        except (Pending, RuntimeError, urllib.error.URLError, OSError, ValueError, KeyError) as e:
            failures.append(f"{new}: {e}")
            log(f"FALHA {new}: {e}")
    log(f"ok: {len(retired)} versão(ões) retirada(s)" if not failures
        else f"{len(failures)} falha(s); {len(retired)} versão(ões) retirada(s)")
    return 1 if failures else 0


def changed_slugs(repo, before):
    if not before or set(before) == {"0"}:
        return set()
    p = subprocess.run(["git", "diff", "--name-only", before, "HEAD", "--", "deliveries/"],
                       cwd=repo, capture_output=True, text=True)
    if p.returncode != 0:
        return set()
    out = set()
    for line in p.stdout.splitlines():
        parts = line.split("/")
        if len(parts) >= 3 and parts[0] == "deliveries" and valid_slug(parts[1]):
            out.add(parts[1])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--slug", action="append", help="nova versão; pode repetir")
    mode.add_argument("--all", action="store_true", help="conferir todas as entregas do índice")
    mode.add_argument("--workflow", "--new", dest="workflow", action="store_true", help="entregas alteradas e novas desde esta regra")
    ap.add_argument("--before", default="", help="commit anterior ao push")
    ap.add_argument("--apply", action="store_true", help="aplicar após verificar a nova versão no app")
    ap.add_argument("--attempts", type=int, default=1)
    ap.add_argument("--delay", type=float, default=5)
    ap.add_argument("--repo", default=REPO)
    args = ap.parse_args(argv)
    repo = os.path.abspath(args.repo)
    index = {x["id"] for x in read_json(os.path.join(repo, "deliveries", "index.json")).get("deliverables", [])}
    if args.slug:
        missing = [s for s in args.slug if s not in index]
        if missing:
            ap.error("fora de deliveries/index.json: " + ", ".join(missing))
        slugs = set(args.slug)
    elif args.all:
        slugs = index
    else:
        changed = changed_slugs(repo, args.before)
        # Entregas novas também entram se uma execução pendente anterior foi substituída na fila do CI.
        slugs = (changed | (index - historical(repo))) & index
    if not slugs:
        print("ok: nenhuma nova versão para conferir")
        return 0
    return run(repo, Client(), slugs, apply=args.apply, attempts=args.attempts, delay=args.delay)


if __name__ == "__main__":
    sys.exit(main())
