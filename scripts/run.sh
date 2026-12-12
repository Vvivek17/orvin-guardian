#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
if [ ! -d .venv ]; then "$PYTHON" -m venv .venv; fi
.venv/bin/python -m pip install -r requirements.txt
if [ ! -f web/dist/index.html ]; then (cd web && npm ci && npm run build); fi
export PYTHONPATH=backend
exec .venv/bin/python -m uvicorn guardian.main:app --host 0.0.0.0 --port "${PORT:-8000}"
