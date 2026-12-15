#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
PYTHON="${PYTHON:-python3}"

CONFIG="${1:-examples/monte_carlo/01_transition_duration/mc.yaml}"
"$PYTHON" -m rapn.client.mc_cli --config "$CONFIG" --no-html
