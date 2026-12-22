#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ -f data/local/quanth.pid ]; then
  pid=$(cat data/local/quanth.pid)
  case "$pid" in *[!0-9]*|'') exit 1 ;; esac
  if ps -p "$pid" -o command= | grep -q 'python.* -m quanth --open'; then
    kill -TERM "$pid"
  fi
fi
