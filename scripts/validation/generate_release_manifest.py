#!/usr/bin/env python3
"""Record exact working sources, distribution archives and validation evidence.

This records identity, not proof that validation succeeded. Output must be
outside the checkout to avoid self-referential hashes. No network or publishing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tarfile
import zipfile
from datetime import datetime, timezone
from email.parser import Parser
from pathlib import Path


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args])


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_identity(root: Path) -> dict:
    root = root.resolve()
    names = sorted(
        set(git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0"))
        - {b""}
    )
    files = []
    for raw in names:
        name = os.fsdecode(raw)
        path = root / name
        item = {"path": name}
        if path.is_symlink():
            target = os.readlink(path)
            item.update(
                kind="symlink",
                target=target,
                sha256=hashlib.sha256(os.fsencode(target)).hexdigest(),
            )
        elif path.is_file():
            item.update(
                kind="file", executable=bool(path.stat().st_mode & 0o111), sha256=sha256(path)
            )
        elif not path.exists():
            item["kind"] = "deleted"
        else:
            raise ValueError(f"Unsupported source entry (submodule or directory): {name}")
        files.append(item)
    canonical = json.dumps(files, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()
    return {
        "git_commit": git(root, "rev-parse", "HEAD").decode().strip(),
        "dirty": bool(git(root, "status", "--porcelain", "--untracked-files=all").strip()),
        "source_sha256": hashlib.sha256(canonical).hexdigest(),
        "source_digest_policy": "SHA-256 of canonical JSON files list; tracked and nonignored untracked paths, current bytes, executable bits, link targets, and tracked deletions; ignored files excluded",
        "files": files,
    }


def project_version(root: Path) -> str:
    # The package maintains a static quoted PEP 621 version. Reject unsupported
    # dynamic metadata rather than guessing from an installed package.
    content = (root / "pyproject.toml").read_text()
    section = re.search(r"^\[project\]\s*\n(.*?)(?=^\[|\Z)", content, re.M | re.S)
    value = (
        re.search(r"^version\s*=\s*[\"\x27]([^\"\x27]+)[\"\x27]\s*$", section.group(1), re.M)
        if section
        else None
    )
    if not value:
        raise ValueError("A static [project].version is required")
    return value.group(1)


def artifact(path: Path) -> dict:
    return {"filename": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)}


def distribution(path: Path, kind: str, expected_version: str) -> dict:
    if kind == "wheel":
        with zipfile.ZipFile(path) as archive:
            names = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
            if len(names) != 1:
                raise ValueError("Wheel must contain exactly one distribution metadata file")
            text = archive.read(names[0]).decode()
    else:
        with tarfile.open(path) as archive:
            members = [
                member
                for member in archive.getmembers()
                if member.name.endswith("/PKG-INFO") and member.name.count("/") == 1
            ]
            if len(members) != 1:
                raise ValueError("Sdist must contain exactly one top-level PKG-INFO")
            stream = archive.extractfile(members[0])
            if stream is None:
                raise ValueError("Sdist metadata is not a regular file")
            text = stream.read().decode()
    metadata = Parser().parsestr(text)
    normalized = re.sub(r"[-_.]+", "-", metadata.get("Name", "")).lower()
    if normalized != "rapn-core" or metadata.get("Version") != expected_version:
        raise ValueError(f"{kind} identity differs from RAPN Core {expected_version}")
    return {**artifact(path), "package": normalized, "version": metadata["Version"]}


def doi(value: str) -> str:
    value = value.removeprefix("https://doi.org/")
    if not re.fullmatch(r"10\.\d{4,9}/\S+", value):
        raise argparse.ArgumentTypeError("Expected an assigned DOI, not a repository URL")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--sdist", type=Path)
    parser.add_argument("--version-doi", type=doi)
    parser.add_argument("--concept-doi", type=doi)
    parser.add_argument("--companion", type=Path)
    parser.add_argument("--validation", type=Path, action="append", default=[])
    args = parser.parse_args(argv)
    root = args.root.resolve()
    output = args.output.resolve()
    if output.is_relative_to(root):
        parser.error("--output must be outside the source checkout")
    if output.exists():
        parser.error("--output already exists; preserve previous manifests")
    version = project_version(root)
    # Compute source identity before and after archive/evidence reads. This
    # catches ordinary edits during generation, but is not a filesystem lock.
    before = source_identity(root)
    core = {
        "version": version,
        **before,
        "version_doi": args.version_doi,
        "concept_doi": args.concept_doi,
        "archives": {
            "wheel": distribution(args.wheel, "wheel", version) if args.wheel else None,
            "sdist": distribution(args.sdist, "sdist", version) if args.sdist else None,
        },
    }
    validation = [artifact(path) for path in args.validation]
    if len({item["filename"] for item in validation}) != len(validation):
        parser.error("Validation artifacts must have distinct filenames")
    companion = None
    if args.companion:
        companion = source_identity(args.companion)
        record = json.loads((args.companion / "release/release-inputs.json").read_text())
        companion.update(
            version=record["companion_version"],
            version_doi=record.get("companion_version_doi"),
            concept_doi=record.get("companion_concept_doi"),
            recorded_core_commit=record["core"]["git_commit"],
        )
    if before != source_identity(root):
        raise RuntimeError("Source changed while recording manifest; rerun after edits finish")
    manifest = {
        "schema_version": 1,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Local candidate identity; hashes do not attest validation success or archive/source equivalence",
        "core": core,
        "companion": companion,
        "validation_artifacts": validation,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        json.dump(manifest, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(output)


if __name__ == "__main__":
    main()
