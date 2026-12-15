from __future__ import annotations

import importlib
import subprocess
import sys

import pytest


def test_rapn_init_help_smoke():
    try:
        importlib.import_module("rapn.client.init_cli")
    except ImportError as exc:
        pytest.skip(f"rapn-init unavailable: {exc}")

    completed = subprocess.run(
        [sys.executable, "-m", "rapn.client.init_cli", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0
    assert "usage:" in completed.stdout.lower()
