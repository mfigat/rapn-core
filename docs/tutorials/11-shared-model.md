# One task graph across three workflows

The sample-return project maintains its graph in `examples/sample_return/net.yaml`.
The generator writes explicit variants and a manifest of parameter differences.
Headless execution, Pygame, and a campaign all use those generated inputs.

From the repository root with `.[viz,pygame]` installed:

```bash
python examples/sample_return/validate_example.py --output generated/sample-return
rapn --config generated/sample-return/run-nominal.yaml
rapn-pygame generated/sample-return/scene-limited.yaml
rapn-campaign --config generated/sample-return/campaign.yaml
```

Validation compares 17 nominal and 11 limited states between the headless simulator
and Pygame adapter, including time zero. With initial energy 18, delivery occurs at
time 8 with 4 remaining. With initial energy 10, collection finishes at time 5 with
2 remaining, insufficient for the return cost of 6. The scene is symbolic; its
screen coordinates do not define additional physical dynamics.

The default campaign performs 120 trials: three travel profiles, two initial
energies, and 20 repetitions. The three profiles retain one graph and use
completion probability 0.92 instead of the deterministic runs' probability 1.
The example README documents generation of a separate 6,000-trial configuration.
Use a new destination when generating inputs again.

| Material | Purpose | Trials |
| --- | --- | ---: |
| Interactive architecture lab | Prerecorded teaching data for battery/solar/rtg | 300 |
| Shared sample-return quick campaign | Runnable introduction with A/B/C profiles | 120 |
| Full SoftwareX configuration | Separate reproducibility experiment | 6,000 |
| RA-L companion S1–S15 | Research protocols; full execution requires separate verification | 58,000 planned |

Browser tutorials replay saved engine data; they do not execute the RAPN engine in
JavaScript. A quick demonstration does not establish reproduction of the larger
experiments.

**Exercise:** use the generated fixed-distance speed variants at initial energy 24.
For speeds 1, 1.5, and 2, both travel duration and power derive from the same speed.
Which delivers by time 6? Which retains a positive reserve? Read `validation.json`
and explain why these are different design requirements.

Continue with [report inspection](05-campaigns.md) and
[charging admission](07-battery-resource-limits.md).
