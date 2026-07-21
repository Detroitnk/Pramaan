"""Clean build artifacts for FolderHash Desktop.

Removes PyInstaller output (``dist/``, ``build/output/``), Python caches,
coverage data, and temporary files so the next build starts fresh.

Usage:
    python clean.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

#: Directories to remove entirely.
DIRS_TO_REMOVE: tuple[str, ...] = (
    "dist",
    "build/output",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "htmlcov",
)

#: Glob patterns for files to remove from the project tree.
FILE_PATTERNS: tuple[str, ...] = (
    "**/__pycache__",
    "**/*.pyc",
    "**/*.pyo",
    ".coverage",
)


def _remove_dir(path: Path) -> None:
    """Remove a directory tree (best effort)."""
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
        print(f"  removed {path.relative_to(PROJECT_ROOT)}")


def _remove_file(path: Path) -> None:
    """Remove a single file (best effort)."""
    if path.is_file():
        path.unlink(missing_ok=True)
        print(f"  removed {path.relative_to(PROJECT_ROOT)}")


def clean() -> None:
    """Remove all build artifacts."""
    print("[clean] Cleaning build artifacts...")

    for rel in DIRS_TO_REMOVE:
        _remove_dir(PROJECT_ROOT / rel)

    for pattern in FILE_PATTERNS:
        for match in PROJECT_ROOT.glob(pattern):
            if match.is_dir():
                _remove_dir(match)
            elif match.is_file():
                _remove_file(match)

    print("[clean] Done.")


if __name__ == "__main__":
    clean()
    sys.exit(0)
