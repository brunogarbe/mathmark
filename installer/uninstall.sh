#!/bin/sh
# Removes the MathMark command line tool installed by install.sh.
# uv itself, the Python it downloaded and your PATH entry are left alone; `uv self uninstall` removes uv.
set -eu

if command -v uv >/dev/null 2>&1; then UV=$(command -v uv)
elif [ -x "$HOME/.local/bin/uv" ]; then UV="$HOME/.local/bin/uv"
elif [ -x "$HOME/.cargo/bin/uv" ]; then UV="$HOME/.cargo/bin/uv"
else echo "uv is not installed, so MathMark was not installed with it. Nothing to do."; exit 0
fi

if ! "$UV" tool list 2>/dev/null | grep -q '^mathmark'; then
    echo "MathMark is not installed as a uv tool. Nothing to do."
    exit 0
fi
"$UV" tool uninstall mathmark
echo "MathMark was removed."
