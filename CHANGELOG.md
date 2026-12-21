# Changelog

## Unreleased

- Reject empty Monte Carlo target components; document the public Python API and portable tutorial setup.
- Run existing interactive-controller tests in documentation CI and verify the optional timed tutorial command.

- Preserve the final sampled trace state through the public `run_simulation(..., max_steps=...)` API while keeping its return value and signature.
- Reject nonfinite or invalid simulation steps, durations and timing variation before execution; valid model dynamics and resource-admission rules are unchanged.
- Reuse the installation environment in tutorials, identify a short starting path and document the public Python API and random-seed boundaries.

- Report terminated outcomes explicitly in Monte Carlo and campaign statistics, exports, and HTML; retain existing outcome classification. Regenerate reports to obtain the new fields.
- Add a campaign HTML index linking scenario-level aggregates and detailed reports.
- Add a shared sample-return model, deterministic adapter comparison, fixed-distance speed exercise, and charging admission tutorial.
- Document resource-semantics discrepancies with strict expected-failure tests; do not change the execution engine.
- Add educational Manim sources and engine-generated trace provenance with separate optional dependencies.

### Earlier unreleased work already present at 9e722fb

- Include interactive tutorial assets and downloadable inputs in source archives.
- Keep the tutorial input ZIP eligible for Git tracking.
- Check tutorial and example contents when validating source distributions.
- Add an independent 117-case mission resource-budget example.

- Add two static interactive tutorials with engine-generated mission traces, 300 seeded teaching trials, downloadable inputs and provenance checks.

- Reject resource integration errors in Monte Carlo before reporting; enforce failure precedence and reject malformed stop predicates.

## 0.2.0 - first public release candidate

- Added public example/benchmark, feature/feedback and research-collaboration forms with a community review guide and label setup.

- Added verified creator ORCID/affiliation, software citation templates and metadata validation.
- Added related RAPN/RSTM2 context, an accessible SVG and concise README navigation.

- Fixed figure captions and tutorial navigation rendered as source text; added rendered-HTML regression checks.
- Moved ROS 2 availability to Integrations and retained middleware-independent external actions in the user guide.
- Prepared gated automatic documentation deployment, disabled until owner enablement.

- Added `rapn-mc --workers` to override YAML with a positive count, `auto`, or `auto-N`; container validation now checks execution on two workers.

- Prepared independent Zenodo metadata and coordinated companion-release instructions.

- Named the public framework `rapn-core`, preserving the `rapn` import namespace and CLI.
- Separated private development and planned `rapn-ral-2026` research materials from the core.
- Completed the existing architecture example with a project generator and an external-workflow tutorial.
- Protected headless demo output from accidental deletion or overwrite.
- Adopted the MIT License for RAPN and synchronized package, citation and website metadata.
- Prepared a clean public-release candidate without the private Git history or generated archives.
- Added a MkDocs Material website, tutorials and a self-contained offline external-action example.
- Defined the core-only release scope; full paper experiments and live ROS integration remain separate.
- Added GitHub Pages publication and Zenodo release guidance using CITATION.cff.
- Added rendered-site link/asset validation; private provenance and companion checks remain local.
- Included documentation, examples and validation tools in source distributions.
- Kept execution algorithms unchanged; normalized formatting and import ordering to pass Ruff.

## Inherited development history

- Added compact/full trace presets for headless execution.
- Added step-log down-sampling and optional transition execution markings.
- Made `trace.json` opt-in to avoid duplicating large CSV traces.
- Disabled blocked-transition logging by default.
- Preserved the final terminated state even when step-log sampling is enabled.
- Improved Pygame log trimming so active transition records are not discarded.
- Added long-run multi-robot trace-size regression tests.
- Added validation/demo scripts, MkDocs documentation, polished examples, and release checks.
- Added documentation connecting the software modes to the RAPN architecture-evaluation manuscript and companion experiment repository.
- Added `rapn-campaign` for generic multi-scenario Monte Carlo campaigns with aggregate summaries.
- Added a runnable campaign example and campaign regression tests.
- Added five end-to-end tutorials covering model YAML, headless config, Pygame scenes, Monte Carlo configs, and campaigns.
- Added a full local setup script and a returning-developer validation guide.
- Added min/max clamping for interactive Pygame parameter controls.
