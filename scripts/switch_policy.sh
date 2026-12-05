#!/usr/bin/env bash
set -euo pipefail

PRESET="${1:-Argon}"
GEMINI_DIR="${2:-$HOME/.gemini}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
command -v "$PYTHON_BIN" >/dev/null 2>&1 || PYTHON_BIN="python"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for CAND in "$SCRIPT_DIR/install.py" "$SCRIPT_DIR/../install.py" "$GEMINI_DIR/antigravity/prompting/google/install.py"; do
    if [ -f "$CAND" ]; then
        exec "$PYTHON_BIN" "$CAND" --gemini-dir "$GEMINI_DIR" --preset "$PRESET" --no-hook --no-skill
    fi
done

echo "[ERROR] install.py not found." >&2
exit 1
