#!/usr/bin/env python3
"""Copy the existing architecture example into a new standalone working directory."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from rapn.docs.model_doc import generate_model_markdown


def create_project(destination: Path) -> Path:
    root = Path(__file__).resolve().parents[2]
    example = root / "examples/campaign/01_architecture_comparison"
    sources = [
        example / name for name in ("net.yaml", "run.yaml", "mc.yaml", "campaign.yaml", "README.md")
    ]
    sources.append(root / "LICENSE")
    destination = destination.expanduser().absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Path already exists; choose a new directory: {destination}")
    for source in sources:
        if not source.is_file():
            raise FileNotFoundError(f"Required example file is missing: {source}")
    destination.mkdir(parents=True, exist_ok=False)
    for source in sources:
        shutil.copyfile(source, destination / source.name)
    generate_model_markdown(destination / "net.yaml", destination / "MODEL.md")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path", type=Path, help="New directory for models, configurations and results"
    )
    args = parser.parse_args()
    try:
        project = create_project(args.path)
    except OSError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Created campaign project: {project}")
    print("Open README.md in that directory for the step-by-step instructions.")
    print("From the new directory, run:")
    print("  rapn --config run.yaml")
    print("  rapn-mc --config mc.yaml")
    print("  rapn-campaign --config campaign.yaml")


if __name__ == "__main__":
    main()
