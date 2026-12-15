from __future__ import annotations


class SimulationObserver:
    def on_initial(self, simulator) -> None:
        pass

    def on_step(self, simulator) -> None:
        pass

    def on_final(self, simulator) -> None:
        pass
