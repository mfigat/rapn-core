#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

if [[ ! -x .venv/bin/python ]]; then
  echo "Error: .venv not found. Run: ./scripts/setup/setup_dev.sh"
  exit 1
fi

export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
.venv/bin/python -m ruff check .
.venv/bin/python -m pytest -m "not slow"
