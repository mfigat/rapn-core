"""Check the worked example against its constant-rate cycle and output contract."""

import csv
import runpy
from pathlib import Path

import pytest

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/monte_carlo/03_battery_charging"
MODULE = runpy.run_path(str(EXAMPLE / "illustrate.py"))


@pytest.mark.parametrize("rate, completion", [(5.0, 22.2), (10.0, 15.2)])
def test_first_recharge_cycle(rate, completion):
    rows = MODULE["simulate"](rate)
    assert rows[0]["battery"] == 70
    assert rows[-1]["fully_recharged"] == 1
    assert rows[-1]["charging"] == 0
    assert rows[-1]["battery"] == pytest.approx(100)
    assert rows[-1]["time"] == pytest.approx(completion)
    assert min(row["battery"] for row in rows) == pytest.approx(30)
    assert next(row["time"] for row in rows if row["charging"]) == pytest.approx(8.1)
    assert all(0 <= row["battery"] <= 100 for row in rows)
    assert rows == MODULE["simulate"](rate)


def test_incomplete_cycle_is_not_reported_as_success():
    with pytest.raises(RuntimeError, match="did not finish"):
        MODULE["simulate"](max_steps=5)


def test_generated_results_and_figures(tmp_path):
    pytest.importorskip("matplotlib")
    MODULE["generate"](tmp_path)
    with (tmp_path / "summary.csv").open() as handle:
        summary = list(csv.DictReader(handle))
    assert len(summary) == 2
    for row in summary:
        rate = float(row["charging_rate"])
        with (tmp_path / f"trace-charge-{rate:g}.csv").open() as handle:
            trace = list(csv.DictReader(handle))
        assert float(trace[-1]["time"]) == float(row["cycle_completed_at"])
        assert float(trace[-1]["fully_recharged"]) == 1
    for name in ("battery-cycle.png", "battery-comparison.png"):
        assert (tmp_path / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert "<svg" in (tmp_path / "battery-phases.svg").read_text()


@pytest.mark.parametrize("later_speed", [1.0, 1.5, 2.0])
def test_extended_energy_balance_and_speed_profile(later_speed):
    rows = MODULE["simulate"](
        model=EXAMPLE / "net_extended.yaml", overrides={"speed_after_switch": later_speed}
    )
    speeds = set()
    charge_rates = []
    for previous, current in zip(rows, rows[1:], strict=False):
        driving_dt = current["drive_elapsed"] - previous["drive_elapsed"]
        if driving_dt > 0:
            speeds.add(current["speed"])
            power = 1 + 2 * current["speed"] ** 2
            assert current["consumption_rate"] == pytest.approx(power)
            assert current["battery"] == pytest.approx(previous["battery"] - power * driving_dt)
        elif current["battery"] > previous["battery"]:
            rate = 10 * max(0.2, 1 - previous["battery"] / 100)
            charge_rates.append(current["charge_rate"])
            assert current["charge_rate"] == pytest.approx(rate)
            assert current["battery"] == pytest.approx(min(100, previous["battery"] + 0.1 * rate))
    assert speeds == {1.0, later_speed}
    assert charge_rates[0] > charge_rates[-1]
    assert charge_rates[-1] == pytest.approx(2)
    assert rows[-1]["battery"] == pytest.approx(100)
    assert rows[-1]["fully_recharged"] == 1
    assert rows[-1]["speed"] == 0
    assert min(row["battery"] for row in rows) < 30


@pytest.mark.parametrize("speed", [1.0, 1.5, 2.0, None])
def test_modular_model_preserves_every_observation(speed, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    overrides = {} if speed is None else {"speed_initial": speed, "speed_after_switch": speed}
    single = MODULE["simulate"](model=EXAMPLE / "net_extended.yaml", overrides=overrides)
    modular = MODULE["simulate"](model=EXAMPLE / "modular/net.yaml", overrides=overrides)
    assert modular == single
