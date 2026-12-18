"""Run only in the optional rendering environment; ordinary CI stays lightweight."""

from pathlib import Path

import pytest

from rapn.visualization.replay import load_replay


def test_renderer_failure_preserves_movie(tmp_path, monkeypatch):
    manim = pytest.importorskip("manim")
    from rapn.visualization.manim_renderer import render

    root = Path(__file__).resolve().parents[1]
    replay = load_replay(
        root / "examples/headless/03_resource_accounting/mission.yaml",
        root / "tests/fixtures/replay/mission.json",
    )
    movie = tmp_path / "previous movie.mp4"
    movie.write_bytes(b"previous")

    def fail(*args):
        raise RuntimeError("forced render failure")

    monkeypatch.setattr(manim.Scene, "render", fail)
    with pytest.raises(RuntimeError, match="forced render failure"):
        render(replay, movie, watch=[])
    assert movie.read_bytes() == b"previous"
    assert not list(tmp_path.glob(".rapn-render-*"))
