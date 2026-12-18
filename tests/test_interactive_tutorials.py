"""Static teaching assets must remain tied to real engine executions."""

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs/assets/interactive"


def generator():
    spec = importlib.util.spec_from_file_location(
        "tutorial_generator", ROOT / "scripts/validation/build_interactive_tutorials.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_all_recordings_reproduce_and_inputs_match(tmp_path):
    saved = json.loads((ASSETS / "data.json").read_text())
    rebuilt = generator().generate(tmp_path / "assets")
    assert rebuilt == saved
    for name, digest in saved["hashes"].items():
        assert hashlib.sha256((ASSETS / name).read_bytes()).hexdigest() == digest
    for rows in saved["experiments"].values():
        assert len(rows) == 50
        assert len({r["run_id"] for r in rows}) == 50
        assert all(r["resource_error"] == 0 and r["energy"] >= -1e-9 for r in rows)


@pytest.mark.parametrize("capacity,time,delivered,energy", [(10, 5, 0, 2), (18, 8, 1, 4)])
def test_mission_matches_independent_energy_budget(capacity, time, delivered, energy):
    # Drive 3*2 + collect 2*1 + return 3*2 = 14; low battery cannot reserve return.
    frames = generator().replay(ASSETS / f"models/mission-{capacity}.yaml")
    assert frames[-1]["time"] == time
    assert frames[-1]["marking"]["Delivered"] == delivered
    assert frames[-1]["marking"]["energy"] == energy
