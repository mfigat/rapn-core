# Manual publication sequence

This is a future release procedure. Preparing, testing or building a candidate
does not publish it. Do not enable archiving, change repository visibility,
push tags, create releases, deploy documentation or deposit files as part of a
local validation run. Resolve the resource-semantics decision before describing
Core as an exact implementation of every manuscript equation.

## Identify the candidate

Freeze and review the intended Core changes, then record the final commit.
Run the release checks, build wheel and sdist, install both in separate clean
environments and validate the companion against those exact artifacts. A
version string alone does not distinguish different builds of version 0.2.0.
Keep validation logs outside the source distribution.

Generate an identity manifest from the repository root (replace artifact paths
with the actual files; choose a new output file on every run):

```bash
python scripts/validation/generate_release_manifest.py \
  --wheel /path/to/rapn_core-0.2.0-py3-none-any.whl \
  --sdist /path/to/rapn_core-0.2.0.tar.gz \
  --companion ../rapn-ral-2026 \
  --validation /path/to/validation.json \
  --output /path/outside/repository/release-manifest.json
```

The manifest records Core's version, HEAD commit, dirty state, a digest and
inventory of current tracked/nonignored untracked source files, exact archive
SHA-256 values, optional companion identity and validation-file hashes.
Deleted tracked files, executable bits and symbolic-link targets contribute
to source identity; ignored generated files do not. It refuses to overwrite a
manifest or write it inside the source checkout. Freeze edits before generating
it. A dirty source digest identifies a working candidate; it does not mean HEAD
contains those edits. Source identity is separate from the GitHub-generated ZIP
and from wheel/sdist hashes.

Archive metadata must identify `rapn-core` and match the source version. Hashes
identify bytes; they do not prove tests passed, that the archives were built
from the recorded sources, or that a DOI resolves correctly. Keep the build and
installation logs with the manifest. For a source-only interim snapshot omit
`--wheel` and `--sdist`; their fields remain null and distribution verification
is incomplete. Omit unknown DOI arguments: never substitute repository URLs or
invent identifiers.

## Publish Core, then validate the archive

1. Review public files, full Git history, rights, license, author information,
   citation metadata and dependencies. Keep private audit evidence outside the
   release. Resolve blockers and select the final commit and artifacts.
2. With the owner's release authorization, make Core public and check anonymous
   cloning/downloads. Verify the release commit's CI; local checks are separate
   evidence from remote CI. Pages deployment is a separate action.
3. Link the owner's GitHub account to Zenodo, synchronize the repository list,
   then enable the intended Core repository. Enabling integration makes future
   releases eligible for automatic archiving. Follow the current
   [Zenodo repository guide](https://help.zenodo.org/docs/vcs/enable-repository/).
4. Check `.zenodo.json` before the release. Where both metadata files exist,
   Zenodo uses `.zenodo.json` and ignores `CITATION.cff` for ingestion; keep them
   consistent. See [Zenodo software metadata](https://help.zenodo.org/docs/vcs/describe-software/zenodo-json/).
5. Create the GitHub Release from the approved immutable tag/commit. Wait for
   Zenodo processing; inspect errors, the resulting record, version, authors,
   license, links and downloadable archive. Do not assume wheel/sdist release
   attachments appear in the record: inspect the actual archived files and
   download/hash the delivered artifacts. See
   [archive a release](https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/).
6. Record the assigned **version DOI** and **concept DOI** separately. Cite the
   version DOI in reproducible experiments; use the concept DOI for the evolving
   software project. A concept DOI resolves to its latest version, so it cannot
   pin the experimental baseline. See [DOI versioning](https://zenodo.org/help/versioning).
7. Generate a new manifest with the verified `--version-doi` and
   `--concept-doi`, and retain the original prepublication manifest. Update
   citation/availability records without silently moving the released tag or
   replacing archived files. GitHub integration does not support reserving a
   DOI before the release; see the [official DOI reservation FAQ](https://support.zenodo.org/help/en-gb/24-github-integration/73-can-i-pre-reserved-a-doi-before-a-github-release).

## Publish the companion

8. Pin the companion to the exact published Core version, commit, version DOI,
   wheel and sdist hashes. Preserve its validation history; do not overwrite a
   historical source pin with an uncommitted Core candidate.
9. Repeat companion dependency checks, tests, all 17 Quick Start missions and
   saved-result comparisons using the released Core artifact. Record both
   repository identities and validation-file hashes. These checks do not
   reproduce the paper's 58,000-run campaign, original E5 seed protocol or
   ROS 2/Gazebo validation.
10. Review and publish the companion independently, enable its Zenodo
    integration, create its release and verify the resulting archive and both
    DOIs. The companion contains research models and analysis; Core owns the
    execution engine. Give each repository its own archive identity.
11. Link both software records to the RAPN article DOI
    `10.1109/LRA.2026.3754631`, and record their exact release identities in the
    SoftwareX materials. Add a SoftwareX DOI only when assigned and verified.
    Recheck public downloads, cross-links, citations and executable examples.

Operational Zenodo guidance checked on 2026-12-18. Recheck the linked official
instructions when the owner performs publication; no live ingestion is tested
by a local metadata check.
