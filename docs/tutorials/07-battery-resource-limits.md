# T9. Resource limits and admission

**Explore (Intermediate)** | [All 15 tutorials and learning paths](00-roadmap.md)

## Before you start

Open a **terminal** (Bash on Linux/macOS, or WSL on Windows). Use Python 3.10+
and a source checkout of RAPN Core; a wheel alone does not include these repository
examples. Replace the first path if your checkout is elsewhere. Run this block
at the start of each new terminal session:

```bash
cd "$HOME/git/rapn-core"
export RAPN_ROOT="$PWD"
source "$RAPN_ROOT/.venv-review/bin/activate"
python -c "import rapn; print('RAPN environment: ready')"
```

??? info "First visit: create the environment before activating it"

    If `.venv-review/bin/activate` does not exist, run the following from the
    checkout, then repeat the activation block above. Installation needs internet
    access. Use `.venv-review` for execution; a docs-only environment is insufficient.

    ```bash
    python3 -m venv .venv-review
    source .venv-review/bin/activate
    python -m pip install -e '.[dev,viz,pygame]'
    python -m pip check
    ```

    Expected final line: `No broken requirements found.` Installation progress
    and versions vary. See [installation](../installation.md) for platform details.

The activation check prints `RAPN environment: ready`. Unless a step explicitly
changes directories, keep this terminal in **`$RAPN_ROOT`**. Code blocks labelled
YAML are file contents, not terminal commands. Run command blocks in order;
reusing a result directory may replace its files. Choose a new output directory
to preserve an earlier run.

The [battery cycle](07-battery-cycle.md) updates energy through an action. Its low-energy guard selects charging and its `min()` expression caps the next value. It assumes immediate access to the charger. It does not demonstrate automatic resource admission or the cost of reaching a station.

| Mechanism | What the model specifies |
| --- | --- |
| `action_updates` | An explicit state update during execution. |
| `resource_rates` | Energy change per unit of execution time. |
| `resource_limits` | Bounds used by resource admission and integration. |
| `guard` | A Boolean prerequisite evaluated before starting. |
| Reservation | Outstanding resource magnitude, not an immediate energy debit. |
| `min()` / `max()` | Explicit clipping in an expression; it can discard a proposed increment. |

Do not update the same energy twice through an action and a resource rate unless that combined effect is intentional. A threshold such as `battery <= 30` changes the control mode; it is not a hard guarantee that energy never drops below 30.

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

    Open `generated/charging-limits/charging-limits.png` and `summary.json`.
    The full-duration cases end at 99, 100 and 96 for initial energies 94, 95
    and 96. The last case is refused. The shortened cases end at 99, 100 and
    100. All six checks should agree with the table and explicit durations.
    A refusal is an expected admission outcome, not a failed installation.

![Engine traces for full and explicitly shortened charging](../assets/battery/charging-limits.png)

The refused full-duration run stops after its first admission check; the green line
is not extended as if charging continued.

## Partial charging is a modeling decision

For one isolated charging activity with a constant positive rate, choose duration `min(1, (100 - energy) / 5)` before admission. At energy 96, duration 0.8 produces exactly 4. The example changes that candidate's duration explicitly. This calculation assumes no competing activity changes the resource while charging; it is not a general concurrent controller.

An action such as `min(100, energy + 5 * dt)` instead clips each increment. It permits a full nominal duration while discarding energy above capacity. These are different models and may have different timing and accounting consequences.

For consumption, use a negative rate. A duration-2 activity at −2 requires 4 energy above its effective lower limit. Energy 4 reaches zero exactly; energy 3 refuses the full activity. With concurrent activities, Core uses outstanding reservation magnitudes and directional effective limits. Concurrent production does not offset a new consumption reservation. Do not infer safety from the final net balance alone: an intermediate bound can be crossed when activities finish at different times.

**Try it:** change the initial energy to 96. Predict Ready, Done, energy, and duration for full reservation, shortened charging, and a clipped action before running each model.

Continue with [variable rates](07-battery-variable-rates.md), [modules](07-battery-modules.md), or [campaigns](05-campaigns.md).

---

[All tutorials](00-roadmap.md) | [Previous: T8. Variable energy rates](07-battery-variable-rates.md) | [Next: T10. Monte Carlo experiments](04-monte-carlo.md)
