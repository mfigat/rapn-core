# T9. Resource limits and admission

**Explore (Intermediate)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Explain why charging may be refused and distinguish a policy threshold from a resource bound. Apply this distinction when interpreting the sample-return charger campaign.

## Before you start

Open a **terminal** (Bash on Linux/macOS, or WSL on Windows) in your RAPN Core
checkout, next to `pyproject.toml`. Complete [installation](../installation.md)
once, then reuse its `.venv` for this tutorial. A wheel installation alone does
not include these repository examples.

```bash
export RAPN_ROOT="$PWD"
source "$RAPN_ROOT/.venv/bin/activate"
python -c "import rapn; print('RAPN environment: ready')"
```

This lesson creates graphical reports. Install the optional dependencies once
in that environment:

```bash
python -m pip install -e '.[viz]'
```

The activation check prints `RAPN environment: ready`. Unless a step explicitly
changes directories, keep this terminal in **`$RAPN_ROOT`**. Code blocks labelled
YAML are file contents, not terminal commands. Run command blocks in order.
Reusing a result directory may replace its files. Choose a new output directory
to preserve an earlier run.

The [battery cycle](07-battery-cycle.md) updates energy through an action. Its low-energy guard selects charging and its `min()` expression caps the next value. It assumes immediate access to the charger. It does not demonstrate automatic resource admission or the cost of reaching a station.

| Mechanism | What the model specifies |
| --- | --- |
| `action_updates` | An explicit state update during execution. |
| `resource_rates` | Energy change per unit of execution time. |
| `resource_limits` | Bounds used by resource admission and integration. |
| `guard` | A Boolean prerequisite evaluated before starting. |
| Reservation | Outstanding resource magnitude, not an immediate energy debit. |
| `min()` / `max()` | Explicit clipping in an expression. It can discard a proposed increment. |

Do not update the same energy twice through an action and a resource rate unless that combined effect is intentional. A threshold such as `battery <= 30` changes the control mode. It is not a hard guarantee that energy never drops below 30.

## Full charging activity

The executable model is `examples/monte_carlo/03_battery_charging/resource_limits.yaml`. A one-unit activity produces energy at +5 with bounds [0,100]. Before it starts, the engine checks room for the full planned production:

| Initial energy | Planned increment | Admission | Final energy |
| ---: | ---: | --- | ---: |
| 94 | 5 | admitted | 99 |
| 95 | 5 | admitted at the boundary | 100 |
| 96 | 5 | refused | 96 |

Refusal keeps the Ready token, produces no Done token, and does not set `_resource_error`. Actual energy changes during execution. Reservation does not instantly change 95 to 100.

Run in the activated terminal from the checkout root. Choose a new output directory:

```bash
python examples/monte_carlo/03_battery_charging/check_limits.py --output generated/charging-limits
```

The command checks all three boundaries and their explicitly shortened counterparts, then saves CSV traces, `summary.json`, and `charging-limits.png`. It refuses an existing output directory.

??? example "See the result"

    Captured result:

    ```text
    [
      {
        "initial": 94,
        "partial": false,
        "accepted": true,
        "final": 99.0
      },
      {
        "initial": 94,
        "partial": true,
        "accepted": true,
        "final": 99.0
      },
      {
        "initial": 95,
        "partial": false,
        "accepted": true,
        "final": 100.0
      },
      {
        "initial": 95,
        "partial": true,
        "accepted": true,
        "final": 100.0
      },
      {
        "initial": 96,
        "partial": false,
        "accepted": false,
        "final": 96
      },
      {
        "initial": 96,
        "partial": true,
        "accepted": true,
        "final": 100.0
      }
    ]
    ```

    Open `generated/charging-limits/charging-limits.png` and `summary.json`.
    The full-duration cases end at 99, 100 and 96 for initial energies 94, 95
    and 96. The last case is refused. The shortened cases end at 99, 100 and
    100. All six checks should agree with the table and explicit durations.
    A refusal is an expected admission outcome, not a failed installation.

![Engine traces for full and explicitly shortened charging](../assets/battery/charging-limits.png)

The refused full-duration run stops after its first admission check. The green line
is not extended as if charging continued.

## Partial charging is a modeling decision

For one isolated charging activity with a constant positive rate, choose duration `min(1, (100 - energy) / 5)` before admission. At energy 96, duration 0.8 produces exactly 4. The example changes that candidate's duration explicitly. This calculation assumes no competing activity changes the resource while charging. It is not a general concurrent controller.

An action such as `min(100, energy + 5 * dt)` instead clips each increment. It permits a full nominal duration while discarding energy above capacity. These are different models and may have different timing and accounting consequences.

For consumption, use a negative rate. A duration-2 activity at −2 requires 4 energy above its effective lower limit. Energy 4 reaches zero exactly. Energy 3 refuses the full activity. With concurrent activities, Core uses outstanding reservation magnitudes and directional effective limits. Concurrent production does not offset a new consumption reservation. Do not infer safety from the final net balance alone: an intermediate bound can be crossed when activities finish at different times.

**Try it:** change the initial energy to 96. Predict Ready, Done, energy, and duration for full reservation, shortened charging, and a clipped action before running each model.

Continue with [variable rates](07-battery-variable-rates.md), [modules](07-battery-modules.md), or [campaigns](05-campaigns.md).

---

[All tutorials](00-roadmap.md) - [Previous: T8. Variable energy rates](07-battery-variable-rates.md) - [Next: T10. Monte Carlo experiments](04-monte-carlo.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
