# Publish a RAPN Core release

This guide describes a manual release of the core library on the maintainer's
personal GitHub account, **mfigat**, followed by a Zenodo archive. Local builds
and checks do not publish anything.

The release includes the engine, templates, examples and documentation. The full
paper experiment archive and live ROS 2 bridge are outside its scope.

## 1. Review the candidate

Follow the [manual checklist](release-checklist.md). From a development environment:

```bash
bash scripts/validation/check_release.sh
python -m build
python scripts/validation/check_install.py dist/*.whl --output /tmp/rapn-release-wheel
python scripts/validation/check_install.py dist/*.tar.gz --output /tmp/rapn-release-sdist
```

The installation check directories must be new. Review the wheel and source
archive, MIT license, authors and `CITATION.cff`. Retain version `0.2.0` for this
candidate unless deliberately changing it in both package and citation metadata.
Do not assign a software DOI before Zenodo provides it. The article DOI belongs
only to the article citation.

Do not copy private Git history. Local environments, results, packaged snapshots
and maintainer notes in `release/local/` are excluded from the public source.
Review `git status --short` and the built archives before committing.

## 2. Review the existing GitHub repository

The intended repository is [mfigat/rapn-core](https://github.com/mfigat/rapn-core).
Keep its history separate from the private research repository.
Use the description and topics in [Repository About settings](#repository-about-settings).

The owner has already created the destination repository. Review its contents and visibility before publication; do not generate a competing README or license.
Review the selected local files and existing public-candidate history before pushing. The validation
workflow runs on pushes and pull requests; wait for its result before the first
release. Local checks do not establish that remote CI passed.

## 3. Publish the documentation

Follow [the documentation website guide](pages.md). The **Documentation**
workflow builds on pushes and pull requests but cannot deploy unless the owner
sets `RAPN_PAGES_ENABLED=true`. After explicit approval, choose GitHub Actions
in Pages settings, enable the variable and run the workflow on `main`.
Later `main` updates deploy automatically while the gate is enabled.

The intended URL is `https://mfigat.github.io/rapn-core/`. Verify it after
deployment before advertising a live link. Check captions, navigation, search,
images and code examples under the `/rapn-core/` prefix.

## 4. Enable Zenodo before creating the release

Sign in to Zenodo, connect the GitHub account and enable archiving for **mfigat/rapn-core**.
Both `.zenodo.json` and `CITATION.cff` are provided. Zenodo gives the JSON
file precedence; keep their title, creator, version, license and paper link in
agreement. See [Zenodo preparation](zenodo.md) for exact metadata and companion
release sequencing. No software DOI is assigned in these files yet.

When ready, create a GitHub release **v0.2.0** from the tested commit. Use the
release notes in `release/RELEASE_NOTES.md`. Confirm the publication date and add
`date-released` to `CITATION.cff` before making that release commit/tag.
Creating the release after enabling the integration publishes an archive in
Zenodo; this is a deliberate publication step, not a local test.

The GitHub integration archives repository source. Do not assume that separately
attached wheels, local outputs or unpublished experiment data are included.
Inspect the actual files in the Zenodo record.

See [GitHub's Zenodo instructions](https://docs.github.com/en/repositories/archiving-a-github-repository/referencing-and-citing-content)
and [Zenodo metadata precedence](https://help.zenodo.org/docs/vcs/describe-software/zenodo-json/).

## 5. Check the archive and record its DOI

Check title, author, software version, MIT license, source files and the article
reference. The software DOI must be distinct from the article DOI. Record the
version-specific DOI in the GitHub release description for exact reproducibility.
An all-versions DOI can be linked from the README for discovery. Adding the link
to the working documentation does not require retagging the archived release.
See [Zenodo DOI versioning](https://zenodo.org/help/versioning).

A later `rapn-ral-2026` release should have a separate archive and identify
the exact RAPN version it uses. It is not required for this core software release.

## DOI badge after archival

After Zenodo assigns the concept DOI, replace `CORE_CONCEPT_DOI` in the following
Markdown with that actual identifier, then add it to the README on the development
branch. This is a template, not an assigned DOI:

```markdown
[![DOI](https://zenodo.org/badge/DOI/CORE_CONCEPT_DOI.svg)](https://doi.org/CORE_CONCEPT_DOI)
```

Use the **version DOI** in scientific citations and in the companion's dependency
metadata. The concept badge is for discovering all versions; it does not identify
the version used in an experiment. Do not move an archived release tag to add
a badge.


## Repository About settings

On the repository's **Code** page, select the gear next to **About**. Save the
description and topics below. Leave **Website** empty until the Pages address
has been deployed and verified; then copy the actual URL from **Settings / Pages**.
Do not advertise a planned address as a live website.

Description: **A Python framework for resource-aware Petri nets, executable robotic task models, stochastic simulation, and robotic architecture evaluation.**

Topics: `robotics`, `petri-nets`, `resource-aware-petri-nets`, `formal-methods`,
`robotic-architecture`, `simulation`, `monte-carlo`, `python`, `research-software`,
`model-based-engineering`, `autonomous-systems`.

After a successful public **Validate** run for the release revision, replace
the pending CI badge in README with the live workflow badge:

```markdown
[![Validate](https://github.com/mfigat/rapn-core/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mfigat/rapn-core/actions/workflows/ci.yml)
```
