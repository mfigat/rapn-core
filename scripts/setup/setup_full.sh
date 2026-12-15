#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../.." && pwd)"
VENV_DIR="${REPO_ROOT}/.venv"

usage() {
  cat <<USAGE
Usage: $0 [--clean]

Create a full RAPN development environment in .venv.

Options:
  --clean   Remove an existing .venv first. Recommended when returning to an
            old checkout or after dependency changes.
  -h, --help
            Show this help message.
USAGE
}

CLEAN=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --clean)
      CLEAN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "$CLEAN" -eq 1 && -d "$VENV_DIR" ]]; then
  echo "Removing existing virtual environment: $VENV_DIR"
  rm -rf "$VENV_DIR"
fi

python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/python" -m pip install -U pip setuptools wheel
"$VENV_DIR/bin/python" -m pip install -e "${REPO_ROOT}[dev,viz,pygame,docs]"

echo
echo "Full RAPN development environment is ready."
echo "Repository root: ${REPO_ROOT}"
echo "Virtual environment: ${VENV_DIR}"
echo "Activate it with:"
echo "  source ${VENV_DIR}/bin/activate"
echo "Then run:"
echo "  ${REPO_ROOT}/scripts/validation/smoke.sh"
