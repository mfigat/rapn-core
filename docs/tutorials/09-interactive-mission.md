# Will your robot finish the mission?

A five-minute guide to task execution, time and resource admission.
No installation is needed for the interactive guide. JavaScript replays results
computed by RAPN Core; it does not simulate a second implementation of RAPN.

[Open the lab in a full browser tab](../assets/interactive/index.html?lesson=mission){ .md-button }

<iframe src="../../assets/interactive/index.html?lesson=mission" title="Will your robot finish the mission?" style="width:100%;height:1250px;border:1px solid #8a9c9c;border-radius:12px" loading="lazy"></iframe>

## Run the same inputs locally

[Download the complete bundle](../assets/interactive/tutorial-inputs.zip) and extract
it into a new directory. Activate the environment where RAPN Core is installed,
then run from that extracted directory:

```bash
rapn models/mission-18.yaml --steps 100 --output-dir results/sufficient --save-trace --no-save-html-analysis
rapn models/mission-10.yaml --steps 100 --output-dir results/limited --save-trace --no-save-html-analysis
```

With 18 units the robot delivers one sample after 8 s, with 4 energy units left.
With 10 units it stops after collection at 5 s, with 2 units left. Return needs
6 units and cannot start. This is normal admission control, not a numerical error.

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
