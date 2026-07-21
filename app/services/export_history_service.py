"""Export history persistence service.

Manages persistent logging of all completed export operations to export_history.json.
Allows listing recent exports, adding new ones, and clearing the history.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from typing import Callable

from app.models.export_history import ExportHistoryEntry
from app.platform import paths

logger = logging.getLogger(__name__)


class ExportHistoryService:
    """Thread-safe persistence for export history.

    Thread Safety:
        Guarded by an internal reentrant lock.
    """

    def __init__(self, max_entries: int = 50) -> None:
        self._lock = threading.RLock()
        self._max_entries = max(1, max_entries)
        self._entries: list[ExportHistoryEntry] = []
        self._listeners: list[Callable[[], None]] = []

    def add_listener(self, callback: Callable[[], None]) -> None:
        """Register a callback to run when the history changes."""
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[], None]) -> None:
        """Remove a previously registered callback."""
        with self._lock:
            if callback in self._listeners:
                self._listeners.remove(callback)

    def load(self) -> None:
        """Load history from disk."""
        with self._lock:
            file_path = paths.export_history_file()
            if not file_path.exists():
                self._entries = []
                return

            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    self._entries = [ExportHistoryEntry.from_dict(d) for d in data]
                else:
                    self._entries = []
                logger.info(f"Loaded {len(self._entries)} export history entries")
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"Failed to load export history, resetting: {exc}")
                self._entries = []

    def add_entry(self, entry: ExportHistoryEntry) -> None:
        """Add a new entry and persist it to disk."""
        with self._lock:
            self._entries.insert(0, entry)
            # Enforce max entries
            if len(self._entries) > self._max_entries:
                self._entries = self._entries[:self._max_entries]
            self._save()
        self._notify_listeners()

    def list_entries(self) -> list[ExportHistoryEntry]:
        """Return a snapshot copy of all history entries, newest first."""
        with self._lock:
            return list(self._entries)

    def get_exports(self, offset: int = 0, limit: int = 10) -> list[ExportHistoryEntry]:
        """Return a paginated slice of recent exports."""
        with self._lock:
            return [e for e in self._entries[offset:offset + limit]]

    def get_total_exports(self) -> int:
        """Return the total number of recent exports."""
        with self._lock:
            return len(self._entries)

    def clear(self) -> None:
        """Clear all entries from history and disk."""
        with self._lock:
            self._entries.clear()
            self._save()
        self._notify_listeners()

    def remove_entry(self, export_id: str) -> None:
        """Remove a specific entry from history and disk."""
        with self._lock:
            # Maintain ordering, atomic persistence, no exceptions if not found
            original_len = len(self._entries)
            self._entries = [e for e in self._entries if e.export_id != export_id]
            if len(self._entries) < original_len:
                self._save()
                
        # Notify outside the lock
        self._notify_listeners()

    def _save(self) -> None:
        """Write the current history list to disk atomically."""
        file_path = paths.export_history_file()
        temp_path = file_path.with_suffix(".tmp")
        try:
            # Ensure folder exists
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            serializable = [entry.to_dict() for entry in self._entries]
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(serializable, f, indent=2, ensure_ascii=False)
            
            # Atomic rename/replace
            if temp_path.exists():
                if file_path.exists():
                    os.replace(temp_path, file_path)
                else:
                    temp_path.rename(file_path)
            logger.debug(f"Saved {len(self._entries)} export history entries")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Failed to save export history: {exc}")
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except Exception:  # noqa: BLE001
                    pass

    def _notify_listeners(self) -> None:
        """Invoke all registered callbacks on change."""
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener()
            except Exception as exc:  # noqa: BLE001
                logger.error(f"Error in export history listener: {exc}")
