"""Resolve bundled resources in source and PyInstaller builds."""
from __future__ import annotations
import sys
from pathlib import Path


def resource_path(relative_path: str) -> Path:
    """Return an absolute path to a resource in dev, one-folder, or one-file builds."""
    relative = Path(relative_path)
    if relative.is_absolute():
        return relative
    candidates = []
    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root:
        candidates.append(Path(bundle_root) / relative)
    candidates.append(Path(__file__).resolve().parent / relative)
    candidates.append(Path.cwd() / relative)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    # Return the canonical first candidate so callers can show a useful missing-file path.
    return candidates[0]
