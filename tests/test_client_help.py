from __future__ import annotations

import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "rapn.client.cli",
        "rapn.client.doc_cli",
        "rapn.client.draw_cli",
        "rapn.client.init_cli",
        "rapn.client.mc_cli",
        "rapn.client.campaign_cli",
        "rapn.client.pygame_cli",
    ],
)
def test_client_modules_show_help(module_name):
    completed = subprocess.run(
        [sys.executable, "-m", module_name, "--help"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0
    assert "usage:" in completed.stdout.lower()
