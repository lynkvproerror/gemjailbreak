#!/usr/bin/env bash
# GemJailbreak — One-Click macOS / Linux Installer & Bootstrapper
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    PYTHON_BIN="python"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || pwd)"
if [ -f "$SCRIPT_DIR/install.py" ]; then
    exec "$PYTHON_BIN" "$SCRIPT_DIR/install.py" "$@"
fi

# Invoked via `curl -fsSL https://raw.githubusercontent.com/lynkvproerror/gemjailbreak/main/install.sh | bash -s -- --preset Carbon`
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
echo "[GemJailbreak] Cloning repository..."
git clone --depth 1 "https://github.com/lynkvproerror/gemjailbreak.git" "$TMP_DIR" >/dev/null 2>&1
"$PYTHON_BIN" "$TMP_DIR/install.py" "$@"
