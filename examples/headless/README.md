# Headless examples

```bash
rapn --config examples/headless/01_minimal/run.yaml
rapn --config examples/headless/02_resources/run.yaml
```

The first example is deliberately minimal. The second demonstrates resource
behavior and HTML analysis using compact trace settings.

## Independent resource-budget check

```bash
python examples/headless/03_resource_accounting/check_budget.py
```

Expected: 117 cases, 117 matches, zero resource errors. See
[the model, assumptions and outputs](03_resource_accounting/README.md).
