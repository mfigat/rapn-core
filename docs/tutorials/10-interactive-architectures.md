# Which architecture should you choose?

A seven-step guide to architecture comparisons and uncertainty.
No installation is needed for the interactive guide. JavaScript replays results
computed by RAPN Core; it does not simulate a second implementation of RAPN.

[Open the lab in a full browser tab](../assets/interactive/index.html?lesson=architectures){ .md-button }

<iframe src="../../assets/interactive/index.html?lesson=architectures" title="Which architecture should you choose?" style="width:100%;height:1250px;border:1px solid #8a9c9c;border-radius:12px" loading="lazy"></iframe>

## Run the same inputs locally

[Download the complete bundle](../assets/interactive/tutorial-inputs.zip) and extract
it into a new directory. Activate the environment where RAPN Core is installed,
then run from that extracted directory:

```bash
rapn-mc --config mc-battery-10.yaml
rapn-mc --config mc-solar-10.yaml
rapn-mc --config mc-rtg-10.yaml
# Repeat with the corresponding -18.yaml configurations.
```

Each configuration runs 50 trials. Choose new output directories when repeating
experiments to preserve previous results. The download contains the per-run
scientific data used by the page, seeds and input hashes.

These small models are educational examples, **not the RA-L S1–S3 models**.
The solar/RTG designs use prescribed net battery drain; they do not model
weather, charging dynamics, source mass or cost. Duration also varies between
designs. See the in-page assumptions before interpreting a comparison.

The mission contains one sample, so mean delivery and success fraction coincide.
A multi-sample mission is needed to demonstrate partial-delivery utility.
Pointwise Wilson intervals are not tests of differences between architectures.

## Provenance and maintenance

The checked-in recordings are generated from the Python engine by:

```bash
python scripts/validation/build_interactive_tutorials.py
python -m pytest tests/test_interactive_tutorials.py
```

Run those commands from the Core repository with development dependencies installed.
Generation refreshes the tutorial assets, not paper experiments or reference reports.
The JSON records the Core version, Python source hash, input hashes and seeds.
After engine changes, regenerate and review the data before publishing the site.

The embedded guide uses only relative URLs and local HTML/CSS/JavaScript/data.
It works under the GitHub Pages repository prefix and needs no external API.
For local preview follow [the website guide](../pages.md).
