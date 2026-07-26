"""Worker for the VerificationService."""

from __future__ import annotations

import time
from pathlib import Path

from folderhash.algorithms import build_default_registry
from folderhash.manifest import ManifestModel
from folderhash.verification.verifier import ManifestVerifier, FileVerifyStatus, FileVerifyResult

from app.constants import (
    EVT_VERIFY_CANCELLED,
    EVT_VERIFY_COMPLETE,
    EVT_VERIFY_ERROR,
    EVT_VERIFY_PROGRESS,
    EVT_VERIFY_STARTED,
)
from app.models.progress import ProgressEvent
from app.models.verification_session import VerificationSession, VerificationSessionStatus, VerificationStatistics
from app.services.event_bus import EventBus
from app.services.worker import AbstractWorker, calculate_eta, _ETA_ALPHA, logger


def _now_iso() -> str:
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


class VerificationWorker(AbstractWorker):
    """Executes the verification pass in a background thread."""
    
    def __init__(
        self,
        session: VerificationSession,
        manifest: ManifestModel,
        event_bus: EventBus,
    ) -> None:
        super().__init__(
            session=session,
            event_bus=event_bus,
            event_started=EVT_VERIFY_STARTED,
            event_progress=EVT_VERIFY_PROGRESS,
            event_complete=EVT_VERIFY_COMPLETE,
            event_cancelled=EVT_VERIFY_CANCELLED,
            event_error=EVT_VERIFY_ERROR,
        )
        self.session: VerificationSession = session
        self.manifest = manifest
        self._verifier = ManifestVerifier()
        self._total_files = 0
        self._total_bytes = 0
        self._current_file = ""
        
    def _on_started(self) -> None:
        self.session.status = VerificationSessionStatus.VERIFYING.value

    def _on_cancelled(self) -> None:
        self.session.status = VerificationSessionStatus.CANCELLED.value

    def _on_complete(self) -> None:
        self.session.status = VerificationSessionStatus.COMPLETE.value

    def _on_error(self, message: str) -> None:
        self.session.status = VerificationSessionStatus.ERROR.value
        self.session.error = message

    def _run_impl(self) -> None:
        try:
            from app.diagnostics.instrumentation import DiagnosticTracker, set_session_id, set_state, log_event
            set_session_id(self.session.session_id)
            set_state("Verifying")
        except ImportError:
            DiagnosticTracker = None
            log_event = None

        if DiagnosticTracker:
            with DiagnosticTracker("VERIFY", "verify_execution", measure_cpu=True):
                self._do_run_impl(log_event)
        else:
            self._do_run_impl(None)

    def _do_run_impl(self, log_event) -> None:
        stats = self.session.statistics
        root_path = Path(self.session.target_directory)
        algorithms = self._verifier._resolve_algorithms(self.manifest.algorithms)
        
        # Prepare tracking sets
        manifest_paths = set()
        
        # 1. Verify files in manifest
        total_manifest_files = len(self.manifest.files)
        
        # We don't know total disk files yet, so total is at least manifest files
        self._total_files = total_manifest_files
        
        for i, entry in enumerate(self.manifest.files):
            if self.session.cancellation_requested:
                self.session.completed_at = _now_iso()
                return
                
            rel_path = entry.get("path")
            if not rel_path:
                continue
                
            manifest_paths.add(rel_path)
            full_path = root_path / rel_path
            
            result = self._verifier._verify_entry(
                entry, 
                full_path, 
                algorithms,
                ignore_timestamps=self.session.ignore_timestamps
            )
            self._record_result(result, stats)
            
            # Emit progress
            elapsed = time.perf_counter() - self._started_at
            processed = stats.total_files
            
            raw_eta = calculate_eta(processed, self._total_files, elapsed)
            if raw_eta >= 0:
                self._smoothed_eta = (
                    raw_eta
                    if self._smoothed_eta < 0
                    else _ETA_ALPHA * raw_eta + (1 - _ETA_ALPHA) * self._smoothed_eta
                )
                
            self._emit_progress(result.status.value, elapsed, self._smoothed_eta)

        # 2. Find new files on disk not in manifest
        if root_path.is_dir():
            try:
                for disk_path in self._verifier._walk_files(root_path):
                    if self.session.cancellation_requested:
                        self.session.completed_at = _now_iso()
                        return
                        
                    rel = disk_path.relative_to(root_path).as_posix()
                    if rel not in manifest_paths:
                        status = FileVerifyStatus.ERROR if self.session.strict_verification else FileVerifyStatus.NEW
                        details = "File not present in manifest (strict verification rejected)" if self.session.strict_verification else "File not present in manifest"
                        result = FileVerifyResult(
                            path=rel,
                            status=status,
                            details=details,
                        )
                        self._total_files += 1
                        self._record_result(result, stats)
                        
                        elapsed = time.perf_counter() - self._started_at
                        self._emit_progress(result.status.value, elapsed, self._smoothed_eta)
            except OSError as exc:
                logger.warning(f"Could not walk directory {root_path}: {exc}")

        # Finalize
        stats.elapsed_time_seconds = time.perf_counter() - self._started_at
        if stats.elapsed_time_seconds > 0:
            stats.files_per_sec = stats.total_files / stats.elapsed_time_seconds
            stats.bytes_per_sec = stats.total_bytes / stats.elapsed_time_seconds
            stats.average_throughput_mb_s = (stats.total_bytes / 1024 / 1024) / stats.elapsed_time_seconds
            
        self.session.completed_at = _now_iso()
        
        logger.info(
            "Verification complete",
            extra={
                "verified": stats.verified_files,
                "modified": stats.modified_files,
                "missing": stats.missing_files,
                "new": stats.added_files,
                "errors": stats.errors,
            },
        )
        if log_event:
            log_event("VERIFY", "verify_complete", verified=stats.verified_files, errors=stats.errors)

    def _record_result(self, result: FileVerifyResult, stats: VerificationStatistics) -> None:
        """Add a result to the session and update statistics."""
        # Calculate size for throughput tracking
        file_size = 0
        if result.status != FileVerifyStatus.MISSING:
            full_path = Path(self.session.target_directory) / result.path
            try:
                if full_path.exists():
                    file_size = full_path.stat().st_size
            except OSError:
                pass
                
        # We need to maintain lock when appending to the session list, 
        # using the proper native method for VerificationSession.
        self.session.add_result(result)
            
        # Update metrics
        stats.total_files += 1
        stats.total_bytes += file_size
        
        if result.status == FileVerifyStatus.OK:
            stats.verified_files += 1
            stats.verified_bytes += file_size
        elif result.status == FileVerifyStatus.MODIFIED or result.status == FileVerifyStatus.HASH_MISMATCH:
            stats.modified_files += 1
            stats.modified_bytes += file_size
        elif result.status == FileVerifyStatus.MISSING:
            stats.missing_files += 1
        elif result.status == FileVerifyStatus.NEW:
            stats.added_files += 1
            stats.errors += 1
            
        self._current_file = result.path
        
    def _emit_progress(
        self,
        status: str,
        elapsed: float,
        eta: float,
    ) -> None:
        """Build a ProgressEvent and publish it."""
        stats = self.session.statistics
        total = max(self._total_files, 1)
        fps = stats.total_files / elapsed if elapsed > 0 else 0.0
        bps = stats.total_bytes / elapsed if elapsed > 0 else 0.0
        
        event = ProgressEvent(
            processed=stats.total_files,
            total=self._total_files,
            percentage=round(stats.total_files / total * 100, 1),
            current_file=self._current_file,
            status=status,
            elapsed_seconds=round(elapsed, 2),
            bytes_processed=stats.total_bytes,
            total_bytes=self._total_bytes,  # In verification, we don't know true total bytes ahead of time without scanning everything twice
            estimated_remaining=round(eta, 1) if eta >= 0 else -1.0,
            files_per_second=round(fps, 1),
            bytes_per_second=round(bps, 1),
        )
        self.event_bus.emit_async(self.evt_progress, (event, self.session.session_id))
