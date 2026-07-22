"""Desktop scan service.

Wraps the CLI engine's :class:`~folderhash.scanner.FolderScanner` and
:class:`~folderhash.hasher.HashEngine` with desktop-specific features:
background-thread execution, progress events (marshaled to the UI thread via the
event bus), ETA estimation, and cooperative cancellation.

All hashing/scanning logic lives in the engine -- this service only orchestrates
it, exactly as the GUI's ``scan_service`` does (see
``.ai-docs/DESKTOP_ARCHITECTURE.md`` -- Scan Operation). No hashing is
reimplemented here.

Key exports:
    DesktopScanService -- primary scan orchestration class
"""

from __future__ import annotations

import datetime
import logging
import threading
import time
from pathlib import Path
from typing import Callable

# -- CLI engine imports (REUSE, never duplicate) ------------------------------
from folderhash.algorithms import HashAlgorithm, build_default_registry
from folderhash.config import DEFAULT_CHUNK_SIZE
from folderhash.exceptions import FolderHashError, InvalidTargetError
from folderhash.hasher import HashEngine
from folderhash.models import FileStatus, ScanSummary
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
from app.services.event_bus import EventBus
from app.services.scan_worker import ScanWorker

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[ProgressEvent], None]
CompleteCallback = Callable[[ScanSession], None]
ErrorCallback = Callable[[str], None]

#: EMA smoothing factor for ETA (see .ai-docs/BACKGROUND_TASKS.md).
_ETA_ALPHA: float = 0.3


def _now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def calculate_eta(processed: int, total: int, elapsed: float) -> float:
    """Estimate remaining seconds from current throughput.

    Returns ``-1.0`` when not yet computable (see
    ``.ai-docs/BACKGROUND_TASKS.md`` -- ETA Calculation).
    """
    if processed <= 0 or elapsed <= 0:
        return -1.0
    rate = processed / elapsed
    if rate <= 0:
        return -1.0
    return (total - processed) / rate


