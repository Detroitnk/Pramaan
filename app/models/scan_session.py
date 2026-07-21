"""Scan session model.

A :class:`ScanSession` represents one active or completed scan in the Desktop
application. It holds the scan parameters, the accumulating CLI-engine results,
and a thread-safe view of live progress. The worker thread writes results and
progress; the UI thread reads them -- all access is guarded by a lock (see
``.ai-docs/THREADING_MODEL.md``).

After a scan completes, the session also computes :class:`DuplicateAnalysis`
by grouping results by their primary hash digest (no second hashing pass).
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

from folderhash.models import FileStatus, HashResult, ScanSummary

from app.models.duplicates import DuplicateAnalysis, DuplicateGroup

if TYPE_CHECKING:
    from app.models.acquisition import AcquisitionSummary


class ScanSessionStatus(Enum):
    """Lifecycle state of a scan session."""

    PENDING = "pending"
    SCANNING = "scanning"
    COMPLETE = "complete"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class ScanSession:
    """An active or completed scan.

    Thread Safety:
        ``results`` and the progress counters are written by the worker thread
        and read by the UI thread. Use the provided thread-safe methods
        (:meth:`add_result`, :meth:`request_cancellation`) and properties
        rather than touching the private fields directly.
    """

    folder: str
    algorithms: list[str]
    exclude_patterns: list[str] = field(default_factory=list)
    chunk_size: int = 1048576
    sort_key: str = "name"
    collect_stats: bool = True
    follow_symlinks: bool = False
    scan_hidden_files: bool = True
    max_file_size: int = 0

    session_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: ScanSessionStatus = ScanSessionStatus.PENDING
    started_at: str = ""
    completed_at: str | None = None

    total_files: int = 0
    total_bytes: int = 0
    current_file: str = ""
    error: str | None = None

    summary: ScanSummary | None = None
    duplicate_analysis: DuplicateAnalysis | None = None
    #: Forensic acquisition summary (Phase 1F). Optional and defaulted so older
    #: pickled/cached sessions that predate it load unchanged (attribute access
    #: falls back to this default). Populated by the scan worker on completion.
    acquisition_summary: "AcquisitionSummary | None" = None

    # -- Private, lock-guarded state ------------------------------------------
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _results: list[HashResult] = field(default_factory=list, repr=False)
    _processed: int = field(default=0, repr=False)
    _bytes_processed: int = field(default=0, repr=False)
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

    # -- Worker-thread writes -------------------------------------------------
    def add_result(self, result: HashResult, byte_size: int) -> None:
        """Append a hash result and advance the processed counters.

        Called by the worker thread once per file.
        """
        with self._lock:
            self._results.append(result)
            self._processed += 1
            self._bytes_processed += byte_size

    # -- UI-thread reads ------------------------------------------------------
    @property
    def processed(self) -> int:
        """Number of files processed so far (thread-safe)."""
        with self._lock:
            return self._processed

    @property
    def bytes_processed(self) -> int:
        """Total bytes processed so far (thread-safe)."""
        with self._lock:
            return self._bytes_processed

    @property
    def results(self) -> list[HashResult]:
        """A snapshot copy of results collected so far (thread-safe)."""
        with self._lock:
            return list(self._results)

    def result_count(self) -> int:
        """Number of results collected so far (thread-safe)."""
        with self._lock:
            return len(self._results)

    # -- Cancellation ---------------------------------------------------------
    def request_cancellation(self) -> None:
        """Signal the worker thread to stop (called by the UI thread)."""
        with self._lock:
            self._cancellation_requested = True

    @property
    def cancellation_requested(self) -> bool:
        """Whether cancellation has been requested (checked by the worker)."""
        with self._lock:
            return self._cancellation_requested

    # -- Duplicate Analysis ---------------------------------------------------
    def analyze_duplicates(self, primary_algorithm: str = "SHA256") -> None:
        """Analyze results for duplicate files by primary hash digest.

        Groups results by the primary algorithm's digest. Filters to groups
        with 2+ files. Creates a DuplicateAnalysis and stores it in
        ``self.duplicate_analysis``.

        Intended to be called after a scan completes, once all results are in.
        No second hashing pass occurs; it reuses existing digests.

        Args:
            primary_algorithm: The algorithm to use for grouping (default: SHA256).
                Must be in ``self.algorithms``.
        """
        # Get snapshot of all results
        all_results = self.results

        # Group by primary digest
        groups_dict: dict[str, list[HashResult]] = {}
        for result in all_results:
            # Only group successfully hashed files
            if result.status != FileStatus.HASHED:
                continue

            # Get digest for primary algorithm
            digest = result.digests.get(primary_algorithm)
            if not digest:
                continue

            if digest not in groups_dict:
                groups_dict[digest] = []
            groups_dict[digest].append(result)

        # Filter to groups with 2+ files
        duplicate_groups = []
        for digest, files in groups_dict.items():
            if len(files) >= 2:
                group = DuplicateGroup(
                    digest=digest,
                    algorithm=primary_algorithm,
                    files=files,
                )
                duplicate_groups.append(group)

        # Sort by wasted space (descending)
        duplicate_groups.sort(key=lambda g: g.wasted_space, reverse=True)

        self.duplicate_analysis = DuplicateAnalysis(
            duplicate_groups=duplicate_groups,
            primary_algorithm=primary_algorithm,
        )

