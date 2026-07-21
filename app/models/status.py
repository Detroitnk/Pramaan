"""Forensic acquisition state machine.

Purpose:
    Defines :class:`FileStatus`, the explicit forensic outcome recorded for
    every discovered filesystem object as it passes through the Evidence
    Acquisition Layer.

Responsibilities:
    - Enumerate the mutually exclusive, non-binary states an acquisition
      attempt can end in (see EVIDENCE_ACQUISITION_ARCHITECTURE.md, section 4).

Usage notes:
    This is the *acquisition* status, distinct from the CLI engine's
    ``folderhash.models.FileStatus`` (HASHED/SKIPPED/ERROR), which remains the
    contract for the existing hashing pipeline. The two are intentionally kept
    separate: the CLI enum describes a hash outcome, this enum describes a
    forensic acquisition outcome. Downstream forensic consumers (Manifest,
    Integrity Validator, Report Engine) key off this enum.

Extension guidelines:
    New acquisition strategies (VSS, Raw Disk) may surface new failure modes.
    Add a new member here rather than overloading an existing one so that
    reports and the Integrity Validator can distinguish states precisely. Do
    not remove or renumber existing members -- persisted sessions and manifests
    reference these values by name.

Architectural reasoning:
    Binary success/exception outcomes are rejected. An evidence-integrity tool
    must record *why* a discovered file was not acquired (access denied vs.
    locked vs. missing) for court-ready reporting.
"""

from __future__ import annotations

from enum import Enum


class FileStatus(Enum):
    """Explicit forensic outcome of an acquisition attempt on one file.

    Members:
        ACQUIRED: Contents successfully read by the Acquisition Layer.
        ACCESS_DENIED: Blocked by Windows Security / NTFS ACLs (PermissionError).
        LOCKED: File exclusively locked by another process (sharing violation).
        NOT_FOUND: File disappeared between discovery and acquisition.
        HASH_FAILED: I/O error during read operations.
        UNSUPPORTED: File type structurally unsupported by the current strategy.
        PARTIAL: Acquisition began but could not complete the full byte stream.
    """

    ACQUIRED = "acquired"
    ACCESS_DENIED = "access_denied"
    LOCKED = "locked"
    NOT_FOUND = "not_found"
    HASH_FAILED = "hash_failed"
    UNSUPPORTED = "unsupported"
    PARTIAL = "partial"
