from __future__ import annotations

import subprocess
import sys


def test_rapn_cli_runs_with_config(test_data_dir):
    config_path = test_data_dir / "run_config.yaml"

    completed = subprocess.run(
        [sys.executable, "-m", "rapn.client.cli", "--config", str(config_path)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0
    assert "Final marking" in completed.stdout
