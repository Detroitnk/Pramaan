"""Immutable acquisition data transfer objects.

Purpose:
    Defines :class:`AcquisitionResult` (the per-file source of truth for one
    acquisition attempt) and :class:`AcquisitionSummary` (the aggregate for an
    entire acquisition session), as specified in
    ACQUISITION_RESULT_SPECIFICATION.md.

Responsibilities:
    - Provide strictly-typed, frozen records that downstream consumers
      (Manifest, Integrity Validator, Report Engine, Audit Logger, History)
      can operate on deterministically without re-parsing exception strings.

Usage notes:
    The Evidence Acquisition Layer is the sole creator of ``AcquisitionResult``
    objects. Once returned, no component may alter them. The core orchestrator
    reduces a stream of results into a single ``AcquisitionSummary`` via
    :meth:`AcquisitionSummary.from_results`.

    Phase 1A note: nothing in the running application consumes these models yet.
    They are the foundation only; wiring into the scan pipeline is Phase 1B.

Extension guidelines:
    Keep both models frozen. Add fields with defaults rather than repurposing
    existing ones so persisted sessions remain readable.

Architectural reasoning:
    Standardizing on a single comprehensive DTO lets advanced acquisition
    strategies be hot-swapped without changing downstream consumers.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Optional

from app.models.status import FileStatus


@dataclass(frozen=True)
class AcquisitionResult:
    """Immutable record of an acquisition attempt on a single discovered file.

    Attributes:
        path: Absolute path to the discovered filesystem object.
        status: The forensic :class:`FileStatus` outcome.
        digests: Mapping of algorithm display name to hexadecimal digest for
            **every** algorithm the acquisition was configured to compute (e.g.
            ``{"MD5": "...", "SHA256": "..."}``). Empty unless ``status`` is
            ``ACQUIRED``. Insertion order matches the configured algorithm order,
            so the first entry is the primary algorithm.
        bytes_read: Exact number of bytes successfully read; ``0`` for failures.
        acquisition_method: Name of the reader used (e.g. ``"StandardReader"``).
        error_code: Native OS error code (e.g. ``5`` for ERROR_ACCESS_DENIED,
            ``32`` for ERROR_SHARING_VIOLATION); ``None`` on success.
        error_message: Localized / system error description; ``None`` on success.
        retry_recommended: Whether elevating privileges or a stronger method
            (e.g. VSS) is likely to succeed.

    Contract note (Phase 1A revision):
        The original single ``hash_value`` field was replaced by the ``digests``
        map because live scans compute multiple algorithms per file and every
        downstream consumer (Export, Duplicate Detection, Verification, UI)
        depends on the full per-algorithm map. ``hash_value`` is retained as a
        read-only *derived* property (the primary algorithm's digest) so callers
        that only need one digest keep working. See
        ``.ai-docs/ACQUISITION_RESULT_SPECIFICATION.md``.
    """

    path: str
    status: FileStatus
    digests: dict[str, str]
    bytes_read: int
    acquisition_method: str
    error_code: Optional[int]
    error_message: Optional[str]
    retry_recommended: bool

    @property
    def hash_value(self) -> Optional[str]:
        """Primary algorithm's digest, or ``None`` when nothing was acquired.

        Derived from :attr:`digests`: the first entry (configured algorithm
        order). Retained for backward compatibility with code and reports that
        reference a single representative digest; the authoritative source of
        truth is now :attr:`digests`.
        """
        for digest in self.digests.values():
            return digest
        return None


@dataclass(frozen=True)
class AcquisitionSummary:
    """Aggregate statistics for an entire acquisition session.

    Attributes:
        total_discovered: Files the enumerator found on disk.
        total_acquired: Files whose contents were successfully read.
        total_hashed: Files for which a hash was generated.
        total_access_denied: Files blocked by Windows Security / NTFS ACLs.
        total_locked: Files exclusively locked by another process.
        total_missing: Files that disappeared after discovery.
        primary_reader_used: Reader that produced most acquisitions.
        administrator_mode: Whether the process ran elevated.
        retry_recommended: Whether any unacquired file recommends a retry.
    """

    total_discovered: int
    total_acquired: int
    total_hashed: int
    total_access_denied: int
    total_locked: int
    total_missing: int
    primary_reader_used: str
    administrator_mode: bool
    retry_recommended: bool

    @classmethod
    def from_results(
        cls,
        results: Iterable[AcquisitionResult],
        *,
        total_discovered: Optional[int] = None,
        administrator_mode: bool = False,
    ) -> "AcquisitionSummary":
        """Reduce a stream of :class:`AcquisitionResult` into a summary.

        Args:
            results: The per-file acquisition results to aggregate.
            total_discovered: Files discovered by the enumerator. Defaults to
                the number of results when not supplied (every discovered file
                should yield exactly one result).
            administrator_mode: Whether the process ran elevated.

        Returns:
            An immutable :class:`AcquisitionSummary`.
        """
        results = list(results)

        total_acquired = 0
        total_hashed = 0
        total_access_denied = 0
        total_locked = 0
        total_missing = 0
        retry_recommended = False
        reader_counts: dict[str, int] = {}

        for result in results:
            reader_counts[result.acquisition_method] = (
                reader_counts.get(result.acquisition_method, 0) + 1
            )
            if result.retry_recommended:
                retry_recommended = True
            if result.status is FileStatus.ACQUIRED:
                total_acquired += 1
                if result.digests:
                    total_hashed += 1
            elif result.status is FileStatus.ACCESS_DENIED:
                total_access_denied += 1
            elif result.status is FileStatus.LOCKED:
                total_locked += 1
            elif result.status is FileStatus.NOT_FOUND:
                total_missing += 1

        primary_reader_used = (
            max(reader_counts, key=reader_counts.__getitem__)
            if reader_counts
            else ""
        )

        return cls(
            total_discovered=(
                total_discovered if total_discovered is not None else len(results)
            ),
            total_acquired=total_acquired,
            total_hashed=total_hashed,
            total_access_denied=total_access_denied,
            total_locked=total_locked,
            total_missing=total_missing,
            primary_reader_used=primary_reader_used,
            administrator_mode=administrator_mode,
            retry_recommended=retry_recommended,
        )
