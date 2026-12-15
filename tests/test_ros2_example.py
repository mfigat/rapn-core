"""The core ROS example remains executable without ROS middleware installed."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from rapn.io.yaml_loader import build_simulator_from_yaml

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/ros2"


@pytest.mark.parametrize(
    "outcome,arrived,failed,energy",
    [
        ("success", 1, 0, 17),
        ("failure", 0, 1, 17),
        ("timeout", 0, 1, 10),
    ],
)
def test_offline_external_action(outcome, arrived, failed, energy):
    result = subprocess.run(
        [sys.executable, str(EXAMPLE / "offline.py"), "--outcome", outcome],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    data = json.loads(result.stdout)
    assert data["marking"]["Ready"] == 0
    assert data["marking"]["Arrived"] == arrived
    assert data["marking"]["Failed"] == failed
    assert data["marking"]["Energy"] == energy
    assert data["active_executions"] == 0
    assert data["reserved_energy"] == 0


def test_binding_matches_external_transition_and_duration():
    sim = build_simulator_from_yaml(EXAMPLE / "net.yaml")
    bindings = yaml.safe_load((EXAMPLE / "bindings.yaml").read_text())
    (action,) = bindings["actions"]
    transition = sim.transitions[action["transition"]]
    assert action["completion_mode"] == transition.completion_mode == "external"
    assert action["timeout_sec"] == transition.duration == 10
    assert action["action_type"] == "nav2_msgs/action/NavigateToPose"
    assert action["action_name"] == "/tutorial/navigate_to_pose"
    assert bindings["engine"]["pause_while_action_pending"] is False
    sim.step()
    for _ in range(150):
        sim.step()
    assert sim.marking["Arrived"] == sim.marking["Failed"] == 0
    assert len(sim.active_transitions) == 1
