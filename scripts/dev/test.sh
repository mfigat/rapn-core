#!/bin/bash

set -euo pipefail

cd "$(dirname "$0")/../.."

if [ ! -f ".venv/bin/python" ]; then
  echo "Error: .venv not found. Run: ./scripts/setup/setup_dev.sh"
  exit 1
fi

export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1

.venv/bin/python -m pytest "$@"
