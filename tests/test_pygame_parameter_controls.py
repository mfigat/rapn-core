import pytest

pytest.importorskip("pygame")

from rapn.client.pygame_cli import _apply_param_delta


class FakeAdapter:
    def __init__(self):
        self.marking = {"x": 5.0}

    def set_marking_value(self, place, value):
        self.marking[place] = value


def test_parameter_control_respects_min_and_max():
    adapter = FakeAdapter()
    param = {"place": "x", "step": 10.0, "min": 0.0, "max": 8.0}

    _apply_param_delta(adapter, param, +1.0)
    assert adapter.marking["x"] == 8.0

    _apply_param_delta(adapter, param, -1.0)
    assert adapter.marking["x"] == 0.0
