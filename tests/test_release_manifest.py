"""Release identity must distinguish dirty sources and actual archive bytes."""

import importlib.util
import io
import json
import subprocess
import tarfile
import zipfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/validation/generate_release_manifest.py"
spec = importlib.util.spec_from_file_location("release_manifest", SCRIPT)
manifest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manifest)


@pytest.fixture
def repository(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "pyproject.toml").write_text('[project]\nname = "rapn-core"\nversion = "0.2.0"\n')
    (root / "module.py").write_text("VALUE = 1\n")
    (root / ".gitignore").write_text("ignored/\n")
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "Fixture",
        ],
        check=True,
    )
    return root


def archives(tmp_path, version="0.2.0"):
    metadata = f"Name: rapn-core\nVersion: {version}\n".encode()
    wheel = tmp_path / "package.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("rapn_core.dist-info/METADATA", metadata)
    sdist = tmp_path / "package.tar.gz"
    with tarfile.open(sdist, "w:gz") as archive:
        info = tarfile.TarInfo("rapn_core/PKG-INFO")
        info.size = len(metadata)
        archive.addfile(info, io.BytesIO(metadata))
    return wheel, sdist


def test_source_digest_tracks_changes_deletions_new_files_and_ignores_outputs(repository):
    baseline = manifest.source_identity(repository)
    assert baseline["dirty"] is False
    (repository / "ignored").mkdir()
    (repository / "ignored/run.log").write_text("ignored result")
    assert manifest.source_identity(repository) == baseline
    (repository / "module.py").write_text("VALUE = 2\n")
    changed = manifest.source_identity(repository)
    assert changed["dirty"] is True
    assert changed["git_commit"] == baseline["git_commit"]
    assert changed["source_sha256"] != baseline["source_sha256"]
    (repository / "module.py").unlink()
    deleted = manifest.source_identity(repository)
    assert deleted["source_sha256"] != changed["source_sha256"]
    assert {"path": "module.py", "kind": "deleted"} in deleted["files"]
    (repository / "new.py").write_text("NEW = True\n")
    assert manifest.source_identity(repository)["source_sha256"] != deleted["source_sha256"]


def test_symlinks_hash_link_target_not_external_contents(repository, tmp_path):
    outside = tmp_path / "outside"
    outside.write_text("private contents are not followed")
    (repository / "link").symlink_to(outside)
    first = manifest.source_identity(repository)
    outside.write_text("changed")
    assert manifest.source_identity(repository) == first
    item = next(item for item in first["files"] if item["path"] == "link")
    assert item["kind"] == "symlink"


def test_records_archives_validation_and_null_dois(repository, tmp_path):
    wheel, sdist = archives(tmp_path)
    evidence = tmp_path / "validation.json"
    evidence.write_text('{"passed": true}')
    output = tmp_path / "manifest.json"
    manifest.main(
        [
            "--root",
            str(repository),
            "--output",
            str(output),
            "--wheel",
            str(wheel),
            "--sdist",
            str(sdist),
            "--validation",
            str(evidence),
        ]
    )
    result = json.loads(output.read_text())
    assert result["core"]["version_doi"] is result["core"]["concept_doi"] is None
    assert result["core"]["archives"]["wheel"]["sha256"] == manifest.sha256(wheel)
    assert result["core"]["archives"]["sdist"]["sha256"] == manifest.sha256(sdist)
    assert result["validation_artifacts"][0]["sha256"] == manifest.sha256(evidence)
    before = manifest.distribution(wheel, "wheel", "0.2.0")["sha256"]
    with zipfile.ZipFile(wheel, "a") as archive:
        archive.writestr("changed.py", "VALUE = 2")
    assert manifest.distribution(wheel, "wheel", "0.2.0")["sha256"] != before


@pytest.mark.parametrize("kind", ["wheel", "sdist"])
def test_wrong_archive_version_rejected(tmp_path, kind):
    wheel, sdist = archives(tmp_path, version="0.1.0")
    with pytest.raises(ValueError, match="identity differs"):
        manifest.distribution(wheel if kind == "wheel" else sdist, kind, "0.2.0")


def test_output_cannot_overwrite_or_hash_itself(repository, tmp_path):
    with pytest.raises(SystemExit):
        manifest.main(["--root", str(repository), "--output", str(repository / "manifest.json")])
    output = tmp_path / "existing.json"
    output.write_text("preserved")
    with pytest.raises(SystemExit):
        manifest.main(["--root", str(repository), "--output", str(output)])
    assert output.read_text() == "preserved"
