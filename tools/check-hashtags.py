#!/usr/bin/env python3
"""Confere o volume real de hashtags no TikTok (endpoint challenge/detail, stats.videoCount).

Uso:
  python tools/check-hashtags.py #tiktokshopbrasil #dicasdecasa ...
  python tools/check-hashtags.py --from work/<slug>/contracts/script.json [--write] [--json]
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_ENDPOINT = "https://www.tiktok.com/api/challenge/detail/"
FORBIDDEN_TAGS = {"#fyp", "#foryou", "#foryoupage", "#viral", "#fy", "#parati", "#pravoce"}
MIN_POSTS = 15_000
TARGET_POSTS = 50_000


def normalize_tag(tag: str) -> str:
    return "#" + str(tag).strip().lstrip("#").lower()


def extract_tags(text: str) -> list[str]:
    return re.findall(r"#[\w\u00C0-\u017F]+", text or "")


def _parse_int_count(val) -> int | None:
    if isinstance(val, int) and not isinstance(val, bool) and val >= 0:
        return val
    if isinstance(val, str):
        s = val.strip()
        if s.isdigit():
            return int(s)
    return None


def extract_video_count(payload: dict) -> int | None:
    if not isinstance(payload, dict):
        return None
    ci = payload.get("challengeInfo")
    candidates = []
    if isinstance(ci, dict):
        for key in ("stats", "statsV2"):
            st = ci.get(key)
            if isinstance(st, dict):
                candidates.append(st.get("videoCount"))
    for key in ("stats", "statsV2"):
        st = payload.get(key)
        if isinstance(st, dict):
            candidates.append(st.get("videoCount"))
    parsed = [n for val in candidates if (n := _parse_int_count(val)) is not None]
    if not parsed:
        return None
    pos = [n for n in parsed if n > 0]
    return max(pos) if pos else 0


def fetch_tag_count(tag: str, base_url: str = DEFAULT_ENDPOINT, timeout: int = 15) -> int:
    clean = str(tag).strip().lstrip("#").lower()
    if not clean:
        raise RuntimeError("hashtag vazia")
    sep = "&" if "?" in base_url else "?"
    url = f"{base_url}{sep}challengeName={urllib.parse.quote(clean)}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
            "Referer": "https://www.tiktok.com/",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} ao consultar #{clean}") from e
    except Exception as e:
        raise RuntimeError(f"falha de rede ao consultar #{clean}: {e}") from e
    if not raw.strip():
        raise RuntimeError(f"resposta vazia do TikTok para #{clean}")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"JSON inválido para #{clean}: {e}") from e
    n = extract_video_count(payload)
    if n is None:
        sc = payload.get("statusCode") if isinstance(payload, dict) else None
        msg = payload.get("statusMsg") if isinstance(payload, dict) else None
        extra = f" (statusCode={sc}, statusMsg={msg})" if sc is not None or msg else ""
        raise RuntimeError(f"stats.videoCount ausente para #{clean}{extra}")
    return n


def evaluate_tags(tags: list[str], counts: dict[str, int | None]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    norm_tags = [normalize_tag(t) for t in tags]
    norm_counts: dict[str, int | None] = {}
    for k, v in (counts or {}).items():
        norm_counts[normalize_tag(k)] = v

    if not 1 <= len(norm_tags) <= 5:
        errors.append(f"use de 1 a 5 hashtags (tem {len(norm_tags)})")
    if len(set(norm_tags)) != len(norm_tags):
        errors.append("hashtags repetidas")
    bad = [t for t in norm_tags if t in FORBIDDEN_TAGS]
    if bad:
        errors.append("hashtag proibida: " + ", ".join(bad))
    if norm_tags.count("#tiktokshopbrasil") != 1:
        errors.append("exige exatamente 1 hashtag #tiktokshopbrasil")
    shop_tags = [t for t in norm_tags if "tiktokshop" in t]
    if len(shop_tags) != 1 or shop_tags[0] != "#tiktokshopbrasil":
        if len(shop_tags) > 1 or any(t != "#tiktokshopbrasil" for t in shop_tags):
            errors.append("use somente #tiktokshopbrasil como hashtag de TikTok Shop (achou " + ", ".join(shop_tags) + ")")

    seen: set[str] = set()
    for t in norm_tags:
        if t in seen:
            continue
        seen.add(t)
        val = norm_counts.get(t)
        if not isinstance(val, int) or isinstance(val, bool) or val < 0:
            errors.append(f"volume real ausente/inválido para {t}")
        elif val < MIN_POSTS:
            errors.append(f"hashtag {t} tem {val} posts (mínimo: {MIN_POSTS}; alvo: ≥ {TARGET_POSTS})")
        elif val < TARGET_POSTS:
            warnings.append(f"hashtag {t} tem {val} posts (alvo: ≥ {TARGET_POSTS})")

    return errors, warnings


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Confere volume real de hashtags no TikTok (stats.videoCount).")
    p.add_argument("tags", nargs="*", help="Hashtags a conferir (com ou sem #)")
    p.add_argument("--from", dest="from_file", help="Arquivo JSON (script.json ou deliverable.json) para ler caption")
    p.add_argument("--write", action="store_true", help="Grava hashtagCounts no JSON indicado em --from se passar")
    p.add_argument("--json", dest="as_json", action="store_true", help="Imprime saída em JSON")
    p.add_argument("--base-url", default=DEFAULT_ENDPOINT, help="Endpoint alternativo (útil para testes)")
    p.add_argument("--timeout", type=int, default=15, help="Timeout HTTP em segundos (padrão: 15)")
    return p


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    if args.from_file and args.tags:
        print("uso inválido: informe tags posicionais OU --from, não ambos", file=sys.stderr)
        return 2
    if not args.from_file and not args.tags:
        print("uso inválido: informe as hashtags ou --from <arquivo.json>", file=sys.stderr)
        return 2
    if args.write and not args.from_file:
        print("uso inválido: --write exige --from <arquivo.json>", file=sys.stderr)
        return 2

    src_data = None
    if args.from_file:
        try:
            with open(args.from_file, encoding="utf-8") as f:
                src_data = json.load(f)
        except Exception as e:
            print(f"erro ao ler {args.from_file}: {e}", file=sys.stderr)
            return 1
        raw_tags = extract_tags(src_data.get("caption") or "")
    else:
        raw_tags = []
        for item in args.tags:
            found = extract_tags(item)
            raw_tags.extend(found if found else [item])

    counts: dict[str, int | None] = {}
    fetch_errors: list[str] = []
    for t in raw_tags:
        nt = normalize_tag(t)
        if nt in counts or nt == "#":
            continue
        try:
            counts[nt] = fetch_tag_count(nt, base_url=args.base_url, timeout=args.timeout)
        except RuntimeError as e:
            counts[nt] = None
            fetch_errors.append(str(e))

    errors, warnings = evaluate_tags(raw_tags, counts)
    for fe in fetch_errors:
        if fe not in errors:
            errors.append(fe)

    passed = len(errors) == 0
    clean_counts = {k: v for k, v in counts.items() if isinstance(v, int) and not isinstance(v, bool)}

    if args.write and src_data is not None:
        if passed:
            src_data["hashtagCounts"] = clean_counts
            with open(args.from_file, "w", encoding="utf-8") as f:
                json.dump(src_data, f, ensure_ascii=False, indent=1)
                f.write("\n")
        else:
            print(f"AVISO: não gravei hashtagCounts em {args.from_file} porque há erro(s)", file=sys.stderr)

    if args.as_json:
        print(json.dumps({
            "hashtagCounts": clean_counts,
            "errors": errors,
            "warnings": warnings,
            "passed": passed,
        }, ensure_ascii=False, indent=2))
    else:
        for k, v in counts.items():
            if v is None:
                print(f"FALHA {k}: sem contagem")
            elif v < MIN_POSTS:
                print(f"FALHA {k}: {v} posts (< {MIN_POSTS})")
            elif v < TARGET_POSTS:
                print(f"AVISO {k}: {v} posts (< {TARGET_POSTS})")
            else:
                print(f"ok    {k}: {v} posts")
        for w in warnings:
            print(f"AVISO {w}")
        for e in errors:
            print(f"FALHA {e}")
        print("PASSOU" if passed else f"REPROVADO: {len(errors)} erro(s)")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
