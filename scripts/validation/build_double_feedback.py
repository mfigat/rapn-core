"""Build a trajectory-tracking double pendulum example (NumPy, SciPy and PyYAML).

Design uses a discrete finite-horizon LQR around the retained nominal maneuver.
Runtime feedback and nonlinear dynamics are evaluated by RAPN YAML transitions.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import yaml
from scipy.linalg import solve_discrete_are

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "examples/pygame/04_inverted_double_pendulum_supervisor"
DT = 0.005
STATE = ["cart_position", "cart_velocity", "theta1", "omega1", "theta2", "omega2"]


def step(z, a):
    x, v, q1, w1, q2, w2 = np.asarray(z).T
    c, s = np.cos(q1 - q2), np.sin(q1 - q2)
    rhs1 = 19.62 * np.sin(q1) - s * w2 * w2 - 2 * a * np.cos(q1) - 0.08 * w1
    rhs2 = 9.81 * np.sin(q2) + s * w1 * w1 - a * np.cos(q2) - 0.08 * w2
    w1 = w1 + DT * (rhs1 - c * rhs2) / (2 - c * c)
    w2 = w2 + DT * (2 * rhs2 - c * rhs1) / (2 - c * c)
    v = v + DT * a
    return np.array([x + DT * v, v, q1 + DT * w1, w1, q2 + DT * w2, w2]).T


def linearize(z, a):
    epsilon = 1e-5
    A = ((step(z + np.eye(6) * epsilon, a) - step(z - np.eye(6) * epsilon, a)) / (2 * epsilon)).T
    B = (step(z, a + epsilon) - step(z, a - epsilon)) / (2 * epsilon)
    return A, B[:, None]


def design():
    controls = np.repeat(
        np.loadtxt(BASE / "swingup-acceleration.csv", delimiter=",", skiprows=1)[:, 1], 40
    )
    states = [np.array([0, 0, np.pi, 0, np.pi, 0])]
    for control in controls:
        states.append(step(states[-1], control))
    Q = np.diag([8, 5, 120, 12, 120, 12]) * DT
    R = np.array([[DT]])
    A, B = linearize(np.zeros(6), 0)
    P = solve_discrete_are(A, B, Q, R)
    gains = []
    for i in reversed(range(len(controls))):
        A, B = linearize(states[i], controls[i])
        K = np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A)
        P = Q + A.T @ P @ (A - B @ K)
        gains.append(K[0])
    return np.asarray(gains[::-1])


def interpolant(times, values):
    """Balanced scalar expression tree keeps YAML inside the existing evaluator."""

    def branch(lo, hi):
        if hi - lo == 1:
            slope = (values[hi] - values[lo]) / (times[hi] - times[lo])
            return f"({values[lo]:.15g} + (time_used - {times[lo]:.15g})*{slope:.15g})"
        mid = (lo + hi) // 2
        return f"({branch(lo, mid)} if time_used < {times[mid]:.15g} else {branch(mid, hi)})"

    return branch(0, len(times) - 1)


def build(output):
    gains = design()
    indices = np.unique(np.r_[np.arange(0, len(gains), 10), len(gains) - 1])
    times = indices * DT
    model = yaml.safe_load((BASE / "double-swingup.yaml").read_text())
    model["metadata"]["description"] = (
        "Feedback tracking from hanging to upright. RAPN corrects state deviations throughout swing-up using scheduled LQR gains. A nominal reference is retained. This is not global replanning."
    )
    marking = model["marking"]
    marking.update(
        feedback_enabled=1, feedback_correction=0.0, tracking_error=0.0, nominal_acceleration=0.0
    )
    swing = next(t for t in model["transitions"] if t["name"] == "SwingUp")
    old = swing["action_updates"]
    reference_keys = [
        "coupling",
        "rhs1",
        "rhs2",
        "alpha1",
        "alpha2",
        "omega1",
        "omega2",
        "theta1",
        "theta2",
        "cart_velocity",
        "cart_position",
    ]
    for key in reference_keys:
        marking["ref_" + key] = marking[key]
    updates = {"balance_mode": "0", "nominal_acceleration": old["control_acceleration"]}
    for i, key in enumerate(STATE):
        marking["gain_" + key] = float(gains[0, i])
        updates["gain_" + key] = interpolant(times, gains[indices, i])
    terms = []
    for key in STATE:
        error = f"wrap_pi({key}-ref_{key})" if key.startswith("theta") else f"({key}-ref_{key})"
        terms.append(f"gain_{key}*{error}")
    updates["tracking_error"] = (
        "max(abs(wrap_pi(theta1-ref_theta1)),abs(wrap_pi(theta2-ref_theta2)))"
    )
    updates["feedback_correction"] = "-feedback_enabled*(" + " + ".join(terms) + ")"
    updates["control_acceleration"] = "clamp(nominal_acceleration+feedback_correction,-15,15)"
    updates.update(
        {k: v for k, v in old.items() if k not in ("balance_mode", "control_acceleration")}
    )

    def reference(expression):
        return re.sub(
            r"\b(" + "|".join(reference_keys + ["acceleration"]) + r")\b",
            lambda m: "nominal_acceleration" if m[0] == "acceleration" else "ref_" + m[0],
            expression,
        )

    for key in reference_keys:
        updates["ref_" + key] = reference(old[key])
    swing["action_updates"] = updates
    swing["name"] = "TrackSwingUp"
    scene = yaml.safe_load((BASE / "scene-swingup.yaml").read_text())
    scene["model"] = "double-feedback.yaml"
    for obj in scene["objects"]:
        if obj["id"] == "swingup_label":
            obj["text"] = "SWING-UP with state feedback"
    scene["window"]["title"] = "Double pendulum with feedback during swing-up and balance"
    scene["timeline"]["transitions"][0] = "TrackSwingUp"
    scene["hud"]["places"] = [
        "theta1",
        "theta2",
        "tracking_error",
        "feedback_correction",
        "control_acceleration",
        "Balanced",
        "balance_mode",
    ]
    scene["hud"]["places"].append("push_strength")
    # The measured tracking error is meaningful during swing-up only.
    balance = next(t for t in model["transitions"] if t["name"] == "Balance")
    balance["action_updates"]["tracking_error"] = "max(abs(theta1),abs(theta2))"
    balance["action_updates"]["feedback_correction"] = "control_acceleration"
    output.mkdir(parents=True, exist_ok=True)
    for filename, data in [("double-feedback.yaml", model), ("scene-feedback.yaml", scene)]:
        with (output / filename).open("x") as stream:
            yaml.safe_dump(data, stream, sort_keys=False, width=100)
    with (output / "swingup-feedback-gains.csv").open("x") as stream:
        np.savetxt(
            stream,
            np.column_stack([times, gains[indices]]),
            delimiter=",",
            header="time_s," + ",".join("K_" + key for key in STATE),
            comments="",
            fmt="%.17g",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    build(parser.parse_args().output_dir)
