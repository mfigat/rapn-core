# Examples

The `examples/` directory contains small runnable examples organized by mode.
Built-in templates remain the broader tutorial library.

## Illustrated battery example

Start with [driving and charging](tutorials/07-battery-cycle.md) for a complete
tutorial with a phase diagram, simulation traces and a comparison of two
charging rates. Regenerate its figures with:

```bash
python examples/monte_carlo/03_battery_charging/illustrate.py
```

Install the `viz` extra first. Outputs go to `generated/battery-tutorial/`.

## Headless

### Minimal execution

```bash
rapn --config examples/headless/01_minimal/run.yaml
```

### Resource-aware execution with HTML analysis

```bash
rapn --config examples/headless/02_resources/run.yaml
```

One-command demo:

```bash
./scripts/demo/run_headless_demo.sh
```

### Independent mission-budget check

```bash
python examples/headless/03_resource_accounting/check_budget.py
```

The checker compares 117 deterministic executions with `E0 >= 8 + 2 * return_duration`.
Expected: 117 matches and zero resource errors. It also checks final energy and
completion time for successful runs. Outputs are saved in a new
`generated/resource-accounting/` directory. Use `--output-dir PATH` for another run.
The scope is a finite grid of sequential, constant-rate, step-aligned actions.

## Pygame

Available scene examples include:

```text
examples/pygame/01_robot_scene/
examples/pygame/02_mass_spring_damper/
examples/pygame/03_inverted_single_pendulum_supervisor/
examples/pygame/04_inverted_double_pendulum_supervisor/
```

Start with:

```bash
rapn-pygame examples/pygame/01_robot_scene/scene.yaml
```

Paper-specific rover missions and larger research scenes belong in separate
research repositories; they are not required for these Pygame examples.

## Monte Carlo

Three compact experiments are included:

### Transition duration sweep

```bash
rapn-mc --config examples/monte_carlo/01_transition_duration/mc.yaml
```

### Navigation under transition uncertainty

```bash
rapn-mc --config examples/monte_carlo/02_navigation_uncertainty/mc.yaml
```

### Battery consumption versus charging rate

```bash
rapn-mc --config examples/monte_carlo/03_battery_charging/mc.yaml
```

These examples are deliberately small. The full Mars Sample Return-inspired
experiment campaign is prepared in a separate companion candidate, not included here;
see [availability of paper materials](reproducibility.md).


## Campaigns

A small two-architecture campaign is included at:

```text
examples/campaign/01_architecture_comparison/
```

Validate it first:

```bash
rapn-campaign --config examples/campaign/01_architecture_comparison/campaign.yaml --dry-run
```

Then execute a small comparison:

```bash
./scripts/demo/run_campaign_demo.sh
```

Campaigns are the generic software mechanism for comparing multiple scenarios.
This existing example now includes `run.yaml` and `mc.yaml` for the preceding
single-run and Monte Carlo stages. Follow the [complete external-project walkthrough](tutorials/08-external-projects.md)
to generate a working copy and interpret its results.
The larger S1-S15 study is outside this release; see [availability of paper materials](reproducibility.md).

## Executor step and numerical sensitivity

See [Choosing the simulation step](time-step-sensitivity.md) for a runnable
two-action example, activation and observation timing, offline/online tradeoffs,
and the scope of the separate sensitivity studies.

## Offline external actions

`examples/ros2/` provides a complete external-action model, a matching bridge
binding and an offline driver:

```bash
python examples/ros2/offline.py
```

See [External actions](external-actions.md) for all offline outcomes, and [ROS 2 Integration](integrations/ros2.md) for the separate package status.
