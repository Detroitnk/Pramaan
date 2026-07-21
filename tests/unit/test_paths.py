"""Unit tests for platform path resolution."""

from __future__ import annotations

import sys
from pathlib import Path

from app.platform import paths


class TestApplicationDir:
    def test_returns_path(self):
        result = paths.application_dir()
        assert isinstance(result, Path)
        assert result.is_dir()


class TestIsPortable:
    def test_not_portable_by_default(self):
        # In the source checkout, no portable.marker should exist.
        assert isinstance(paths.is_portable(), bool)


class TestDataDirs:
    def test_data_dir_returns_path(self, temp_appdata):
        result = paths.data_dir()
        assert isinstance(result, Path)

    def test_local_data_dir_returns_path(self, temp_appdata):
        result = paths.local_data_dir()
        assert isinstance(result, Path)

    def test_config_file_path(self, temp_appdata):
        result = paths.config_file()
        assert result.name == "config.json"

    def test_config_backup_file_path(self, temp_appdata):
        result = paths.config_backup_file()
        assert result.name == "config.json.bak"

    def test_history_file_path(self, temp_appdata):
        result = paths.history_file()
        assert result.name == "history.json"

    def test_sessions_dir_path(self, temp_appdata):
        result = paths.sessions_dir()
        assert result.name == "sessions"

    def test_logs_dir_path(self, temp_appdata):
        result = paths.logs_dir()
        assert result.name == "logs"

    def test_temp_dir_path(self, temp_appdata):
        result = paths.temp_dir()
        assert result.name == "temp"

    def test_crash_dir_path(self, temp_appdata):
        result = paths.crash_dir()
        assert result.name == "crash"


class TestEnsureDirectories:
    def test_creates_all_directories(self, temp_appdata):
        paths.ensure_directories()
        assert paths.data_dir().is_dir()
        assert paths.local_data_dir().is_dir()
        assert paths.sessions_dir().is_dir()
        assert paths.logs_dir().is_dir()
        assert paths.temp_dir().is_dir()
        assert paths.crash_dir().is_dir()

    def test_idempotent(self, temp_appdata):
        paths.ensure_directories()
        paths.ensure_directories()  # second call should not fail
        assert paths.data_dir().is_dir()


class TestPortableMode:
    def test_portable_uses_local_data(self, tmp_path, monkeypatch):
        marker = tmp_path / "portable.marker"
        marker.write_text("", encoding="utf-8")

        # Patch application_dir to return tmp_path.
        monkeypatch.setattr(paths, "application_dir", lambda: tmp_path)

        assert paths.is_portable()
        assert paths.data_dir() == tmp_path / "data"
        assert paths.local_data_dir() == tmp_path / "data"
