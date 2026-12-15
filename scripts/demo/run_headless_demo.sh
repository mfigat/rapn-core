#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
PYTHON="${PYTHON:-python3}"

MODEL="examples/headless/02_resources/net.yaml"
if [[ $# -gt 0 ]]; then
  OUT="$1"
  # Reserve a new directory; never remove or overwrite previous results.
  mkdir -- "$OUT" || {
    echo "Choose a new output directory; existing paths are preserved." >&2
    exit 1
  }
else
  OUT="$(mktemp -d "${TMPDIR:-/tmp}/rapn_headless_demo.XXXXXX")"
fi

"$PYTHON" -m rapn.client.cli "$MODEL" \
  --steps 100 \
  --trace-detail compact \
  --output-dir "$OUT" \
  --save-trace \
  --no-save-html-analysis

echo
echo "Headless demo completed."
echo "Trace: $OUT/trace_net"
