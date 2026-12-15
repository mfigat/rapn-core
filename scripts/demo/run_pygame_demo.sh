#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
PYTHON="${PYTHON:-python3}"

SCENE="${1:-examples/pygame/01_robot_scene/scene.yaml}"

if ! "$PYTHON" -c 'import pygame' >/dev/null 2>&1; then
  echo "pygame is not installed. Install RAPN with the pygame extra:"
  echo "  pip install -e '.[pygame]'"
  exit 2
fi

"$PYTHON" -m rapn.client.pygame_cli "$SCENE"
