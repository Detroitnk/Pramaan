"""Progress event model for scan operations.

A :class:`ProgressEvent` is emitted by the scan worker thread for each file
processed and delivered to the UI thread via the event bus. It is a plain,
immutable snapshot -- it carries no references to widgets or services.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProgressEvent:
    """Immutable snapshot of scan progress at a point in time.

    Attributes:
        processed: Files processed so far.
        total: Total files to process.
        percentage: Completion percentage, 0.0-100.0.
        current_file: Relative path of the file just processed.
        status: One of ``"scanning"``, ``"hashing"``, ``"complete"``, ``"error"``.
        elapsed_seconds: Seconds since the scan started.
        bytes_processed: Total bytes hashed so far.
        total_bytes: Total bytes to hash.
        estimated_remaining: Estimated seconds remaining, ``-1.0`` if unknown.
        files_per_second: Current throughput in files/second.
        bytes_per_second: Current throughput in bytes/second.
    """

    processed: int
    total: int
    percentage: float
    current_file: str
    status: str
    elapsed_seconds: float
    bytes_processed: int
    total_bytes: int
    estimated_remaining: float
    files_per_second: float
    bytes_per_second: float
