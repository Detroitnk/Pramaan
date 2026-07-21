"""Unit tests for Phase 1A core verification models."""

import pytest
import pickle
import threading

from app.models.base_session import BaseSession
from app.models.verification_session import (
    VerificationSession,
    VerificationSessionStatus,
    VerificationStatistics,
)
from folderhash.verification.verifier import FileVerifyResult, FileVerifyStatus


def test_base_session_initialization():
    session = BaseSession()
    assert session.session_id is not None
    assert session.status == "pending"
    assert session.started_at == ""
    assert session.completed_at is None
    assert session.error is None
    assert not session.cancellation_requested


def test_base_session_cancellation():
    session = BaseSession()
    assert not session.cancellation_requested
    session.request_cancellation()
    assert session.cancellation_requested


def test_base_session_pickling():
    session = BaseSession()
    session.request_cancellation()
    
    # Simulate caching/serialization
    serialized = pickle.dumps(session)
    restored = pickle.loads(serialized)
    
    assert restored.session_id == session.session_id
    assert restored.cancellation_requested is True
    # Ensure lock was restored
    assert hasattr(restored, "_lock")
    assert isinstance(restored._lock, type(threading.Lock()))


def test_verification_session_initialization():
    session = VerificationSession()
    assert session.session_id is not None
    assert session.status == "pending"
    assert session.manifest_path == ""
    assert session.target_directory == ""
    assert isinstance(session.statistics, VerificationStatistics)
    assert session.result_count() == 0


def test_verification_session_thread_safe_writes():
    session = VerificationSession()
    result = FileVerifyResult(path="test.txt", status=FileVerifyStatus.OK)
    
    # Add result mimics worker thread
    session.add_result(result)
    
    assert session.processed == 1
    assert session.result_count() == 1
    assert len(session.results) == 1
    assert session.results[0].path == "test.txt"


def test_verification_statistics_defaults():
    stats = VerificationStatistics()
    assert stats.total_files == 0
    assert stats.elapsed_time_seconds == 0.0
    assert stats.average_throughput_mb_s == 0.0
    assert stats.files_per_sec == 0.0
    assert stats.bytes_per_sec == 0.0
    assert stats.warnings == 0
    assert stats.skipped_files == 0
    assert stats.permission_failures == 0

