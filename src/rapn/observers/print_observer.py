from __future__ import annotations

from rapn.simulation.observer import SimulationObserver


class PrintObserver(SimulationObserver):
    def on_initial(self, sim):
        active = sim.get_active_remaining_times()

        print(
            f"Initial: "
            f"time={sim.time:.2f}, "
            f"enabled={sim.enabled_transitions}, "
            f"active={active}, "
            f"marking={sim.marking}"
        )

    def on_step(self, sim):
        active = sim.get_active_remaining_times()

        print(
            f"Step {sim.step_index}: "
            f"time={sim.time:.2f}, "
            f"enabled={sim.enabled_transitions}, "
            f"active={active}, "
            f"marking={sim.marking}"
        )

    def on_final(self, sim):
        print(f"Final marking: {sim.marking}")
