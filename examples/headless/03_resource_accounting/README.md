# Check a mission energy budget

This example checks local resource admission against an independent mission
budget. It uses the installed RAPN package and its standard dependencies.
From the repository root, after installation, run:

```bash
python examples/headless/03_resource_accounting/check_budget.py
```

Expected summary: **117 cases, 117 matches, zero resource errors**.
The output directory `generated/resource-accounting/` contains the observations
in `energy-boundary.csv` and the checked grid in `summary.json`.
For another run, choose a new directory with `--output-dir PATH`.
An existing directory is rejected to preserve earlier results.

The model executes Drive, Collect and Return in sequence. Drive takes three time
units at an energy consumption rate of two. Collect takes two time units at a
rate of one. Return consumes two units per time unit. Initial energy ranges from
6 to 18 in unit increments. Return duration ranges from 1 to 5 in increments of
0.5. The simulation step is 0.5. All outcomes are deterministic.

The independently specified delivery condition is `E0 >= 8 + 2 * return_duration`.
For completed missions, the checker also verifies final energy and completion
time `5 + return_duration`. All runs must retain a zero resource-error flag.
A blocked mission is a valid outcome: local admission does not reserve the
energy of future activities. Values are illustrative model units.

These checks cover this finite grid with sequential, constant-rate actions.
They do not establish correctness for nonlinear rates, concurrent activities or
durations that are not aligned with the simulation step. A mismatch raises an
exception and produces a nonzero exit status, including with Python optimization
enabled.

See [replay a recorded mission](../../../docs/tutorials/06-trace-animation.md) for an optional MP4 generated from the exact full JSON trace.
