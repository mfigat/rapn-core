from __future__ import annotations

import argparse
import shutil  # used for checking ffmpeg and removing frames dir
import subprocess  # used for calling ffmpeg to build video
import tempfile
from pathlib import Path

from tqdm import tqdm  # used for showing progress when generating video frames

from rapn.client._completion import enable_argcomplete
from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.visualization.graphviz import visualize_petri_net_from_dict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rapn-draw",
        description="Draw RAPN Petri net snapshots from a YAML model.",
    )
    parser.add_argument("model", help="Path to the YAML model file.")
    parser.add_argument(
        "--output-dir",
        default="generated",
        help="Directory for generated drawings.",
    )
    parser.add_argument(
        "--base-name",
        default=None,
        help="Base file name without extension. Default: model file stem.",
    )
    parser.add_argument(
        "--snapshot",
        choices=["initial", "final", "both"],
        default="both",
        help="Which snapshot to generate.",
    )
    parser.add_argument(
        "--video",
        action="store_true",
        help="Generate a video from simulation snapshots.",
    )

    parser.add_argument(
        "--video-step",
        type=int,
        default=1,
        metavar="N",
        help="Generate and save one video frame every N simulation steps (default: 1).",
    )

    parser.add_argument(
        "--video-fps",
        type=int,
        default=10,
        metavar="FPS",
        help="Output video frame rate (frames per second, default: 10).",
    )

    parser.add_argument(
        "--video-keep-frames",
        action="store_true",
        help="Keep generated video frames on disk.",
    )

    parser.add_argument(
        "--steps",
        type=int,
        default=10,
        help="Number of simulation steps for the final snapshot.",
    )
    parser.add_argument(
        "--view",
        action="store_true",
        help="Open the rendered graph after generation.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=100,
        help="Rendering DPI.",
    )
    parser.add_argument(
        "--detail-level",
        choices=["minimal", "standard", "full"],
        default="standard",
        help="Visualization detail level.",
    )

    parser.add_argument(
        "--show-resources",
        action="store_true",
        help="Show resource places in the visualization.",
    )
    parser.add_argument(
        "--hide-resources",
        action="store_true",
        help="Hide resource places in the visualization.",
    )
    parser.add_argument(
        "--show-resource-error",
        action="store_true",
        help="Show the resource error place if present.",
    )
    parser.add_argument(
        "--hide-resource-error",
        action="store_true",
        help="Hide the resource error place.",
    )
    parser.add_argument(
        "--show-active-info",
        action="store_true",
        help="Show information about active transitions.",
    )
    parser.add_argument(
        "--show-guards",
        action="store_true",
        help="Show guards in the visualization.",
    )
    parser.add_argument(
        "--show-actions",
        action="store_true",
        help="Show action updates in the visualization.",
    )
    parser.add_argument(
        "--show-read-arcs",
        action="store_true",
        help="Show read arcs in the visualization.",
    )

    parser.add_argument(
        "--show-rates",
        action="store_true",
        help="Show resource rates near transitions.",
    )
    parser.add_argument(
        "--show-limits",
        action="store_true",
        help="Show resource limits near transitions.",
    )
    parser.add_argument(
        "--show-priorities",
        action="store_true",
        help="Show transition priorities.",
    )
    parser.add_argument(
        "--show-probabilities",
        action="store_true",
        help="Show transition fire probabilities.",
    )
    parser.add_argument(
        "--hide-inhibitor-arcs",
        action="store_true",
        help="Hide inhibitor arcs in the visualization.",
    )

    parser.add_argument(
        "--hide-disconnected-places",
        action="store_true",
        help="Hide places that are not connected to any transition by arcs or dependencies.",
    )

    return parser


