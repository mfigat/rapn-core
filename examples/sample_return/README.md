# Can the robot bring the sample back?

Edit **net.yaml** to change the task graph. `prepare.py` generates explicit parameter variants and client configurations from that one source. No private repository is required. Only run trusted models: YAML expressions and actions are executable code.

From the repository root, install `python -m pip install -e '.[viz,pygame]'`, then:

```bash
python examples/sample_return/validate_example.py --output generated/sample-return
rapn --config generated/sample-return/run-nominal.yaml
rapn --config generated/sample-return/run-limited.yaml
rapn-pygame generated/sample-return/scene-nominal.yaml
rapn-campaign --config generated/sample-return/campaign.yaml
```

Use a new output directory when repeating validation. Generation refuses to overwrite an existing directory. If you only need the inputs, use `prepare.py --output generated/sample-return` instead of validation.

The nominal run starts with 18 energy units, delivers at time 8, and retains 4. The limited run starts with 10, collects at time 5, and retains 2; Return requires 6 and cannot start. Neither is a modeled failure. Validation compares every state with the Pygame adapter: 17 nominal and 11 limited states including time zero. The scene depicts symbolic task state, not physical robot motion; the energy chart reads the engine state.

## A quick experiment

The default campaign has 20 trials for each of three profiles and two initial energies: **120 trials**. Its activities complete with probability 0.92. Deterministic runs use probability 1. The profiles change both travel activities:

| Profile | Travel duration | Energy rate | Collection |
| --- | ---: | ---: | --- |
| A | 3 | −2 | duration 2, rate −1 |
| B | 4 | −1 | duration 2, rate −1 |
| C | 3 | −0.75 | duration 2, rate −1 |

All profiles retain energy bounds [0,18] for both initial energies. The manifest records the base hash, variant hashes, and all changed model parameters. Structural comparison covers places, transitions, arc endpoints/weights/types, guards, failure destinations, and resource names; a negative test changes an arc destination.

Reports are written below `generated/sample-return/results/campaign`. Serve this directory to load full run records in HTML:

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory generated/sample-return/results/campaign
```

Open `http://127.0.0.1:8000/index.html`. Scenario aggregates mix the two energies; use grouped statistics or individual records for configuration-specific conclusions. A `terminated` record is not automatically a resource blockage. In this example, inspect Collected, Delivered, Failed, and energy to establish why Return did not start.

To prepare the **separate full 6,000-trial experiment**, explicitly request:

```bash
python examples/sample_return/prepare.py --output generated/sample-return-full --runs 1000
rapn-campaign --config generated/sample-return-full/campaign.yaml
```

The quick demonstration does not reproduce the full experiment's frequencies. Seeds and final markings are saved in each scenario's `summary.json`.

## Fixed distance, variable speed

Validation also generates nine deterministic speed models. Each travel leg has distance 3, duration `3 / speed`, and rate `-(1 + 2 * speed**2)`. Collection still takes 2 and costs 2. Bounds are [0,30]. Duration and rate are derived together from one speed, not independently swept.

At initial energy 24, speed 1 delivers at time 8 with 4 remaining; speed 1.5 delivers at time 6 with zero; speed 2 cannot return and retains 8.5. For a deadline of 6, only speed 1.5 delivers on time. A positive final-reserve requirement would exclude it too. This is a separate illustrative exercise, not the SoftwareX campaign or a calibrated robot model.
