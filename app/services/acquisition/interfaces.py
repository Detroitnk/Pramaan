"""Reader interface for the Evidence Acquisition Layer.

Purpose:
    Defines :class:`ReaderInterface`, the abstract contract every acquisition
    reader (Standard, BackupPrivilege, and future VSS / Raw Disk readers) must
    implement.

Responsibilities:
    - Declare the single ``acquire`` entry point that turns a discovered path
      into an immutable :class:`~app.models.acquisition.AcquisitionResult`.
    - Expose the reader's ``method_name`` so results and summaries can record
      which acquisition strategy produced them.

Usage notes:
    A reader owns opening the file, permission handling, and streaming bytes.
    The cryptographic digest is produced by the ``folderhash.algorithms`` hash
    layer (the same units the CLI ``HashEngine`` uses), so the separation of
    responsibilities described in EVIDENCE_ACQUISITION_ARCHITECTURE.md is
    preserved: the reader never implements crypto and the hash layer never
    opens files.

Extension guidelines:
    New strategies subclass :class:`ReaderInterface` and are selected by the
    (future) orchestrator. Readers must never modify permissions, take
    ownership, or rewrite metadata -- a forensic tool observes, never mutates.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from folderhash.models import FileRecord
from app.models.acquisition import AcquisitionResult


class ReaderInterface(ABC):
    """Abstract contract for an evidence acquisition reader.

    Implementations translate a single discovered :class:`FileRecord` into an
    immutable :class:`AcquisitionResult`, trapping every I/O failure at the
    handle-acquisition boundary rather than letting exceptions propagate.
    """

    @property
    @abstractmethod
    def method_name(self) -> str:
        """Stable identifier for this reader (e.g. ``"StandardReader"``).

        Recorded on every :class:`AcquisitionResult` and used to populate
        :attr:`AcquisitionSummary.primary_reader_used`.
        """
        raise NotImplementedError

    @abstractmethod
    def acquire(self, record: FileRecord) -> AcquisitionResult:
        """Acquire one discovered file and record the forensic outcome.

        Args:
            record: The discovered file to acquire.

        Returns:
            An immutable :class:`AcquisitionResult` describing the attempt.
            Implementations must never raise for expected I/O failures
            (permission denied, sharing violation, missing file, I/O error);
            those are mapped onto :class:`FileStatus` instead.
        """
        raise NotImplementedError
