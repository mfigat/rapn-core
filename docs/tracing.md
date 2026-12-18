# Trace design and scalability

Execution traces are valuable for explainability and debugging, but naive trace
collection can dominate storage in long, multi-robot simulations. RAPN therefore
separates **event logging** from **sampled state logging**.

## Compact trace preset

The default headless preset uses:

```text
step_log_interval              = 10
record_execution_markings      = false
record_blocked_transitions     = false
record_failed_transitions      = true
save_trace_json                = false
```

This preserves:

- sampled marking evolution across the entire run;
- exact transition start/completion events;
- probabilistic failures;
- the final state, including runs stopped by a configured step limit;

while avoiding repeated copies of large markings and repeated blocked-transition
records.

## Why `trace.json` is opt-in

`trace.json` serializes the same four logical logs that are already saved as
CSV. For long runs this duplicates a large amount of data. It is therefore not
created by `save_trace_data()` unless explicitly requested.

```bash
rapn net.yaml --save-trace-json
```

## Long-run regression test

The automated slow test executes the built-in three-robot charging model for
10,000 steps and asserts that compact CSV trace artifacts remain below 3 MiB.
It also checks that:

- `trace.json` is absent by default;
- blocked-transition logging is empty in compact mode;
- transition execution markings are omitted;
- the step log contains roughly one state per 10 steps.

Run it directly:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest \
  tests/test_trace_scalability.py::test_long_multi_robot_trace_stays_bounded -v
```

Or use the standalone benchmark:

```bash
./scripts/validation/check_trace_size.sh
```

Example custom threshold:

```bash
./scripts/validation/check_trace_size.sh --steps 20000 --max-mib 6
```

The threshold is a regression guard, not a formal upper bound for every RAPN
model. Event-log size still depends on how often transitions start and complete.

## Paper-scale manual stress check

The automated regression uses 10,000 steps so it remains practical in routine
development. For a heavier local check, use the same three-robot model at 100,000
steps:

```bash
./scripts/validation/check_trace_size.sh --steps 100000 --max-mib 20
```

This is a diagnostic threshold for the bundled stress model, not a universal RAPN
size guarantee. Transition-event volume remains model dependent. Monte Carlo runs
disable trace recording by default, so large statistical campaigns do not normally
accumulate these per-run files.

## Admission diagnostics: coverage limit

A resource-only refusal can be detected by the candidate prefilter before an entry
is added to `blocked_transitions_log.csv`. An empty blocked log therefore does not
establish that every activity had enough resources. For example, the limited
sample-return model stops at time 5 with Collected=1 and energy=2; Return requires
6. The charging-boundary model at energy=96 refuses a planned increment of 5
under an upper bound of 100. In both cases, use the final marking together with
the model's rate, duration, and bounds to explain the refusal. That numerical
diagnosis is an analysis of the model and state, not a reason recorded by the log.
