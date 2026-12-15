from __future__ import annotations

import argparse
import webbrowser
from datetime import datetime
from pathlib import Path

from rapn.client._completion import enable_argcomplete
from rapn.config import load_run_config
from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.observers.print_observer import PrintObserver
from rapn.simulation.runner import run_simulation


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rapn",
        description=(
            "RAPN - Resource-Aware Petri Net simulator.\n\n"
            "Simulates a RAPN model defined in a YAML file and prints the state at each step.\n"
            "Supports timed and resource-aware transitions with optional multiple instances."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("model", nargs="?", help="Path to the YAML model file.")
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to a YAML run configuration file. The config may define the model and CLI options.",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=None,
        help="Maximum number of simulation steps to execute.",
    )

    parser.add_argument(
        "--trace-mode",
        choices=["latest", "timestamped"],
        default=None,
        help="How trace output directory should be named.",
    )

    parser.add_argument(
        "--trace-detail",
        choices=["compact", "full"],
        default=None,
        help=(
            "Trace preset. compact samples step state and omits repeated execution markings; "
            "full records every step and transition markings."
        ),
    )
    parser.add_argument(
        "--step-log-interval",
        type=int,
        default=None,
        help="Record one step-log state every N simulation steps.",
    )
    parser.add_argument(
        "--record-execution-markings",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Attach initial/final markings to transition execution events.",
    )
    parser.add_argument(
        "--record-blocked-transitions",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Record blocked-transition diagnostics (can be large for long runs).",
    )
    parser.add_argument(
        "--record-failed-transitions",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Record probabilistic transition failures.",
    )
    parser.add_argument(
        "--save-trace-json",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Also save trace.json. Disabled by default because it duplicates CSV trace data.",
    )

    parser.add_argument(
        "--save-trace",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Save CSV trace data after the run.",
    )
    parser.add_argument(
        "--save-html-analysis",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Generate timeline, marking, and combined HTML analysis files.",
    )
    parser.add_argument(
        "--full-marking-hover",
        action="store_true",
        default=None,
        help="Show full marking (place=value list) in marking plot hover.",
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Directory where experiment with generated trace and analysis files should be saved.",
    )

    # This mode is used to control how Plotly is included in the generated HTML files. "embed" creates a self-contained HTML file that includes all necessary JavaScript and data, allowing it to be viewed offline. "cdn" creates a smaller HTML file that references Plotly's JavaScript from a Content Delivery Network, which requires an internet connection to view the plots.
    parser.add_argument(
        "--html-mode",
        choices=["cdn", "embed"],
        default=None,
        help=(
            "How to include Plotly in generated HTML:\n"
            "- embed: self-contained file (works offline, larger size)\n"
            "- cdn: smaller file, requires internet connection (loads Plotly JS from a Content Delivery Network)"
        ),
    )
    parser.add_argument(
        "--html-auto-open",
        action="store_true",
        default=None,
        help="Automatically open generated HTML in browser.",
    )
    parser.add_argument(
        "--html-live",
        type=float,
        nargs="?",
        const=20.0,
        default=None,
        help="Enable live reload with optional interval (seconds).",
    )

    return parser


DEFAULT_RUN_OPTIONS = {
    "steps": 10,
    "trace_mode": "latest",
    "trace_detail": "compact",
    "step_log_interval": None,
    "record_execution_markings": None,
    "record_blocked_transitions": None,
    "record_failed_transitions": None,
    "save_trace_json": False,
    "save_trace": True,
    "save_html_analysis": False,
    "full_marking_hover": False,
    "html_mode": "cdn",
    "html_auto_open": False,
    "html_live": None,
    "output_dir": None,
}


def apply_run_config(
    args: argparse.Namespace, parser: argparse.ArgumentParser
) -> argparse.Namespace:
    config: dict = {}
    if args.config is not None:
        config = load_run_config(args.config)

    model = args.model or config.get("model")
    if model is None:
        parser.error("Provide a model YAML file or use --config with a 'model' field.")

    resolved = vars(args).copy()
    resolved["model"] = model

    config_path = Path(args.config).resolve() if args.config is not None else None

    # Resolve model relative to config.
    if config_path is not None and args.model is None:
        model_path = Path(resolved["model"])
        if not model_path.is_absolute():
            resolved["model"] = str((config_path.parent / model_path).resolve())

    for key, default_value in DEFAULT_RUN_OPTIONS.items():
        cli_value = getattr(args, key, None)
        config_value = config.get(key, None)
        resolved[key] = (
            cli_value
            if cli_value is not None
            else config_value
            if config_value is not None
            else default_value
        )

    if isinstance(resolved["html_live"], bool):
        resolved["html_live"] = 20.0 if resolved["html_live"] else None

    if resolved.get("output_dir") is not None:
        output_path = Path(resolved["output_dir"])
        if config_path is not None and not output_path.is_absolute():
            output_path = config_path.parent / output_path
        resolved["output_dir"] = str(output_path.resolve())

    return argparse.Namespace(**resolved)


