"""UI model for the Scan Completion Hub."""

from __future__ import annotations

from dataclasses import dataclass

from app.models.scan_session import ScanSession

@dataclass(frozen=True)
class CompletionSummary:
    """Immutable UI representation of a completed scan session.
    
    This acts as the single source of truth for the Completion Hub, ensuring
    the UI does not recompute statistics or hold mutable domain state.
    """
    
    session_id: str
    folder: str
    algorithms: list[str]
    files_discovered: int
    files_hashed: int
    files_skipped: int
    errors: int
    elapsed_seconds: float
    bytes_processed: int
    completed_at: str | None

    # -- Phase 1F: forensic acquisition view (optional, backward-compatible) --
    #: Files not successfully hashed (discovered - hashed). 0 for clean scans.
    files_unacquired: int = 0
    #: Percentage of discovered files successfully hashed (0-100).
    evidence_completeness: float = 100.0
    #: One aggregated post-scan warning, or ``None`` when every file acquired.
    acquisition_warning: str | None = None

    @classmethod
    def from_session(cls, session: ScanSession) -> CompletionSummary:
        """Create a completion summary from a finalized scan session."""
        summary = session.summary

        # Phase 1F: derive the forensic acquisition view. Prefer the session's
        # AcquisitionSummary (populated by the worker); fall back to deriving it
        # from the results so older cached sessions still render sensibly.
        from app.services.acquisition.reporting import (
            build_acquisition_warning,
            evidence_completeness,
            summarize_hash_results,
            total_unacquired,
        )

        results = session.results
        acq = getattr(session, "acquisition_summary", None)
        if acq is None and results:
            acq = summarize_hash_results(results)

        if acq is not None:
            unacquired = total_unacquired(acq)
            completeness = evidence_completeness(acq)
        else:
            unacquired = 0
            completeness = 100.0

        warning = build_acquisition_warning(results) if results else None

        return cls(
            session_id=session.session_id,
            folder=session.folder,
            algorithms=list(session.algorithms),
            files_discovered=summary.files_discovered if summary else 0,
            files_hashed=summary.files_hashed if summary else session.processed,
            files_skipped=summary.files_skipped if summary else 0,
            errors=summary.errors if summary else (1 if session.error else 0),
            elapsed_seconds=summary.elapsed_seconds if summary else 0.0,
            bytes_processed=session.bytes_processed,
            completed_at=session.completed_at,
            files_unacquired=unacquired,
            evidence_completeness=completeness,
            acquisition_warning=warning,
        )
