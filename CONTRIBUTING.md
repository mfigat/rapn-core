# Contributing to RAPN

Thank you for your interest in RAPN. The project is research software, so changes
should preserve executable semantics, reproducibility, and small, reviewable
commits.

## Propose a use case or research collaboration

No RAPN or Petri-net experience is required to suggest an example, benchmark or
research question. Use the [community guide](docs/community.md) and its issue
forms. Issues will be public; share only non-confidential material that you have
the right to publish. Do not include personal contact details or proprietary data.
Requests are reviewed individually and do not guarantee implementation.

## License

Contributions to RAPN are accepted under the project's [MIT License](LICENSE).
Submit code and documentation that you have the right to contribute under these
terms, and retain any applicable third-party copyright and license notices.

## Development setup

```bash
bash scripts/setup/setup_dev.sh
source scripts/setup/activate_dev.sh
```

## Before opening a pull request

Run:

```bash
./scripts/validation/check_release.sh
```

At minimum, a change should:

1. include or update tests for modified behavior;
2. keep existing YAML examples working;
3. update documentation when CLI/model behavior changes;
4. avoid committing generated traces, Monte Carlo results, caches, or build artifacts;
5. keep long-run trace growth bounded unless full diagnostic tracing is explicitly requested.

## Tests

Fast tests:

```bash
./scripts/dev/test.sh -m "not slow"
```

All tests, including long-run scalability checks:

```bash
./scripts/dev/test.sh
```

## Style

RAPN uses Ruff for linting and formatting:

```bash
./scripts/dev/fix.sh
./scripts/dev/check.sh
```

## Optional animation checks

Replay tests run without Manim: `pytest tests/test_replay.py`.
Legacy integration tests in `tests/test_draw_video_isolation.py` require dot,
FFmpeg and ffprobe and skip when unavailable. The separate manually triggered
animation workflow renders both examples. Inspect frames locally; codec checks
are not visual-layout review. Ordinary CI does not install Manim.
