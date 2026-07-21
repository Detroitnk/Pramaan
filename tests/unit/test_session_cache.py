"""Unit tests for SessionCacheService."""

from __future__ import annotations

import pytest

from app.models.scan_session import ScanSession
from app.services.session_cache_service import SessionCacheService

@pytest.fixture(autouse=True)
def mock_cache_path(tmp_path, monkeypatch):
    monkeypatch.setattr("app.platform.paths.sessions_cache_file", lambda: tmp_path / "test_cache.pkl")


def test_session_cache_basic_operations() -> None:
    cache = SessionCacheService(max_sessions=3)
    
    s1 = ScanSession(folder="C:/folder1", algorithms=["MD5"])
    s2 = ScanSession(folder="C:/folder2", algorithms=["SHA256"])
    s3 = ScanSession(folder="C:/folder3", algorithms=["SHA1"])
    s4 = ScanSession(folder="C:/folder4", algorithms=["SHA512"])

    # Verify initial empty state
    assert len(cache.list_sessions()) == 0
    assert cache.get_session(s1.session_id) is None

    # Add first session
    cache.add_session(s1)
    assert len(cache.list_sessions()) == 1
    assert cache.get_session(s1.session_id) == s1

    # Add second session (newest should be first in list)
    cache.add_session(s2)
    sessions = cache.list_sessions()
    assert len(sessions) == 2
    assert sessions[0] == s2
    assert sessions[1] == s1

    # Add third session
    cache.add_session(s3)
    assert len(cache.list_sessions()) == 3

    # Add fourth session (first one should be evicted since capacity is 3)
    cache.add_session(s4)
    sessions = cache.list_sessions()
    assert len(sessions) == 3
    assert sessions[0] == s4
    assert sessions[1] == s3
    assert sessions[2] == s2
    assert cache.get_session(s1.session_id) is None  # evicted
    assert cache.get_session(s2.session_id) == s2


def test_session_cache_update_and_move_to_front() -> None:
    cache = SessionCacheService(max_sessions=3)
    s1 = ScanSession(folder="C:/folder1", algorithms=["MD5"])
    s2 = ScanSession(folder="C:/folder2", algorithms=["SHA256"])
    s3 = ScanSession(folder="C:/folder3", algorithms=["SHA1"])

    cache.add_session(s1)
    cache.add_session(s2)
    cache.add_session(s3)

    # Order is [s3, s2, s1]
    assert cache.list_sessions() == [s3, s2, s1]

    # Re-adding/updating s1 should move it to front
    cache.add_session(s1)
    assert cache.list_sessions() == [s1, s3, s2]


def test_session_cache_memory_eviction() -> None:
    """SET-004: a byte budget evicts oldest sessions but keeps the newest."""
    import pickle

    from folderhash.models import FileRecord, FileStatus, HashResult

    def _big_session(tag: str) -> ScanSession:
        s = ScanSession(folder=f"C:/{tag}", algorithms=["SHA256"])
        for i in range(200):
            rec = FileRecord(
                path=__import__("pathlib").Path(f"C:/{tag}/f{i}"),
                relative_path=__import__("pathlib").Path(f"f{i}"),
                size=i,
            )
            s.add_result(
                HashResult(record=rec, status=FileStatus.HASHED, digests={"SHA256": "a" * 64}),
                i,
            )
        return s

    per_session = len(pickle.dumps(_big_session("probe")))

    cache = SessionCacheService(max_sessions=100, max_cache_mb=0)
    # Budget for roughly two sessions.
    cache._max_cache_bytes = int(2.5 * per_session)

    for t in range(5):
        cache.add_session(_big_session(str(t)))

    kept = cache.list_sessions()
    # Fits ~2 sessions, always keeps the newest first.
    assert 1 <= len(kept) <= 3
    assert kept[0].folder == "C:/4"
    assert sum(cache._sizes.values()) <= cache._max_cache_bytes


def test_session_cache_update_limits_evicts() -> None:
    """SET-004: tightening the count limit at runtime evicts immediately."""
    cache = SessionCacheService(max_sessions=5)
    for i in range(4):
        cache.add_session(ScanSession(folder=f"C:/folder{i}", algorithms=["MD5"]))
    assert len(cache.list_sessions()) == 4

    cache.update_limits(max_sessions=2)
    kept = cache.list_sessions()
    assert len(kept) == 2
    assert kept[0].folder == "C:/folder3"  # newest retained


def test_session_cache_clear() -> None:
    cache = SessionCacheService()
    s1 = ScanSession(folder="C:/folder1", algorithms=["MD5"])
    cache.add_session(s1)
    assert len(cache.list_sessions()) == 1
    
    cache.clear()
    assert len(cache.list_sessions()) == 0
