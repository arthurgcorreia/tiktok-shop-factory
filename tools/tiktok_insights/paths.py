"""Pastas do repo e de analytics, sem caminho absoluto de máquina."""
import os

BRT_NAME = "America/Sao_Paulo"
GATE_FROM = "2026-12-17"
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def repo_root():
    return os.environ.get("TSF_REPO") or REPO


def analytics_dir():
    return os.environ.get("TSF_ANALYTICS_DIR") or os.path.join(repo_root(), "analytics")


def inside_repo(path):
    root = os.path.realpath(repo_root())
    target = os.path.realpath(path)
    return target == root or target.startswith(root + os.sep)
