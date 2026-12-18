"""Generate explicit client inputs from one maintained task graph."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

import yaml

BASE = Path(__file__).with_name("net.yaml")
PROFILES = {"A": (3.0, -2.0), "B": (4.0, -1.0), "C": (3.0, -0.75)}


def topology(model):
    """Capture structural semantics, excluding declared numerical parameters."""
    return {
        "places": sorted(model["marking"]),
        "resources": sorted(model.get("resource_places", [])),
        "transitions": [
            {
                key: value
                for key, value in transition.items()
                if key
                not in {"duration", "resource_rates", "resource_limits", "completion_probability"}
            }
            for transition in model["transitions"]
        ],
        "resource_names": [sorted(t.get("resource_rates", {})) for t in model["transitions"]],
    }


def variant(base, *, energy=18, profile="A", probability=1.0, speed=None):
    model = copy.deepcopy(base)
    model["marking"]["energy"] = energy
    duration, rate = PROFILES[profile]
    if speed is not None:
        duration, rate = 3.0 / speed, -(1.0 + 2.0 * speed**2)
    for transition in model["transitions"]:
        transition["completion_probability"] = probability
        transition["resource_limits"]["energy"] = [0, 30 if speed is not None else 18]
        if transition["name"] in {"Drive", "Return"}:
            transition["duration"] = duration
            transition["resource_rates"]["energy"] = rate
    if topology(base) != topology(model):
        raise ValueError("A parameter variant changed the task graph")
    return model


def scene(model):
    return {
        "model": model,
        "window": {
            "width": 1280,
            "height": 820,
            "fps": 30,
            "title": "Can the robot bring the sample back?",
        },
        "simulation": {
            "auto_start": False,
            "steps_per_second": 4,
            "max_steps": 100,
            "stop_when_terminated": True,
        },
        "layout": {"right_panel_width": 620},
        "world": {"background": [20, 28, 40]},
        "panels": {
            "show_marking": True,
            "show_info": True,
            "show_enabled": True,
            "show_active": True,
            "show_controls": True,
            "show_timeline": True,
            "show_chart": True,
        },
        "hud": {"places": ["Ready", "AtSample", "Collected", "Delivered", "Failed", "energy"]},
        "chart": {"series": ["energy"], "max_points": 100, "height": 220},
        "timeline": {
            "transitions": ["Drive", "Collect", "Return"],
            "max_points": 100,
            "height": 160,
        },
        "objects": [
            {
                "id": "explanation",
                "type": "label",
                "text": "Symbolic task state (not physical motion)",
                "x": 30,
                "y": 340,
                "color": "white",
            },
            {
                "id": "base",
                "type": "circle",
                "x": 130,
                "y": 290,
                "radius": 35,
                "label": "Base",
                "color": "blue",
            },
            {
                "id": "sample",
                "type": "circle",
                "x": 460,
                "y": 290,
                "radius": 35,
                "label": "Sample",
                "color": "yellow",
            },
            {
                "id": "robot_at_sample",
                "type": "robot",
                "x": 460,
                "visible_if": "AtSample + Collected > 0",
                "y": 400,
                "radius": 20,
                "color": "green",
                "label": "Task state",
            },
            {
                "id": "robot_at_base",
                "type": "robot",
                "x": 130,
                "y": 400,
                "radius": 20,
                "visible_if": "Ready + Delivered > 0",
                "color": "green",
                "label": "Task state",
            },
            {
                "id": "active_label",
                "type": "label",
                "x": 230,
                "y": 400,
                "text": "Activity in progress",
                "color": "white",
                "visible_if": "Ready + AtSample + Collected + Delivered + Failed == 0",
            },
            {
                "id": "delivered",
                "type": "label",
                "text": "DELIVERED",
                "x": 80,
                "y": 450,
                "color": "green",
                "visible_if": "Delivered > 0",
            },
            {
                "id": "failed",
                "type": "label",
                "text": "MODELED FAILURE",
                "x": 80,
                "y": 480,
                "color": "red",
                "visible_if": "Failed > 0",
            },
        ],
    }


def prepare(output: Path, runs=20):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    base = yaml.safe_load(BASE.read_text())
    manifest = {"base_sha256": hashlib.sha256(BASE.read_bytes()).hexdigest(), "variants": {}}

    def write(name, data):
        path = output / name
        path.write_text(yaml.safe_dump(data, sort_keys=False))
        return path

    def model(name, **changes):
        data = variant(base, **changes)
        path = write(name, data)
        manifest["variants"][name] = {
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "arguments": changes,
            "changes": {
                "marking": {"energy": data["marking"]["energy"]},
                "transitions": [
                    {
                        "name": t["name"],
                        **{
                            k: t[k]
                            for k in (
                                "duration",
                                "resource_rates",
                                "resource_limits",
                                "completion_probability",
                            )
                            if t[k] != b[k]
                        },
                    }
                    for t, b in zip(data["transitions"], base["transitions"], strict=True)
                ],
            },
        }

    for name, energy in (("nominal", 18), ("limited", 10)):
        model(f"{name}.yaml", energy=energy)
        write(
            f"run-{name}.yaml",
            {
                "model": f"{name}.yaml",
                "simulation": {"steps": 100},
                "trace": {"trace_detail": "compact", "step_log_interval": 1},
                "output": {
                    "output_dir": f"results/{name}",
                    "save_trace": True,
                    "trace_mode": "latest",
                },
                "analysis": {"save_html_analysis": False},
            },
        )
        write(f"scene-{name}.yaml", scene(f"{name}.yaml"))
    for profile in PROFILES:
        model(f"{profile}.yaml", profile=profile, probability=0.92)
    write(
        "campaign.yaml",
        {
            "name": "sample_return",
            "output_dir": "results/campaign",
            "runs": runs,
            "steps": 100,
            "max_time": 50,
            "seed": 42,
            "workers": 1,
            "save_final_marking": True,
            "sampling": {"mode": "grid"},
            "success": {"places": {"Delivered": {"ge": 1}}},
            "failure": {"places": {"Failed": {"ge": 1}}},
            "report": {"html": True, "analysis": True, "plots": True},
            "scenarios": [
                {
                    "name": p,
                    "model": f"{p}.yaml",
                    "parameters": [{"name": "E0", "target": "marking.energy", "values": [10, 18]}],
                }
                for p in PROFILES
            ],
        },
    )
    (output / "model-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--runs",
        type=int,
        default=20,
        help="Trials per profile and energy; 1000 recreates the full campaign size",
    )
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    print(prepare(args.output, args.runs))
