#!/usr/bin/env bash
# Run the project Python environment.
# On this Linux PC Tkinter is provided by a user-space copy under
# ~/.local/share/garbage_ai_tk; on normal PCs these variables are harmless.
set -euo pipefail
cd "$(dirname "$0")"

TK_ROOT="${HOME}/.local/share/garbage_ai_tk"
if [ -d "${TK_ROOT}" ]; then
  export LD_LIBRARY_PATH="${TK_ROOT}/usr/lib/x86_64-linux-gnu:${TK_ROOT}/usr/lib${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"
  export TCL_LIBRARY=/usr/share/tcltk/tcl8.6
  export TK_LIBRARY="${TK_ROOT}/usr/share/tcltk/tk8.6"
fi

if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="python3"
fi
exec "${PY}" "$@"
