#!/bin/bash
# Launch the local terminal. Stop both services when this window closes.
set -euo pipefail
cd "$(dirname "$0")"

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing $1. $2" >&2
    exit 1
  fi
}
require_command python3 "Install Python 3.11 or newer from python.org."
require_command node "Install Node.js 20.19 or newer from nodejs.org."
require_command npm "Install Node.js with npm from nodejs.org."
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' || {
  echo "Python 3.11 or newer is required." >&2; exit 1;
}
node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit((a>20||(a===20&&b>=19))?0:1)' || {
  echo "Node.js 20.19 or newer is required." >&2; exit 1;
}

if [ "${1:-}" = "--check" ]; then
  echo "Python, Node.js and npm are available."
  exit 0
fi

python3 - <<'PY'
import socket
for port in (8000,5173):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1",port))
        except OSError:
            raise SystemExit(f"Port {port} is already in use. Stop the other local service and retry.")
PY

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
requirements_hash="$(python3 -c 'import hashlib,pathlib;print(hashlib.sha256(pathlib.Path("backend/requirements.txt").read_bytes()).hexdigest())')"
if [ "$(cat .venv/.vector-requirements.sha256 2>/dev/null || true)" != "$requirements_hash" ]; then
  .venv/bin/python -m pip install -r backend/requirements.txt
  printf '%s' "$requirements_hash" > .venv/.vector-requirements.sha256
fi
lock_hash="$(python3 -c 'import hashlib,pathlib;print(hashlib.sha256(pathlib.Path("frontend/package-lock.json").read_bytes()).hexdigest())')"
if [ ! -x frontend/node_modules/.bin/vite ] || [ "$(cat frontend/node_modules/.vector-lock.sha256 2>/dev/null || true)" != "$lock_hash" ]; then
  (cd frontend && npm ci)
  printf '%s' "$lock_hash" > frontend/node_modules/.vector-lock.sha256
fi
if [ ! -f backend/.env ]; then
  (umask 077; cp backend/.env.example backend/.env)
fi

backend_pid=
frontend_pid=
cleanup() {
  trap - EXIT INT TERM
  if [ -n "$frontend_pid" ]; then kill "$frontend_pid" 2>/dev/null || true; fi
  if [ -n "$backend_pid" ]; then kill "$backend_pid" 2>/dev/null || true; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
.venv/bin/python -m uvicorn vector_app.main:app --app-dir backend --host 127.0.0.1 --port 8000 &
backend_pid=$!
(cd frontend && exec node node_modules/vite/bin/vite.js --host 127.0.0.1) &
frontend_pid=$!

python3 - "$backend_pid" "$frontend_pid" <<'PY'
import os, sys, time, urllib.request
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for _ in range(120):
    for pid in sys.argv[1:]:
        try:
            os.kill(int(pid),0)
        except ProcessLookupError:
            raise SystemExit("A local service failed to start. Check the terminal output.")
    try:
        with opener.open("http://127.0.0.1:5173/api/v1/status",timeout=1) as response:
            if response.status==200:
                break
    except OSError:
        time.sleep(.5)
else:
    raise SystemExit("The local services did not start. Check the terminal output.")
PY
echo "Iftikhar Vector is running at http://127.0.0.1:5173"
echo "Use Settings > Connect live market data to verify your private Alpaca keys."
echo "Keep this window open. Press Ctrl+C to stop."
if command -v open >/dev/null 2>&1 && [ "${1:-}" != "--no-open" ]; then
  open "http://127.0.0.1:5173" || true
fi
while kill -0 "$backend_pid" 2>/dev/null && kill -0 "$frontend_pid" 2>/dev/null; do
  sleep 1
done
echo "A local service stopped." >&2
exit 1
