"""Desktop verification service.

Wraps the CLI engine's verification capabilities with desktop-specific features:
background-thread execution, progress events (marshaled to the UI thread via the
event bus), ETA estimation, and cooperative cancellation.

Key exports:
    VerificationService -- primary verification orchestration class
"""

from __future__ import annotations

import logging
import threading
from typing import Callable

from folderhash.manifest import ManifestModel

from app.constants import (
    EVT_VERIFY_CANCELLED,
    EVT_VERIFY_COMPLETE,
    EVT_VERIFY_ERROR,
    EVT_VERIFY_PROGRESS,
    EVT_VERIFY_STARTED,
)
from app.models.progress import ProgressEvent
from app.models.verification_session import VerificationSession, VerificationSessionStatus
from app.services.event_bus import EventBus
from app.services.verification_worker import VerificationWorker

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[ProgressEvent], None]
CompleteCallback = Callable[[VerificationSession], None]
ErrorCallback = Callable[[str], None]


class VerificationService:
    """Orchestrates verification operations for the Desktop application.

    Wraps the CLI engine's verification logic with:
    * Background daemon-thread execution (the UI thread never blocks).
    * Progress events dispatched via EventBus to the UI thread.
    * Cooperative cancellation.
    * A VerificationSession handle per run.

    Thread Safety:
        start_verification spawns one daemon worker. Progress is published
        through the event bus (which marshals to the UI thread). Session state
        is mutated only through the session's thread-safe methods.
    """

    def __init__(self, event_bus: EventBus) -> None:
        """Create the verification service.

        Args:
            event_bus: Bus used to publish lifecycle/progress events.
        """
        self._event_bus = event_bus
        self._lock = threading.Lock()
        self._sessions: dict[str, VerificationSession] = {}
        self._active_thread: threading.Thread | None = None

    # -- Public API -----------------------------------------------------------

    def get_session(self, session_id: str) -> VerificationSession | None:
        """Retrieve a verification session by id, or None if unknown."""
        with self._lock:
            return self._sessions.get(session_id)

    def is_verifying(self) -> bool:
        """Return True if a verification worker is currently running."""
        with self._lock:
            return self._active_thread is not None and self._active_thread.is_alive()

    def start_verification(
        self,
        manifest: ManifestModel,
        target_directory: str,
        strict_verification: bool = False,
        ignore_timestamps: bool = False,
        on_progress: ProgressCallback | None = None,
        on_complete: CompleteCallback | None = None,
        on_error: ErrorCallback | None = None,
    ) -> VerificationSession:
        """Start a background verification; returns immediately with a session handle.

        Args:
            manifest: The loaded ManifestModel containing files and hashes to verify.
            target_directory: The directory to verify against the manifest.
            on_progress: Optional callback invoked via EventBus on progress updates.
            on_complete: Optional callback invoked via EventBus on graceful completion.
            on_error: Optional callback invoked via EventBus if verification crashes.

        Returns:
            The active VerificationSession handle.
        """
        if self.is_verifying():
            raise RuntimeError("A verification is already in progress.")

        session = VerificationSession(
            manifest_path="",
            target_directory=target_directory,
            strict_verification=strict_verification,
            ignore_timestamps=ignore_timestamps,
        )

        sub_ids: list[int] = []

        # Auto-unsubscribe helper
        def _cleanup_and_call(cb: Callable[..., None], *args, **kwargs) -> None:
            for sub_id in sub_ids:
                self._event_bus.unsubscribe(sub_id)
            if cb:
                cb(*args, **kwargs)

        # Wire up one-time callbacks to the event bus
        if on_progress:
            def _progress(payload: tuple[ProgressEvent, str]) -> None:
                evt, sid = payload
                if sid == session.session_id:
                    on_progress(evt)

            sub_ids.append(self._event_bus.subscribe(EVT_VERIFY_PROGRESS, _progress))

        def _complete(s: VerificationSession) -> None:
            if s.session_id == session.session_id:
                _cleanup_and_call(on_complete, s) if on_complete else _cleanup_and_call(None)

        def _cancelled(s: VerificationSession) -> None:
            if s.session_id == session.session_id:
                _cleanup_and_call(None)

        def _error(payload: tuple[str, str]) -> None:
            sid, msg = payload
            if sid == session.session_id:
                _cleanup_and_call(on_error, msg) if on_error else _cleanup_and_call(None)

        sub_ids.append(self._event_bus.subscribe(EVT_VERIFY_COMPLETE, _complete))
        sub_ids.append(self._event_bus.subscribe(EVT_VERIFY_CANCELLED, _cancelled))
        sub_ids.append(self._event_bus.subscribe(EVT_VERIFY_ERROR, _error))

        with self._lock:
            self._sessions[session.session_id] = session
            thread = VerificationWorker(session, manifest, self._event_bus)
            self._active_thread = thread

        logger.info(
            "Verification started",
            extra={
                "target": target_directory,
                "manifest_files": len(manifest.files),
            },
        )
        thread.start()
        return session

    def cancel_verification(self, session_id: str) -> bool:
        """Request cooperative cancellation of a verification run.

        Returns:
            True if the session was found and cancellation was requested.
        """
        with self._lock:
            session = self._sessions.get(session_id)
            if not session:
                return False

            if session.status != VerificationSessionStatus.VERIFYING.value:
                return False

            session.cancel()
            return True
