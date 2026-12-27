#!/usr/bin/env bash
# Native run path for Gearworks (Linux/macOS): serves http://127.0.0.1:15615/
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${LV_PYTHON:-python3}"
cd "$ROOT"
exec "$PY" scripts/serve.py --port 15615 --root "$ROOT"
