"""Helpers for portable, public research manifests."""

from __future__ import annotations

from pathlib import Path


def portable_manifest_path(path: Path, project_root: Path, external_label: str) -> str:
    """Return a repository-relative path or a stable label for external data."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return f"<{external_label}>"
