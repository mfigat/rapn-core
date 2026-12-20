# Cite RAPN Core

If you use the RAPN formalism or its architectural evaluation methodology,
please cite:

M. Figat, A. Pinto, and R. M. Mackey, “Resource-Aware Petri Nets for Robotic
Architecture Evaluation,” *IEEE Robotics and Automation Letters*, 2026,
doi: [10.1109/LRA.2026.3754631](https://doi.org/10.1109/LRA.2026.3754631).

[Read on IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11802924){ .md-button }
[Download BibTeX](assets/rapn.bib){ .md-button }

## BibTeX

```bibtex
@article{Figat2026RAPN,
  author  = {Maksym Figat and Alessandro Pinto and Ryan M. Mackey},
  title   = {Resource-Aware Petri Nets for Robotic Architecture Evaluation},
  journal = {IEEE Robotics and Automation Letters},
  year    = {2026},
  doi     = {10.1109/LRA.2026.3754631},
  url     = {https://ieeexplore.ieee.org/document/11802924}
}
```

The citation uses the accepted article's DOI. Volume, issue and final page
numbers can be added when assigned by the publisher.

## Cite the implementation used in an experiment

Record the RAPN Core (`rapn-core`) version or commit alongside the article citation. When an
archived software release is available, also cite its version-specific Zenodo
DOI. The article DOI identifies the method; the software DOI identifies the
implementation used to obtain your results.

The repository's `CITATION.cff` contains the article as `preferred-citation`, so
GitHub's **Cite this repository** link in the right sidebar presents the
article in APA and BibTeX formats once the file is on the default branch.
This citation control is separate from the README, Contributing and License tabs.
`CITATION.bib` contains the BibTeX entry above.

## Paper experiment materials

The complete experiment archive and live ROS 2 bridge are not included in this
release. When those materials become available, cite their archived versions
alongside the article and the exact RAPN version used. See
[release scope](reproducibility.md).

## Related publication

[RSTM2](related-research.md#rstm2) is a related methodology for robotic
specification synthesis
([DOI: 10.1109/LRA.2026.3754636](https://doi.org/10.1109/LRA.2026.3754636)). Cite it when discussing or using that methodology;
the RAPN article above remains the primary scientific citation for this library.

## Software license

RAPN is distributed under the [MIT License](license.md). The citation request is
separate from the license and does not add a condition on using the software.
The IEEE article retains its own publication terms.


## Creator metadata

Software creator: **Maksym Figat**, Warsaw University of Technology,
[ORCID 0000-0002-1898-0540](https://orcid.org/0000-0002-1898-0540).
Software authorship is distinct from the paper's coauthorship.
The ORCID is recorded in the [RAPN publisher-deposited metadata](https://api.crossref.org/works/10.1109/LRA.2026.3754631);
the affiliation is recorded in the [RSTM2 publisher-deposited metadata](https://api.crossref.org/works/10.1109/LRA.2026.3754636).
Both were checked on 2026-12-15. RSTM2 is assigned to volume 12, issue 1,
pages 646-653, January 2027. RAPN remains cited as 2026 without an unverified
volume or issue; its early-access page range is not treated as final pagination.


## Software BibTeX after DOI assignment

This is a template, not an assigned DOI. After archiving, replace
`VERSION_DOI_ASSIGNED_BY_ZENODO` with the actual **version DOI** and set the
year to the release year. Keep the version that was actually used.

```bibtex
@software{FigatRAPNCore,
  author    = {Maksym Figat},
  title     = {RAPN Core: A Python Framework for Resource-Aware Petri Nets},
  version   = {0.2.0},
  publisher = {Zenodo},
  doi       = {VERSION_DOI_ASSIGNED_BY_ZENODO}
}
```
