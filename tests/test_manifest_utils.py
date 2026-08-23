"""Tests for public manifest path normalization."""

from pathlib import Path

from scripts.manifest_utils import portable_manifest_path


def test_portable_manifest_path_uses_repository_relative_paths(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    artifact = project_root / "results" / "candidate" / "manifest.json"

    assert portable_manifest_path(artifact, project_root, "ARTIFACT") == "results/candidate/manifest.json"


def test_portable_manifest_path_redacts_external_machine_paths(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    external_data = tmp_path / "vendor" / "daily-bars"

    assert portable_manifest_path(external_data, project_root, "TDX_ROOT") == "<TDX_ROOT>"
