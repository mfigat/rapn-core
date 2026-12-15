#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
PYTHON="${PYTHON:-python3}"

"$PYTHON" -c 'import ruff, mkdocs, build, setuptools, wheel, coverage, pygame, plotly, matplotlib, graphviz' || {
  echo "Release checks require development and docs dependencies: pip install -e '.[dev,viz,pygame,docs]'" >&2
  exit 1
}

"$PYTHON" -m compileall -q src tests

"$PYTHON" -m ruff check .
"$PYTHON" -m ruff format --check .
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy MPLBACKEND=Agg
export COVERAGE_FILE="$ROOT/generated/coverage/.coverage"
mkdir -p "$ROOT/generated/coverage"
"$PYTHON" -m coverage erase
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 "$PYTHON" -m coverage run -m pytest
"$PYTHON" -m coverage combine
"$PYTHON" -m coverage json
"$PYTHON" -m coverage html
"$PYTHON" -m coverage report
"$PYTHON" scripts/validation/check_templates.py --steps 20
"$PYTHON" scripts/validation/check_docs.py
"$PYTHON" scripts/validation/check_package.py
"$PYTHON" scripts/validation/check_trace_size.py --steps 10000 --max-mib 3.0

"$PYTHON" -m mkdocs build --strict
"$PYTHON" scripts/validation/check_site.py

echo "Release checks: PASS"
