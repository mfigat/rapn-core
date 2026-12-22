#!/usr/bin/env bash
# Shared by GitHub Actions and the local CI runner. Use a disposable environment.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
PYTHON="${PYTHON:-python3}"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy MPLBACKEND=Agg
"$PYTHON" -m pip install -e '.[dev,viz,pygame,docs]'
"$PYTHON" -m pip install -r requirements-validation.txt
"$PYTHON" scripts/validation/check_metadata.py
bash scripts/validation/check_release.sh
"$PYTHON" -m build
INSTALL_ROOT="$(mktemp -d "$PWD/generated/ci-install.XXXXXX")"
"$PYTHON" scripts/validation/check_install.py dist/*.whl --output "$INSTALL_ROOT/wheel"
"$PYTHON" scripts/validation/check_install.py dist/*.tar.gz --output "$INSTALL_ROOT/sdist"
echo "Python CI job: PASS (installation evidence: $INSTALL_ROOT)"