TRACE_PRESETS = {
    "compact": {
        "step_log_interval": 10,
        "record_execution_markings": False,
        "record_blocked_transitions": False,
        "record_failed_transitions": True,
    },
    "full": {
        "step_log_interval": 1,
        "record_execution_markings": True,
        "record_blocked_transitions": True,
        "record_failed_transitions": True,
    },
}


def resolve_trace_options(args: argparse.Namespace) -> dict[str, object]:
    preset = TRACE_PRESETS[args.trace_detail]
    return {
        key: getattr(args, key) if getattr(args, key) is not None else value
        for key, value in preset.items()
    }


def build_trace_dir(
    model_path: str | Path, trace_mode: str, output_dir: str | Path | None = None
) -> Path:
    model_path = Path(model_path).resolve()
    model_stem = model_path.stem

    if output_dir is None:
        generated_dir = model_path.parent / "generated"
    else:
        generated_dir = Path(output_dir).resolve()

    if trace_mode == "latest":
        return generated_dir / f"trace_{model_stem}"

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return generated_dir / f"trace_{model_stem}_{timestamp}"


def generate_html_analysis(
    trace_dir: Path,
    *,
    show_full_marking: bool = True,
    html_mode: str = "cdn",
    html_live: bool = False,
    html_live_interval: float = 20.0,
) -> Path | None:
    try:
        from rapn.analysis.combined_plot import generate_combined_for_trace_dir
        from rapn.analysis.marking_plot import generate_marking_for_trace_dir
        from rapn.analysis.timeline import generate_timeline_for_trace_dir
    except ImportError as exc:
        print(
            "Warning: HTML analysis requires visualization dependencies. "
            "Install visualization dependencies from the RAPN Core source: pip install '.[viz]'"
        )
        print(f"Details: {exc}")
        return None

    html_path = None
    try:
        generate_timeline_for_trace_dir(
            trace_dir,
            html_filename="timeline.html",
            png_filename=None,
        )
        print(f"Timeline HTML saved to: {trace_dir / 'timeline.html'}")
    except Exception as exc:
        print(f"Warning: failed to generate timeline.html: {exc}")

    try:
        generate_marking_for_trace_dir(
            trace_dir,
            html_filename="marking.html",
            png_filename=None,
            show_full_marking=show_full_marking,
        )
        print(f"Marking HTML saved to: {trace_dir / 'marking.html'}")
    except Exception as exc:
        print(f"Warning: failed to generate marking.html: {exc}")

    try:
        generate_combined_for_trace_dir(
            trace_dir,
            html_filename="combined.html",
            png_filename=None,
            show_full_marking=show_full_marking,
            html_mode=html_mode,
            html_live=html_live,
            html_live_interval=html_live_interval,
        )
        print(f"Combined HTML saved to: {trace_dir / 'combined.html'}")
        html_path = trace_dir / "combined.html"

    except Exception as exc:
        print(f"Warning: failed to generate combined.html: {exc}")

    return html_path


def main() -> None:
    parser = build_parser()
    enable_argcomplete(parser)
    args = apply_run_config(parser.parse_args(), parser)

    if args.html_live is not None and args.html_live <= 0:
        parser.error("--html-live interval must be > 0")
    if args.step_log_interval is not None and args.step_log_interval < 1:
        parser.error("--step-log-interval must be >= 1")

    simulator = build_simulator_from_yaml(args.model)
    trace_options = resolve_trace_options(args)
    simulator.configure_trace(**trace_options)
    simulator.record_trace = bool(args.save_trace or args.save_html_analysis)

    # Log initial state to trace: step=0, time=0.0.
    simulator.log_current_step_state()

    observer = PrintObserver()
    run_simulation(simulator, args.steps, observers=[observer])

    trace_dir: Path | None = None

    if args.save_trace:
        trace_dir = build_trace_dir(args.model, args.trace_mode, args.output_dir)
        simulator.save_trace_data(trace_dir, save_json=args.save_trace_json)
        print(f"Trace data saved to: {trace_dir}")

    if args.save_html_analysis:
        if trace_dir is None:
            print("Warning: HTML analysis skipped because trace data was not saved.")
        else:
            html_live_enabled = args.html_live is not None
            html_live_interval = args.html_live if args.html_live is not None else 0.0

            html_path = generate_html_analysis(
                trace_dir,
                show_full_marking=args.full_marking_hover,
                html_mode=args.html_mode,
                html_live=html_live_enabled,
                html_live_interval=html_live_interval,
            )

            if args.html_auto_open and html_path is not None:
                webbrowser.open_new_tab(Path(html_path).resolve().as_uri())


if __name__ == "__main__":
    main()
