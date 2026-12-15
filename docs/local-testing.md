# Local setup and validation after a long break

This page is the recommended sequence when you return to the RAPN repository on
a workstation and want to verify that the code, examples, documentation, and
long-run trace behavior still work.

## 1. Enter the repository

```bash
cd ~/git/rapn
```

Check Git state before changing anything:

```bash
git status
git branch --show-current
git log -1 --oneline
```

## 2. Create a complete development environment

For all documented functionality (tests, plots, Pygame, and MkDocs):

```bash
./scripts/setup/setup_full.sh
source .venv/bin/activate
```

If `.venv` already exists but is old, it is often cleaner to recreate it:

```bash
rm -rf .venv
./scripts/setup/setup_full.sh
source .venv/bin/activate
```

Check installed CLI commands:

```bash
rapn --help
rapn-pygame --help
rapn-mc --help
rapn-campaign --help
rapn-init --help
rapn-draw --help
```

## 3. Fast confidence check

```bash
./scripts/validation/smoke.sh
```

This checks import/compilation, headless execution, Monte Carlo, campaign
expansion/execution, templates, docs links, and a compact trace-size regression.

## 4. Run unit/integration tests

Fast tests:

```bash
pytest -m "not slow"
```

All tests including slow scalability tests:

```bash
pytest
```

Code quality:

```bash
ruff check .
ruff format --check .
```

Or use:

```bash
./scripts/dev/check.sh
```

## 5. Exercise each user-facing mode

### Headless

```bash
./scripts/demo/run_headless_demo.sh
```

### Monte Carlo

```bash
./scripts/demo/run_monte_carlo_demo.sh
```

### Campaign

```bash
./scripts/demo/run_campaign_demo.sh
```

### Pygame

This requires a graphical session:

```bash
./scripts/demo/run_pygame_demo.sh
```

## 6. Check the advanced three-robot trace

```bash
./scripts/validation/check_trace_size.sh
```

This is the dedicated regression for the original large-trace problem.

## 7. Check all packaged templates

Fast parser/execution validation:

```bash
python scripts/validation/check_templates.py --steps 20
```

Generate and exercise template projects:

```bash
./scripts/models/test_all_examples.sh
```

The second command creates generated projects under the configured test root and
is broader/slower than the first.

## 8. Build and inspect documentation

```bash
mkdocs build --strict
mkdocs serve
```

Then open the local URL printed by MkDocs, normally `http://127.0.0.1:8000/`.

## 9. Full pre-release check

Before a public release tag:

```bash
./scripts/validation/check_release.sh
```

This combines tests, templates, docs, packaging, the long trace-size regression,
and a strict site build with rendered-link and image checks. The development and
documentation dependencies are required; missing tools are not silently skipped.

## 10. Suggested order

For a normal development session after a long break:

1. setup_full.sh
2. smoke.sh
3. run_headless_demo.sh
4. run_monte_carlo_demo.sh
5. run_campaign_demo.sh
6. manual Pygame demo
7. check_trace_size.sh
8. mkdocs serve

Only run the complete release check once the quick checks look healthy.