def resolve_visual_options(args: argparse.Namespace) -> dict:
    if args.detail_level == "minimal":
        show_resources = False
        show_resource_error = False
        show_active_info = False
        show_guards = False
        show_actions = False
        show_read_arcs = False
        show_rates = False
        show_limits = False
        show_priorities = False
        show_probabilities = False
        show_inhibitor_arcs = True

    elif args.detail_level == "standard":
        show_resources = True
        show_resource_error = False
        show_active_info = False
        show_guards = False
        show_actions = False
        show_read_arcs = False
        show_rates = False
        show_limits = False
        show_priorities = False
        show_probabilities = False
        show_inhibitor_arcs = True
    else:  # full
        show_resources = True
        show_resource_error = True
        show_active_info = True
        show_guards = True
        show_actions = True
        show_read_arcs = True
        show_rates = True
        show_limits = True
        show_priorities = True
        show_probabilities = True
        show_inhibitor_arcs = True

    if args.show_resources:
        show_resources = True
    if args.hide_resources:
        show_resources = False

    if args.show_resource_error:
        show_resource_error = True
    if args.hide_resource_error:
        show_resource_error = False

    if args.show_active_info:
        show_active_info = True
    if args.show_guards:
        show_guards = True
    if args.show_actions:
        show_actions = True
    if args.show_read_arcs:
        show_read_arcs = True
    if args.show_rates:
        show_rates = True
    if args.show_limits:
        show_limits = True
    if args.show_priorities:
        show_priorities = True
    if args.show_probabilities:
        show_probabilities = True
    if args.hide_inhibitor_arcs:
        show_inhibitor_arcs = False

    return {
        "show_resources": show_resources,
        "show_resource_error": show_resource_error,
        "show_info_about_activated_transitions": show_active_info,
        "show_guards": show_guards,
        "show_actions": show_actions,
        "show_read_arcs": show_read_arcs,
        "show_rates": show_rates,
        "show_limits": show_limits,
        "show_priorities": show_priorities,
        "show_probabilities": show_probabilities,
        "show_inhibitor_arcs": show_inhibitor_arcs,
        "hide_disconnected_places": args.hide_disconnected_places,
    }


def draw_snapshot(
    simulator,
    output_path: Path,
    view: bool,
    dpi: int,
    step: int | None,
    visual_options: dict,
    output_format: str = "svg",
) -> None:
    simulator.check_enabled_for_next_step()

    visualize_petri_net_from_dict(
        marking=simulator.marking,
        transitions=simulator.transitions,
        active_transitions=simulator.get_active_transition_counts(),
        active_transition_times=simulator.get_active_transition_times(),
        enabled_transitions=simulator.enabled_transitions,
        output_path=str(output_path),
        output_format=output_format,
        step=step,
        view=view,
        value_dpi=dpi,
        sim_time=simulator.time,
        **visual_options,
    )


def draw_video_frames(
    simulator,
    output_dir: Path,
    base_name: str,
    steps: int,
    dpi: int,
    visual_options: dict,
    video_step: int,
) -> tuple[list[Path], Path]:
    frames_dir = output_dir / f"{base_name}_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    generated_frames: list[Path] = []
    frame_index = 0

    # frame 0 = initial state
    frame_base = frames_dir / f"{base_name}_{frame_index:05d}"
    draw_snapshot(
        simulator=simulator,
        output_path=frame_base,
        view=False,
        dpi=dpi,
        step=0,
        visual_options=visual_options,
        output_format="png",
    )
    generated_frames.append(frame_base.with_suffix(".png"))

    progress = tqdm(
        range(1, steps + 1),
        desc="Generating video frames",
        unit="step",
    )

    for step_idx in progress:
        if simulator.terminated:
            break

        simulator.step()

        if step_idx % video_step == 0 or simulator.terminated:
            frame_index += 1
            current_step = getattr(simulator, "step_count", step_idx)

            frame_base = frames_dir / f"{base_name}_{frame_index:05d}"
            draw_snapshot(
                simulator=simulator,
                output_path=frame_base,
                view=False,
                dpi=dpi,
                step=current_step,
                visual_options=visual_options,
                output_format="png",
            )
            generated_frames.append(frame_base.with_suffix(".png"))

            progress.set_postfix(frames=frame_index)  # update progress bar with current frame count

    return generated_frames, frames_dir


def build_video_from_frames(
    frames_dir: Path,
    base_name: str,
    output_dir: Path,
    video_fps: int,
    frame_count: int,
) -> Path:
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path is None:
        raise RuntimeError("ffmpeg is required to generate video, but it was not found in PATH.")

    output_video = output_dir / f"{base_name}.mp4"
    input_pattern = str(frames_dir / f"{base_name}_%05d.png")

    print("Building video with ffmpeg...")

    # Call ffmpeg to build the video from the frames
    subprocess.run(
        [
            ffmpeg_path,
            "-y",
            "-framerate",
            str(video_fps),
            "-i",
            input_pattern,
            "-frames:v",
            str(frame_count),
            "-vf",
            "scale=trunc(iw/2)*2:trunc(ih/2)*2",
            "-pix_fmt",
            "yuv420p",
            str(output_video),
        ],
        check=True,
    )

    return output_video


