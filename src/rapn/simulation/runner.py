from __future__ import annotations

from collections.abc import Callable, Iterable

from rapn.simulation.observer import SimulationObserver


def run_simulation(
    simulator,
    steps: int,
    observers: Iterable[SimulationObserver] | None = None,
    *,
    stop_condition: Callable[[object], bool] | None = None,
) -> None:
    """Execute up to ``steps`` simulation steps and notify observers.

    When tracing is enabled, the final state is forced into the sampled step log
    so a run stopped by its step limit remains self-contained.
    """
    observers = list(observers) if observers else []

    simulator.check_enabled_for_next_step()

    for observer in observers:
        observer.on_initial(simulator)

    def stop_requested():
        if stop_condition is not None and stop_condition(simulator):
            simulator.terminated = True
            simulator.termination_time = simulator.time
            return True
        return False

    stop_requested()
    for _ in range(steps):
        if simulator.terminated:
            break

        simulator.step()
        stop_requested()

        for observer in observers:
            observer.on_step(simulator)

        if simulator.terminated:
            break

    if getattr(simulator, "record_trace", False):
        simulator.log_current_step_state(force=True)

    for observer in observers:
        observer.on_final(simulator)
