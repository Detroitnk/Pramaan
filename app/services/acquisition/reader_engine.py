"""Drop-in acquisition-backed replacement for the CLI ``HashEngine``.

Purpose:
    Defines :class:`ReaderHashEngine`, an adapter that exposes the exact
    ``hash_file(record) -> HashResult`` surface the desktop ``ScanWorker`` already
    consumes, but computes each result through the Evidence Acquisition Layer
    (:class:`~app.services.acquisition.readers.StandardReader`) instead of
    ``folderhash.hasher.HashEngine``.

Responsibilities:
    - Acquire each discovered file via :class:`StandardReader`.
    - Bridge the resulting :class:`~app.models.acquisition.AcquisitionResult`
      back to a legacy :class:`folderhash.models.HashResult` via
      :func:`~app.services.acquisition.compat.to_hash_result`.
    - Reproduce ``HashEngine``'s ERROR ``error`` strings exactly so downstream
      consumers (Export columns, Hash Details dialog, Results table) cannot
      distinguish which engine produced a result.

Usage notes:
    This adapter is intentionally shaped like ``HashEngine``: same constructor
    ``(algorithms, chunk_size=...)`` and the same ``hash_file(record)`` method,
    so it drops into both the sequential and thread-pool hashing paths in
    ``ScanWorker`` (``engine.hash_file(record)`` and
    ``pool.submit(engine.hash_file, record)``) without changing any control
    flow, ordering, or cancellation logic.

    The underlying ``AcquisitionResult`` carries the full per-algorithm
    ``digests`` map, so the reconstructed ``HashResult`` preserves every
    configured algorithm in the exact order the user selected (the reader never
    sorts or reorders).

Architectural reasoning:
    Keeping the adapter separate from ``StandardReader`` preserves the clean
    reader contract (a reader returns an ``AcquisitionResult``) while giving the
    legacy pipeline the ``HashResult`` shape it still expects. Legacy models stay
    frozen; only the *producer* of ``HashResult`` changes.
"""

from __future__ import annotations

from folderhash.algorithms import HashAlgorithm
from folderhash.config import DEFAULT_CHUNK_SIZE
from folderhash.models import FileRecord, HashResult
from folderhash.models import FileStatus as LegacyFileStatus

from app.models.acquisition import AcquisitionResult
from app.models.status import FileStatus as AcquisitionFileStatus
from app.services.acquisition.compat import to_hash_result
from app.services.acquisition.readers import StandardReader

#: Legacy ``HashEngine`` ERROR wording, reproduced for byte-identical output.
#: ``HashEngine`` caught ``PermissionError`` first and emitted "Permission
#: denied" for *every* permission error (including a Windows sharing violation,
#: which Python raises as ``PermissionError``); a ``FileNotFoundError`` became
#: "File not found (removed during scan)"; any other ``OSError`` used the OS
#: ``strerror``. The acquisition layer refines a permission error into
#: ACCESS_DENIED vs. LOCKED and a missing file into NOT_FOUND, so those forensic
#: states are relabelled back to the exact legacy strings here. UNSUPPORTED /
#: HASH_FAILED originate from the generic ``OSError`` path in both engines and
#: already carry the same ``strerror``, so their message is preserved as-is.
_LEGACY_ERROR_MESSAGES: dict[AcquisitionFileStatus, str] = {
    AcquisitionFileStatus.ACCESS_DENIED: "Permission denied",
    AcquisitionFileStatus.LOCKED: "Permission denied",
    AcquisitionFileStatus.NOT_FOUND: "File not found (removed during scan)",
}


class ReaderHashEngine:
    """Acquisition-backed engine exposing the legacy ``hash_file`` surface.

    One instance is configured per scan with the user's selected algorithms,
    mirroring ``HashEngine``. Internally it drives a :class:`StandardReader` and
    bridges each result to a :class:`HashResult`.
    """

    def __init__(
        self,
        algorithms: list[HashAlgorithm],
        chunk_size: int = DEFAULT_CHUNK_SIZE,
    ) -> None:
        """Initialize the adapter.

        Args:
            algorithms: Algorithms to compute for every file, in user-selected
                order. Preserved verbatim by the reader (never sorted).
            chunk_size: Bytes read per iteration; must be positive.

        Raises:
            ValueError: If no algorithms are given or chunk size is invalid
                (raised by :class:`StandardReader`, matching ``HashEngine``).
        """
        self._reader = StandardReader(algorithms, chunk_size=chunk_size)

    @property
    def algorithm_names(self) -> list[str]:
        """Display names of the configured algorithms, in order.

        Present for parity with ``HashEngine.algorithm_names``.
        """
        return list(self._reader.algorithm_names)

    def hash_file(self, record: FileRecord) -> HashResult:
        """Acquire and hash one file, returning a legacy :class:`HashResult`.

        Behaviour matches ``HashEngine.hash_file``: errors never propagate; they
        are captured as an ERROR result so a scan always continues. On success
        the returned ``HashResult`` carries every configured algorithm's digest
        in selection order.

        Args:
            record: The file to hash.

        Returns:
            ``HASHED`` with the full ``digests`` map on success, or ``ERROR``
            with a legacy-equivalent ``error`` string on failure.
        """
        acquisition = self._reader.acquire(record)
        result = to_hash_result(acquisition, record)

        if result.status is LegacyFileStatus.ERROR:
            return self._with_legacy_error(result, record, acquisition)
        return result

    @staticmethod
    def _with_legacy_error(
        result: HashResult,
        record: FileRecord,
        acquisition: AcquisitionResult,
    ) -> HashResult:
        """Relabel an ERROR result's message to match ``HashEngine`` exactly.

        For the forensic states the legacy engine collapsed onto a fixed string
        (permission / missing), substitute that wording; otherwise keep the
        bridge's message (the OS ``strerror``, identical to what the legacy
        generic ``OSError`` branch produced).
        """
        legacy_message = _LEGACY_ERROR_MESSAGES.get(acquisition.status)
        if legacy_message is None:
            return result
        # Preserve the rich forensic status carried by the bridge (Phase 1E)
        # while only relabelling the human-readable message for parity.
        return HashResult(
            record=record,
            status=LegacyFileStatus.ERROR,
            error=legacy_message,
            acquisition_status=result.acquisition_status,
        )
