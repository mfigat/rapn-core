# Built-in templates

RAPN ships with five template families under `src/rapn/templates`. They form a
progressive tutorial from isolated semantics to larger robotic examples.

For a worked comparison of the resource templates with continuous and hybrid
PN, plus PRISM/UPPAAL architectural questions, see
[Formalism comparison](formalism-comparison.md).
For a deterministic comparison of unsuccessful execution paths and their
outputs, see [Transition outcomes](transition-outcomes.md).

List available templates with:

```bash
rapn-init --help
```

Create any template with:

```bash
rapn-init --template TEMPLATE_NAME TARGET_DIRECTORY
```


## Run templates directly from a source checkout

You do not have to generate a project first. From the repository root, one
representative model from each of the five families can be executed directly:

```bash
# 1. Core semantics
rapn src/rapn/templates/01_basics/01_minimal.yaml --steps 20 --no-save-trace

# 2. Executable features
rapn src/rapn/templates/02_features/04_driving_battery.yaml --steps 100 --no-save-trace

# 3. Hybrid dynamics
rapn src/rapn/templates/03_hybrid_dynamics/01_mass_spring_damper.yaml --steps 100 --no-save-trace

# 4. Robotic-system examples
rapn src/rapn/templates/04_system_examples/02_rover_battery_navigation.yaml --steps 200 --no-save-trace

# 5. Advanced/multi-robot models
rapn src/rapn/templates/05_advanced/03_multi_robot_charging_two_A_one_B/main.yaml \
  --steps 1000 --trace-detail compact
```

For reusable work, prefer `rapn-init`: it copies the model and any required
subnetworks into a standalone project together with `run.yaml`, `mc.yaml`, and
documentation files.

## 1. `01_basics` - core RAPN semantics

| Template | Focus |
|---|---|
| `01_basics/01_minimal` | minimal transition firing |
| `01_basics/02_priority` | conflict resolution using priority |
| `01_basics/03_inhibitor` | inhibitor thresholds |
| `01_basics/04_resources` | resource rates and limits |
| `01_basics/05_transition_failure` | probabilistic failure outputs |

Example:

```bash
rapn-init --template 01_basics/04_resources ~/rapn_test/resources
cd ~/rapn_test/resources
rapn --config run.yaml
```

## 2. `02_features` - executable features

| Template | Focus |
|---|---|
| `02_features/01_actions_basic_dynamics` | action updates |
| `02_features/02_action_inhibited` | actions combined with inhibition |
| `02_features/03_transition_instances` | repeated transition instances |
| `02_features/04_driving_battery` | battery dynamics |
| `02_features/05_actions_math_functions` | mathematical expressions |
| `02_features/06_outcome_paths` | activation failure, completion failure, inhibition, and successful completion |
| `02_features/multi_instance/main` | multi-file model and subnetworks |

## 3. `03_hybrid_dynamics` - discrete/continuous examples

| Template | Focus |
|---|---|
| `03_hybrid_dynamics/01_mass_spring_damper` | continuous state evolution |
| `03_hybrid_dynamics/03_obstacle_avoidance_bug` | debugging a hybrid behavior |
| `03_hybrid_dynamics/soft_gripper/01_simple` | simple soft-gripper dynamics |
| `03_hybrid_dynamics/soft_gripper/02_normal` | richer soft-gripper model |
| `03_hybrid_dynamics/soft_gripper/03_complex` | complex soft-gripper behavior |

## 4. `04_system_examples` - compact robotic systems

| Template | Focus |
|---|---|
| `04_system_examples/01_pick_and_place_simple` | manipulation task |
| `04_system_examples/02_rover_battery_navigation` | rover navigation with energy |
| `04_system_examples/03_inverted_double_pendulum_supervisor` | supervisory hybrid control |

## 5. `05_advanced` - stress tests and multi-robot examples

| Template | Focus |
|---|---|
| `05_advanced/01_complex_resource_mission` | larger resource-aware mission |
| `05_advanced/02_multi_robot_resource_sharing` | shared resources |
| `05_advanced/03_multi_robot_charging/03_multi_robot_charging` | multi-robot charging |
| `05_advanced/03_multi_robot_charging_two_A_one_B/main` | three robots with multi-file subnets |
| `05_advanced/04_soft_chain_robot_target_seeking` | target seeking with hybrid dynamics |

The three-robot charging model is intentionally used by the trace-scalability
regression test because it generates a much richer event stream than the basic
examples.

## Batch-check all templates

```bash
./scripts/models/test_all_examples.sh
```

For a fast execution check that loads and runs every packaged template without
Graphviz rendering:

```bash
python scripts/validation/check_templates.py --steps 20
```

For the broader release-oriented checks:

```bash
./scripts/validation/check_release.sh
```
