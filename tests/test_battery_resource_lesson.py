"""Independent boundary expectations for the charging lesson."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1] / "examples/monte_carlo/03_battery_charging/check_limits.py"
)
SPEC = importlib.util.spec_from_file_location("battery_limits_lesson", SCRIPT)
LESSON = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LESSON)


@pytest.mark.parametrize(
    "initial,accepted,final", [(94, True, 99), (95, True, 100), (96, False, 96)]
)
def test_full_activity_admission(initial, accepted, final):
    sim, rows = LESSON.charging(initial)
    assert rows[0]["energy"] == initial
    assert sim.marking["energy"] == pytest.approx(final)
    assert sim.marking["Ready"] == int(not accepted)
    assert sim.marking["Done"] == int(accepted)
    assert sim.marking.get("_resource_error", 0) == 0
    assert all(0 <= row["energy"] <= 100 for row in rows)


def test_partial_duration_is_explicit():
    sim, rows = LESSON.charging(96, partial=True)
    assert sim.transitions["Charge"].duration == pytest.approx(0.8)
    assert sim.marking["energy"] == pytest.approx(100)
    assert sim.marking["Done"] == 1
    assert rows[0]["energy"] == 96
