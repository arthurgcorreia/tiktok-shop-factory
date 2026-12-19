#!/bin/sh
# Instala os hooks versionados deste repositório.
set -e
ROOT=$(git rev-parse --show-toplevel)
cd "$ROOT"
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit .githooks/pre-push scripts/install-hooks.sh 2>/dev/null || true
echo "hooks instalados: core.hooksPath=.githooks"
echo "teste: python scripts/run-guards.py --changed"
