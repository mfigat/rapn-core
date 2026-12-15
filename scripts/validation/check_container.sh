#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMAGE="${1:-rapn-core:local}"
OUTPUT="$(mktemp -d "${TMPDIR:-/tmp}/rapn-container-check.XXXXXX")"
trap 'rm -rf "$OUTPUT"' EXIT
# Build and run locally. No image or result is pushed to a registry.
docker build -t "$IMAGE" "$ROOT"
docker run --rm --network none "$IMAGE" rapn --help
docker run --rm --network none "$IMAGE" python -c 'import os; assert os.geteuid() != 0'
docker run --rm --network none --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$OUTPUT,dst=/results" "$IMAGE" \
  rapn /opt/rapn/examples/headless/01_minimal/net.yaml --steps 5 \
  --output-dir /results/first-run --save-trace --no-save-html-analysis
docker run --rm --network none --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$OUTPUT,dst=/results" "$IMAGE" \
  rapn-mc --config /opt/rapn/examples/monte_carlo/01_transition_duration/mc.yaml \
  --runs 2 --workers 2 --output-dir /results/mc --no-html --no-analysis
docker run --rm --network none --user "$(id -u):$(id -g)" --mount "type=bind,src=$OUTPUT,dst=/results,readonly" \
  "$IMAGE" python -c '
import ast, csv, json
from pathlib import Path
rows = list(csv.DictReader(Path("/results/first-run/trace_net/step_log.csv").open()))
marking = ast.literal_eval(rows[-1]["marking"])
assert marking["Ready"] == 0 and marking["Done"] == 1
runs = json.loads(Path("/results/mc/summary.json").read_text())
assert len(runs) == 6
assert sum(r["status"] == "completed" for r in runs) == 4
assert sum(r["status"] == "timeout" for r in runs) == 2
stats = json.loads(Path("/results/mc/stats.json").read_text())
assert stats["runtime_metadata"]["workers"] == 2
print("Container check: PASS (final marking and six Monte Carlo outcomes on two workers)")'
