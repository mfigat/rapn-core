"""Write local teaching inputs for the repeated sample-return mission."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "mission_inputs", ROOT / "scripts/validation/build_interactive_tutorials.py"
)
mission_inputs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mission_inputs)


def prepare(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)

    def save(name, value):
        (output / name).write_text(yaml.safe_dump(value, sort_keys=False))

    models = []
    for speed in (1, 2):
        for charger in (2, 8):
            name = f"speed-{speed}-charger-{charger}"
            model = mission_inputs.mission_model(
                100, "quadratic", 0.5, speed, 5, charger=charger, stochastic=True
            )
            save(name + ".yaml", model)
            models.append(dict(name=name, model=name + ".yaml"))
    model = mission_inputs.mission_model(100, samples=5)
    save("mission.yaml", model)
    save(
        "run.yaml",
        dict(
            model="mission.yaml",
            simulation={"steps": 2000},
            trace={"trace_detail": "full", "step_log_interval": 1},
            output={"save_trace": True, "output_dir": "single-run"},
            analysis={"save_html_analysis": True},
            html={"auto_open": False},
        ),
    )
    common = dict(
        runs=20,
        steps=2000,
        seed=42,
        workers=1,
        max_time=600,
        save_final_marking=True,
        success={"places": {"Delivered": {"ge": 5}}},
        failure={"places": {"Failed": {"ge": 1}}},
        report_places=[
            {"name": "delivered", "target": "marking.Delivered"},
            {"name": "energy", "target": "marking.energy"},
        ],
        report={"html": True, "analysis": True, "plots": True},
    )
    save(
        "mc.yaml",
        dict(
            common,
            model="mission.yaml",
            output_dir="mc-results",
            sampling={"mode": "grid"},
            parameters=[dict(name="initial_energy", target="marking.energy", values=[50, 100])],
        ),
    )
    save(
        "campaign.yaml",
        dict(
            common,
            name="sample_return_chargers",
            output_dir="campaign-results",
            scenarios=models,
            sampling={"mode": "grid"},
            parameters=[
                dict(name="charge_threshold", target="marking.charge_threshold", values=[30, 70])
            ],
        ),
    )
    scene_spec = importlib.util.spec_from_file_location(
        "sample_scene", ROOT / "examples/sample_return/prepare.py"
    )
    module = importlib.util.module_from_spec(scene_spec)
    scene_spec.loader.exec_module(module)
    scene = module.scene("mission.yaml")
    scene["simulation"].update(steps_per_second=2, max_steps=2000)
    scene["window"]["title"] = "Repeated sample return: five-sample goal, 100 energy"
    scene["hud"]["places"].append("target_samples")
    scene["chart"].update(series=["energy", "Delivered"], max_points=1000)
    for obj in scene["objects"]:
        if obj["id"] == "robot_at_base":
            obj["visible_if"] = "Ready > 0"
        elif obj["id"] == "active_label":
            obj["visible_if"] = "Ready + AtSample + Collected + Failed == 0"
        elif obj["id"] == "delivered":
            obj["text"] = "Delivered: {Delivered} / {target_samples}"
    save("scene.yaml", scene)
    print(f"Mission, run, scene, MC and campaign inputs written to: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args().output)
