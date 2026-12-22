#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
PYTHON="${PYTHON:-python3}"
node tests/js/test_interactive_tutorials.cjs
"$PYTHON" -m pip install -r requirements-docs.txt
"$PYTHON" -m mkdocs build --strict
"$PYTHON" scripts/validation/check_site.py
