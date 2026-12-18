"""The tutorial must preserve its graph and agree across execution clients."""

import copy
import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "sample_return_prepare", ROOT / "examples/sample_return/prepare.py"
)
EXAMPLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EXAMPLE)


def test_variants_preserve_topology_and_reject_wrong_arc():
    base = yaml.safe_load(EXAMPLE.BASE.read_text())
    for profile in EXAMPLE.PROFILES:
        assert EXAMPLE.topology(base) == EXAMPLE.topology(
            EXAMPLE.variant(base, profile=profile, probability=0.92)
        )
    broken = copy.deepcopy(base)
    broken["transitions"][0]["output_arcs"] = {"Delivered": 1}
    assert EXAMPLE.topology(base) != EXAMPLE.topology(broken)


def test_generation_refuses_overwrite(tmp_path):
    destination = tmp_path / "sample"
    EXAMPLE.prepare(destination)
    with pytest.raises(FileExistsError):
        EXAMPLE.prepare(destination)


def test_speed_couples_duration_and_power():
    base = yaml.safe_load(EXAMPLE.BASE.read_text())
    for speed in (1, 1.5, 2):
        model = EXAMPLE.variant(base, speed=speed)
        for transition in model["transitions"]:
            if transition["name"] in {"Drive", "Return"}:
                assert transition["duration"] * speed == pytest.approx(3)
                assert transition["resource_rates"]["energy"] == -(1 + 2 * speed**2)


def test_end_to_end_and_adapter_equivalence(tmp_path):
    import subprocess
    import sys

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "examples/sample_return/validate_example.py"),
            "--output",
            str(tmp_path / "validated"),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def test_scene_uses_supported_bindings_for_visible_task_states():
    pytest.importorskip("pygame")
    from rapn.pygame.renderer import coord, truth

    objects = EXAMPLE.scene("nominal.yaml")["objects"]
    robots = [o for o in objects if o["type"] == "robot"]
    for state, expected_x in (
        ("Ready", 130),
        ("AtSample", 460),
        ("Collected", 460),
        ("Delivered", 130),
    ):
        marking = dict.fromkeys(("Ready", "AtSample", "Collected", "Delivered", "Failed"), 0)
        marking[state] = 1
        visible = [o for o in robots if truth(marking, o["visible_if"])]
        assert len(visible) == 1
        assert coord(marking, visible[0], "x") == expected_x
        assert 0 < coord(marking, visible[0], "y") < 820
