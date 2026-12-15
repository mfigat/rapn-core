#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

./scripts/models/clean_templates.sh
./scripts/models/generate_all_templates.sh
./scripts/models/run_all_examples.sh --root-dir "$HOME/rapn_test" --steps 10 --jobs 1