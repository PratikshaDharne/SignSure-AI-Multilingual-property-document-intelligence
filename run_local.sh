#!/usr/bin/env bash
# Run without Docker (uses SQLite unless DATABASE_URL is set).
set -e
cd "$(dirname "$0")"
python3 -m venv .venv 2>/dev/null || true
. .venv/bin/activate
pip install -q -r requirements.txt opencv-python-headless
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
