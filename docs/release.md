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

## 2. Create the public GitHub repository

The intended repository is [mfigat/rapn-core](https://github.com/mfigat/rapn-core).
Keep its history separate from the private `rapn-research` repository.

The owner has already created the destination repository. Review its contents and visibility before publication; do not generate a competing README or license.
Review the selected local files and initial commit before pushing. The validation
workflow runs on pushes and pull requests; wait for its result before the first
release. Local checks do not establish that remote CI passed.

## 3. Publish the documentation

Set **Settings / Pages / Source / GitHub Actions**. Run the workflow
**Publish documentation (manual)** after reviewing the source version to publish.
It is not triggered automatically by a push. The intended site is
[RAPN Core documentation](https://mfigat.github.io/rapn-core/).

Inspect the public site, search, images, code blocks and links under the `/rapn-core/`
prefix. The workflow derives the actual Pages URL from GitHub configuration.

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
