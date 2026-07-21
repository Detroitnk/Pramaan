"""Phase 1F regression tests: acquisition information surfaced in the app.

Covers the reporting helpers (summary derivation, completeness, aggregated
warning), CompletionSummary metrics, ScanSession persistence of the acquisition
summary, and backward compatibility (old sessions / results without the new
fields still work).
"""

from __future__ import annotations

import pickle
from pathlib import Path, PurePosixPath

import pytest

from folderhash.models import FileRecord, FileStatus as LegacyStatus, HashResult, ScanSummary

from app.models.scan_session import ScanSession
from app.models.status import FileStatus as AcqStatus
from app.services.acquisition.reporting import (
    acquisition_breakdown,
    build_acquisition_warning,
    evidence_completeness,
    summarize_hash_results,
    total_unacquired,
)


def _hashed(name: str, digest: str = "d", size: int = 10) -> HashResult:
    return HashResult(
        record=FileRecord(
            path=Path(f"C:/data/{name}"),
            relative_path=PurePosixPath(name),
            size=size,
        ),
        status=LegacyStatus.HASHED,
        digests={"SHA256": digest},
    )


def _unacquired(name: str, acq_status: str) -> HashResult:
    return HashResult(
        record=FileRecord(
            path=Path(f"C:/data/{name}"),
            relative_path=PurePosixPath(name),
            size=None,
        ),
        status=LegacyStatus.ERROR,
        digests={},
        error="blocked",
        acquisition_status=acq_status,
    )


# ---------------------------------------------------------------------------
# Reporting helpers
# ---------------------------------------------------------------------------

class TestSummarize:
    def test_all_hashed(self):
        results = [_hashed("a"), _hashed("b"), _hashed("c")]
        s = summarize_hash_results(results)
        assert s.total_discovered == 3
        assert s.total_acquired == 3
        assert s.total_hashed == 3
        assert s.total_access_denied == 0
        assert s.retry_recommended is False

    def test_mixed_states(self):
        results = [
            _hashed("a"),
            _hashed("b"),
            _unacquired("denied.txt", "access_denied"),
            _unacquired("held.txt", "locked"),
            _unacquired("gone.txt", "not_found"),
        ]
        s = summarize_hash_results(results)
        assert s.total_discovered == 5
        assert s.total_hashed == 2
        assert s.total_access_denied == 1
        assert s.total_locked == 1
        assert s.total_missing == 1
        assert s.retry_recommended is True

    def test_completeness_and_unacquired(self):
        results = [_hashed("a"), _hashed("b"), _hashed("c"), _unacquired("x", "access_denied")]
        s = summarize_hash_results(results)
        assert total_unacquired(s) == 1
        assert evidence_completeness(s) == 75.0

    def test_completeness_empty_is_100(self):
        s = summarize_hash_results([])
        assert evidence_completeness(s) == 100.0

    def test_breakdown_has_stable_keys(self):
        counts = acquisition_breakdown([_hashed("a")])
        # Every state present as a key, even at zero.
        assert set(counts) == set(AcqStatus)
        assert counts[AcqStatus.ACQUIRED] == 1


class TestWarning:
    def test_no_warning_when_all_acquired(self):
        assert build_acquisition_warning([_hashed("a"), _hashed("b")]) is None

    def test_aggregated_single_message(self):
        results = [
            _hashed("a"),
            _unacquired("d1", "access_denied"),
            _unacquired("d2", "access_denied"),
            _unacquired("l1", "locked"),
        ]
        warning = build_acquisition_warning(results)
        assert warning is not None
        # One consolidated message, counts per reason, admin hint present.
        assert "3 files could not be fully acquired." in warning
        assert "2 Access Denied" in warning
        assert "1 Locked" in warning
        assert "Administrator" in warning
        # Never one line per file — exactly one bullet per distinct reason.
        assert warning.count("•") == 2

    def test_singular_phrasing(self):
        warning = build_acquisition_warning([_hashed("a"), _unacquired("x", "not_found")])
        assert "1 file could not be fully acquired." in warning
        # Missing files alone do not recommend Administrator.
        assert "Administrator" not in warning


# ---------------------------------------------------------------------------
# CompletionSummary
# ---------------------------------------------------------------------------

class TestCompletionSummary:
    def _session(self, results: list[HashResult]) -> ScanSession:
        session = ScanSession(folder="C:/data", algorithms=["SHA256"])
        for r in results:
            session.add_result(r, r.record.size or 0)
        session.summary = ScanSummary(
            folders_scanned=1,
            files_discovered=len(results),
            files_hashed=sum(1 for r in results if r.status is LegacyStatus.HASHED),
            files_skipped=0,
            errors=sum(1 for r in results if r.status is LegacyStatus.ERROR),
            elapsed_seconds=1.0,
        )
        return session

    def test_clean_scan_has_no_warning(self):
        from app.ui.models.completion_summary import CompletionSummary

        session = self._session([_hashed("a"), _hashed("b")])
        cs = CompletionSummary.from_session(session)
        assert cs.acquisition_warning is None
        assert cs.files_unacquired == 0
        assert cs.evidence_completeness == 100.0

    def test_mixed_scan_surfaces_metrics(self):
        from app.ui.models.completion_summary import CompletionSummary

        session = self._session(
            [_hashed("a"), _hashed("b"), _hashed("c"), _unacquired("x", "access_denied")]
        )
        cs = CompletionSummary.from_session(session)
        assert cs.files_unacquired == 1
        assert cs.evidence_completeness == 75.0
        assert cs.acquisition_warning is not None
        assert "1 Access Denied" in cs.acquisition_warning


# ---------------------------------------------------------------------------
# ScanSession persistence + backward compatibility
# ---------------------------------------------------------------------------

class TestSessionPersistence:
    def test_acquisition_summary_field_defaults_none(self):
        session = ScanSession(folder="C:/data", algorithms=["SHA256"])
        assert session.acquisition_summary is None

    def test_session_with_summary_pickles(self):
        session = ScanSession(folder="C:/data", algorithms=["SHA256"])
        session.add_result(_hashed("a"), 10)
        session.acquisition_summary = summarize_hash_results(session.results)
        revived = pickle.loads(pickle.dumps(session))
        assert revived.acquisition_summary is not None
        assert revived.acquisition_summary.total_hashed == 1

    def test_legacy_session_without_field_still_loads(self):
        """A session pickled before acquisition_summary existed must load."""
        session = ScanSession(folder="C:/data", algorithms=["SHA256"])
        state = session.__getstate__()
        state.pop("acquisition_summary", None)
        revived = ScanSession.__new__(ScanSession)
        revived.__setstate__(state)
        # Missing attribute falls back to the class-level default.
        assert revived.acquisition_summary is None
        # And the completion summary still derives cleanly from results.
        from app.ui.models.completion_summary import CompletionSummary

        assert CompletionSummary.from_session(revived).evidence_completeness == 100.0
