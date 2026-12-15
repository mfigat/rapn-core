#!/usr/bin/env bash

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../.." && pwd)"
VENV_DIR="${REPO_ROOT}/.venv"

if [[ ! -f "${VENV_DIR}/bin/activate" ]]; then
    echo "Error: Virtual environment not found: ${VENV_DIR}"
    echo "Run first:"
    echo "  bash ${REPO_ROOT}/scripts/setup/setup_dev.sh"
    return 1 2>/dev/null || exit 1
fi

source "${VENV_DIR}/bin/activate"

if ! command -v register-python-argcomplete >/dev/null 2>&1; then
    echo "Warning: argcomplete not found. Install with:"
    echo "  pip install argcomplete"
else
    eval "$(register-python-argcomplete rapn)"
    eval "$(register-python-argcomplete rapn-draw)"
    eval "$(register-python-argcomplete rapn-init)"
    eval "$(register-python-argcomplete rapn-mc)"
    eval "$(register-python-argcomplete rapn-campaign)"
fi

echo "OK: RAPN environment activated"
echo "   VENV: ${VENV_DIR}"
echo "   Commands: rapn, rapn-draw, rapn-init, rapn-mc, rapn-campaign, rapn-pygame"
echo "   Run this script with:"
echo "   source ${REPO_ROOT}/scripts/setup/activate_dev.sh"


# Shortcuts for tests - commands prefixed with `r` refer to `RAPN`.
alias rt="${REPO_ROOT}/scripts/dev/test.sh"
alias rtv="${REPO_ROOT}/scripts/dev/test.sh -v -s"
alias rf="${REPO_ROOT}/scripts/dev/fix.sh"
alias rc="${REPO_ROOT}/scripts/dev/check.sh"
alias rd="rapn-dev"

rapn-dev() {
  echo "RAPN dev commands:"
  echo
  echo "  rt   -> run tests (default)"
  echo "  rtv  -> run tests with verbose output"
  echo "  rf   -> fix code (ruff lint + format)"
  echo "  rc   -> full check (lint + tests)"
}

rapn-help() {
  echo "RAPN commands:"
  echo
  echo "Core:"
  echo "  rapn        -> run simulation"
  echo "  rapn-draw   -> visualize Petri net"
  echo "  rapn-init   -> generate template project"
  echo "  rapn-mc     -> run Monte Carlo experiments"
  echo "  rapn-campaign -> run multi-scenario Monte Carlo campaigns"
  echo "  rapn-pygame -> run interactive Pygame simulation"
  echo
  echo "Dev shortcuts:"
  echo "  rt          -> run tests"
  echo "  rtv         -> run tests (verbose)"
  echo "  rf          -> fix code (lint + format)"
  echo "  rc          -> full check (lint + tests)"
  echo
  echo "More:"
  echo "  rapn-dev          -> show dev commands"
  echo "  <command> --help  -> show detailed CLI help"
}