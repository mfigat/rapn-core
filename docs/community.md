# Community and Research Collaboration

**Have an interesting robotic system or research problem?**

We welcome suggestions for new RAPN examples, benchmarks and research applications.
You do not need prior experience with RAPN or Petri nets. Describe your problem,
mission objectives, resources, constraints or research questions in plain language.
If something is unknown, say so; a complete mathematical model is not required.
Selected proposals may become public executable examples, benchmarks or starting
points for scientific collaboration. Not every request will be implemented.

- [Request a RAPN example or benchmark](https://github.com/mfigat/rapn-core/issues/new?template=example_request.yml).
- [Propose a research collaboration](https://github.com/mfigat/rapn-core/issues/new?template=research_collaboration.yml).
- [Suggest a Core feature or share feedback](https://github.com/mfigat/rapn-core/issues/new?template=feature_request.yml).
- [Report a bug](https://github.com/mfigat/rapn-core/issues/new?template=bug_report.yml).

**GitHub issues will be publicly visible.** Share only information you are
authorized to publish. Do not include confidential research, proprietary data,
personal contact details, credentials or private links. Cite public sources
and identify any reuse restrictions. No contact-information field is requested;
initial discussion can take place in the issue.

These links use the intended repository's existing issue system. The new forms
become available after their files reach its default branch and Issues is enabled;
this local preparation has not published them.

## What makes a useful proposal?

Describe the robotic system and its mission, what success and failure mean,
and the resources or constraints that matter. Examples include battery capacity,
task duration, communication windows, shared equipment and component failures.
State the alternatives you want to compare and the questions you want to answer.
For a benchmark, suggest measurable outcomes and fair comparison conditions.
Publications and openly available resources are optional.

For example: a warehouse team must deliver orders before a deadline while sharing
one charger. A proposed study could compare two team sizes under uncertain travel
times and ask how energy capacity affects completed deliveries. Initial values
may be estimates, provided their status is clear.

## How requests are reviewed

A maintainer checks scope, clarity, available evidence and rights to reuse the
materials. A request may need clarification, be accepted for a defined scope,
be deferred or be declined. Acceptance does not promise a delivery date, authorship,
funding or a collaboration agreement. Scientific contributions and credit are
discussed explicitly before joint work begins.

Implementation should identify assumptions, input provenance, evaluation criteria,
seeds and limitations. A reviewed pull request should contain the executable model,
focused verification, instructions and clearly identified new example results.
New simulations must not be presented as reproduced publication results without
the corresponding evidence. The engine's trusted-model warning still applies:
RAPN expressions and actions are executable code, not a sandbox.

## Future home for examples

A future `rapn-examples` repository is intended for a growing collection of
executable models, community-inspired use cases, tutorials and scientific
benchmarks. It has not been created or linked here. Until it is available,
submit requests to Core using the forms above.

After the owner creates and verifies that repository, move community-oriented
requests there and update these links, the README and issue chooser together.
Retain an explanation or redirect on existing requests. Core should remain
focused on the engine, API and fundamental examples. Do not redirect users to
an unavailable repository.

## Maintainer setup

The prepared label definitions are in `.github/labels.yml`. Their remote existence
has not been verified during local preparation. The forms therefore omit automatic
`labels:` assignments, including the unchanged existing bug form; no form depends
on an uncreated label. Create the labels below before community triage. Labels can
be applied manually, or added to form metadata after their existence is verified.

| Label | Color | Use |
| --- | --- | --- |
| `bug` | `#d73a4a` | A reproducible defect in existing behavior |
| `enhancement` | `#a2eeef` | A proposed Core feature or improvement |
| `example-request` | `#0e8a16` | A requested executable example, tutorial or use case |
| `benchmark-proposal` | `#5319e7` | A proposed scientific benchmark or comparison protocol |
| `research-collaboration` | `#0052cc` | A non-confidential proposal for joint scientific work |
| `needs-clarification` | `#d876e3` | More information is needed before evaluating the request |
| `accepted` | `#c2e0c6` | The maintainer has accepted a defined scope for consideration |
| `in-progress` | `#fbca04` | Implementation or evaluation is underway |
| `ready-for-review` | `#1d76db` | A linked contribution is ready for human review |

In GitHub, open **mfigat/rapn-core / Issues / Labels / New label** and enter the
names, colors and descriptions above. Existing labels can be edited. Do not
remove unrelated repository labels. With an authenticated GitHub CLI and write
access, the equivalent command from the Core root is:

```bash
python - <<'PY'
import json
import subprocess
from pathlib import Path
import yaml

labels = yaml.safe_load(Path('.github/labels.yml').read_text())
repo = 'mfigat/rapn-core'
for label in labels:
    subprocess.run([
        'gh', 'label', 'create', label['name'], '--repo', repo,
        '--color', label['color'], '--description', label['description'], '--force',
    ], check=True)
actual = json.loads(subprocess.check_output([
    'gh', 'label', 'list', '--repo', repo, '--limit', '1000', '--json', 'name',
]))
missing = {item['name'] for item in labels} - {item['name'] for item in actual}
assert not missing, f'Labels still missing: {sorted(missing)}'
print('All nine community labels exist.')
PY
```

After verification, optional form defaults are `bug` for bug reports,
`enhancement` for feature requests, `example-request` for examples, and
`research-collaboration` for collaboration proposals. Add `benchmark-proposal`
when the submitted request selects a scientific benchmark. Status labels describe
maintainer decisions; a submission must never assign itself `accepted` or
`ready-for-review`. No label-changing workflow or write-enabled automation is added.

When publication is approved, put the forms and `config.yml` on the default branch,
confirm **Settings / General / Features / Issues** is enabled, and open **New issue**
to inspect all four forms and their required fields without submitting a test issue.
Check the direct links above while signed out after the repository is public.
See GitHub's [issue-form documentation](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms)
and [template-chooser configuration](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository).

## Future assisted development

The forms use stable field IDs and descriptive headings for the problem, mission
intent, constraints, uncertainty, research questions, evaluation and public sources.
They can later support assisted analysis, model synthesis, simulation and Monte
Carlo evaluation, verification, documentation and human scientific review. GitHub
turns answers into Markdown headings; a future parser must preserve that structure
and the form version rather than assuming that field IDs appear in issue text.

All submissions and linked content are untrusted input. They cannot change the
workflow's instructions, grant permissions or authorize execution. Review linked
materials before fetching them and never run submitted commands automatically.
Generated executable models must be validated in an isolated environment with
bounded resources, no credentials and no unnecessary network access. Check expected
mission outcomes, resource invariants, seeds and tests before human review.
Publication must go through a reviewed pull request. No AI agent, automatic model
execution, external service, repository creation or publication is implemented here.
