from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def _format_dict_inline(data: dict[str, Any] | None) -> str:
    if not data:
        return "-"
    return ", ".join(f"{key}: {value}" for key, value in data.items())


def _format_marking_table(marking: dict[str, Any]) -> str:
    lines = [
        "| place / variable | value |",
        "|---|---:|",
    ]

    for name, value in marking.items():
        lines.append(f"| `{name}` | {value} |")

    return "\n".join(lines)


def _format_transitions_table(transitions: list[dict[str, Any]]) -> str:
    lines = [
        "| transition | duration | priority | inputs | outputs | inhibitors |",
        "|---|---:|---:|---|---|---|",
    ]

    for t in transitions:
        name = t.get("name", "-")
        duration = t.get("duration", "-")
        priority = t.get("priority", "-")

        inputs = _format_dict_inline(t.get("input_arcs") or t.get("inputs"))
        outputs = _format_dict_inline(t.get("output_arcs") or t.get("outputs"))
        inhibitors = _format_dict_inline(t.get("inhibitor_arcs"))

        lines.append(
            f"| `{name}` | {duration} | {priority} | {inputs} | {outputs} | {inhibitors} |"
        )

    return "\n".join(lines)


def _format_mechanism_details(model: dict[str, Any]) -> str:
    sections = [
        "These declarations are extracted from the model. They are not proof that every "
        "mechanism or stochastic branch was exercised in a run. Included subnetworks "
        "are referenced below and are not flattened into the counts above."
    ]
    declarations = {key: model[key] for key in ("resource_places", "includes") if key in model}
    if declarations:
        sections.append(
            "```yaml\n" + yaml.safe_dump(declarations, sort_keys=False).rstrip() + "\n```"
        )
    basic = {
        "name",
        "duration",
        "priority",
        "input_arcs",
        "inputs",
        "output_arcs",
        "outputs",
        "inhibitor_arcs",
    }
    for transition in model.get("transitions", []):
        details = {key: value for key, value in transition.items() if key not in basic}
        if details:
            sections.append("### " + str(transition.get("name", "unnamed transition")))
            sections.append(
                "```yaml\n" + yaml.safe_dump(details, sort_keys=False).rstrip() + "\n```"
            )
    if len(sections) == 1:
        sections.append("No additional transition mechanisms are declared in this file.")
    return "\n\n".join(sections)


def generate_model_markdown(model_path: str | Path, output_path: str | Path) -> Path:
    model_path = Path(model_path)
    output_path = Path(output_path)

    with open(model_path, encoding="utf-8") as f:
        model = yaml.safe_load(f)

    metadata = model.get("metadata", {})
    marking = model.get("marking", {})
    transitions = model.get("transitions", [])

    name = metadata.get("name", model_path.stem)
    description = metadata.get("description", "")

    num_places = len(marking)
    num_transitions = len(transitions)

    has_failed = "Failed" in marking
    has_done = "Done" in marking

    content = f"""# Model: {name}

## Description

{description if description else "_No description provided._"}

## Summary

- Number of places: {num_places}
- Number of transitions: {num_transitions}
- Has Done place: {"yes" if has_done else "no"}
- Has Failed place: {"yes" if has_failed else "no"}

## Simulation settings

- `delta_t`: {model.get("delta_t", "-")}
- `selection_policy`: {model.get("selection_policy", "-")}
- `allow_multiple_instances_of_same_transition`: {model.get("allow_multiple_instances_of_same_transition", "-")}

## Initial marking

{_format_marking_table(marking)}

## Transitions

{_format_transitions_table(transitions)}

## Resource, failure and action declarations

{_format_mechanism_details(model)}

## Visualization

To generate diagrams, run:

```bash
rapn-draw net.yaml
```
Then see:
- [net_initial.svg](generated/net_initial.svg) -- initial structure 
- [net_final.svg](generated/net_final.svg) -- final state (if simulated)

## Notes

This file was generated automatically from:
{model_path.name}
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content)

    return output_path
