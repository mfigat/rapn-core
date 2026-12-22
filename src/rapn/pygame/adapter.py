from __future__ import annotations

from importlib import import_module
from pathlib import Path
from typing import Any

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.mc.termination import should_stop_mc


class RAPNPygameAdapter:
    def __init__(self, model_path: str | Path, *, simulation: dict | None = None):
        self.model_path = model_path
        self.simulation = dict(simulation or {})
        self.reset()

    def reset(self) -> None:
        self.sim = build_simulator_from_yaml(
            self.model_path,
            rng_seed=self.simulation.get("rng_seed"),
            marking_overrides=self.simulation.get("marking_overrides"),
        )
        self.environment = None
        environment = self.simulation.get("environment")
        if environment:
            module, name = environment["factory"].split(":", 1)
            factory = getattr(import_module(module), name)
            config = Path(self.model_path).resolve().parent / environment["config"]
            self.environment = factory(config)
            self.environment.reset(self.sim)
        self.initial_marking = dict(self.sim.marking)

        # Pygame does not need huge blocked-transition logs.
        self.sim.record_trace = True
        self.sim.configure_trace(
            step_log_interval=1,
            record_execution_markings=False,
            record_blocked_transitions=False,
            record_failed_transitions=False,
        )

        self.step_count = 0
        if hasattr(self.sim, "check_enabled_for_next_step"):
            self.sim.check_enabled_for_next_step()

    @property
    def marking(self) -> dict[str, Any]:
        return dict(self.sim.marking)

    @property
    def time(self) -> float:
        return float(getattr(self.sim, "time", 0.0))

    @property
    def terminated(self) -> bool:
        return bool(getattr(self.sim, "terminated", False))

    @property
    def enabled(self) -> list[str]:
        return list(getattr(self.sim, "enabled_transitions", []))

    @property
    def active(self) -> list[str]:
        return [t.name for t in getattr(self.sim, "active_transitions", [])]

    @property
    def execution_log(self) -> list[dict]:
        return list(getattr(getattr(self.sim, "_trace", None), "transition_execution_log", []))

    def trim_execution_log(self, max_entries: int, *, since: float | None = None) -> None:
        """Keep the visible time window, or use the legacy count limit if unspecified."""
        if since is None:
            self.sim._trace.trim_execution_log(max_entries)
            return
        log = self.sim._trace.transition_execution_log
        # Preserve running records so completion can update them, including
        # transitions that started before the visible window.
        log[:] = [
            entry
            for entry in log
            if entry.get("end_time") is None or float(entry["end_time"]) >= since
        ]

    def trim_step_log(self, max_entries: int) -> None:
        """Bound GUI step history."""
        self.sim._trace.trim_step_log(max_entries)

    def step(self) -> None:
        if not self.terminated:
            self.sim.step()
            if self.environment is not None:
                self.environment.after_step(self.sim)
            self.step_count += 1
            cfg = self.simulation
            if cfg and (
                should_stop_mc(
                    self.sim,
                    cfg.get("max_time"),
                    cfg.get("success", {}),
                    cfg.get("failure", {}),
                    self.initial_marking,
                )
                or (cfg.get("max_steps") is not None and self.step_count >= cfg["max_steps"])
            ):
                self.sim.terminated = True
                self.sim.termination_time = self.sim.time

    def apply_control(self, control: dict[str, Any]) -> None:
        action, place = control.get("action"), control.get("place")
        if action == "reset":
            self.reset()
            return
        if action == "step":
            self.step()
            return
        if not place:
            return
        m = self.sim.marking
        if action == "set":
            m[place] = control.get("value", 1)
        elif action == "toggle":
            m[place] = 0 if float(m.get(place, 0)) else 1
        elif action == "increment":
            m[place] = float(m.get(place, 0)) + float(control.get("value", 1))
        elif action == "decrement":
            m[place] = float(m.get(place, 0)) - float(control.get("value", 1))

    def set_marking_value(self, place: str, value: float) -> None:
        self.sim.marking[place] = value
