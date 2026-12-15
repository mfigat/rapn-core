# RAPN tests

Install `.[dev,viz,pygame,docs]` and the Graphviz system binary for full validation.

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest
```

`bash scripts/validation/check_release.sh` also records line and branch coverage,
including Python subprocesses and multiprocessing workers. Open
`generated/coverage/html/index.html` to inspect missing paths.

The `slow` marker covers generated-template and trace-scalability tests. Use
`-m "not slow"` for a shorter loop; release validation always includes them.

## Example and tutorial coverage

- `test_examples.py` discovers every example YAML, executes every model, checks
  headless traces/HTML reports, exercises the full MC parameter grids with one
  repetition and a bounded horizon, and verifies the time-step example.
- `test_pygame_examples.py` executes and renders all 11 scenes using SDL's dummy
  driver, applies their controls, verifies reset, and exercises the keyboard loop.
- `test_tutorials.py` runs named complete Markdown snippets and the first-run
  commands, including output assertions. Explanatory fragments are not executed
  independently. The six tutorials are covered by these tests together with the
  Pygame and external-action example tests.
- `test_ros2_example.py` checks success, failure and timeout for the shipped
  external-action example without importing ROS, plus model/binding consistency.
- `test_analysis.py` checks imports for every shipped module, trace parsing and
  the legacy structural projection. Importability is distinct from behavior coverage.
- `mc/test_sampling.py` checks seeded random sampling, declared parameter domains,
  the legacy grid format and invalid sampling configurations.

Stable unit-test models live in `tests/data/`; all 26 packaged templates are also
covered by the template validation workflow. Companion repositories and live ROS
are tested separately. See [development](../docs/development.md) for boundaries
and clean-install checks, and [the manual checklist](../docs/release-checklist.md)
for real-browser and GUI acceptance.
