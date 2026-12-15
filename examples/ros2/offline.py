"""Exercise the external action contract without importing ROS 2."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rapn.io.yaml_loader import build_simulator_from_yaml


def run(outcome: str) -> dict:
    sim = build_simulator_from_yaml(Path(__file__).with_name("net.yaml"), rng_seed=42)
    sim.step()
    execution_id = sim.active_transitions[0].id
    # The transport reports elapsed time and the result for this execution ID.
    # Model steps alone do not complete an external action.
    if outcome == "timeout":
        sim.advance_external(execution_id, 10.0)
    else:
        sim.advance_external(execution_id, 3.0)
        sim.complete_external(execution_id, succeeded=outcome == "success")
    return {
        "outcome": outcome,
        "marking": sim.marking,
        "active_executions": len(sim.active_transitions),
        "reserved_energy": sim.resource_reservations().get("Energy", 0.0),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outcome", choices=["success", "failure", "timeout"], default="success")
    print(json.dumps(run(parser.parse_args().outcome), indent=2))
