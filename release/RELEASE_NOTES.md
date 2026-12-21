# RAPN Core 0.2.0

Standalone, general-purpose framework for executable RAPN models, based on
*Resource-Aware Petri Nets for Robotic Architecture Evaluation*, IEEE Robotics and Automation Letters,
DOI [10.1109/LRA.2026.3754631](https://doi.org/10.1109/LRA.2026.3754631).

## Included

- Python engine for timed and stochastic Petri-net execution with resources.
- CLI tools for simulation, traces, Monte Carlo studies and architecture campaigns.
- Reusable templates, runnable examples and Markdown documentation.
- A generator and step-by-step tutorial for external models and campaigns.
- Pygame scenes and optional visualization tools.
- An offline example of externally completed actions; ROS is not required.
- MIT License and machine-readable citation metadata.
- Public example/benchmark, feature/feedback and research-collaboration request forms, with a community review guide.

## Install

Download and extract the source archive, then run in its root directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
rapn examples/headless/01_minimal/net.yaml --steps 5 --no-save-html-analysis
```

The minimal model finishes with `Ready=0` and `Done=1`.
See the [installation guide](https://github.com/mfigat/rapn-core/blob/main/docs/installation.md)
and [tutorials](https://github.com/mfigat/rapn-core/blob/main/docs/tutorials/00-roadmap.md).

## Scope

The full paper experiment archive and live ROS 2/Gazebo bridge are not included.
The demonstrated ROS 2/Nav2/Gazebo integration is intended for `rapn-ros2`,
a separate package which is not yet publicly available.
The paper companion `rapn-ral-2026` is prepared locally as a separate, unpublished candidate. The distribution name
is `rapn-core`; the `rapn` import namespace and existing CLI commands are preserved.
These examples demonstrate software execution, not complete reproduction of the
paper's numerical results. Python 3.12/Linux was checked locally; other configured
Python versions require successful CI. Optional Docker validation is reported
separately in the container guide. APIs may change in later research releases.

Please cite the RA-L article when using the formalism, and record the software
version used in computational work. The Zenodo DOI will identify this archived
software release separately from the article.

Zenodo metadata now uses `.zenodo.json`, synchronized with `CITATION.cff`.
The proposed archive title is “RAPN Core: A Python Framework for Resource-Aware Petri Nets”.
See `docs/zenodo.md` before publishing. No DOI or public release was created.

## Local preparation after baseline 9e722fb

The working candidate adds terminated counts/rates to aggregate reports, a campaign
HTML index, a shared sample-return project, charging-admission examples, and
optional educational animation sources. Existing per-run status meanings and
resource execution algorithms remain unchanged. New aggregate fields require
report regeneration; they do not by themselves require new stochastic runs.

The earlier statement that execution algorithms were unchanged describes the
initial cleanup. Baseline 9e722fb already included later Monte Carlo classification
changes (resource errors, failure precedence, malformed predicates). Do not apply
that historical statement to an arbitrary pair of 0.2.0 source trees. Record the
source revision and artifact hashes used for each experiment.

Resource admission uses unsigned reservation magnitudes. Its equivalence to the
signed reservation formalism remains an author decision; local regression tests
explicitly record the discrepancy. A resource-prefilter refusal may not appear in
the blocked-transition log. Diagnose it from the marking and model rather than
claiming the log supplies an explanation.

## Final candidate validation fixes

The compatibility Python runner now keeps the final trace sample at a step
limit. Invalid time steps, duration parameters and malformed Monte Carlo target
paths fail early. Tutorials reuse the documented environment from any checkout
path; the existing interactive controller test runs in documentation CI. Public
Python entry points and lifecycle are documented in `docs/api.md`.

Timed resource admission still checks the bound in the direction of the rate,
and reservations sum magnitudes. Three strict expected-failure tests preserve
the unresolved differences from signed reservations and two-sided admission.
This candidate does not claim formal equivalence to the paper. The final
historical replay reproduced one archived execution each for S2, S3, S4, S8
and S15 exactly on the historical engine and this candidate, excluding wall
clock time. The absolute-value mechanism is retained for historical
compatibility; the documented formal differences remain unresolved. These
five cases do not establish full-campaign equivalence. Publication still
requires the owner's explicit approval and final artifact identification.
