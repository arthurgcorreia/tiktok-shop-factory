#!/usr/bin/env python3
"""Roda os guards do repositório: segredos, paridade das instruções e entregas.

Uso:
  python scripts/run-guards.py              # scan + paridade + todas as entregas
  python scripts/run-guards.py --changed    # entregas só as modificadas no git
"""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(args):
    print("+ " + " ".join(args), flush=True)
    proc = subprocess.run(args, cwd=REPO)
    return proc.returncode


def main():
    py = sys.executable
    changed = "--changed" in sys.argv
    steps = [
        [py, os.path.join("scripts", "secret_scan.py")],
        [py, os.path.join("scripts", "sync_agent_docs.py"), "--check"],
        [py, os.path.join("tools", "check-instruction-parity.py")],
        [py, os.path.join("tools", "check-orchestrator.py")],
        [py, os.path.join("tools", "validate-3d-library.py")],
        [py, os.path.join("tools", "validate-delivery.py")] + (["--changed"] if changed else []),
    ]
    failed = 0
    for step in steps:
        code = run(step)
        if code:
            failed = code
    return failed


if __name__ == "__main__":
    sys.exit(main())
