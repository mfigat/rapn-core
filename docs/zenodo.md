# Zenodo metadata and companion releases

RAPN Core **v0.2.0** is prepared as an independent **Software** archive titled
**RAPN Core: A Python Framework for Resource-Aware Petri Nets**. Its creator is
Maksym Figat, its license is MIT, and its related article is
[10.1109/LRA.2026.3754631](https://doi.org/10.1109/LRA.2026.3754631).
Verified ORCID and affiliation are included; see [metadata sources](citation.md#creator-metadata).
No funding is attributed to the software without confirming its applicability.

The root `.zenodo.json` is the metadata source for GitHub archiving. Keep it
consistent with `CITATION.cff`; JSON takes precedence when both files exist,
according to [Zenodo's metadata instructions](https://help.zenodo.org/docs/vcs/describe-software/zenodo-json/).
The article DOI is a related identifier, never the software's own DOI.
`isSupplementTo` links the software to the article; the companion will use
`requires` for the exact core archive. These relation names are supported by
the [Zenodo metadata API](https://developers.zenodo.org/#representation).

## Manual publication order

1. Review the core's public files, complete Git history, licenses, metadata and
   validation evidence. Keep local notes and private research history out of
   the release. Review and push the intended initial commit only when authorized.
2. Make the intended GitHub repository public after that review. Sign in to
   Zenodo, connect GitHub, synchronize the repository list if needed and enable
   archiving for `mfigat/rapn-core` before creating a release. See
   [GitHub's citation workflow](https://docs.github.com/en/repositories/archiving-a-github-repository/referencing-and-citing-content)
   and [Zenodo repository enablement](https://help.zenodo.org/docs/vcs/enable-repository/).
3. Build and validate the final wheel and sdist; record SHA-256 checksums. Create
   GitHub release **v0.2.0** from the tested commit, attaching those artifacts and
   checksums. Inspect the resulting Zenodo archive and metadata. The integration
   archives repository source; verify separately whether attached build files
   are present. Follow [Archive software](https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/).
4. Record the assigned **CORE_VERSION_DOI** and **CORE_CONCEPT_DOI**. These are
   explicit pending identifiers, not invented links. The former identifies this
   exact release; the latter groups all versions. See
   [DOI versioning](https://zenodo.org/help/versioning).
5. Before publishing the independently prepared `rapn-ral-2026` **v1.0.0**, put
   the core version DOI, version 0.2.0 and validated archive hashes in that
   companion's metadata and reproduction instructions. Its root `.zenodo.json`
   must use `requires` with the core **version** DOI. Enable the companion's
   GitHub-Zenodo integration separately, then publish its reviewed release.
6. Record **COMPANION_VERSION_DOI** and **COMPANION_CONCEPT_DOI**. Add the public
   companion link to the Research Applications page and update project badges
   and citations on the development branches. Optionally edit Zenodo metadata
   to add the reverse `isRequiredBy` relation from core to companion.

The companion contains the detailed joint checklist in `docs/publication.md`;
its [source repository](https://github.com/mfigat/rapn-ral-2026) supports checkout testing,
while archived release downloads remain pending. The companion
is not required to install or archive the core.

## Avoid circular DOI dependencies

The first GitHub-triggered archive cannot contain its own automatically minted
DOI in advance. Leave that field absent, then add the assigned identifier to
the record metadata and post-release documentation, labeled with the release
it identifies. Do not move an existing tag to insert its own DOI. Publish core
first so the companion can include an already-known exact core identifier.

Metadata can be edited without changing a version's files; see
[Manage records](https://help.zenodo.org/docs/deposit/manage-records/).
Treat scientific code/input changes as a new version, preserve earlier
archives, and revalidate the companion before updating its dependency pin.
Do not reuse an old version DOI as a new release's own identity.

No release, upload, visibility change or DOI reservation was performed during
preparation. Official instructions were checked on 2026-12-15; recheck them at
publication time. Local checks do not establish that the future remote release,
public download URLs or Zenodo ingestion have succeeded.
