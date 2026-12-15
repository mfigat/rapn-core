#!/bin/bash

set -euo pipefail

cd "$(dirname "$0")/../.."

.venv/bin/python -m ruff format .