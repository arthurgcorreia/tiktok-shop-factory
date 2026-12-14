#!/usr/bin/env sh
# macOS/Linux: ./scripts/setup.sh [--all|--blender|--fonts|--system|--dev]
set -e
cd "$(dirname "$0")/.."
PY="$(command -v python3 || command -v python)"
[ -z "$PY" ] && { echo "Instale Python 3.10+ (https://www.python.org/downloads/ ou brew install python)"; exit 1; }
exec "$PY" scripts/setup.py "$@"
