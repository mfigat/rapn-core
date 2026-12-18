# RAPN project reference

This project was generated with `rapn-init`.

## Headless execution

```bash
rapn --config run.yaml
```

`run.yaml` supports grouped settings:

```yaml
model: net.yaml
simulation:
  steps: 100
trace:
  trace_detail: compact
  save_trace_json: false
output:
  trace_mode: latest
  save_trace: true
  output_dir: generated
analysis:
  save_html_analysis: true
html:
  mode: cdn
```

### Trace settings

- `trace_detail: compact` - recommended for long runs; samples step state,
  omits transition execution markings, and disables blocked-transition logs.
- `trace_detail: full` - records every step, execution markings, and blocked
  transitions; useful for short debugging runs.
- `step_log_interval` - optional explicit state-sampling interval.
- `record_execution_markings` - include initial/final markings with transition events.
- `record_blocked_transitions` - collect detailed blocked-transition diagnostics.
- `record_failed_transitions` - collect probabilistic failure diagnostics.
- `save_trace_json` - duplicate the CSV trace in a single JSON file; off by default.

## RAPN model structure

Common top-level fields in `net.yaml`:

| Field | Meaning |
|---|---|
| `metadata` | optional descriptive metadata |
| `delta_t` | simulation time step |
| `selection_policy` | `priority`, `random`, or `priority_prob` |
| `rng_seed` | stochastic execution seed |
| `allow_multiple_instances_of_same_transition` | global concurrent-instance option |
| `resource_places` | resource place names |
| `marking` | initial marking/state |
| `transitions` | transition definitions |
| `includes` | optional subnetwork YAML files |

Typical transition fields:

```yaml
- name: drive
  duration: 2.0
  priority: 2
  fire_probability: 1.0
  completion_probability: 1.0
  input_arcs:
    idle: 1
  output_arcs:
    idle: 1
  inhibitor_arcs:
    failed: 1
  resource_rates:
    energy: -2.0
  resource_limits:
    energy: [0.0, 100.0]
  guard: "energy > 20"
  action_ctx:
    max_speed: 2.0
  action_updates:
    distance: "distance + max_speed * dt"
```

Failure outputs can be declared with `fire_failure_output_arcs` and
`completion_failure_output_arcs`.

## Drawing

```bash
rapn-draw net.yaml
rapn-draw net.yaml --detail-level full
rapn-draw net.yaml --snapshot final --steps 50
```

Video generation requires `ffmpeg`:

```bash
rapn-draw net.yaml --video --steps 100 --video-step 5
```

## Monte Carlo

`mc.yaml` is a runnable starting point. Typical parameter injection:

```yaml
parameters:
  - name: drive_duration
    target: transitions.drive.duration
    values: [1.0, 2.0, 3.0]
  - name: battery_capacity
    target: marking.energy_max
    values: [100, 200, 300]
```

Success/failure criteria:

```yaml
success:
  places:
    mission_success:
      eq: 1
failure:
  places:
    mission_failure:
      eq: 1
```

Run:

```bash
rapn-mc --config mc.yaml
```

## Model-specific documentation

`MODEL.md` is generated from `net.yaml` and summarizes the selected template.

## Optional trace animation

With the optional Manim dependencies installed, record a short full JSON trace
using `--trace-detail full --step-log-interval 1 --save-trace-json --save-trace`.
For `net.yaml` and output directory `generated/replay`, replay it with
`rapn-animate net.yaml --trace generated/replay/trace_net/trace.json --output generated/replay/net.mp4`.
The renderer does not simulate again. `rapn-animate --help` works without Manim.
