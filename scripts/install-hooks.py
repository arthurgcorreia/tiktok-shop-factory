#!/usr/bin/env python3
"""Instala os hooks versionados (Windows, macOS, Linux)."""
import os
import stat
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    subprocess.check_call(["git", "config", "core.hooksPath", ".githooks"], cwd=REPO)
    for name in ("pre-commit", "pre-push"):
        path = os.path.join(REPO, ".githooks", name)
        if os.path.isfile(path):
            mode = os.stat(path).st_mode
            os.chmod(path, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print("hooks instalados: core.hooksPath=.githooks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
