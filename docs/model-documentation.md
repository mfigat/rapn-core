# Generated model documentation

`rapn-doc` produces a compact Markdown summary directly from a RAPN YAML model.
It is useful for code review, experiment records, and generated template
projects.

```bash
rapn-doc net.yaml --output MODEL.md
```

`rapn-init` runs the same generator automatically, so a newly created template
project includes `MODEL.md` alongside `net.yaml`, `run.yaml`, and `mc.yaml`.

The generated page summarizes model metadata, simulation settings, initial
marking, resource places, and transitions. Treat it as a generated artifact:
when the model changes, regenerate it rather than editing the summary by hand.

For the hand-authored YAML reference, see [RAPN YAML model format](model-format.md).
