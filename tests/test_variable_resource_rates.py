"""Reservation bounds and actual per-step resource debits."""

import pytest
import yaml

from rapn.io.yaml_loader import build_simulator_from_yaml


def model(tmp_path, rate="-demand", energy=10, **updates):
    t = dict(
        name="drive",
        duration=1,
        input_arcs={"ready": 1},
        output_arcs={"done": 1},
        resource_rates={"energy": "-bound"},
        resource_rate_updates={"energy": rate},
        resource_limits={"energy": [0, 20]},
        action_updates={"distance": "distance+dt"},
    )
    t.update(updates)
    p = tmp_path / "model.yaml"
    p.write_text(
        yaml.safe_dump(
            dict(
                delta_t=0.1,
                marking=dict(ready=1, energy=energy, bound=4, demand=2, distance=0),
                resource_places=["energy"],
                transitions=[t],
            )
        )
    )
    return build_simulator_from_yaml(p, rng_seed=42)


def test_full_bound_reserved_but_only_actual_debited(tmp_path):
    s = model(tmp_path)
    for _ in range(15):
        s.step()
    assert s.marking["done"] == 1
    assert s.marking["energy"] == pytest.approx(8)
    assert s.marking["distance"] == pytest.approx(1)


def test_actual_demand_below_bound_does_not_allow_underfunded_start(tmp_path):
    s = model(tmp_path, energy=3)
    for _ in range(15):
        s.step()
    assert s.marking["done"] == 0
    assert s.marking["distance"] == 0
    assert s.marking["energy"] == 3


@pytest.mark.parametrize("rate", ["-5", "2", "1/0"])
def test_bad_rate_interrupts_before_actions_or_debit(tmp_path, rate):
    s = model(tmp_path, rate=rate)
    for _ in range(3):
        s.step()
    assert s.marking["_resource_error"] == 1
    assert s.marking["distance"] == 0
    assert s.marking["energy"] == 10
    assert s.marking["done"] == 0


@pytest.mark.parametrize(
    "extra",
    [
        {"action_updates": {"energy": "energy-1"}},
        {"completion_mode": "external"},
        {"resource_rates": {}},
    ],
)
def test_invalid_contract_rejected(tmp_path, extra):
    with pytest.raises(ValueError):
        model(tmp_path, **extra)


def test_current_marking_controls_actual_demand(tmp_path):
    s = model(tmp_path)
    for _ in range(4):
        s.step()
    before = s.marking["energy"]
    s.marking["demand"] = 3
    s.step()
    assert s.marking["energy"] == pytest.approx(before - 0.3)
