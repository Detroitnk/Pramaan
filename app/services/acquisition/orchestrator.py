"""Evidence acquisition orchestration layer.

Purpose:
    Defines :class:`AcquisitionOrchestrator`, the Phase 1B component that drives
    a :class:`~app.services.acquisition.interfaces.ReaderInterface` over a stream
    of discovered :class:`~folderhash.models.FileRecord` objects and reduces the
    resulting :class:`~app.models.acquisition.AcquisitionResult` stream into a
    single immutable :class:`~app.models.acquisition.AcquisitionSummary`.

Responsibilities:
    - Iterate discovered records and delegate each to the injected reader.
    - Support cooperative cancellation via a caller-supplied predicate.
    - Detect the process elevation state for the summary.
    - Aggregate all per-file results into an ``AcquisitionSummary``.

Non-responsibilities:
    - Discovery / enumeration (owned by ``folderhash.scanner``).
    - Opening files and trapping I/O errors (owned by the reader).
    - Cryptographic algorithm implementation (owned by ``folderhash.hasher``).

Usage notes:
    This orchestrator is a standalone, opt-in service. Phase 1B introduces it as
    the acquisition pipeline foundation; it is intentionally NOT wired into the
    existing ``ScanWorker`` / ``ScanSession`` flow, which continues to use
    ``folderhash.hasher.HashEngine`` and ``folderhash.models.HashResult``
    unchanged. Wiring it into the desktop scan flow is a later phase.

Architectural reasoning:
    The reader is injected (dependency inversion) so future acquisition
    strategies (BackupPrivilege, VSS, Raw Disk) can be orchestrated without
    changing this layer -- exactly the decoupling described in
    ``.ai-docs/EVIDENCE_ACQUISITION_ARCHITECTURE.md``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from folderhash.algorithms import HashAlgorithm
from folderhash.config import DEFAULT_CHUNK_SIZE
from folderhash.models import FileRecord

from app.models.acquisition import AcquisitionResult, AcquisitionSummary
from app.services.acquisition.interfaces import ReaderInterface
from app.services.acquisition.readers import StandardReader


@dataclass(frozen=True)
class AcquisitionOutcome:
    """Immutable bundle of a completed acquisition run.

    Attributes:
        results: Per-file acquisition results in discovery order.
        summary: Aggregate statistics for the whole run.
        cancelled: Whether the run stopped early on a cancellation request.
    """

    results: tuple[AcquisitionResult, ...]
    summary: AcquisitionSummary
    cancelled: bool = False


def detect_administrator_mode() -> bool:
    """Best-effort check of whether the current process is elevated.

    Never raises: on any failure (unexpected platform, missing API) it returns
    ``False`` so acquisition can proceed in Standard mode. This mirrors the
    "observe, never modify" principle -- detection is passive.
    """
    import os

    try:
        # POSIX: root has uid 0.
        getuid = getattr(os, "getuid", None)
        if getuid is not None:
            return getuid() == 0
        # Windows: shell32.IsUserAnAdmin() returns non-zero when elevated.
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - detection must never break acquisition
        return False


class AcquisitionOrchestrator:
    """Drives a reader over discovered records and aggregates the outcome.

    One orchestrator wraps one :class:`ReaderInterface`. The reader owns opening
    files, permission handling, and streaming; the orchestrator owns iteration,
    cancellation, and aggregation only.
    """

    def __init__(
        self,
        reader: ReaderInterface,
        *,
        administrator_mode: bool | None = None,
    ) -> None:
        """Initialize the orchestrator.

        Args:
            reader: The acquisition reader to drive. Injected so any
                :class:`ReaderInterface` implementation can be orchestrated.
            administrator_mode: Elevation state to record on the summary. When
                ``None`` (default) it is auto-detected via
                :func:`detect_administrator_mode`.
        """
        self._reader = reader
        self._administrator_mode = (
            detect_administrator_mode()
            if administrator_mode is None
            else administrator_mode
        )

    @classmethod
    def with_standard_reader(
        cls,
        algorithms: list[HashAlgorithm],
        *,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        administrator_mode: bool | None = None,
    ) -> "AcquisitionOrchestrator":
        """Convenience constructor wiring a :class:`StandardReader`.

        Args:
            algorithms: Algorithms to compute for every acquired file.
            chunk_size: Bytes read per iteration; must be positive.
            administrator_mode: See :meth:`__init__`.

        Returns:
            An orchestrator backed by a freshly configured ``StandardReader``.
        """
        reader = StandardReader(algorithms, chunk_size=chunk_size)
        return cls(reader, administrator_mode=administrator_mode)

    @property
    def administrator_mode(self) -> bool:
        """Elevation state recorded on produced summaries."""
        return self._administrator_mode

    def acquire_all(
        self,
        records: Iterable[FileRecord],
        *,
        total_discovered: int | None = None,
        cancellation_requested: Callable[[], bool] | None = None,
        on_result: Callable[[FileRecord, AcquisitionResult], None] | None = None,
    ) -> AcquisitionOutcome:
        """Acquire every record and reduce the stream into an outcome.

        Args:
            records: Discovered files to acquire, in the order to process them.
            total_discovered: Files the enumerator found. Defaults to the number
                of records actually processed. Supply this when discovery and
                acquisition counts may differ (e.g. cancellation).
            cancellation_requested: Optional predicate polled before each file;
                when it returns ``True`` the run stops early and the outcome is
                marked ``cancelled``. Mirrors ``ScanSession.cancellation_requested``.
            on_result: Optional callback invoked after each acquisition with the
                originating record and its result (for progress reporting). Must
                not raise.

        Returns:
            An immutable :class:`AcquisitionOutcome`. When cancelled, the summary
            aggregates only the results produced before cancellation, and
            ``total_discovered`` (if supplied) is preserved so the shortfall is
            visible to downstream consumers.
        """
        results: list[AcquisitionResult] = []
        cancelled = False

        for record in records:
            if cancellation_requested is not None and cancellation_requested():
                cancelled = True
                break
            result = self._reader.acquire(record)
            results.append(result)
            if on_result is not None:
                on_result(record, result)

        summary = AcquisitionSummary.from_results(
            results,
            total_discovered=total_discovered,
            administrator_mode=self._administrator_mode,
        )
        return AcquisitionOutcome(
            results=tuple(results),
            summary=summary,
            cancelled=cancelled,
        )
