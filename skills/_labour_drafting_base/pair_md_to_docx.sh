#!/usr/bin/env bash
# pair_md_to_docx.sh — Unix wrapper around pair_md_to_docx.py.
#
# Used by agents in the wolfgang_rush drafting pipeline (Reader, Format,
# Drafter, Verifier, Refiner, Overseer) to ensure every .md output has a paired
# .docx the advocate can open in Word.
#
# Usage:
#   pair_md_to_docx.sh [--posh] <input.md> [<reference.docx>] [<output.docx>]
#
# Requires: python3 (with python-docx), pandoc, pair_md_to_docx.py, and
# fix_docx_tables.py in the same directory as this script.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON:-python3}"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    PYTHON_BIN="python"
fi

exec "$PYTHON_BIN" "$SCRIPT_DIR/pair_md_to_docx.py" "$@"
