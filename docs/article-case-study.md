# Mars Sample Return-inspired case study

The [RA-L article](https://doi.org/10.1109/LRA.2026.3754631), Sections IV-V,
uses a sample-return mission to study how architectural choices affect mission
outcomes. The objective is to deliver ten samples before 10,000 simulated seconds
in a 1000 m by 1000 m environment. Mission, environment and rover submodels share
one executable representation. Parameters are illustrative rather than calibrated
to a flight system.

## Experiments

| Experiment | Scenarios | Comparison |
| --- | --- | --- |
| E1 | S1-S3 | Battery-only, solar-assisted and RTG-assisted power in continuous daylight |
| E2 | S4-S5, compared with S2-S3 | Effect of the day/night cycle |
| E3 | S6-S7, compared with S4-S5 | Night-operation capability |
| E4 | S8-S10 | Premium single rover and simpler two- or three-rover architectures |
| E5 | S11-S15 | One to five identical rovers with fixed per-rover parameters |

Collect-Single and Collect-All policies are compared within S1-S8. E4 compares
architecture bundles: power, capability, speed, capacity and reliability vary
together. E5 isolates team size at fixed per-rover settings; total hardware and
battery capacity increase with the team.

Tables II-IV report **58,000 runs**: 8,000 for each of S1-S7, 600 for S8,
200 for each of S9-S10, and 200 for each of S11-S15. Metrics include full-mission
success, termination time, samples delivered, distance and energy consumption.
Partial-delivery distributions retain information that a binary success score omits.

## Complementary checks in the article

- ROS 2/Gazebo executes a reduced mission model with Nav2 and a Jackal/J100 robot
  across 16 configurations, covering four terrains and selected operating policies.
- Execution-step sensitivity compares a reduced sequence and selected full models
  at different time increments.
- An independent mathematical model cross-checks partial-delivery outcomes and
  policy ordering in the battery-only scenario S1.

These are results reported in the article. The local software checks described
in this repository verify installation, interfaces and bounded execution;
reproducing the numerical results requires the archived inputs and full campaigns.

## Code and data

Small runnable demonstrations belong in the RAPN package. Exact paper models,
parameter grids, seeds, raw results and plotting scripts belong in
the locally prepared `rapn-ral-2026` companion, pinned to a RAPN Core release.
That archive and the separate live ROS 2/Gazebo integration are not included
or publicly provided with this release.

See [reproducibility](reproducibility.md) for release scope and archival requirements.