class DesktopScanService:
    """Orchestrates scan operations for the Desktop application.

    Wraps the CLI engine's scanning and hashing with:

    * Background daemon-thread execution (the UI thread never blocks).
    * Progress events dispatched via :class:`EventBus` to the UI thread.
    * Cooperative cancellation checked between files.
    * A :class:`ScanSession` handle per scan for progress and results.

    Thread Safety:
        :meth:`start_scan` spawns one daemon worker. Progress is published
        through the event bus (which marshals to the UI thread). Session state
        is mutated only through the session's thread-safe methods.

    Version 1.1.0 restricts concurrency to a single active scan (see
    ``.ai-docs/THREADING_MODEL.md`` -- one active scan worker).

    Usage:
        service = DesktopScanService(event_bus)
        session = service.start_scan("C:/Evidence", ["SHA256"], on_progress=cb)
    """

    def __init__(self, event_bus: EventBus) -> None:
        """Create the scan service.

        Args:
            event_bus: Bus used to publish scan lifecycle/progress events.
        """
        self._event_bus = event_bus
        self._registry = build_default_registry()
        self._lock = threading.Lock()
        self._sessions: dict[str, ScanSession] = {}
        self._active_thread: threading.Thread | None = None

    # -- Public API -----------------------------------------------------------
    def get_algorithms(self) -> list[HashAlgorithm]:
        """Return all available algorithms from the engine registry."""
        return self._registry.all()

    def get_algorithm_names(self) -> list[str]:
        """Return all available algorithm display names, in registry order."""
        return [algo.name for algo in self._registry.all()]

    def get_session(self, session_id: str) -> ScanSession | None:
        """Retrieve a scan session by id, or ``None`` if unknown."""
        with self._lock:
            return self._sessions.get(session_id)

    def is_scanning(self) -> bool:
        """Return ``True`` if a scan worker is currently running."""
        with self._lock:
            return self._active_thread is not None and self._active_thread.is_alive()

    def start_scan(
        self,
        folder: str,
        algorithms: list[str],
        exclude_patterns: list[str] | None = None,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        sort_key: str = "name",
        collect_stats: bool = True,
        follow_symlinks: bool = False,
        scan_hidden_files: bool = True,
        max_file_size: int = 0,
        max_workers: int = 1,
        on_progress: ProgressCallback | None = None,
        on_complete: CompleteCallback | None = None,
        on_error: ErrorCallback | None = None,
    ) -> ScanSession:
        """Start a background scan; returns immediately with a session handle.

        Args:
            folder: Absolute path of the directory to scan.
            algorithms: Algorithm display names (e.g. ``["SHA256", "MD5"]``).
            exclude_patterns: Optional glob patterns to skip.
            chunk_size: Bytes read per hash iteration.
            sort_key: Result sort key (``name``/``path``/``size``/``modified``).
            collect_stats: Whether to collect per-file performance stats.
            max_workers: Number of parallel hashing threads (SET-004). 1 keeps
                the deterministic sequential path.
            on_progress: Optional per-file callback (invoked on the UI thread).
            on_complete: Optional completion callback (invoked on the UI thread).
            on_error: Optional fatal-error callback (invoked on the UI thread).

        Returns:
            The :class:`ScanSession` tracking this scan.

        Raises:
            RuntimeError: If a scan is already running.
            InvalidTargetError: If the folder is missing or not a directory.
            AlgorithmNotFoundError: If any algorithm name is unknown.
        """
        if self.is_scanning():
            raise RuntimeError(
                "A scan is already in progress. Please wait for it to finish "
                "or cancel it."
            )

        # Resolve algorithms up front so a bad name fails fast (before the
        # thread starts) and surfaces as a normal exception to the caller.
        resolved = [self._registry.get(name) for name in algorithms]

        session = ScanSession(
            folder=folder,
            algorithms=list(algorithms),
            exclude_patterns=list(exclude_patterns or []),
            chunk_size=chunk_size,
            sort_key=sort_key,
            collect_stats=collect_stats,
            follow_symlinks=follow_symlinks,
            scan_hidden_files=scan_hidden_files,
            max_file_size=max_file_size,
            status=ScanSessionStatus.PENDING,
            started_at=_now_iso(),
        )

        # Per-scan event subscriptions bridging the bus to the caller's
        # callbacks. They are cleaned up when the scan finishes.
        self._wire_callbacks(session, on_progress, on_complete, on_error)

        with self._lock:
            self._sessions[session.session_id] = session
            thread = ScanWorker(session, resolved, self._event_bus, max_workers=max_workers)
            self._active_thread = thread

        logger.info(
            "Scan started",
            extra={
                "folder": Path(folder).name,
                "algorithms": list(algorithms),
                "exclude": bool(exclude_patterns),
            },
        )
        thread.start()
        return session

    def cancel_scan(self, session_id: str) -> bool:
        """Request cancellation of a running scan.

        Returns ``True`` if a matching, still-running scan was signalled.
        """
        session = self.get_session(session_id)
        if session is None:
            return False
        if session.status is not ScanSessionStatus.SCANNING:
            return False
        session.request_cancellation()
        logger.info("Scan cancellation requested", extra={"session": session_id[:8]})
        return True

    # -- Callback wiring ------------------------------------------------------
    def _wire_callbacks(
        self,
        session: ScanSession,
        on_progress: ProgressCallback | None,
        on_complete: CompleteCallback | None,
        on_error: ErrorCallback | None,
    ) -> None:
        """Subscribe caller callbacks to this session's bus events.

        Subscriptions are filtered by session id and torn down on terminal
        events so repeated scans do not accumulate handlers.
        """
        sub_ids: list[str] = []

        def teardown() -> None:
            for sub_id in sub_ids:
                self._event_bus.unsubscribe(sub_id)

        if on_progress is not None:
            def _progress(payload: object) -> None:
                evt, sid = payload  # type: ignore[misc]
                if sid == session.session_id:
                    on_progress(evt)

            sub_ids.append(self._event_bus.subscribe(EVT_SCAN_PROGRESS, _progress))

        def _complete(payload: object) -> None:
            if payload is session:
                if on_complete is not None:
                    on_complete(session)
                teardown()

        def _cancelled(payload: object) -> None:
            if payload is session:
                if on_complete is not None:
                    on_complete(session)
                teardown()

        def _error(payload: object) -> None:
            sid, message = payload  # type: ignore[misc]
            if sid == session.session_id:
                if on_error is not None:
                    on_error(message)
                teardown()

        sub_ids.append(self._event_bus.subscribe(EVT_SCAN_COMPLETE, _complete))
        sub_ids.append(self._event_bus.subscribe(EVT_SCAN_CANCELLED, _cancelled))
        sub_ids.append(self._event_bus.subscribe(EVT_SCAN_ERROR, _error))


