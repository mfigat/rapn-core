from __future__ import annotations

from pathlib import Path

from rapn.config import load_run_config


def test_run_config_loads(test_data_dir):
    config = load_run_config(test_data_dir / "run_config.yaml")

    assert Path(config["model"]).name == "simple.yaml"
    assert config["steps"] == 5


def test_grouped_run_config_loads_trace_and_resolves_output_dir(tmp_path):
    model = tmp_path / "net.yaml"
    model.write_text("marking: {}\ntransitions: []\n", encoding="utf-8")

    config_path = tmp_path / "run.yaml"
    config_path.write_text(
        """model: net.yaml
simulation:
  steps: 123
trace:
  trace_detail: compact
  step_log_interval: 20
  record_execution_markings: false
output:
  output_dir: generated
analysis:
  save_html_analysis: false
html:
  mode: cdn
""",
        encoding="utf-8",
    )

    config = load_run_config(config_path)

    assert config["steps"] == 123
    assert config["trace_detail"] == "compact"
    assert config["step_log_interval"] == 20
    assert config["record_execution_markings"] is False
    assert config["html_mode"] == "cdn"
    # Model paths are resolved by the config loader. Output paths are resolved
    # after CLI/default merging in apply_run_config.
    assert Path(config["model"]) == model.resolve()
    assert config["output_dir"] == "generated"
