"""History and pinned-folders persistence service.

Manages :class:`~app.models.history.ScanHistoryEntry` and
:class:`~app.models.history.PinnedFolder` with JSON file persistence:

* ``history.json`` — ordered list of recent scans (newest first)
* ``pinned_folders.json`` — ordered list of pinned folders

All reads/writes are thread-safe. Disk writes are atomic (temp + rename).
"""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from app.models.history import PinnedFolder, ScanHistoryEntry, HistoryEntryType
from app.models.scan_session import ScanSession
from app.models.verification_session import VerificationSession
from app.platform import paths

logger = logging.getLogger(__name__)


class HistoryService:
    """Thread-safe persistence for recent scans and pinned folders.

    Thread Safety:
        All public methods are guarded by an internal lock.
    """

    def __init__(self, max_recent: int = 50) -> None:
        self._lock = threading.RLock()
        self._max_recent = max(1, max_recent)
        self._recent: list[ScanHistoryEntry] = []
        self._pinned: list[PinnedFolder] = []
        self._listeners: list[Callable[[], None]] = []

    # -- Lifecycle ------------------------------------------------------------
    def load(self) -> None:
        """Load recent scans and pinned folders from disk."""
        with self._lock:
            self._recent = self._load_list(
                paths.history_file(), ScanHistoryEntry.from_dict
            )
            self._pinned = self._load_list(
                paths.pinned_folders_file(), PinnedFolder.from_dict
            )
            logger.info(
                "History loaded: %d recent, %d pinned",
                len(self._recent),
                len(self._pinned),
            )

    # -- Recent scans ---------------------------------------------------------
    @property
    def recent_scans(self) -> list[ScanHistoryEntry]:
        """Return recent scans, newest first (thread-safe copy)."""
        with self._lock:
            return list(self._recent)

    def get_scans(self, offset: int = 0, limit: int = 10) -> list[ScanHistoryEntry]:
        """Return a paginated slice of recent scans."""
        with self._lock:
            return [e for e in self._recent[offset:offset + limit]]

    def get_total_scans(self) -> int:
        """Return the total number of recent scans."""
        with self._lock:
            return len(self._recent)

    def add_scan(self, session: ScanSession) -> None:
        """Record a completed scan from a ScanSession.

        Creates a :class:`ScanHistoryEntry` from the session metadata and
        persists immediately.
        """
        summary = session.summary
        entry = ScanHistoryEntry(
            session_id=session.session_id,
            folder=session.folder,
            folder_name=Path(session.folder).name,
            entry_type=HistoryEntryType.SCAN.value,
            algorithms=list(session.algorithms),
            timestamp=datetime.now(timezone.utc).isoformat(),
            total_files=summary.files_discovered if summary else session.total_files,
            files_hashed=summary.files_hashed if summary else 0,
            duplicates=0,
            errors=summary.errors if summary else 0,
            elapsed_seconds=summary.elapsed_seconds if summary else 0.0,
            duplicate_groups=session.duplicate_analysis.duplicate_group_count if getattr(session, 'duplicate_analysis', None) else 0,
        )
        self._insert_entry(entry)

    def add_verification(self, session: VerificationSession) -> None:
        """Record a completed verification from a VerificationSession."""
        stats = session.statistics
        entry = ScanHistoryEntry(
            session_id=session.session_id,
            folder=session.target_directory,
            folder_name=Path(session.target_directory).name,
            entry_type=HistoryEntryType.VERIFICATION.value,
            algorithms=[],
            timestamp=datetime.now(timezone.utc).isoformat(),
            total_files=stats.total_files if stats else 0,
            files_hashed=stats.verified_files if stats else 0,
            duplicates=0,
            errors=stats.errors if stats else 0,
            elapsed_seconds=stats.elapsed_time_seconds if stats else 0.0,
            duplicate_groups=0,
        )
        self._insert_entry(entry)
        
    def _insert_entry(self, entry: ScanHistoryEntry) -> None:
        """Helper to insert an entry and save."""
        with self._lock:
            # Remove duplicate for same folder (keeps newest only) for same entry type.
            self._recent = [r for r in self._recent if not (r.folder == entry.folder and getattr(r, 'entry_type', HistoryEntryType.SCAN.value) == entry.entry_type)]
            self._recent.insert(0, entry)
            # Trim to max.
            self._recent = self._recent[: self._max_recent]
            self._save_recent()
        self._notify()

    def remove_recent(self, folder: str) -> None:
        """Remove a single entry from recent scans by folder path."""
        with self._lock:
            self._recent = [r for r in self._recent if r.folder != folder]
            self._save_recent()
        self._notify()

    def clear_recent(self) -> None:
        """Remove all recent scans."""
        with self._lock:
            self._recent.clear()
            self._save_recent()
        self._notify()

    def update_limit(self, max_recent: int) -> None:
        """Update the recent-scan retention limit and trim if needed.

        Called when the user changes ``max_recent_scans`` in settings so the
        limit takes effect at runtime without a restart (SET-001).
        """
        new_limit = max(1, int(max_recent))
        with self._lock:
            if new_limit == self._max_recent:
                return
            self._max_recent = new_limit
            trimmed = len(self._recent) > new_limit
            if trimmed:
                self._recent = self._recent[:new_limit]
                self._save_recent()
        if trimmed:
            self._notify()

    # -- Pinned folders -------------------------------------------------------
    @property
    def pinned_folders(self) -> list[PinnedFolder]:
        """Return pinned folders (thread-safe copy)."""
        with self._lock:
            return list(self._pinned)

    def pin_folder(self, folder_path: str, display_name: str = "") -> None:
        """Pin a folder. No-op if already pinned."""
        with self._lock:
            for p in self._pinned:
                if p.path == folder_path:
                    return  # already pinned
            name = display_name or Path(folder_path).name
            entry = PinnedFolder(
                path=folder_path,
                display_name=name,
                pinned_at=datetime.now(timezone.utc).isoformat(),
            )
            self._pinned.append(entry)
            self._save_pinned()
        self._notify()

    def unpin_folder(self, folder_path: str) -> None:
        """Remove a pinned folder by path."""
        with self._lock:
            self._pinned = [p for p in self._pinned if p.path != folder_path]
            self._save_pinned()
        self._notify()

    def rename_pinned(self, folder_path: str, new_name: str) -> None:
        """Rename the display name of a pinned folder."""
        with self._lock:
            for p in self._pinned:
                if p.path == folder_path:
                    p.display_name = new_name
                    break
            self._save_pinned()
        self._notify()

    def is_pinned(self, folder_path: str) -> bool:
        """Check if a folder is pinned."""
        with self._lock:
            return any(p.path == folder_path for p in self._pinned)

    # -- Change listeners -----------------------------------------------------
    def add_listener(self, callback: Callable[[], None]) -> None:
        """Register a callback invoked whenever data changes."""
        if callback not in self._listeners:
            self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[], None]) -> None:
        """Remove a registered callback."""
        if callback in self._listeners:
            self._listeners.remove(callback)

    def _notify(self) -> None:
        for cb in self._listeners:
            try:
                cb()
            except Exception:  # noqa: BLE001
                logger.warning("History listener error", exc_info=True)

    # -- Persistence ----------------------------------------------------------
    def _save_recent(self) -> None:
        self._save_list(
            paths.history_file(),
            [e.to_dict() for e in self._recent],
        )

    def _save_pinned(self) -> None:
        self._save_list(
            paths.pinned_folders_file(),
            [p.to_dict() for p in self._pinned],
        )

    @staticmethod
    def _save_list(filepath: Path, data: list[dict]) -> None:
        """Atomically write a JSON list to disk."""
        try:
            filepath.parent.mkdir(parents=True, exist_ok=True)
            tmp = filepath.with_suffix(".json.tmp")
            tmp.write_text(
                json.dumps(data, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            os.replace(tmp, filepath)
        except OSError as exc:
            logger.warning("Could not save %s: %s", filepath.name, exc)

    @staticmethod
    def _load_list(filepath: Path, from_dict) -> list:
        """Load a JSON list from disk, returning [] on any error."""
        if not filepath.exists():
            return []
        try:
            raw = json.loads(filepath.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return [from_dict(item) for item in raw if isinstance(item, dict)]
        except (json.JSONDecodeError, OSError, ValueError) as exc:
            logger.warning("Could not load %s: %s", filepath.name, exc)
        return []
