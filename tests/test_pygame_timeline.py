"""Regression checks for fast transitions filling the visible timeline."""

from pathlib import Path
from types import SimpleNamespace

import pytest

pygame = pytest.importorskip("pygame")
from rapn.pygame.adapter import RAPNPygameAdapter  # noqa: E402
from rapn.pygame.widgets import PALETTE, TimelinePanel  # noqa: E402


def test_timeline_keeps_start_of_dense_history():
    pygame.font.init()
    panel = TimelinePanel(["Control"], max_points=300)
    surface = pygame.Surface((470, 170))
    rect = surface.get_rect()
    entries = [
        dict(event_type="transition", name="Control", start_time=i * 0.02, end_time=(i + 1) * 0.02)
        for i in range(484)
    ]
    panel.draw(surface, rect, entries, t0=0, t1=9.68)
    plot, _, _ = panel._layout(rect, ["Control"])
    assert tuple(surface.get_at((plot.left + 5, plot.centery)))[:3] == PALETTE[0]


def test_time_retention_preserves_overlapping_and_running_entries():
    entries = [
        dict(start_time=0, end_time=1),
        dict(start_time=0, end_time=15),
        dict(start_time=1, end_time=None),
        dict(start_time=9, end_time=10),
        dict(start_time=11, end_time=12),
    ]
    adapter = RAPNPygameAdapter.__new__(RAPNPygameAdapter)
    adapter.sim = SimpleNamespace(_trace=SimpleNamespace(transition_execution_log=entries.copy()))
    adapter.trim_execution_log(1, since=10)
    retained = adapter.execution_log
    assert retained == entries[1:]
    assert retained[1] is entries[2]


def test_pendulum_history_survives_count_limit():
    root = Path(__file__).resolve().parents[1]
    adapter = RAPNPygameAdapter(
        root / "examples/pygame/03_inverted_single_pendulum_supervisor/torque-pendulum.yaml"
    )
    for _ in range(1200):
        adapter.step()
        adapter.trim_execution_log(1000, since=max(0, adapter.time - 60))
    control = [e for e in adapter.execution_log if e.get("name") == "Control"]
    assert len(control) > 1000
    assert min(e["start_time"] for e in control) == pytest.approx(0)