def validate_args(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.video_step <= 0:
        parser.error("--video-step must be > 0")

    if args.video_fps <= 0:
        parser.error("--video-fps must be > 0")

    if args.steps < 0:
        parser.error("--steps must be >= 0")


def resolve_output_dir(model_path: Path, output_dir_arg: str) -> Path:
    if output_dir_arg == "generated":
        output_dir = model_path.parent / "generated"
    else:
        output_dir = Path(output_dir_arg)

    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def resolve_base_name(model_path: Path, base_name_arg: str | None) -> str:
    return base_name_arg if base_name_arg is not None else model_path.stem


def advance_simulator(simulator, steps: int) -> int:
    for _ in range(steps):
        if simulator.terminated:
            break
        simulator.step()

    final_step = getattr(simulator, "step_count", None)
    if final_step is None:
        final_step = steps
    return final_step


def generate_initial_snapshot(
    simulator,
    output_dir: Path,
    base_name: str,
    args: argparse.Namespace,
    visual_options: dict,
) -> Path:
    initial_path = output_dir / f"{base_name}_initial"
    draw_snapshot(
        simulator=simulator,
        output_path=initial_path,
        view=args.view and args.snapshot == "initial",
        dpi=args.dpi,
        step=0,
        visual_options=visual_options,
    )
    return initial_path


def generate_final_snapshot(
    model_path: Path,
    simulator,
    output_dir: Path,
    base_name: str,
    args: argparse.Namespace,
    visual_options: dict,
) -> Path:
    if args.snapshot == "final":
        simulator = build_simulator_from_yaml(model_path)

    final_step = advance_simulator(simulator, args.steps)

    final_path = output_dir / f"{base_name}_final"
    draw_snapshot(
        simulator=simulator,
        output_path=final_path,
        view=args.view,
        dpi=args.dpi,
        step=final_step,
        visual_options=visual_options,
    )
    return final_path


def generate_video(
    model_path: Path,
    output_dir: Path,
    base_name: str,
    args: argparse.Namespace,
    visual_options: dict,
) -> Path:
    simulator_for_video = build_simulator_from_yaml(model_path)
    # Each invocation owns exactly one temporary directory. Never encode or
    # remove frames belonging to an earlier run, even after an FFmpeg failure.
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".rapn-video-", dir=output_dir) as temporary:
        workspace = Path(temporary)
        frames_dir = workspace / f"{base_name}_frames"
        try:
            generated_frames, frames_dir = draw_video_frames(
                simulator=simulator_for_video,
                output_dir=workspace,
                base_name=base_name,
                steps=args.steps,
                dpi=args.dpi,
                visual_options=visual_options,
                video_step=args.video_step,
            )
            generated_video = build_video_from_frames(
                frames_dir=frames_dir,
                base_name=base_name,
                output_dir=workspace,
                video_fps=args.video_fps,
                frame_count=len(generated_frames),
            )
            destination = output_dir / f"{base_name}.mp4"
            generated_video.replace(destination)
        finally:
            if args.video_keep_frames and frames_dir.exists():
                kept = output_dir / f"{base_name}_frames"
                try:
                    kept.mkdir()
                except FileExistsError:
                    kept = Path(tempfile.mkdtemp(prefix=f"{base_name}_frames-", dir=output_dir))
                for frame in frames_dir.iterdir():
                    shutil.move(str(frame), kept / frame.name)
                print(f"Retained frames: {kept}")
    return destination


def main() -> None:
    parser = build_parser()
    enable_argcomplete(parser)
    args = parser.parse_args()
    validate_args(parser, args)

    model_path = Path(args.model)
    simulator = build_simulator_from_yaml(model_path)

    output_dir = resolve_output_dir(model_path, args.output_dir)
    base_name = resolve_base_name(model_path, args.base_name)
    visual_options = resolve_visual_options(args)

    generated_files: list[Path] = []
    generated_video: Path | None = None

    if args.snapshot in {"initial", "both"}:
        generated_files.append(
            generate_initial_snapshot(
                simulator=simulator,
                output_dir=output_dir,
                base_name=base_name,
                args=args,
                visual_options=visual_options,
            )
        )

    if args.video:
        generated_video = generate_video(
            model_path=model_path,
            output_dir=output_dir,
            base_name=base_name,
            args=args,
            visual_options=visual_options,
        )

    if args.snapshot in {"final", "both"}:
        generated_files.append(
            generate_final_snapshot(
                model_path=model_path,
                simulator=simulator,
                output_dir=output_dir,
                base_name=base_name,
                args=args,
                visual_options=visual_options,
            )
        )

    print("Generated files:")
    for path in generated_files:
        print(f"  - {path}.svg")

    if generated_video is not None:
        print(f"  - {generated_video}")


if __name__ == "__main__":
    main()
