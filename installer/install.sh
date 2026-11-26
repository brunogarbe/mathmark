#!/bin/sh
# Installs the MathMark command line tool (`mathmark`) for the current user (Linux and macOS).
#
#   sh installer/install.sh                     # wheel next to this script or in ../dist/release, else PyPI
#   sh installer/install.sh --source ./mathmark-0.1.0-py3-none-any.whl --yes
#
# Options:
#   --source SPEC     wheel file, source folder, URL or package specifier (mathmark==0.1.0)
#   --yes             do not ask before installing uv
#   --no-bootstrap    fail instead of installing uv when it is missing
#   --no-path-update  do not change your shell profile
#
# It finds uv (https://docs.astral.sh/uv/) or installs it with Astral's official script after asking,
# then runs `uv tool install` (isolated environment, no root needed; uv fetches a Python if needed).

set -eu

SOURCE=""
YES=0
BOOTSTRAP=1
PATH_UPDATE=1

while [ $# -gt 0 ]; do
    case "$1" in
        --source) [ $# -ge 2 ] || { echo "error: --source needs a value" >&2; exit 2; }; SOURCE="$2"; shift ;;
        --yes|-y) YES=1 ;;
        --no-bootstrap) BOOTSTRAP=0 ;;
        --no-path-update) PATH_UPDATE=0 ;;
        -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
        *) echo "error: unknown option $1" >&2; exit 2 ;;
    esac
    shift
done

step() { printf '==> %s\n' "$1"; }
fail() { printf 'error: %s\n' "$1" >&2; exit 1; }

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

find_uv() {
    if command -v uv >/dev/null 2>&1; then command -v uv; return 0; fi
    for dir in "$HOME/.local/bin" "$HOME/.cargo/bin"; do
        [ -x "$dir/uv" ] && { echo "$dir/uv"; return 0; }
    done
    return 1
}

find_local_wheel() {
    for dir in "$HERE" "$HERE/../dist/release"; do
        wheel=$(ls -t "$dir"/mathmark-*.whl 2>/dev/null | head -n 1 || true)
        [ -n "$wheel" ] && { echo "$wheel"; return 0; }
    done
    return 1
}

step "Looking for uv"
if ! UV=$(find_uv); then
    [ "$BOOTSTRAP" -eq 1 ] || fail "uv is not installed. Install it from https://docs.astral.sh/uv/ and run this script again."
    echo "uv (the Python tool installer MathMark uses) is not installed."
    echo "It can be installed for you with Astral's official script (https://astral.sh/uv/install.sh)."
    if [ "$YES" -ne 1 ]; then
        printf 'Install uv now? [Y/n] '
        read -r answer || answer=n
        case "$answer" in ""|y|Y|yes|YES) ;; *) fail "uv is required. Nothing was installed." ;; esac
    fi
    step "Installing uv"
    command -v curl >/dev/null 2>&1 || fail "curl is needed to install uv."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    UV=$(find_uv) || fail "uv was installed but cannot be found. Open a new terminal and run this script again."
fi
echo "uv: $UV"

if [ -z "$SOURCE" ]; then SOURCE=$(find_local_wheel || true); fi
[ -n "$SOURCE" ] || SOURCE="mathmark"
step "Installing MathMark from $SOURCE"
"$UV" tool install --force "$SOURCE" || fail "uv could not install MathMark."

TOOL_BIN=$("$UV" tool dir --bin)
if [ "$PATH_UPDATE" -eq 1 ]; then
    step "Making sure the tool folder is on your PATH"
    "$UV" tool update-shell || true
fi
case ":$PATH:" in *":$TOOL_BIN:"*) ;; *) PATH="$TOOL_BIN:$PATH"; export PATH ;; esac

step "Checking the installation"
[ -x "$TOOL_BIN/mathmark" ] || fail "mathmark is not in $TOOL_BIN after the installation."
"$TOOL_BIN/mathmark" --version || fail "mathmark did not start."

printf '\nMathMark is installed.\n'
echo "Open a NEW terminal if 'mathmark' is not found yet, then try:"
echo "  mathmark --demo -o demo.html"
echo "  mathmark --list-themes"
echo "To remove it: sh installer/uninstall.sh (or: uv tool uninstall mathmark)"
