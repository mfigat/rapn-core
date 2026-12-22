# Research Applications and Case Studies

RAPN Core provides reusable modeling, execution and evaluation tools. Publication-specific
inputs and results belong in separately versioned companion repositories.

## Resource-Aware Petri Nets for Robotic Architecture Evaluation

**Maksym Figat, Alessandro Pinto, and Ryan M. Mackey.**
“Resource-Aware Petri Nets for Robotic Architecture Evaluation.”
*IEEE Robotics and Automation Letters*, 2026.
DOI: [10.1109/LRA.2026.3754631](https://doi.org/10.1109/LRA.2026.3754631).

The application evaluates robotic architectures before detailed controller
implementation. Resource-aware models combine task progression, energy limits,
operating capabilities and uncertain outcomes. Stochastic simulation and Monte
Carlo analysis compare alternative power systems, operating policies and rover
teams using mission success, completion time and resource consumption.

The case study described in the existing project materials is **Mars Sample
Return-inspired**. The same modeling workflow can be applied to lunar robotic
missions, but this release does not provide or validate a lunar mission study.
See the [case-study overview](article-case-study.md) and [citation guide](citation.md).

### Mission recordings

<div class="rapn-mission-gallery" markdown="1">
<figure markdown="1">

![1 rover, S8 Mars Sample Return simulation](assets/showcase/msr-one-rover.png){ .rapn-animation data-animation="msr-one-rover.gif" loading="eager" decoding="async" width="480" height="479" }

<figcaption><strong>1 rover, S8</strong><br>One premium rover collects samples across changing day/night conditions.</figcaption>
</figure>
<figure markdown="1">

![2 rovers, S9 Mars Sample Return simulation](assets/showcase/msr-two-rovers.png){ .rapn-animation data-animation="msr-two-rovers.gif" loading="eager" decoding="async" width="480" height="479" }

<figcaption><strong>2 rovers, S9</strong><br>Two simpler rovers execute their sampling and return tasks concurrently.</figcaption>
</figure>
<figure markdown="1">

![3 rovers, S10 Mars Sample Return simulation](assets/showcase/msr-three-rovers.png){ .rapn-animation data-animation="msr-three-rovers.gif" loading="eager" decoding="async" width="480" height="479" }

<figcaption><strong>3 rovers, S10</strong><br>Three simpler rovers share the mission. Night capability constrains progress.</figcaption>
</figure>
</div>

These are 12-second excerpts from the original Pygame scenario recordings in the
research workspace (`11_06_2026`): **S8** (one premium rover), **S9** (two simple
rovers), and **S10** (three simple rovers). They illustrate sampling, travel,
delivery and day/night operating constraints in the architecture study.

The excerpts retain the source recording speed. Their clocks are not aligned,
and the rover capabilities differ: the clips are not evidence that adding a
rover alone improves performance. Quantitative conclusions require the study's
campaign results. These are historical frontend recordings, not reruns of the
current Core examples and not physical robot footage.

The [media source manifest](assets/showcase/sources.json) records source filenames,
SHA-256 identities, excerpt lengths and conversion settings. The small Core
mission/battery replays elsewhere on this site are separate teaching examples.
The report GIFs are explicitly labelled tours of captured report screenshots.

To rebuild the previews from the retained research/media workspaces (FFmpeg and
Pillow required), run from the Core checkout:

```bash
python scripts/validation/build_doc_previews.py \
  --experiments-repo /path/to/rapn-experiments \
  --media-repo /path/to/rapn-media \
  --output-dir docs/assets/showcase
```

The GIFs and static alternatives are included with the documentation. Viewing
them does not require either external workspace.

### Companion source and archival status

The separate **[rapn-ral-2026](https://github.com/mfigat/rapn-ral-2026) v1.0.0 candidate** contains S1-S15 mission models,
E1-E4 full-grid configurations, an explicitly adapted E5 campaign, a complete
three-stage Mars mission tutorial, and real Quick Start reports. It requires
**RAPN Core 0.2.0** as an external package. The detailed tutorial remains in
that companion's `docs/tutorial.md`; it is not duplicated here.

Tagged releases and the companion's Zenodo DOI are pending. Source checkouts
can be used for testing with the repository's existing access permissions;
follow the [companion tutorial](https://github.com/mfigat/rapn-ral-2026/blob/main/docs/tutorial.md).
The full 58,000-run results, original E5 seed schedule, ROS 2/Gazebo checks and
paired time-step experiments are not claimed as reproduced by this candidate.
Its MkDocs research website is prepared at the planned address
`https://mfigat.github.io/rapn-ral-2026/`; deployment remains disabled pending
owner approval. Use the repository Markdown until that address is live.
See [Zenodo preparation](zenodo.md) for archival coordination.

## Related research: RSTM2

**A Methodology for Robotic Specification Synthesis**

Maksym Figat, Ryan M. Mackey and Michel D. Ingham.

*IEEE Robotics and Automation Letters*, vol. 12, no. 1, pp. 646-653, January 2027.

[Read the RSTM2 article](https://ieeexplore.ieee.org/abstract/document/11802925){ .md-button }
[Citation and BibTeX](citation.md#cite-the-related-rstm2-methodology){ .md-button }

RSTM2 addresses knowledge-driven robotic specification synthesis
([DOI: 10.1109/LRA.2026.3754636](https://doi.org/10.1109/LRA.2026.3754636)). Its
structured conceptual model and executable specifications provide related
research context for RAPN's architecture evaluation workflow. The methods are
technically independent in the software provided here.

See [the publications and research context](related-research.md) for the
RSTM2 journal article, its open preprint and the RAPN software diagram.

## Repository responsibilities

| Repository | Contents | Status |
| --- | --- | --- |
| `rapn-core` | General-purpose library, CLI, reusable examples, tutorials and tests | This release |
| `rapn-ral-2026` | Paper-specific models, campaigns and reproduction materials | Source checkout for testing; archival release pending |

The demonstrated ROS 2/Nav2/Gazebo integration is planned as **`rapn-ros2`**,
which is not yet publicly available. See [ROS 2 Integration](integrations/ros2.md).
Other simulator bridges remain separate.
The core supports headless execution and an optional Pygame frontend.

An external repository only needs an installed RAPN Core package and its own
model/configuration files. Follow [External models and campaigns](tutorials/08-external-projects.md)
for a working example today. Companions can use the same commands and pin
the tested core version without changing the engine. See also
[reproduction and archival requirements](reproducibility.md).
