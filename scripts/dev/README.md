# Development scripts

Run from the repository root after `scripts/setup/setup_dev.sh`.

```bash
./scripts/dev/test.sh                 # all tests
./scripts/dev/test.sh -m "not slow" # fast tests
./scripts/dev/lint.sh                 # Ruff lint
./scripts/dev/format.sh               # Ruff format
./scripts/dev/fix.sh                  # Ruff auto-fix + format
./scripts/dev/check.sh                # lint + fast tests
```

For release-oriented validation including the long-run trace-size check and an
optional strict documentation build, use:

```bash
./scripts/validation/check_release.sh
```
