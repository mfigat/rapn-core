#!/usr/bin/env python3
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

import yaml

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def _nav_files(node: Any) -> list[str]:
    files: list[str] = []
    if isinstance(node, str):
        files.append(node)
    elif isinstance(node, list):
        for item in node:
            files.extend(_nav_files(item))
    elif isinstance(node, dict):
        for value in node.values():
            files.extend(_nav_files(value))
    return files


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    config_path = root / "mkdocs.yml"
    docs_dir = root / "docs"

    config = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(config, dict):
        raise SystemExit("mkdocs.yml must contain a mapping")

    missing: list[str] = []
    for relative in _nav_files(config.get("nav", [])):
        path = docs_dir / relative
        if not path.is_file():
            missing.append(f"mkdocs nav: {relative}")

    markdown_files = [root / "README.md", *docs_dir.rglob("*.md"), *root.glob("*.md")]
    markdown_files += list((root / "examples").rglob("*.md"))

    seen: set[Path] = set()
    for markdown in markdown_files:
        if markdown in seen or not markdown.is_file():
            continue
        seen.add(markdown)
        text = markdown.read_text(encoding="utf-8")
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            relative = unquote(urlsplit(target).path)
            if not relative:
                continue
            destination = (markdown.parent / relative).resolve()
            if not destination.exists():
                missing.append(f"{markdown.relative_to(root)} -> {target}")

    if missing:
        print("Documentation check: FAIL")
        for item in missing:
            print(f"  missing: {item}")
        return 1

    print(
        f"Documentation check: PASS ({len(_nav_files(config.get('nav', [])))} nav pages, "
        f"{len(seen)} Markdown files)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
