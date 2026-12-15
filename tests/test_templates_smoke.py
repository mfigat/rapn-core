import subprocess
from pathlib import Path

import pytest


@pytest.mark.slow
def test_all_generated_examples_run(tmp_path):
    repo_root = Path(__file__).resolve().parents[1]

    subprocess.run(
        ["bash", "scripts/models/generate_all_templates.sh", "--out-dir", str(tmp_path)],
        cwd=repo_root,
        check=True,
    )

    subprocess.run(
        [
            "bash",
            "scripts/models/run_all_examples.sh",
            "--root-dir",
            str(tmp_path),
            "--steps",
            "10",
            "--jobs",
            "8",
        ],
        cwd=repo_root,
        check=True,
    )
