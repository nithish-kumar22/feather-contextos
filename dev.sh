#!/usr/bin/env bash
# Start the Operational Memory Layer (backend + frontend) for local dev.
# Usage: ./dev.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

# --- backend ---------------------------------------------------------------
cd "$ROOT/backend"
if [ ! -d .venv ]; then
  echo "› creating python venv"
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
echo "› starting backend on http://localhost:8000"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# --- frontend --------------------------------------------------------------
cd "$ROOT/frontend"
if [ ! -d node_modules ]; then
  echo "› installing frontend deps"
  npm install
fi
echo "› starting frontend on http://localhost:3000"
npm run dev &
FRONTEND_PID=$!

trap 'echo; echo "stopping…"; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true' INT TERM
wait
