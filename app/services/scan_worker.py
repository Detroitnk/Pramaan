"""Worker for the DesktopScanService."""

from __future__ import annotations

import time
from pathlib import Path

from folderhash.algorithms import HashAlgorithm
from folderhash.exceptions import FolderHashError, InvalidTargetError
from folderhash.models import FileRecord, FileStatus, ScanSummary
from folderhash.scanner import FolderScanner
from folderhash.sorting import sort_results

from app.constants import (
    EVT_SCAN_CANCELLED,
    EVT_SCAN_COMPLETE,
    EVT_SCAN_ERROR,
    EVT_SCAN_PROGRESS,
    EVT_SCAN_STARTED,
)
from app.models.progress import ProgressEvent
from app.models.scan_session import ScanSession, ScanSessionStatus
from app.services.acquisition.reader_engine import ReaderHashEngine
from app.services.event_bus import EventBus
from app.services.worker import AbstractWorker, calculate_eta, _ETA_ALPHA, logger

def _now_iso() -> str:
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

class ScanWorker(AbstractWorker):
    """Executes the folder scan and hash generation in a background thread."""
    
    def __init__(
        self,
        session: ScanSession,
        algorithms: list[HashAlgorithm],
        event_bus: EventBus,
        max_workers: int = 1,
    ) -> None:
        super().__init__(
            session=session,
            event_bus=event_bus,
            event_started=EVT_SCAN_STARTED,
            event_progress=EVT_SCAN_PROGRESS,
            event_complete=EVT_SCAN_COMPLETE,
            event_cancelled=EVT_SCAN_CANCELLED,
            event_error=EVT_SCAN_ERROR,
        )
        self.session: ScanSession = session  # Type hinting refinement
        self.algorithms = algorithms
        # SET-004: bound the hashing fan-out by the user's Worker Threads
        # setting. 1 keeps the original sequential path (used by tests).
        self._max_workers = max(1, int(max_workers))
        self._last_progress_emit = 0.0

    def _run_impl(self) -> None:
        try:
            from app.diagnostics.instrumentation import set_session_id, set_state, log_event, DiagnosticTracker
            set_session_id(self.session.session_id)
            set_state("Scanning")
        except ImportError:
            DiagnosticTracker = None
            log_event = None

        if DiagnosticTracker:
            with DiagnosticTracker("SCAN", "scan_execution", measure_cpu=True):
                self._do_run_impl()
        else:
            self._do_run_impl()

    def _do_run_impl(self) -> None:
        summary = ScanSummary()

        def on_error(path: Path, reason: str) -> None:
            summary.errors += 1
            logger.warning(
                "Scan entry error",
                extra={"code": "FH-2002", "reason": reason},
            )

        target = Path(self.session.folder)
        # Phase 1C: hashing now flows through the Evidence Acquisition Layer.
        # ReaderHashEngine is a drop-in for HashEngine (same
        # ``hash_file(record) -> HashResult`` surface), so the sequential /
        # thread-pool / cancellation / ordering logic below is unchanged.
        engine = ReaderHashEngine(self.algorithms, chunk_size=self.session.chunk_size)

        # SCAN-001: accept either a single file or a folder. Folders go through
        # the recursive FolderScanner; a single file yields one FileRecord
        # directly, bypassing the directory-only FolderScanner assertion.
        if target.is_file():
            try:
                size: int | None = target.stat().st_size
            except OSError:
                size = None
            records = [
                FileRecord(
                    path=target,
                    relative_path=Path(target.name),
                    size=size,
                )
            ]
            folders_scanned = 0
        else:
            scanner = FolderScanner(
                target,
                on_error=on_error,
                exclude_patterns=self.session.exclude_patterns,
                follow_symlinks=self.session.follow_symlinks,
                scan_hidden_files=self.session.scan_hidden_files,
                max_file_size=self.session.max_file_size,
            )
            records = list(scanner.scan())
            folders_scanned = scanner.folders_scanned
        self.session.total_files = len(records)
        self.session.total_bytes = sum(r.size or 0 for r in records)
        summary.files_discovered = len(records)

        # SET-004: hash sequentially when only one worker is configured
        # (preserves deterministic ordering for tests), otherwise fan out the
        # I/O-bound hashing across a bounded thread pool.
        if self._max_workers <= 1:
            cancelled = self._hash_sequential(records, engine, summary)
        else:
            cancelled = self._hash_parallel(records, engine, summary)

        if cancelled:
            # Let AbstractWorker handle cancellation finalization.
            self.session.summary = summary
            self.session.completed_at = _now_iso()
            return

        # Successful completion finalization
        summary.elapsed_seconds = time.perf_counter() - self._started_at
        summary.folders_scanned = folders_scanned
        self.session.summary = summary
        self.session.completed_at = _now_iso()

        # SET-004: parallel hashing appends results in completion order. Restore
        # discovery order so multi-worker output is byte-identical to the
        # sequential/previous implementation regardless of sort_key.
        if self._max_workers > 1:
            discovery_index = {id(record): i for i, record in enumerate(records)}
            with self.session._lock:
                self.session._results.sort(
                    key=lambda r: discovery_index.get(id(r.record), 0)
                )

        if self.session.sort_key:
            sorted_results = sort_results(self.session.results, self.session.sort_key)
            with self.session._lock:
                self.session._results = sorted_results

        if self.session.algorithms:
            primary_algorithm = self.session.algorithms[0]
            self.session.analyze_duplicates(primary_algorithm)

        # Phase 1F: derive the forensic AcquisitionSummary from the collected
        # results (which carry the Phase 1E acquisition_status) and attach it to
        # the session so the UI and exports surface already-computed acquisition
        # metrics without recalculating. Best-effort: never fail a completed
        # scan over reporting metadata.
        try:
            from app.services.acquisition.reporting import summarize_hash_results

            self.session.acquisition_summary = summarize_hash_results(
                self.session.results,
                total_discovered=summary.files_discovered,
            )
        except Exception:  # noqa: BLE001 - reporting must never break a scan
            logger.warning(
                "Failed to derive acquisition summary",
                extra={"code": "FH-2005"},
            )

        logger.info(
            "Scan complete",
            extra={
                "files": summary.files_hashed,
                "errors": summary.errors,
                "elapsed": round(summary.elapsed_seconds, 2),
            },
        )
        
        if 'log_event' in locals() and log_event:
            log_event("SCAN", "scan_complete", 
                      file_count=summary.files_hashed, 
                      total_size_mb=round(self.session.total_bytes / (1024*1024), 2))

    def _hash_sequential(
        self,
        records: list[FileRecord],
        engine: ReaderHashEngine,
        summary: ScanSummary,
    ) -> bool:
        """Hash records one at a time. Returns True if cancelled midway."""
        for record in records:
            if self.session.cancellation_requested:
                return True
            result = engine.hash_file(record)
            self._record_result(record, result, summary)
        return False

    def _hash_parallel(
        self,
        records: list[FileRecord],
        engine: ReaderHashEngine,
        summary: ScanSummary,
    ) -> bool:
        """Hash records across a bounded thread pool (SET-004).

        Hashing is I/O-bound, so a thread pool overlaps disk reads. Result
        aggregation (``_record_result``) runs only on this thread as futures
        complete, keeping summary/session mutations serial. Returns True if
        the scan was cancelled before all work finished.
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed

        with ThreadPoolExecutor(
            max_workers=self._max_workers,
            thread_name_prefix=f"hash-{self.session.session_id[:8]}",
        ) as pool:
            futures = {
                pool.submit(engine.hash_file, record): record for record in records
            }
            try:
                for future in as_completed(futures):
                    if self.session.cancellation_requested:
                        # Stop scheduling/collecting; cancel any not-yet-started
                        # futures and let the pool drain in-flight work.
                        for pending in futures:
                            pending.cancel()
                        return True
                    record = futures[future]
                    self._record_result(record, future.result(), summary)
            except BaseException:
                for pending in futures:
                    pending.cancel()
                raise
        return False

    def _record_result(
        self,
        record: FileRecord,
        result,
        summary: ScanSummary,
    ) -> None:
        """Aggregate one hash result into the summary/session and emit progress.

        Must be called from the worker thread only (serial), never from pool
        workers, so ``summary`` counters need no additional locking.
        """
        if result.status is FileStatus.HASHED:
            summary.files_hashed += 1
        elif result.status is FileStatus.SKIPPED:
            summary.files_skipped += 1
        else:
            summary.errors += 1

        byte_size = record.size or 0
        self.session.add_result(result, byte_size)
        self.session.current_file = record.relative_path.as_posix()

        elapsed = time.perf_counter() - self._started_at
        processed = self.session.processed
        raw_eta = calculate_eta(processed, self.session.total_files, elapsed)
        if raw_eta >= 0:
            self._smoothed_eta = (
                raw_eta
                if self._smoothed_eta < 0
                else _ETA_ALPHA * raw_eta + (1 - _ETA_ALPHA) * self._smoothed_eta
            )

        self._emit_progress(result.status.value, elapsed, self._smoothed_eta)

    def _emit_progress(
        self,
        status: str,
        elapsed: float,
        eta: float,
    ) -> None:
        """Build a ProgressEvent and publish it."""
        processed = self.session.processed
        total = max(self.session.total_files, 1)
        bytes_done = self.session.bytes_processed
        fps = processed / elapsed if elapsed > 0 else 0.0
        bps = bytes_done / elapsed if elapsed > 0 else 0.0
        event = ProgressEvent(
            processed=processed,
            total=self.session.total_files,
            percentage=round(processed / total * 100, 1),
            current_file=self.session.current_file,
            status=status,
            elapsed_seconds=round(elapsed, 2),
            bytes_processed=bytes_done,
            total_bytes=self.session.total_bytes,
            estimated_remaining=round(eta, 1) if eta >= 0 else -1.0,
            files_per_second=round(fps, 1),
            bytes_per_second=round(bps, 1),
        )
        self.event_bus.emit_async(self.evt_progress, (event, self.session.session_id))

    def _on_started(self) -> None:
        self.session.status = ScanSessionStatus.SCANNING

    def _on_cancelled(self) -> None:
        self.session.status = ScanSessionStatus.CANCELLED

    def _on_complete(self) -> None:
        self.session.status = ScanSessionStatus.COMPLETE

    def _on_error(self, message: str) -> None:
        self.session.status = ScanSessionStatus.ERROR
        self.session.error = message
