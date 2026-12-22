#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=backend
if [ -f backend/quanth/.env ]; then
  set -a
  . backend/quanth/.env
  set +a
fi
exec python3 -m quanth --open
