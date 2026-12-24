#!/usr/bin/env bash
# Convenience launcher for the desktop app.
# On a normal PC with Tkinter installed, `python app.py` is enough.
set -euo pipefail
cd "$(dirname "$0")"
exec ./run_py.sh app.py "$@"
