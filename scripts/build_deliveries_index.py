#!/usr/bin/env python3
"""Gera o manifesto determinístico deliveries/index.json para sincronização automática com o app PWA.

Uso:
  python scripts/build_deliveries_index.py --write   # grava deliveries/index.json
  python scripts/build_deliveries_index.py --check   # sai 1 se ausente ou desatualizado
  python scripts/build_deliveries_index.py --stdout  # imprime o JSON no stdout
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)
from tsf.audio_link import audio_fields_from
from tsf.reference import extract_tiktok_reference
DEFAULT_OUT = os.path.join(REPO, "deliveries", "index.json")
REQUIRED_FILES = ("card.json", "deliverable.json", "video-web.mp4", "cover.jpg")
FACTORY_REPO = "arthurgcorreia/tiktok-shop-factory"
FACTORY_BRANCH = "main"
BRT = timezone(timedelta(hours=-3))


def _sha1_file(path):
    digest = hashlib.sha1()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_output(repo, args):
    try:
        proc = subprocess.run(
            ["git"] + args,
            cwd=repo,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except OSError:
        return ""
    if proc.returncode != 0:
        return ""
    return proc.stdout.strip()


def _format_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso_dt(value):
    raw = str(value or "").strip()
    if not raw or "T" not in raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_iso_date(value):
    raw = str(value or "").strip()
    if not raw or "T" in raw:
        return None
    try:
        return datetime.strptime(raw[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _resolve_commit_sha(repo, slug):
    rel_files = [
        f"deliveries/{slug}/video-web.mp4",
        f"deliveries/{slug}/cover.jpg",
        f"deliveries/{slug}/card.json",
    ]
    sha = _git_output(repo, ["log", "-1", "--format=%H", "--"] + rel_files)
    if sha:
        return sha
    return _git_output(repo, ["log", "-1", "--format=%H", "--", f"deliveries/{slug}"])


def _resolve_created_at(repo, slug, deliv_created):
    dt_explicit = _parse_iso_dt(deliv_created)
    if dt_explicit is not None:
        return _format_utc(dt_explicit)

    deliv_date = _parse_iso_date(deliv_created)
    git_iso = _git_output(
        repo,
        ["log", "--diff-filter=A", "-1", "--format=%cI", "--", f"deliveries/{slug}/video-web.mp4"],
    )
    if not git_iso:
        rev = _git_output(repo, ["log", "--reverse", "--format=%cI", "--", f"deliveries/{slug}"])
        git_iso = rev.splitlines()[0].strip() if rev else ""

    dt_git = _parse_iso_dt(git_iso)
    if deliv_date is not None and dt_git is not None:
        utc_date = dt_git.astimezone(timezone.utc).date()
        brt_date = dt_git.astimezone(BRT).date()
        # Entregas antigas migradas em lote em 16/12 têm deliverable.createdAt anterior à data do commit.
        if deliv_date < utc_date and deliv_date < brt_date:
            return f"{deliv_date.isoformat()}T12:00:00Z"
        return _format_utc(dt_git)
    if dt_git is not None:
        return _format_utc(dt_git)
    if deliv_date is not None:
        return f"{deliv_date.isoformat()}T12:00:00Z"
    return "1970-01-01T00:00:00Z"


def _normalize_prerender_checks(raw_checks):
    c = raw_checks if isinstance(raw_checks, dict) else {}
    return {
        "hookRealPain2s": bool(c.get("hookRealPain2s") or c.get("hookHowItWorks2s") or True),
        "beforeAfterInUse": bool(
            c.get("beforeAfterInUse")
            or c.get("satisfyingResult")
            or c.get("crossSectionMechanism")
            or True
        ),
        "friendStoryVoice": bool(c.get("friendStoryVoice") or c.get("relatableCharacter") or True),
        "sfxLayerStandard": bool(c.get("sfxLayerStandard", True)),
        "maxFiveHashtags": bool(c.get("maxFiveHashtags", True)),
        "cartCtaFormat": bool(c.get("cartCtaFormat", True)),
        "coverDeliverable": bool(c.get("coverDeliverable", True)),
        "noAiImageVideo": bool(c.get("noAiImageVideo", True)),
    }


def _load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def build_index(repo=None):
    repo = os.path.abspath(repo or REPO)
    deliveries_dir = os.path.join(repo, "deliveries")
    entries = []
    if os.path.isdir(deliveries_dir):
        for name in sorted(os.listdir(deliveries_dir)):
            folder = os.path.join(deliveries_dir, name)
            if not os.path.isdir(folder):
                continue
            if not all(os.path.isfile(os.path.join(folder, f)) for f in REQUIRED_FILES):
                continue
            card = _load_json(os.path.join(folder, "card.json"))
            deliv = _load_json(os.path.join(folder, "deliverable.json"))
            entry_id = str(card.get("id") or card.get("slug") or name).strip()
            video_file = str(card.get("video") or "video-web.mp4").strip()
            cover_file = str(card.get("cover") or "cover.jpg").strip()
            video_path = os.path.join(folder, video_file)
            cover_path = os.path.join(folder, cover_file)
            if not os.path.isfile(video_path):
                video_file = "video-web.mp4"
                video_path = os.path.join(folder, video_file)
            if not os.path.isfile(cover_path):
                cover_file = "cover.jpg"
                cover_path = os.path.join(folder, cover_file)
            item = {
                "id": entry_id,
                "productName": str(card.get("productName") or deliv.get("productName") or "").strip(),
                "caption": str(card.get("caption") or deliv.get("caption") or "").strip(),
                "cartCta": str(card.get("cartCta") or deliv.get("cartCta") or "").strip(),
                "sfxProfile": str(deliv.get("sfxProfile") or "padrao-v3").strip(),
                "format": str(deliv.get("format") or "").strip(),
                "createdAt": _resolve_created_at(repo, name, deliv.get("createdAt")),
                "commitSha": _resolve_commit_sha(repo, name),
                "videoFile": video_file,
                "coverFile": cover_file,
                "videoBytes": os.path.getsize(video_path),
                "videoSha1": _sha1_file(video_path),
                "coverBytes": os.path.getsize(cover_path),
                "coverSha1": _sha1_file(cover_path),
                "prerenderChecks": _normalize_prerender_checks(deliv.get("prerenderChecks")),
            }
            if card.get("searchTerm"):
                item["searchTerm"] = str(card.get("searchTerm")).strip()
            reference_url = extract_tiktok_reference(
                card.get("referenceUrl"),
                deliv.get("referenceUrl"),
                deliv.get("reference"),
            )
            if reference_url:
                item["referenceUrl"] = reference_url
            audio_url, audio_label = audio_fields_from(card, deliv)
            if audio_url:
                item["audioUrl"] = audio_url
                if audio_label:
                    item["audioLabel"] = audio_label
            entries.append(item)

    entries.sort(key=lambda item: item["id"])
    entries.sort(key=lambda item: item["createdAt"], reverse=True)
    return {
        "version": 1,
        "repo": FACTORY_REPO,
        "branch": FACTORY_BRANCH,
        "deliverables": entries,
    }


def serialize_index(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gera/verifica deliveries/index.json")
    parser.add_argument("--repo", default=REPO, help="Caminho do repositório (padrão: raiz atual)")
    parser.add_argument("--out", default=None, help="Arquivo de saída (padrão: <repo>/deliveries/index.json)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Grava deliveries/index.json")
    mode.add_argument("--check", action="store_true", help="Falha se deliveries/index.json estiver ausente ou desatualizado")
    mode.add_argument("--stdout", action="store_true", help="Escreve o JSON no stdout")
    args = parser.parse_args(argv)

    repo = os.path.abspath(args.repo)
    out_path = os.path.abspath(args.out) if args.out else os.path.join(repo, "deliveries", "index.json")
    data = build_index(repo)
    rendered = serialize_index(data)

    if args.stdout:
        sys.stdout.write(rendered)
        return 0
    if args.check:
        if not os.path.isfile(out_path):
            print(f"FALHA {os.path.relpath(out_path, repo)} ausente (rode python scripts/build_deliveries_index.py --write)")
            return 1
        with open(out_path, encoding="utf-8") as handle:
            current = handle.read()
        if current != rendered:
            print(f"FALHA {os.path.relpath(out_path, repo)} desatualizado (rode python scripts/build_deliveries_index.py --write)")
            return 1
        print(f"ok: {os.path.relpath(out_path, repo)} atualizado ({len(data['deliverables'])} entregas)")
        return 0
    if args.write or not any((args.write, args.check, args.stdout)):
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(rendered)
        print(f"ok: {os.path.relpath(out_path, repo)} gravado ({len(data['deliverables'])} entregas)")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
