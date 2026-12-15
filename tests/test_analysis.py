"""Regression checks for trace readers and the legacy structural projection."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

from rapn.analysis.plots import prepare_step_dataframe
from rapn.analysis.reachability import from_tpn, generate_and_save_rg, generate_rg
from rapn.core.timed_petri_net import RAPNSimulator, Transition

MODULES = sorted((Path(__file__).resolve().parents[1] / "src" / "rapn").rglob("*.py"))


@pytest.mark.parametrize(
    "path", MODULES, ids=lambda p: str(p.relative_to(Path(__file__).resolve().parents[1] / "src"))
)
def test_every_shipped_python_module_imports(path):
    root = Path(__file__).resolve().parents[1] / "src"
    module = ".".join(path.relative_to(root).with_suffix("").parts)
    importlib.import_module(module.removesuffix(".__init__"))


def test_structural_graph_respects_guard_and_inhibitor(tmp_path):
    sim = RAPNSimulator(
        marking={"Ready": 1, "Done": 0, "Stop": 0},
        transitions={
            "Work": Transition(
                "Work", {"Ready": 1}, {"Done": 1}, guard="Ready == 1", inhibitor_arcs={"Stop": 1}
            )
        },
    )
    net = from_tpn(sim)
    result = generate_and_save_rg(net, sim.marking, out_dir=tmp_path, max_states=10, max_depth=3)
    assert result["counts"] == {"nodes": 2, "edges": 1}
    data = json.loads(result["paths"]["json"].read_text())
    assert len(data["nodes"]) == 2
    assert "Work" in result["paths"]["dot"].read_text()
    assert "Work" in result["paths"]["html"].read_text()
    assert not generate_rg(net, {"Ready": 1, "Done": 0, "Stop": 1}).edges
    assert not generate_rg(net, {"Ready": 2, "Done": 0, "Stop": 0}).edges
    assert not generate_rg(net, sim.marking, max_depth=0).edges


def test_step_dataframe_parses_marking_and_orders_steps(tmp_path):
    path = tmp_path / "steps.csv"
    path.write_text("step,time,marking\n2,0.2,\"{'Done': 1}\"\n1,0.1,\"{'Ready': 1}\"\n")
    frame = prepare_step_dataframe(path)
    assert frame["step"].tolist() == [1, 2]
    assert frame["marking"].tolist() == [{"Ready": 1}, {"Done": 1}]
    path.write_text("step,time\n1,0.1\n")
    with pytest.raises(ValueError, match="marking"):
        prepare_step_dataframe(path)
