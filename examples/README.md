# RAPN examples

This directory contains small runnable examples grouped by execution mode.

- `headless/` — direct `rapn` execution and trace generation;
- `pygame/` — interactive scene examples;
- `monte_carlo/` — small parameter-sweep experiments for `rapn-mc`;
- `campaign/` — comparison of two architectures;
- `ros2/` — an external-action model, bridge bindings and an offline driver.

The much larger tutorial collection is packaged under `src/rapn/templates/` and
is documented in [`docs/templates.md`](../docs/templates.md).

See [`docs/examples.md`](../docs/examples.md) for exact commands.

- `time_step/` — a two-action example separating completion and observation time;
  run `python examples/time_step/run.py` from the repository root.
