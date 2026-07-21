"""Data models shared across FolderHash CLI modules.

These immutable dataclasses form the contract between the scanner, the hash
engine, and the output layer. Future features (exporters, verification,
duplicate detection) consume the same models, so their shape should remain
stable across versions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class FileStatus(Enum):
    """Outcome of processing a single file."""

    HASHED = "hashed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass(frozen=True)
class FileRecord:
    """A single file discovered by the scanner.

    Attributes:
        path: Absolute path to the file.
        relative_path: Path relative to the scan root (used for display).
        size: File size in bytes, or ``None`` if it could not be determined.
    """

    path: Path
    relative_path: Path
    size: int | None


@dataclass(frozen=True)
class HashResult:
    """The result of hashing one file with the selected algorithms.

    Attributes:
        record: The file that was processed.
        status: Whether hashing succeeded, was skipped, or failed.
        digests: Mapping of algorithm display name to hexadecimal digest.
        error: Human-readable reason when status is not ``HASHED``.
        acquisition_status: Optional finer-grained forensic acquisition state
            (e.g. ``"access_denied"``, ``"locked"``, ``"not_found"``) preserved
            from the Evidence Acquisition Layer. ``None`` for the ordinary CLI
            hashing path and for successfully hashed files, so existing
            behaviour is unchanged. This field is *additive and optional*: older
            pickled sessions that predate it unpickle fine (attribute access
            falls back to this class-level default), and the CLI never sets it.
    """

    record: FileRecord
    status: FileStatus
    digests: dict[str, str] = field(default_factory=dict)
    error: str | None = None
    acquisition_status: str | None = None

    @property
    def display_status(self) -> str:
        """Status string for display/serialization.

        Returns the finer-grained forensic :attr:`acquisition_status` when the
        acquisition layer supplied one, otherwise the legacy
        :attr:`status` value. This lets reports show ``ACCESS_DENIED`` /
        ``LOCKED`` etc. instead of a generic ``ERROR`` without changing the
        underlying :class:`FileStatus` contract that duplicate detection,
        verification, and integrity validation rely on.
        """
        return self.acquisition_status or self.status.value


@dataclass
class ScanSummary:
    """Aggregate statistics for a completed scan."""

    folders_scanned: int = 0
    files_discovered: int = 0
    files_hashed: int = 0
    files_skipped: int = 0
    errors: int = 0
    elapsed_seconds: float = 0.0
