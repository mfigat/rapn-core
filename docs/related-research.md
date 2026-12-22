# Related research

RAPN is part of a broader research effort on robotic specification synthesis,
executable modeling and architecture evaluation.
[RSTM2](https://doi.org/10.1109/LRA.2026.3754636) addresses knowledge-driven
specification synthesis; RAPN focuses on resource-aware executable models and
quantitative evaluation of robotic architectures.

RSTM2 is the Robotic System Task to Model Transformation Methodology, written
as RS(TM)² in the journal article. It combines a structured conceptual model
with resource-aware stochastic timed Petri nets at mission, system and subsystem
levels. Both contributions use executable models to examine robotic systems,
with different emphases:

| Contribution | Main emphasis | Publication |
| --- | --- | --- |
| RSTM2 | Synthesize robotic specifications from a structured description of tasks and system concepts | [A Methodology for Robotic Specification Synthesis](https://doi.org/10.1109/LRA.2026.3754636) |
| RAPN | Model resource constraints and uncertain execution, then compare architectural alternatives quantitatively | [Resource-Aware Petri Nets for Robotic Architecture Evaluation](https://doi.org/10.1109/LRA.2026.3754631) |

These are complementary research contributions. The RSTM2 article does not
identify its Petri-net formalism as RAPN, and the repositories below do not
implement an integrated RSTM2-to-RAPN workflow. Using RAPN does not require RSTM2.

## Research context and software

![RSTM2 and RAPN are peer research contributions. Only RAPN connects to rapn-core, rapn-ral-2026 and the planned rapn-ros2 package.](assets/research-context.svg)

*RSTM2 and RAPN share a research direction. The software group belongs to RAPN;
its connecting lines indicate grouping rather than dependencies. The companion
requires RAPN Core. The dashed box marks a planned package.*

[Open the scalable diagram](assets/research-context.svg) to inspect the labels
at full size. The SVG is the editable source and uses self-contained colors for
readability on light and dark pages.

## Publications

### RAPN

Maksym Figat, Alessandro Pinto, and Ryan M. Mackey.
**Resource-Aware Petri Nets for Robotic Architecture Evaluation.**
*IEEE Robotics and Automation Letters*, 2026.
[DOI: 10.1109/LRA.2026.3754631](https://doi.org/10.1109/LRA.2026.3754631).
[IEEE Xplore](https://ieeexplore.ieee.org/document/11802924).

### RSTM2

Maksym Figat, Ryan M. Mackey, and Michel D. Ingham.
**A Methodology for Robotic Specification Synthesis.**
*IEEE Robotics and Automation Letters*, vol. 12, no. 1, pp. 646-653,
January 2027.
[DOI: 10.1109/LRA.2026.3754636](https://doi.org/10.1109/LRA.2026.3754636).
[Read RSTM2 on IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11802925){ .md-button }
[Download RSTM2 BibTeX](assets/rstm2.bib){ .md-button }

The journal record assigns RSTM2 to the January 2027 issue; the DOI contains
2026. An openly available [earlier preprint on arXiv](https://arxiv.org/abs/2602.05456)
has the title *Ontology-Driven Robotic Specification Synthesis*. Use the journal
record for the final article citation; the preprint is an earlier version.

## Repositories and documentation

| Repository | Purpose | Documentation |
| --- | --- | --- |
| [rapn-core](https://github.com/mfigat/rapn-core) | General-purpose library, execution engine, CLI and reusable examples | [Core documentation source](https://github.com/mfigat/rapn-core/tree/main/docs) |
| [rapn-ral-2026](https://github.com/mfigat/rapn-ral-2026) | RAPN paper models, experiment configurations and reproducibility materials; requires RAPN Core | [Companion documentation source](https://github.com/mfigat/rapn-ral-2026/tree/main/docs) |
| `rapn-ros2` (planned) | Separate packaging of the demonstrated ROS 2 integration | No public package is linked yet |

The companion documents its reproduction scope and remaining gaps. It does not
reproduce the RSTM2 case study. Repository access follows the existing GitHub
permissions; a source link does not imply a completed archival release.

Use the [local documentation guide](pages.md#build-and-preview-locally) to
preview this site. GitHub Pages publication remains a separate step; the
documentation sources above remain the cross-repository entry points until
the sites are deployed and verified. See the [reproducibility guide](reproducibility.md)
for the scope of the supplied models and results.

## Which work to cite

The RAPN article remains the primary scientific citation for RAPN. Record the
software versions or commits used in a computational study, following the
[citation guide](citation.md). Cite RSTM2 when discussing or using its specification
synthesis methodology. Its inclusion here provides related research context
and does not change the RAPN software citation.
