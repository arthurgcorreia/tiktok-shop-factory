#!/usr/bin/env python3
"""Baixa e mantém em cache local os rigs humanos CC-BY 4.0 do Blender Studio (Snow v4 e Rain v3)."""
from __future__ import annotations
import argparse, glob, os, urllib.request, zipfile

DEFAULT_CACHE = os.environ.get("TSF_RIG_CACHE", "/var/tmp/tsf-studio-rigs")

RIGS = {
    "snow": {
        "name": "Snow v4 (Blender Studio)",
        "url": "https://studio.blender.org/download-source/files/ba/0f/ba0fe6d810333b1d73c1c359e4dc03cb-6.zip",
        "source": "https://studio.blender.org/characters/snow/v4/",
        "license": "CC-BY 4.0",
        "attribution": "Snow Character Rig by Blender Studio (studio.blender.org), CC-BY 4.0",
    },
    "rain": {
        "name": "Rain v3 (Blender Studio)",
        "url": "https://studio.blender.org/download-source/files/ee/a7/eea73e55dba1cea31c09848df6a794b2-4.zip",
        "source": "https://studio.blender.org/characters/rain/v3/",
        "license": "CC-BY 4.0",
        "attribution": "Rain Character Rig by Blender Studio (studio.blender.org), CC-BY 4.0",
    },
}

def find_blend(folder: str) -> str | None:
    blends = [b for b in sorted(glob.glob(os.path.join(folder, "**", "*.blend"), recursive=True)) if not b.endswith(".blend1")]
    if not blends:
        return None
    for b in blends:
        low = os.path.basename(b).lower()
        if "snow" in low or "rain" in low:
            return b
    return blends[0]

def ensure_rig(rig_key: str, cache_dir: str = DEFAULT_CACHE) -> str:
    if rig_key not in RIGS:
        raise ValueError(f"Unknown rig: {rig_key}")
    meta = RIGS[rig_key]
    target_dir = os.path.join(cache_dir, rig_key)
    os.makedirs(target_dir, exist_ok=True)
    existing = find_blend(target_dir)
    if existing and os.path.getsize(existing) > 100_000:
        return existing
    zip_path = os.path.join(target_dir, f"{rig_key}.zip")
    print(f"[fetch_studio_rigs] Downloading {meta['name']} ({meta['license']})...", flush=True)
    req = urllib.request.Request(meta["url"], headers={"User-Agent": "tiktok-shop-factory/1.0"})
    with urllib.request.urlopen(req, timeout=180) as resp, open(zip_path, "wb") as fh:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            fh.write(chunk)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(target_dir)
    try:
        os.remove(zip_path)
    except OSError:
        pass
    blend = find_blend(target_dir)
    if not blend:
        raise RuntimeError(f"No .blend found after extracting {rig_key} into {target_dir}")
    print(f"[fetch_studio_rigs] Ready: {blend}", flush=True)
    return blend

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", default=DEFAULT_CACHE)
    ap.add_argument("--rig", choices=("snow", "rain", "all"), default="all")
    args = ap.parse_args()
    keys = ["snow", "rain"] if args.rig == "all" else [args.rig]
    for k in keys:
        p = ensure_rig(k, args.cache_dir)
        print(f"{k}: {p}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
