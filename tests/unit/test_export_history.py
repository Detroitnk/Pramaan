"""Unit tests for ExportHistoryService."""

from __future__ import annotations

import json
import os
from pathlib import Path
import pytest

from app.models.export_history import ExportHistoryEntry
from app.services.export.contracts import ExportFormat, ExportSource
from app.services.export_history_service import ExportHistoryService
from app.platform import paths


@pytest.fixture
def temp_history_file(tmp_path, monkeypatch):
    """Point history file to a temporary location."""
    file_path = tmp_path / "export_history.json"
    monkeypatch.setattr(paths, "export_history_file", lambda: file_path)
    return file_path


def test_export_history_save_and_load(temp_history_file) -> None:
    service = ExportHistoryService(max_entries=3)
    service.load()
    assert len(service.list_entries()) == 0

    entry1 = ExportHistoryEntry(
        session_id="session1",
        source=ExportSource.ENTIRE_SCAN,
        formats=[ExportFormat.CSV],
        destination=str(temp_history_file.parent),
        filenames=["entire_scan.csv"],
        file_count=10,
    )
    
    entry2 = ExportHistoryEntry(
        session_id="session2",
        source=ExportSource.DUPLICATE_ANALYSIS,
        formats=[ExportFormat.JSON, ExportFormat.HTML],
        destination=str(temp_history_file.parent),
        filenames=["duplicates.json", "duplicates.html"],
        file_count=5,
    )

    # Add first entry
    service.add_entry(entry1)
    assert len(service.list_entries()) == 1
    
    # Reload and check
    service2 = ExportHistoryService()
    service2.load()
    entries = service2.list_entries()
    assert len(entries) == 1
    assert entries[0].session_id == "session1"
    assert entries[0].formats == [ExportFormat.CSV]
    assert entries[0].filenames == ["entire_scan.csv"]

    # Add second entry (should be first in list)
    service.add_entry(entry2)
    entries = service.list_entries()
    assert len(entries) == 2
    assert entries[0].session_id == "session2"
    assert entries[1].session_id == "session1"

    # Verify reload of multiple entries
    service3 = ExportHistoryService()
    service3.load()
    assert len(service3.list_entries()) == 2


def test_export_history_limit(temp_history_file) -> None:
    service = ExportHistoryService(max_entries=2)
    
    e1 = ExportHistoryEntry("s1", ExportSource.ENTIRE_SCAN, [ExportFormat.CSV], "dest", ["f1"], 1)
    e2 = ExportHistoryEntry("s2", ExportSource.ENTIRE_SCAN, [ExportFormat.CSV], "dest", ["f2"], 1)
    e3 = ExportHistoryEntry("s3", ExportSource.ENTIRE_SCAN, [ExportFormat.CSV], "dest", ["f3"], 1)

    service.add_entry(e1)
    service.add_entry(e2)
    service.add_entry(e3)

    entries = service.list_entries()
    assert len(entries) == 2
    assert entries[0].session_id == "s3"
    assert entries[1].session_id == "s2"


def test_export_history_clear(temp_history_file) -> None:
    service = ExportHistoryService()
    e1 = ExportHistoryEntry("s1", ExportSource.ENTIRE_SCAN, [ExportFormat.CSV], "dest", ["f1"], 1)
    service.add_entry(e1)
    assert len(service.list_entries()) == 1
    assert temp_history_file.exists()

    service.clear()
    assert len(service.list_entries()) == 0
    
    # Check that disk file is cleared (stores empty list)
    with open(temp_history_file, "r") as f:
        data = json.load(f)
    assert data == []
