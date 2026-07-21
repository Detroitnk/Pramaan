"""Verification session models.

Purpose:
    Holds the authoritative state for a verification run, tracking the manifest, 
    the target directory, the stream of file results, and comprehensive statistics.

Responsibilities:
    - Maintains the accumulating list of `FileVerifyResult` objects.
    - Provides a thread-safe boundary for the worker thread to push results and 
      the UI thread to read progress.
    - Holds the immutable `VerificationStatistics` tracking throughput and bytes.

Usage notes:
    Instantiated by the `VerificationService`. Passed down to the `VerificationWorker`
    which calls `add_result()` continuously. The UI pulls from the `.results` 
    property to update the `VerificationTableModel`. Once status reaches `COMPLETE`,
    this object is treated as immutable and handed to the `HistoryService`.

Extension guidelines:
    Do not add arbitrary metadata to this class. If custom enterprise properties are 
    needed (e.g., AD Group info), subclass it into `EnterpriseVerificationSession`.

Architectural reasoning:
    Separating `VerificationSession` from `ScanSession` prevents a monolithic "God class".
    Inheriting from `BaseSession` allows the `SessionCacheService` and `ExportDialog`
    to manage this session identically to standard scans.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from folderhash.verification.verifier import FileVerifyResult, FileVerifyStatus
from app.models.base_session import BaseSession


class VerificationSessionStatus(Enum):
    """Lifecycle state of a verification session.
    
    Purpose: Ensures strong typing for the session's overall lifecycle state.
    """

    PENDING = "pending"
    VALIDATING = "validating"
    VERIFYING = "verifying"
    COMPLETE = "complete"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class VerificationStatistics:
    """Detailed metrics collected during a verification run.
    
    Purpose: Provides the Verification Dashboard with real-time analytics.
    
    Architectural reasoning: Grouped into a separate dataclass to prevent the 
    parent session class from bloating with 15+ individual properties. This object 
    can be easily serialized into JSON for forensic reporting.
    """

    total_files: int = 0
    verified_files: int = 0
    modified_files: int = 0
    missing_files: int = 0
    added_files: int = 0
    errors: int = 0
    warnings: int = 0
    
    total_bytes: int = 0
    verified_bytes: int = 0
    modified_bytes: int = 0
    missing_bytes: int = 0
    
    elapsed_time_seconds: float = 0.0
    average_throughput_mb_s: float = 0.0
    peak_throughput_mb_s: float = 0.0
    files_per_sec: float = 0.0
    bytes_per_sec: float = 0.0
    
    permission_failures: int = 0
    skipped_files: int = 0


@dataclass
class VerificationSession(BaseSession):
    """An active or completed verification run.
    
    Inherits thread-safe cancellation tracking from BaseSession.
    """

    manifest_path: str = ""
    target_directory: str = ""
    
    # Override status with the Verification-specific enum string value
    status: str = VerificationSessionStatus.PENDING.value
    
    strict_verification: bool = False
    ignore_timestamps: bool = False
    
    statistics: VerificationStatistics = field(default_factory=VerificationStatistics)
    
    # -- Private, lock-guarded state ------------------------------------------
    _results: list[FileVerifyResult] = field(default_factory=list, repr=False)
    _processed: int = field(default=0, repr=False)

    # -- Worker-thread writes -------------------------------------------------
    def add_result(self, result: FileVerifyResult) -> None:
        """Append a verification result. Called by the worker thread."""
        with self._lock:
            self._results.append(result)
            self._processed += 1

    # -- UI-thread reads ------------------------------------------------------
    @property
    def processed(self) -> int:
        """Number of files processed so far (thread-safe)."""
        with self._lock:
            return self._processed

    @property
    def results(self) -> list[FileVerifyResult]:
        """A snapshot copy of results collected so far (thread-safe)."""
        with self._lock:
            return list(self._results)

    def result_count(self) -> int:
        """Number of results collected so far (thread-safe)."""
        with self._lock:
            return len(self._results)
