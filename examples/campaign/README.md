# Campaign examples

`01_architecture_comparison` demonstrates a small campaign that evaluates two
architectural variants using the same RAPN model but different Monte Carlo
parameter ranges.

Validate without running simulations:

```bash
rapn-campaign --config examples/campaign/01_architecture_comparison/campaign.yaml --dry-run
```

Run a tiny smoke campaign:

```bash
rapn-campaign \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --runs 2 \
  --steps 50 \
  --workers 1
```

Run the configuration as written:

```bash
rapn-campaign --config examples/campaign/01_architecture_comparison/campaign.yaml
```
