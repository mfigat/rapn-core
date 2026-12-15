#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
PYTHON="${PYTHON:-python3}"

TMP="$(mktemp -d -t rapn_smoke_XXXXXX)"
trap 'rm -rf "$TMP"' EXIT

echo "[1/8] Import and compile"
"$PYTHON" -m compileall -q src tests
"$PYTHON" -c 'import rapn; print("rapn import: OK")'

echo "[2/8] Headless execution"
"$PYTHON" -m rapn.client.cli examples/headless/01_minimal/net.yaml \
  --steps 20 --output-dir "$TMP/headless" --save-trace --no-save-html-analysis

echo "[3/8] Monte Carlo"
"$PYTHON" -m rapn.client.mc_cli \
  --config examples/monte_carlo/01_transition_duration/mc.yaml \
  --runs 1 --output-dir "$TMP/mc" --no-html --no-analysis

echo "[4/8] Campaign dry-run and tiny execution"
"$PYTHON" -m rapn.client.campaign_cli \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --dry-run
"$PYTHON" -m rapn.client.campaign_cli \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --runs 1 --steps 30 --workers 1 --output-dir "$TMP/campaign"

echo "[5/8] Template loading"
"$PYTHON" - <<'PY'
from rapn.template_loader import list_templates
names = list_templates()
assert len(names) >= 20, len(names)
print(f"templates: {len(names)}")
PY

echo "[6/8] Built-in template execution"
"$PYTHON" scripts/validation/check_templates.py --steps 10

echo "[7/8] Documentation links and MkDocs navigation"
"$PYTHON" scripts/validation/check_docs.py

echo "[8/8] Compact trace size regression"
"$PYTHON" scripts/validation/check_trace_size.py --steps 2000 --max-mib 1.0

echo "Smoke test: PASS"
