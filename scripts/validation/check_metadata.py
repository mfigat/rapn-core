#!/usr/bin/env python3
"""Validate CFF and the supported Zenodo fields without creating a deposit."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml
from cffconvert import Citation


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def main() -> None:
    root = next(p for p in Path(__file__).resolve().parents if (p / ".zenodo.json").is_file())
    Citation((root / "CITATION.cff").read_text()).validate()
    cff = yaml.safe_load((root / "CITATION.cff").read_text())
    zenodo = json.loads((root / ".zenodo.json").read_text())
    require(cff["type"] == zenodo["upload_type"] == "software", "Artifact must be software")
    require(cff["title"] == zenodo["title"], "Software titles differ")
    require(cff["version"] == zenodo["version"], "Software versions differ")
    require(cff["license"].lower() == zenodo["license"] == "mit", "License mismatch")
    require(zenodo["access_right"] == "open", "Expected open software metadata")
    require(
        isinstance(zenodo["description"], str) and bool(zenodo["description"]),
        "Missing description",
    )
    require(zenodo["language"] == "eng", "Expected English metadata")
    require(all(isinstance(k, str) and k for k in zenodo["keywords"]), "Invalid keywords")
    creators = zenodo["creators"]
    require(len(creators) == len(cff["authors"]), "Software creator lists differ")
    for creator, author in zip(creators, cff["authors"], strict=True):
        require(
            creator["name"] == f"{author['family-names']}, {author['given-names']}",
            "Creator mismatch",
        )
        require(creator.get("affiliation") == author.get("affiliation"), "Affiliations differ")
        require(
            creator.get("orcid") == author.get("orcid", "").removeprefix("https://orcid.org/"),
            "ORCIDs differ",
        )
        require(
            bool(re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", creator["orcid"])), "Invalid ORCID"
        )
    paper = cff["preferred-citation"]
    require(paper["type"] == "article", "Preferred citation must remain the paper")
    require(paper["doi"] == "10.1109/LRA.2026.3754631", "Unexpected preferred DOI")
    require(
        cff.get("doi") != paper["doi"] and zenodo.get("doi") != paper["doi"],
        "Paper DOI used for software",
    )
    require(
        any(
            r["relation"] == "isSupplementTo"
            and r["identifier"] == "https://doi.org/" + paper["doi"]
            and r["resource_type"] == "publication-article"
            for r in zenodo["related_identifiers"]
        ),
        "Missing article relation",
    )
    for relation in zenodo["related_identifiers"]:
        require(
            isinstance(relation["identifier"], str)
            and relation["identifier"].startswith("https://"),
            "Invalid related URL",
        )
        require(
            relation["relation"] in {"isSupplementTo", "requires"}, "Review new relation semantics"
        )
        require(
            relation["resource_type"] in {"software", "publication-article"},
            "Review new resource type",
        )
    manifest_path = root / "release/release-inputs.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        require(cff["version"] == manifest["companion_version"], "Manifest version mismatch")
        require(
            bool(re.fullmatch(r"[0-9a-f]{40}", manifest["core"]["git_commit"])),
            "Core needs an exact commit",
        )
        require(
            cff["references"][0]["version"] == manifest["core"]["version"], "Core versions differ"
        )
        for checksum in manifest["core"]["archives"].values():
            require(bool(re.fullmatch(r"[0-9a-f]{64}", checksum)), "Invalid archive checksum")
    else:
        version = re.search(
            r'^version = "([^"]+)"', (root / "pyproject.toml").read_text(), re.MULTILINE
        )
        require(version is not None and version[1] == cff["version"], "Package version mismatch")
    print("Metadata: PASS (CFF schema; Zenodo field and cross-file consistency checks)")
    print("Live Zenodo ingestion and institutional release rights require owner review.")


if __name__ == "__main__":
    main()
