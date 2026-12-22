#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import sys
import tarfile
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
        subprocess.run(
            [sys.executable, "-m", "build", "--sdist", "--no-isolation", "--outdir", tmp],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        sdists = list(Path(tmp).glob("rapn_core-*.tar.gz"))
        if len(sdists) != 1:
            print("Package check: FAIL (expected one source distribution)")
            return 1
        with tarfile.open(sdists[0]) as archive:
            names = {name.split("/", 1)[-1] for name in archive.getnames()}
        required_sources = [
            path.relative_to(root).as_posix()
            for directory in (
                root / "docs/assets",
                root / "examples/pygame",
                root / "examples/headless/03_resource_accounting",
                root / "tests/js",
            )
            for path in directory.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts
        ]
        missing = sorted(set(required_sources) - names)
        if missing:
            print(f"Package check: FAIL (missing source content: {missing})")
            return 1
        print(f"Source package check: PASS ({len(required_sources)} tutorial/example files)")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
