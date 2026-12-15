#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[2]

    with tempfile.TemporaryDirectory(prefix="rapn_wheel_check_") as tmp:
        wheel_dir = Path(tmp) / "wheels"
        wheel_dir.mkdir()

        command = [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            str(root),
            "--no-deps",
            "--no-build-isolation",
            "--wheel-dir",
            str(wheel_dir),
        ]
        completed = subprocess.run(
            command,
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            print("Package check: FAIL (wheel build)")
            print(completed.stdout)
            print(completed.stderr)
            return 1

        wheels = sorted(wheel_dir.glob("rapn_core-*.whl"))
        if len(wheels) != 1:
            print(f"Package check: FAIL (expected one wheel, found {len(wheels)})")
            return 1

        wheel = wheels[0]
        with zipfile.ZipFile(wheel) as archive:
            names = archive.namelist()

        required = [
            "rapn/__init__.py",
            "rapn/templates/01_basics/01_minimal.yaml",
            "rapn/templates/05_advanced/03_multi_robot_charging_two_A_one_B/main.yaml",
            "rapn/templates/05_advanced/03_multi_robot_charging_two_A_one_B/subnetworks/robot_a1.yaml",
        ]
        missing = [path for path in required if path not in names]
        if missing:
            print("Package check: FAIL (missing wheel content)")
            for path in missing:
                print(f"  {path}")
            return 1

        packaged_templates = [
            name for name in names if name.startswith("rapn/templates/") and name.endswith(".yaml")
        ]
        print(
            f"Package check: PASS ({wheel.name}, {len(packaged_templates)} YAML template/config files)"
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
