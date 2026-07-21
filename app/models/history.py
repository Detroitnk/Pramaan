"""Scan history and pinned folder models.

:class:`ScanHistoryEntry` is an immutable summary of a completed scan, stored
in ``history.json``. It holds only metadata -- never full per-file results --
so the history list stays small. Full results, when persisted, live in a
separate session file keyed by ``session_id``.

:class:`PinnedFolder` represents a user-pinned directory that appears in the
sidebar for quick re-scanning. Stored in ``pinned_folders.json``. PinnedFolder
is mutable to support renaming.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class HistoryEntryType(str, Enum):
    SCAN = "scan"
    VERIFICATION = "verification"


@dataclass(frozen=True)
class ScanHistoryEntry:
    """Immutable metadata record for a past scan or verification."""

    session_id: str = ""
    folder: str = ""
    folder_name: str = ""
    entry_type: str = HistoryEntryType.SCAN.value
    algorithms: list[str] = field(default_factory=list)
    timestamp: str = ""
    total_files: int = 0
    files_hashed: int = 0
    duplicates: int = 0
    errors: int = 0
    elapsed_seconds: float = 0.0
    has_saved_results: bool = False
    status: str = "Complete"
    duplicate_groups: int = 0
    export_history: list[str] = field(default_factory=list)
    last_export_time: str | None = None

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "folder": self.folder,
            "folder_name": self.folder_name,
            "algorithms": self.algorithms,
            "timestamp": self.timestamp,
            "total_files": self.total_files,
            "files_hashed": self.files_hashed,
            "duplicates": self.duplicates,
            "errors": self.errors,
            "elapsed_seconds": self.elapsed_seconds,
            "has_saved_results": self.has_saved_results,
            "status": self.status,
            "duplicate_groups": self.duplicate_groups,
            "export_history": self.export_history,
            "last_export_time": self.last_export_time,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ScanHistoryEntry":
        return cls(
            session_id=data.get("session_id", ""),
            folder=data.get("folder", ""),
            folder_name=data.get("folder_name", ""),
            algorithms=list(data.get("algorithms", [])),
            timestamp=data.get("timestamp", ""),
            total_files=data.get("total_files", 0),
            files_hashed=data.get("files_hashed", 0),
            duplicates=data.get("duplicates", 0),
            errors=data.get("errors", 0),
            elapsed_seconds=data.get("elapsed_seconds", 0.0),
            has_saved_results=data.get("has_saved_results", False),
            status=data.get("status", "Complete"),
            duplicate_groups=data.get("duplicate_groups", 0),
            export_history=list(data.get("export_history", [])),
            last_export_time=data.get("last_export_time"),
        )


@dataclass
class PinnedFolder:
    """A user-pinned folder for quick sidebar access."""

    path: str = ""
    display_name: str = ""
    pinned_at: str = ""

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "display_name": self.display_name,
            "pinned_at": self.pinned_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PinnedFolder":
        return cls(
            path=data.get("path", ""),
            display_name=data.get("display_name", ""),
            pinned_at=data.get("pinned_at", ""),
        )
