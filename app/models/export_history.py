"""Export history models.

Represents a completed export operation for tracking, auditing, and re-export.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from app.services.export.contracts import ExportFormat, ExportSource


@dataclass
class ExportHistoryEntry:
    """Record of a past export execution."""

    session_id: str
    source: ExportSource
    formats: list[ExportFormat]
    destination: str
    filenames: list[str]
    file_count: int
    total_size_bytes: int = 0
    duration_seconds: float = 0.0
    success: bool = True
    error: str | None = None
    export_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict:
        """Serialize the entry to a JSON-compatible dictionary."""
        return {
            "export_id": self.export_id,
            "timestamp": self.timestamp,
            "session_id": self.session_id,
            "source": self.source.value,
            "formats": [f.value for f in self.formats],
            "destination": self.destination,
            "filenames": self.filenames,
            "file_count": self.file_count,
            "total_size_bytes": self.total_size_bytes,
            "duration_seconds": self.duration_seconds,
            "success": self.success,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: dict) -> ExportHistoryEntry:
        """Create an entry from a dictionary."""
        return cls(
            export_id=data.get("export_id", ""),
            timestamp=data.get("timestamp", ""),
            session_id=data.get("session_id", ""),
            source=ExportSource(data.get("source", "entire_scan")),
            formats=[ExportFormat(f) for f in data.get("formats", [])],
            destination=data.get("destination", ""),
            filenames=list(data.get("filenames", [])),
            file_count=data.get("file_count", 0),
            total_size_bytes=data.get("total_size_bytes", 0),
            duration_seconds=data.get("duration_seconds", 0.0),
            success=data.get("success", True),
            error=data.get("error"),
        )
