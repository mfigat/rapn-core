#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

rapn-campaign \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --runs 2 \
  --steps 50 \
  --workers 1
