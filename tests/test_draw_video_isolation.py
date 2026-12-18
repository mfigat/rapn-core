import argparse
import shutil
import subprocess
from pathlib import Path

import pytest

from rapn.client import draw_cli

MODEL = (
    Path(__file__).resolve().parents[1] / "examples/headless/03_resource_accounting/mission.yaml"
)


@pytest.mark.parametrize("keep", [False, True])
@pytest.mark.parametrize("fail", [False, True])
def test_isolation_and_failure(tmp_path, monkeypatch, keep, fail):
    old = tmp_path / "mission_frames"
    old.mkdir()
    (old / "foreign.png").write_bytes(b"author data")
    movie = tmp_path / "mission.mp4"
    movie.write_bytes(b"previous movie")

    def frames(**kw):
        folder = kw["output_dir"] / "mission_frames"
        folder.mkdir()
        p = folder / "mission_00000.png"
        p.write_bytes(b"new")
        return [p], folder

    def encode(**kw):
        assert kw["frame_count"] == 1
        assert kw["frames_dir"] != old
        if fail:
            raise subprocess.CalledProcessError(1, "ffmpeg")
        p = kw["output_dir"] / "mission.mp4"
        p.write_bytes(b"new movie")
        return p

    monkeypatch.setattr(draw_cli, "draw_video_frames", frames)
    monkeypatch.setattr(draw_cli, "build_video_from_frames", encode)
    args = argparse.Namespace(steps=1, dpi=72, video_step=1, video_fps=10, video_keep_frames=keep)
    if fail:
        with pytest.raises(subprocess.CalledProcessError):
            draw_cli.generate_video(MODEL, tmp_path, "mission", args, {})
    else:
        draw_cli.generate_video(MODEL, tmp_path, "mission", args, {})
    assert (old / "foreign.png").read_bytes() == b"author data"
    assert movie.read_bytes() == (b"previous movie" if fail else b"new movie")
    assert not list(tmp_path.glob(".rapn-video-*"))
    assert bool(list(tmp_path.glob("mission_frames-*"))) == keep


@pytest.mark.slow
@pytest.mark.parametrize("keep", [False, True])
def test_real_two_exports(tmp_path, keep):
    if not all(shutil.which(x) for x in ("dot", "ffmpeg", "ffprobe")):
        pytest.skip("optional integration requires dot, FFmpeg and ffprobe")
    args = argparse.Namespace(steps=5, dpi=72, video_step=2, video_fps=10, video_keep_frames=keep)
    for steps, interval, expected in [(5, 2, 3), (1, 1, 2)]:
        args.steps, args.video_step = steps, interval
        movie = draw_cli.generate_video(MODEL, tmp_path, "mission", args, {})
        result = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                str(movie),
            ],
            text=True,
        )
        assert int(result.strip()) == expected
    if keep:
        assert len(list((tmp_path / "mission_frames").glob("*.png"))) == 3
        assert len(list(tmp_path.glob("mission_frames-*/*.png"))) == 2
