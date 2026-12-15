#!/bin/bash

set -euo pipefail

cd "$(dirname "$0")/../.."

.venv/bin/python -m ruff check . --fix
.venv/bin/python -m ruff format .