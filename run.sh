#!/bin/sh
set -eu
# Switch to the project folder so the launcher also works from another directory.
cd "$(dirname "$0")"
# Prefer the project environment and forward all arguments, including --fullscreen.
if [ -x .venv/bin/python ]; then
    exec .venv/bin/python main.py "$@"
fi
exec python3 main.py "$@"
