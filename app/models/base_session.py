"""Base session model for polymorphic session handling.

Purpose:
    Provides an abstract foundation for all long-running sessions (Scan, Verify, Report)
    within FolderHash Desktop.

Responsibilities:
    - Maintains standard lifecycle timestamps (started_at, completed_at).
    - Tracks global status (pending, running, complete, error).
    - Provides a unified thread-safe cancellation lock mechanism.
    - Generates unique session identifiers.

Usage notes:
    This class is not meant to be instantiated directly. Inherit from `BaseSession` 
    when building concrete session models. Ensure subclasses leverage `_lock` when 
    mutating internal arrays or dictionaries to maintain UI-thread safety.

Extension guidelines:
    To introduce a new session type (e.g., ReportSession), inherit from this class.
    Override `__getstate__` and `__setstate__` only if adding additional unpicklable 
    objects (like custom threading primitives).

Architectural reasoning:
    Prior to v1.1.0, the SessionCacheService rigidly expected `ScanSession` objects. 
    By extracting common metadata into `BaseSession`, the caching layer, history 
    serialization layer, and Export Center adapter layer can rely on a polymorphic 
    base interface, adhering to the Open/Closed Principle.
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field


@dataclass
class BaseSession:
    """Abstract base class for all sessions.
    
    Provides standard lifecycle properties required by the UI, cache, and history.
    """

    session_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: str = "pending"
    started_at: str = ""
    completed_at: str | None = None
    error: str | None = None

    # -- Private, lock-guarded state for generic cancellation -----------------
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _cancellation_requested: bool = field(default=False, repr=False)

    def __getstate__(self) -> dict:
        state = self.__dict__.copy()
        # Remove the lock from the state to allow pickling
        state.pop('_lock', None)
        return state

    def __setstate__(self, state: dict) -> None:
        self.__dict__.update(state)
        # Recreate the lock upon unpickling
        self._lock = threading.Lock()

    def request_cancellation(self) -> None:
        """Signal the background worker to halt gracefully."""
        with self._lock:
            self._cancellation_requested = True

    @property
    def cancellation_requested(self) -> bool:
        """Check if a cancellation request has been issued."""
        with self._lock:
            return self._cancellation_requested
