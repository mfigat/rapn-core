# Release scope and paper reproducibility

This release provides the RAPN Core engine, command-line tools, reusable templates,
small examples and documentation. These workflows run without private repositories.
The [RA-L article](https://doi.org/10.1109/LRA.2026.3754631) also reports experiments
whose complete reproduction materials are not included in this release.

## Available in this repository

| Workflow | Start here |
| --- | --- |
| Install and execute a minimal model | [First execution](getting-started.md) |
| Define tasks, resources and outcomes | [Model tutorial](tutorials/01-model-definition.md) |
| Inspect traces and interactive scenes | [Headless runs](tutorials/02-headless-config.md) and [Pygame](tutorials/03-pygame-scene.md) |
| Run Monte Carlo and compare small architectures | [Monte Carlo](tutorials/04-monte-carlo.md) and [campaigns](tutorials/05-campaigns.md) |
| Work outside the core checkout | [External models and campaigns](tutorials/08-external-projects.md) |
| Examine execution-step effects | [Simulation step](time-step-sensitivity.md) |
| Exercise externally completed actions without ROS | [External actions](external-actions.md) |

These examples demonstrate the software. They do not reproduce the article's
full numerical results. Automated checks and their scope are described in
[development](development.md); interactive checks are listed in the
[manual checklist](release-checklist.md).

## Implementation limits

Core is not established as a generally equivalent implementation of every
resource rule in the article. Its reservations use magnitudes, and timed
admission checks the bound in the direction of the resource rate. See the
[precise contract and examples](concepts.md#resource-admission-in-this-implementation).
Three strict expected failures in `tests/test_resource_semantics_review.py`
keep the signed-reservation and two-sided-admission differences visible.
They are known limitations, not passing scientific-equivalence checks.
Do not change these rules merely to make the suite green: that requires a
separate scientific decision and a comparison of affected experiment results.

## Representative historical replay

This is the public summary of the validation report **Final representative
historical reproduction — 2026-12-21**. The full report and execution evidence are
retained locally at `release/local/historical-reproduction-2026-12-21/REPORT.md`
and its adjacent `evidence/` directory; they are not bundled with this website.

On 2026-12-21, five complete individual executions from the archived E1–E5
campaign were replayed with the historical engine
`cb72be01df1d3ed1be0496185b4e8b28f7207e77` and the current 0.2.0 candidate.
S2/S3/S4 used historical run 650 (seed 220661337), S8 used run 300
(seed 323169889), and S15 used the native E5 seed 42. Frozen model inputs,
parameters, both RNG initializations, the 0.1 s step and stopping rules were
preserved. E5 did not use Core's adapted campaign seed generator.

All saved scientific fields, including final markings, agreed exactly with the
archived records on both engines. Wall-clock time was excluded. The selected
S4 mission failed as it did historically; the other four completed. Every run
had zero recorded resource errors. This is representative historical
compatibility, not reproduction of campaign statistics or formal equivalence.

The companion's S4 model has a later charging-phase assignment change. Running
that existing variant on both engines also matched the selected historical
result exactly; this single case does not establish equivalence for all seeds
or time steps. The original model and archived results were not changed.

## Separate research materials

A separate **rapn-ral-2026** repository is prepared locally for the paper's models,
parameter grids, documented seed protocols, newly executed tutorial reports and
paper-style analysis scripts. Historical raw campaign archives are not bundled.
It is maintained in its [own source repository](https://github.com/mfigat/rapn-ral-2026)
for checkout testing; tagged archival releases remain pending.
The demonstrated ROS 2/Nav2/Gazebo integration is intended for a separate
`rapn-ros2` package, which is not yet publicly available. See
[ROS 2 Integration](integrations/ros2.md). Core does not require those components.

The [case study](article-case-study.md) describes the reported experiments,
including E1-E5 and the complementary ROS 2/Gazebo checks. Availability of the
engine alone should not be interpreted as availability of every research artifact.

## Requirements for a future reproduction archive

The experiment archive should identify a tested RAPN release and its exact
version DOI or commit. For each paper table or figure it should preserve:

- model inputs, parameter grids, seeds and stopping rules;
- definitions of success, failure and reported metrics;
- raw results, checksums and scripts generating the published outputs;
- dependency versions and the execution environment;
- commands for a small execution check and for the complete experiment;
- comparison criteria and any known numerical differences.

Archive the software and experiment materials as separately versioned records.
The experiment record should point to the exact RAPN version it uses; the article
DOI identifies the scientific method, not the software or dataset version.
See [citation](citation.md) and [release guidance](release.md).
