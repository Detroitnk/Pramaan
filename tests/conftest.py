"""Shared test fixtures.

Ensures the CLI engine and app package are importable, and redirects all
application data (config, logs) into a temporary directory so tests never touch
the developer's real ``%APPDATA%``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Make the project root (and thus the bundled engine + app package) importable.
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


@pytest.fixture()
def temp_appdata(tmp_path, monkeypatch):
    """Point all app data directories at a temp folder for the test."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    return tmp_path


@pytest.fixture()
def sample_tree(tmp_path):
    """Create a small folder tree with known content and return its path."""
    root = tmp_path / "evidence"
    files = {
        "readme.txt": b"hello world",
        "sub/data.bin": bytes(range(256)) * 8,
        "sub/deep/notes.log": b"line\n" * 32,
    }
    for rel, content in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
    return root
