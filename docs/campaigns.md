# Experiment campaigns

`rapn-campaign` runs multiple Monte Carlo scenarios from one campaign file. It
is intended for architecture comparisons where several RAPN models or design
variants share a common evaluation protocol.

Quick start:

```bash
rapn-campaign \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --dry-run

rapn-campaign \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --runs 2 --steps 50 --workers 1
```

A campaign writes normal Monte Carlo outputs for every scenario and adds
`campaign_summary.csv` / `campaign_summary.json` at campaign level.

For the complete file format, inheritance/override rules, parameter grids, and
the recommended relation to the paper-specific locally prepared `rapn-ral-2026` companion repository,
see [Tutorial 5 - define a multi-scenario campaign](tutorials/05-campaigns.md).

For installation, project generation and result interpretation outside the core
checkout, follow [External models and campaigns](tutorials/08-external-projects.md).
