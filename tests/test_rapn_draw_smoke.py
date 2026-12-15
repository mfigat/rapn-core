from __future__ import annotations

import importlib
import subprocess
import sys

import pytest


def test_rapn_draw_help_smoke():
    try:
        importlib.import_module("rapn.client.draw_cli")
    except ImportError as exc:
        pytest.skip(f"rapn-draw unavailable, likely missing optional viz dependency: {exc}")

    completed = subprocess.run(
        [sys.executable, "-m", "rapn.client.draw_cli", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0
    assert "usage:" in completed.stdout.lower()
