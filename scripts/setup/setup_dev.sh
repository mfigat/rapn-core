#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../.." && pwd)"
VENV_DIR="${REPO_ROOT}/.venv"

python3 -m venv "${VENV_DIR}"
"${VENV_DIR}/bin/python" -m pip install -U pip setuptools wheel
"${VENV_DIR}/bin/python" -m pip install -e "${REPO_ROOT}[dev,viz]"

echo
echo "Setup complete."
echo "Repository root: ${REPO_ROOT}"
echo "Virtual environment: ${VENV_DIR}"
echo "Run:"
echo "  source ${REPO_ROOT}/scripts/setup/activate_dev.sh"