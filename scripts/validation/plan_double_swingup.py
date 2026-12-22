"""Plan nominal hanging-to-upright cart acceleration (requires NumPy and SciPy).

The runtime model needs neither optimizer nor SciPy. Its YAML executes the
resulting acceleration schedule through the nonlinear plant, not recorded poses.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

DT = 0.005
SEGMENTS = 40
STEPS_PER_SEGMENT = 40


def rollout(controls, *, record=False, step_size=DT):
    controls = np.atleast_2d(controls)
    state = np.zeros((len(controls), 6))
    state[:, [2, 4]] = np.pi
    checkpoints, history = [], []
    for i in range(SEGMENTS):
        acceleration = controls[:, i]
        for _ in range(round(0.2 / step_size)):
            x, v, q1, w1, q2, w2 = state.T
            c, s = np.cos(q1 - q2), np.sin(q1 - q2)
            rhs1 = 19.62 * np.sin(q1) - s * w2 * w2 - 2 * acceleration * np.cos(q1) - 0.08 * w1
            rhs2 = 9.81 * np.sin(q2) + s * w1 * w1 - acceleration * np.cos(q2) - 0.08 * w2
            w1 = w1 + step_size * (rhs1 - c * rhs2) / (2 - c * c)
            w2 = w2 + step_size * (2 * rhs2 - c * rhs1) / (2 - c * c)
            v = v + step_size * acceleration
            state = np.array(
                [x + step_size * v, v, q1 + step_size * w1, w1, q2 + step_size * w2, w2]
            ).T
            if record:
                history.append(state.copy())
        checkpoints.append(state.copy())
    checkpoints = np.stack(checkpoints, axis=1)
    x, v, q1, w1, q2, w2 = state.T
    residual = np.concatenate(
        [
            np.array(
                [
                    x * 0.5,
                    v * 0.5,
                    10 * np.sin(q1),
                    10 * (1 - np.cos(q1)),
                    w1 * 2,
                    10 * np.sin(q2),
                    10 * (1 - np.cos(q2)),
                    w2 * 2,
                ]
            ).T,
            3 * np.maximum(0, np.abs(checkpoints[:, :, 0]) - 1.5),
            controls * 0.002,
        ],
        axis=1,
    )
    return (residual, np.stack(history, axis=1)) if record else residual


def residual(controls):
    return rollout(controls)[0]


def jacobian(controls):
    epsilon = 1e-5
    batch = np.tile(controls, (SEGMENTS + 1, 1))
    batch[1:] += np.eye(SEGMENTS) * epsilon
    values = rollout(batch)
    return ((values[1:] - values[0]) / epsilon).T


def robust_residual_batch(controls):
    return np.concatenate([rollout(controls, step_size=dt) for dt in (0.005, 0.0025)], axis=1)


def robust_jacobian(controls):
    epsilon = 1e-5
    batch = np.tile(controls, (SEGMENTS + 1, 1))
    batch[1:] += np.eye(SEGMENTS) * epsilon
    values = robust_residual_batch(batch)
    return ((values[1:] - values[0]) / epsilon).T


def plan(output):
    rng = np.random.default_rng(42)
    for attempt in range(12):
        t = np.arange(SEGMENTS) * DT * STEPS_PER_SEGMENT
        initial = 3 * np.sin(t * rng.uniform(1, 4) + rng.uniform(-np.pi, np.pi))
        initial += rng.normal(0, 0.5, SEGMENTS)
        result = least_squares(
            residual,
            initial,
            jac=jacobian,
            bounds=(-15, 15),
            max_nfev=160,
            ftol=1e-8,
            xtol=1e-8,
            gtol=1e-8,
        )
        errors, history = rollout(result.x, record=True)
        terminal_error = np.linalg.norm(errors[0, :8])
        peak_x = np.max(np.abs(history[0, :, 0]))
        print(f"Attempt {attempt + 1}: terminal residual={terminal_error:.6f}, |x|max={peak_x:.6f}")
        if terminal_error < 0.1 and peak_x < 1.8:
            # Refine the same controls against both time resolutions, so the
            # maneuver does not rely on one integrator's discretization error.
            result = least_squares(
                lambda u: robust_residual_batch(u)[0],
                result.x,
                jac=robust_jacobian,
                bounds=(-15, 15),
                max_nfev=160,
                ftol=1e-9,
                xtol=1e-9,
                gtol=1e-9,
            )
            for dt in (0.005, 0.0025, 0.00125):
                _, path = rollout(result.x, record=True, step_size=dt)
                terminal = path[0, -1]
                angles = (terminal[[2, 4]] + np.pi) % (2 * np.pi) - np.pi
                if (
                    np.max(np.abs(path[0, :, 0])) >= 1.8
                    or np.max(np.abs(angles)) >= 0.1
                    or np.max(np.abs(terminal[[3, 5]])) >= 0.3
                ):
                    raise RuntimeError("Refined trajectory did not pass the handover checks")
            with output.open("x") as stream:
                np.savetxt(
                    stream,
                    np.column_stack([t, result.x]),
                    delimiter=",",
                    header="start_time_s,cart_acceleration_m_s2",
                    comments="",
                    fmt="%.17g",
                )
            return
    raise RuntimeError("No accepted trajectory; the output was not written")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    plan(parser.parse_args().output)
