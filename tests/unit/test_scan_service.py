"""Unit tests for the scan service (non-threaded parts)."""

from __future__ import annotations

from app.services.event_bus import EventBus
from app.services.scan_service import DesktopScanService, calculate_eta


def test_get_algorithm_names_matches_engine():
    service = DesktopScanService(EventBus())
    names = service.get_algorithm_names()
    assert "SHA256" in names and "MD5" in names
    assert len(names) == 14  # 14 algorithms per the engine registry


def test_calculate_eta_unknown_when_no_progress():
    assert calculate_eta(0, 100, 0.0) == -1.0
    assert calculate_eta(0, 100, 5.0) == -1.0


def test_calculate_eta_estimates():
    # 10 files in 5s -> 2 files/s; 90 remaining -> 45s
    eta = calculate_eta(10, 100, 5.0)
    assert abs(eta - 45.0) < 0.001


def test_unknown_algorithm_raises_before_thread():
    import pytest
    from folderhash.exceptions import AlgorithmNotFoundError

    service = DesktopScanService(EventBus())
    with pytest.raises(AlgorithmNotFoundError):
        service.start_scan("/tmp", ["NOPE"])


def _run_worker_sync(session):
    """Drive a ScanWorker's scan/hash pipeline synchronously (no thread)."""
    import time

    from app.services.scan_worker import ScanWorker
    from folderhash.algorithms import build_default_registry

    registry = build_default_registry()
    algorithms = [registry.get(name) for name in session.algorithms]
    worker = ScanWorker(session, algorithms, EventBus())
    worker._started_at = time.perf_counter()
    worker._run_impl()
    return session


def test_scan_single_file(tmp_path):
    """SCAN-001: a single file target yields exactly one hashed record."""
    from app.models.scan_session import ScanSession

    target = tmp_path / "hello.txt"
    target.write_text("single file scan", encoding="utf-8")

    session = ScanSession(folder=str(target), algorithms=["SHA256"])
    _run_worker_sync(session)

    assert session.total_files == 1
    assert len(session.results) == 1
    result = session.results[0]
    assert result.record.relative_path.name == "hello.txt"
    assert session.summary.files_hashed == 1
    assert session.summary.folders_scanned == 0


def test_scan_folder_still_works(tmp_path):
    """Regression: folder scanning behaviour is unchanged after SCAN-001."""
    from app.models.scan_session import ScanSession

    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.txt").write_text("c", encoding="utf-8")

    session = ScanSession(folder=str(tmp_path), algorithms=["SHA256"])
    _run_worker_sync(session)

    assert session.summary.files_hashed == 3
    assert session.summary.folders_scanned >= 2


def test_validate_scan_target_accepts_file_and_folder(tmp_path):
    from app.utils import validators

    f = tmp_path / "file.txt"
    f.write_text("x", encoding="utf-8")

    assert validators.validate_scan_target(str(f)) == f.resolve()
    assert validators.validate_scan_target(str(tmp_path)) == tmp_path.resolve()

    import pytest

    with pytest.raises(validators.ValidationError):
        validators.validate_scan_target(str(tmp_path / "missing"))
