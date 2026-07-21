"""In-memory cache service for completed scan sessions.

Provides thread-safe storage of BaseSession objects (both ScanSession and VerificationSession), keeping HistoryService
focused on lightweight metadata. Keyed by session_id, ordered newest first,
and capped to a maximum size to limit memory usage.
"""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.base_session import BaseSession

logger = logging.getLogger(__name__)


class SessionCacheService:
    """In-memory cache for BaseSession objects.

    Thread Safety:
        All operations are synchronized using a reentrant lock.
    """

    def __init__(self, max_sessions: int = 10, max_cache_mb: int = 0) -> None:
        self._lock = threading.RLock()
        self._max_sessions = max(1, max_sessions)
        # SET-004: optional memory budget (MB). 0 disables the byte cap and
        # falls back to the count-based limit only.
        self._max_cache_bytes = max(0, int(max_cache_mb)) * 1024 * 1024
        self._sessions: dict[str, BaseSession] = {}
        self._sizes: dict[str, int] = {}
        self._order: list[str] = []
        self._load()

    @staticmethod
    def _estimate_size(session: BaseSession) -> int:
        """Estimate a session's in-memory footprint via its pickled size."""
        import pickle
        try:
            return len(pickle.dumps(session))
        except Exception:
            return 0

    def _evict_to_fit(self) -> None:
        """Evict oldest sessions until within count and memory limits.

        Caller must hold ``self._lock``.
        """
        # Count cap.
        while len(self._order) > self._max_sessions:
            self._evict_oldest()
        # Memory cap (keep at least one session so a single large scan is
        # never fully evicted out of existence).
        if self._max_cache_bytes > 0:
            while len(self._order) > 1 and sum(self._sizes.values()) > self._max_cache_bytes:
                self._evict_oldest()

    def _evict_oldest(self) -> None:
        """Remove the oldest cached session. Caller must hold ``self._lock``."""
        oldest_id = self._order.pop()
        self._sessions.pop(oldest_id, None)
        self._sizes.pop(oldest_id, None)
        logger.info(f"Evicted scan session from cache: {oldest_id}")

    def _load(self) -> None:
        import pickle
        from app.platform.paths import sessions_cache_file
        path = sessions_cache_file()
        if not path.exists():
            return
        try:
            with open(path, "rb") as f:
                data = pickle.load(f)
                self._sessions = data.get("sessions", {})
                self._order = data.get("order", [])
                self._sizes = {
                    sid: self._estimate_size(s) for sid, s in self._sessions.items()
                }
            logger.info(f"Loaded {len(self._order)} scan sessions from cache.")
        except Exception as e:
            logger.error(f"Failed to load session cache: {e}")

    def _save(self) -> None:
        import pickle
        import tempfile
        import os
        from app.platform.paths import sessions_cache_file
        path = sessions_cache_file()
        try:
            # Atomic write
            fd, tmp = tempfile.mkstemp(dir=path.parent)
            with os.fdopen(fd, "wb") as f:
                pickle.dump({"sessions": self._sessions, "order": self._order}, f)
            os.replace(tmp, path)
        except Exception as e:
            logger.error(f"Failed to save session cache: {e}")

    def add_session(self, session: BaseSession) -> None:
        """Cache a scan session.

        Moves the session to the front (newest) if it's already cached.
        Evicts the oldest session if the cache exceeds max_sessions.
        """
        sid = session.session_id
        with self._lock:
            if sid in self._sessions:
                # Update and move to front.
                self._sessions[sid] = session
                self._sizes[sid] = self._estimate_size(session)
                self._order.remove(sid)
                self._order.insert(0, sid)
                logger.debug(f"Updated session in cache: {sid}")
                self._evict_to_fit()
                self._save()
                return

            # Add to cache.
            self._sessions[sid] = session
            self._sizes[sid] = self._estimate_size(session)
            self._order.insert(0, sid)
            logger.info(f"Cached scan session: {sid} (total={len(self._order)})")

            # Enforce count + memory capacity.
            self._evict_to_fit()
            self._save()

    def update_limits(self, max_sessions: int | None = None, max_cache_mb: int | None = None) -> None:
        """Apply new capacity limits at runtime and evict to fit (SET-004).

        Called when the user changes Worker/Memory settings so the cache honours
        the new budget without a restart.
        """
        with self._lock:
            if max_sessions is not None:
                self._max_sessions = max(1, int(max_sessions))
            if max_cache_mb is not None:
                self._max_cache_bytes = max(0, int(max_cache_mb)) * 1024 * 1024
            self._evict_to_fit()
            self._save()

    def get_session(self, session_id: str) -> BaseSession | None:
        """Retrieve a cached BaseSession by ID, or None if not found."""
        with self._lock:
            return self._sessions.get(session_id)

    def list_sessions(self) -> list[BaseSession]:
        """Return all cached BaseSessions, ordered newest first."""
        with self._lock:
            return [self._sessions[sid] for sid in self._order if sid in self._sessions]

    def clear(self) -> None:
        """Clear all cached sessions."""
        with self._lock:
            self._sessions.clear()
            self._sizes.clear()
            self._order.clear()
            logger.info("Cleared scan session cache")
