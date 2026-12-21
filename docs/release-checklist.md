# Manual release checklist

Use this checklist from a fresh checkout with no previous RAPN environment.
Record the operating system, Python version, source revision and each outcome.
An automated check is evidence for its stated scope; complete the interactive
checks separately.

## First-time user

- [ ] Follow [installation](installation.md) in a new virtual environment.
      Run `python -m pip check` and confirm where `rapn` is imported from.
- [ ] Follow every command in [first execution](getting-started.md), in order.
      Verify `Ready=0`, `Done=1`, the generated project and the six-run MC summary.
- [ ] Complete [model definition](tutorials/01-model-definition.md). Create the
      minimal and compact rover models; verify token flow and resource changes.
- [ ] Complete [headless configuration](tutorials/02-headless-config.md). Inspect
      CSV traces and open timeline, marking and combined HTML reports.
- [ ] Complete [Pygame](tutorials/03-pygame-scene.md) on a real display. Check
      pause, single step, reset, panels, speed, parameter controls and exit.
- [ ] Complete [Monte Carlo](tutorials/04-monte-carlo.md) and
      [campaigns](tutorials/05-campaigns.md). Check counts, parameter columns,
      outcomes and aggregate summaries.
- [ ] Run all three offline outcomes in [external actions](external-actions.md).
- [ ] On a machine with Docker access, complete the [container examples](containers.md)
      and `bash scripts/validation/check_container.sh`.

## Owner acceptance record

Use the linked tutorials for file contents and prerequisites. Run commands from
an activated checkout unless the tutorial says otherwise. Record PASS/FAIL and
any observed problem; these boxes are not filled by automated tests.

| Check | Command or interaction | Expected result |
| --- | --- | --- |
| Installation | `python -m pip check`; `python -c "import rapn; print(rapn.__file__)"` | No broken requirements; selected environment/checkout |
| First execution | Follow the four command blocks in [first execution](getting-started.md) | `Ready=0`, `Done=1`; six MC runs, four completed and two timeouts |
| T4 | Create both [models](tutorials/01-model-definition.md), then run the documented `rapn` commands | Minimal token reaches Done; rover resource values match the page |
| T5 | `rapn --config generated/tutorial-t5/run.yaml` | Files in `generated/tutorial-t5/results/trace_net/`; open HTML after enabling analysis |
| T10 | `rapn-mc --config generated/tutorial-t10/mc.yaml` | 120 rows for the complete grid; inspect summary and graphical-report variant |
| T11 | Follow [campaign commands](tutorials/05-campaigns.md) | Two architectures; graphical variant has 80 runs each and a comparison report |
| T2/T3 | Open both [browser labs](tutorials/09-interactive-mission.md); step/play/reset, change scenarios, download inputs | Recorded values change; controls, plots and downloads work on desktop and a narrow screen |
| T6 | Run the [Pygame scene](tutorials/03-pygame-scene.md) on a real display | Pause, step, reset, panels, controls and exit work |
| T13 | `python examples/sample_return/validate_example.py --output generated/sample-return` | Nominal: Delivered=1, energy=4; limited: Delivered=0, energy=2; inspect both scenes using [T13](tutorials/11-shared-model.md) |

For feedback, record the tutorial, command/action, expected and actual output,
source revision and relevant log. Recheck the affected path after a correction.

## Website and presentation

- [ ] Build and serve the site; visit every top-level section and all tutorials listed in the roadmap.
- [ ] Open the [mission](tutorials/09-interactive-mission.md) and
      [architecture](tutorials/10-interactive-architectures.md) labs. Check stepping,
      playback, reset, scenario selection, plots and YAML downloads. Confirm that
      recorded data load on a narrow screen and under the `/rapn-core/` site prefix.
      See [local preview URLs](pages.md).
- [ ] Test search, code-copy buttons, light/dark mode and a narrow browser window.
- [ ] Open diagrams and generated reports. Check clipping, legibility and captions.
- [ ] Open the IEEE article and DOI links; download BibTeX and verify the citation.
- [ ] Confirm the public repository and Pages URLs are correct, and unavailable companions are identified.

## Scope of this release

- [ ] Review the [resource-admission differences](concepts.md#resource-admission-in-this-implementation)
      and three strict expected failures. Describe this release by its tested
      Core contract; do not claim general equivalence with the article.

- [ ] Verify that all core tutorial commands work without private repositories.
- [ ] Confirm that the experiment archive and live ROS 2/Gazebo bridge are marked
      as outside this release; do not claim complete paper reproduction.
- [ ] Review the [case study](article-case-study.md) as a description of the article,
      separate from the software checks completed for this release.

Full experiment runs, figure regeneration and live ROS validation belong to the
later companion releases and do not block release of the core library.

## Release contents and metadata

- [ ] Run the complete [validation workflow](development.md), including clean
      wheel and source-archive installations. Review remaining coverage gaps.
- [ ] Confirm the MIT License is included in source and wheel archives and is
      identified consistently in package and citation metadata. Retain applicable
      third-party notices. The article has its own publication terms.
- [ ] Inspect the intended Git tree and built archives for private material,
      credentials, absolute local paths, generated results and unintended large files.
- [ ] Verify `CITATION.cff`, `CITATION.bib`, `.zenodo.json`, version, changelog and authors.
- [ ] After hosting becomes authorized, require a successful CI run for the release
      revision before tagging or enabling Zenodo archiving.

Keep publication as a separate final action. See [release and archiving](release.md).
