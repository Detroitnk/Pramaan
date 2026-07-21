"""Unit tests for the ScanHistoryEntry model."""

from __future__ import annotations

from app.models.history import ScanHistoryEntry


class TestScanHistoryEntry:
    def test_default_values(self):
        entry = ScanHistoryEntry(session_id="abc123", folder="/evidence")
        assert entry.session_id == "abc123"
        assert entry.folder == "/evidence"
        assert entry.algorithms == []
        assert entry.timestamp == ""
        assert entry.total_files == 0
        assert entry.files_hashed == 0
        assert entry.errors == 0
        assert entry.elapsed_seconds == 0.0
        assert not entry.has_saved_results

    def test_full_construction(self):
        entry = ScanHistoryEntry(
            session_id="xyz789",
            folder="C:/Evidence",
            algorithms=["SHA256", "MD5"],
            timestamp="2026-07-10T00:00:00Z",
            total_files=100,
            files_hashed=98,
            errors=2,
            elapsed_seconds=3.5,
            has_saved_results=True,
        )
        assert entry.algorithms == ["SHA256", "MD5"]
        assert entry.total_files == 100
        assert entry.files_hashed == 98
        assert entry.errors == 2
        assert entry.elapsed_seconds == 3.5
        assert entry.has_saved_results

    def test_frozen(self):
        entry = ScanHistoryEntry(session_id="a", folder="/x")
        import dataclasses

        assert dataclasses.is_dataclass(entry)
        # ScanHistoryEntry is frozen=True; should not allow assignment.
        try:
            entry.folder = "/y"  # type: ignore[misc]
            assert False, "Should have raised FrozenInstanceError"
        except (AttributeError, dataclasses.FrozenInstanceError):
            pass
