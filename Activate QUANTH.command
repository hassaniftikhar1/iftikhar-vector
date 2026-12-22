#!/bin/bash
set -eu
cd "$(dirname "$0")"
umask 077
export PYTHONPATH="$PWD/backend"
exec python3 -m quanth.activate "$@"
