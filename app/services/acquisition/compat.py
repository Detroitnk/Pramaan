"""Backward-compatibility bridge for the Evidence Acquisition Layer.

Purpose:
    Maps a new :class:`~app.models.acquisition.AcquisitionResult` back onto the
    legacy :class:`folderhash.models.HashResult` so that, in a later phase, the
    acquisition pipeline can feed existing consumers (duplicate detection,
    exporters, reports, verification) without any of them changing.

Responsibilities:
    - Translate the forensic :class:`app.models.status.FileStatus` state machine
      onto the legacy ``folderhash.models.FileStatus`` (HASHED / SKIPPED /
      ERROR).
    - Copy the acquisition's full per-algorithm ``digests`` map onto the legacy
      ``HashResult.digests`` without discarding any digest.

Usage notes:
    Phase 1B introduces this bridge as foundation only; nothing in the running
    application calls it yet. The existing ``ScanWorker`` continues to produce
    ``HashResult`` objects directly via ``HashEngine`` and is untouched.

    Both ``AcquisitionResult`` (after the Phase 1A revision) and ``HashResult``
    carry a per-algorithm ``digests`` map, so the bridge copies the map
    verbatim -- every configured algorithm is preserved. The optional
    ``primary_algorithm`` argument is retained only for call-site compatibility
    with the pre-revision signature; it no longer affects the digests copied.

Architectural reasoning:
    Keeping the mapping in one small, well-tested function means the acquisition
    layer never has to import or mimic legacy status semantics internally, and
    the legacy models stay frozen.
"""

from __future__ import annotations

from folderhash.models import FileRecord, HashResult
from folderhash.models import FileStatus as LegacyFileStatus

from app.models.acquisition import AcquisitionResult
from app.models.status import FileStatus as AcquisitionFileStatus

#: Forensic acquisition status -> legacy hash status. Every non-acquired
#: forensic state collapses onto the legacy ``ERROR`` outcome, which is the
#: only failure state the legacy pipeline understands. ``ACQUIRED`` maps to
#: ``HASHED`` only when a digest is present (see :func:`to_hash_result`).
_STATUS_MAP: dict[AcquisitionFileStatus, LegacyFileStatus] = {
    AcquisitionFileStatus.ACQUIRED: LegacyFileStatus.HASHED,
    AcquisitionFileStatus.ACCESS_DENIED: LegacyFileStatus.ERROR,
    AcquisitionFileStatus.LOCKED: LegacyFileStatus.ERROR,
    AcquisitionFileStatus.NOT_FOUND: LegacyFileStatus.ERROR,
    AcquisitionFileStatus.HASH_FAILED: LegacyFileStatus.ERROR,
    AcquisitionFileStatus.UNSUPPORTED: LegacyFileStatus.ERROR,
    AcquisitionFileStatus.PARTIAL: LegacyFileStatus.ERROR,
}


def to_hash_result(
    result: AcquisitionResult,
    record: FileRecord,
    primary_algorithm: str | None = None,
) -> HashResult:
    """Translate an :class:`AcquisitionResult` into a legacy :class:`HashResult`.

    Args:
        result: The acquisition result to translate.
        record: The originating file record (``HashResult`` is record-anchored).
        primary_algorithm: Ignored; retained only for backward compatibility
            with the pre-revision signature. The full ``result.digests`` map is
            copied regardless, so no algorithm is dropped.

    Returns:
        A :class:`HashResult` equivalent to what the legacy ``HashEngine`` would
        have produced for the same outcome: status ``HASHED`` with the complete
        per-algorithm ``digests`` map on success, or ``ERROR`` carrying
        ``error_message`` on any non-acquired forensic state.
    """
    legacy_status = _STATUS_MAP.get(result.status, LegacyFileStatus.ERROR)

    if legacy_status is LegacyFileStatus.HASHED and result.digests:
        # Copy the full per-algorithm map verbatim; every configured algorithm
        # (MD5, SHA1, SHA256, SHA512, ...) is preserved for downstream consumers.
        return HashResult(
            record=record,
            status=LegacyFileStatus.HASHED,
            digests=dict(result.digests),
        )

    # Any non-acquired state (or an acquired state with no digests) is an error
    # in legacy terms; preserve the forensic reason where available. The precise
    # forensic state (ACCESS_DENIED / LOCKED / NOT_FOUND / HASH_FAILED /
    # UNSUPPORTED / PARTIAL) is carried on the optional ``acquisition_status``
    # field so downstream consumers can surface it instead of the generic
    # ERROR, without changing ``status`` (which stays ERROR for full backward
    # compatibility). The common HASHED path above leaves ``acquisition_status``
    # as None, so normal files render exactly as before.
    return HashResult(
        record=record,
        status=LegacyFileStatus.ERROR,
        error=result.error_message or result.status.value,
        acquisition_status=result.status.value,
    )
