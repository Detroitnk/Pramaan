"""Evidence Acquisition Layer.

This package implements the Evidence Acquisition Layer described in
``.ai-docs/EVIDENCE_ACQUISITION_ARCHITECTURE.md``. It is solely responsible for
reading data from discovered filesystem paths and recording the forensic
outcome of each attempt as an
:class:`~app.models.acquisition.AcquisitionResult`.

Responsibilities:
    - Open discovered files at the I/O boundary (no TOCTOU pre-checks).
    - Stream bytes and drive cryptographic hashing via the CLI ``HashEngine``.
    - Trap permission / locking / missing-file conditions and map them onto the
      forensic :class:`~app.models.status.FileStatus` state machine.

Non-responsibilities:
    - Discovery / enumeration (owned by the discovery scanner).
    - Cryptographic algorithm implementation (owned by ``folderhash.hasher``).

Phase 1B note:
    Phase 1A introduced the models and the ``StandardReader``; Phase 1B adds the
    :class:`~app.services.acquisition.orchestrator.AcquisitionOrchestrator`
    (drives a reader over discovered records and aggregates an
    ``AcquisitionSummary``) and the ``to_hash_result`` compatibility bridge. This
    subsystem remains a standalone, opt-in service: the existing ``ScanWorker`` /
    ``ScanSession`` flow continues to use ``folderhash.hasher.HashEngine`` and
    ``folderhash.models.HashResult`` unchanged. See
    ``.ai-docs/EVIDENCE_ACQUISITION_ARCHITECTURE.md``.
"""

from __future__ import annotations

from app.services.acquisition.compat import to_hash_result
from app.services.acquisition.interfaces import ReaderInterface
from app.services.acquisition.orchestrator import (
    AcquisitionOrchestrator,
    AcquisitionOutcome,
    detect_administrator_mode,
)
from app.services.acquisition.reader_engine import ReaderHashEngine
from app.services.acquisition.readers import StandardReader
from app.services.acquisition.reporting import (
    acquisition_breakdown,
    build_acquisition_warning,
    evidence_completeness,
    summarize_hash_results,
    total_unacquired,
)

__all__ = [
    "ReaderInterface",
    "StandardReader",
    "AcquisitionOrchestrator",
    "AcquisitionOutcome",
    "detect_administrator_mode",
    "to_hash_result",
    "ReaderHashEngine",
    "summarize_hash_results",
    "acquisition_breakdown",
    "build_acquisition_warning",
    "evidence_completeness",
    "total_unacquired",
]
