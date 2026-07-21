"""Unit tests for HistoryService.update_limit (SET-001)."""

from __future__ import annotations

from app.models.history import ScanHistoryEntry
from app.services.history_service import HistoryService


def _service_with_entries(count: int, max_recent: int) -> HistoryService:
    service = HistoryService(max_recent=max_recent)
    # Populate directly and stub persistence/notification to avoid disk I/O.
    service._recent = [
        ScanHistoryEntry(session_id=str(i), folder=f"/f{i}") for i in range(count)
    ]
    service._save_recent = lambda: None  # type: ignore[method-assign]
    service._notify = lambda: None  # type: ignore[method-assign]
    return service


def test_update_limit_trims_excess_entries():
    service = _service_with_entries(count=10, max_recent=50)
    service.update_limit(3)
    assert service._max_recent == 3
    assert len(service._recent) == 3


def test_update_limit_no_trim_when_within_limit():
    service = _service_with_entries(count=2, max_recent=50)
    service.update_limit(5)
    assert service._max_recent == 5
    assert len(service._recent) == 2


def test_update_limit_clamps_to_minimum_one():
    service = _service_with_entries(count=4, max_recent=50)
    service.update_limit(0)
    assert service._max_recent == 1
    assert len(service._recent) == 1


def test_update_limit_noop_when_unchanged():
    service = _service_with_entries(count=4, max_recent=4)
    service.update_limit(4)
    assert service._max_recent == 4
    assert len(service._recent) == 4
