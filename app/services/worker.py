"""Abstract worker infrastructure for background execution.

Provides a unified threading lifecycle for the Scan and Verification engines.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Any

from app.models.base_session import BaseSession
from app.services.event_bus import EventBus
from app.models.progress import ProgressEvent

logger = logging.getLogger(__name__)

# EMA smoothing factor for ETA
_ETA_ALPHA: float = 0.3


def calculate_eta(processed: int, total: int, elapsed: float) -> float:
    """Estimate remaining seconds from current throughput."""
    if processed <= 0 or elapsed <= 0:
        return -1.0
    rate = processed / elapsed
    if rate <= 0:
        return -1.0
    return (total - processed) / rate


class AbstractWorker(threading.Thread):
    """Base thread worker for long-running sessions.
    
    Encapsulates lifecycle events, cancellation checking, and progress publishing 
    so concrete workers can focus purely on business logic.
    """

    def __init__(
        self,
        session: BaseSession,
        event_bus: EventBus,
        event_started: str,
        event_progress: str,
        event_complete: str,
        event_cancelled: str,
        event_error: str,
    ) -> None:
        """Initialize the background worker.

        Args:
            session: The generic session object to mutate and track.
            event_bus: The application event bus for UI marshaling.
            event_started: Event string emitted when the thread begins.
            event_progress: Event string emitted repeatedly during execution.
            event_complete: Event string emitted upon normal termination.
            event_cancelled: Event string emitted if cancellation interrupts work.
            event_error: Event string emitted on unhandled exceptions.
        """
        super().__init__(name=f"worker-{session.session_id[:8]}", daemon=True)
        self.session = session
        self.event_bus = event_bus
        
        self.evt_started = event_started
        self.evt_progress = event_progress
        self.evt_complete = event_complete
        self.evt_cancelled = event_cancelled
        self.evt_error = event_error

        self._started_at = 0.0
        self._smoothed_eta = -1.0

    def run(self) -> None:
        """Standard execution wrapper."""
        self._started_at = time.perf_counter()
        self._on_started()
        self.event_bus.emit_async(self.evt_started, self.session)

        try:
            self._run_impl()
            
            if self.session.cancellation_requested:
                self._on_cancelled()
                logger.info("Worker cancelled", extra={"session": self.session.session_id[:8]})
                self.event_bus.emit_async(self.evt_cancelled, self.session)
            else:
                self._on_complete()
                self.event_bus.emit_async(self.evt_complete, self.session)
                
        except Exception as exc:
            logger.exception(f"{self.name} crashed")
            self._on_error(f"An unexpected error occurred: {exc}")
            logger.error(f"Worker failed", extra={"code": "FH-3000"})
            self.event_bus.emit_async(self.evt_error, (self.session.session_id, str(exc)))

    def _run_impl(self) -> None:
        raise NotImplementedError()

    def _on_started(self) -> None:
        """Hook to update session status to started."""
        self.session.status = "running"
        
    def _on_cancelled(self) -> None:
        """Hook to update session status to cancelled."""
        self.session.status = "cancelled"

    def _on_complete(self) -> None:
        """Hook to update session status to complete."""
        self.session.status = "complete"

    def _on_error(self, message: str) -> None:
        """Hook to update session status to error."""
        self.session.status = "error"
        self.session.error = message
