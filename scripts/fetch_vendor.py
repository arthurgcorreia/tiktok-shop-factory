#!/usr/bin/env python3
"""Baixa os vendors opcionais nas versões fixadas (vendor/MANIFEST.md). Uso: python scripts/fetch_vendor.py [--install]"""
import os, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDORS = [("earshot", "https://github.com/Leonxlnx/earshot", "7a7f7c5"), ("clipwing-skills", "https://github.com/Clipwing/skills", "edbefcb")]


def main():
    for name, url, rev in VENDORS:
        d = os.path.join(REPO, "vendor", name)
        if not os.path.isdir(os.path.join(d, ".git")):
            subprocess.check_call(["git", "clone", "--filter=blob:none", url, d])
        subprocess.check_call(["git", "-C", d, "fetch", "--all", "--quiet"])
        subprocess.check_call(["git", "-C", d, "checkout", "--quiet", rev])
        print("ok", name, rev)
    if "--install" in sys.argv:
        py = os.path.join(REPO, ".venv", "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
        subprocess.check_call([py if os.path.isfile(py) else sys.executable, "-m", "pip", "install", "-e", os.path.join(REPO, "vendor", "earshot")])


if __name__ == "__main__":
    main()
