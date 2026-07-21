# Acquisition Result Specification

## 1. Overview
The `AcquisitionResult` is an immutable, foundational data transfer object (DTO) within the Evidence Acquisition Framework. It represents the absolute source of truth for a single file's journey through the acquisition pipeline.

By standardizing on a single, comprehensive object, downstream consumers (Manifest, Integrity Validator, Report Engine, Audit Logger) can operate deterministically without recalculating status or parsing generic exception strings.

## 2. Model Definition
The model must be strictly typed and frozen (immutable).

```python
from dataclasses import dataclass
from typing import Optional
from app.models.status import FileStatus

@dataclass(frozen=True)
class AcquisitionResult:
    """Immutable record of an acquisition attempt on a discovered file."""

    path: str
    status: FileStatus
    digests: dict[str, str]           # algorithm display name -> hex digest
    bytes_read: int
    acquisition_method: str
    error_code: Optional[int]
    error_message: Optional[str]
    retry_recommended: bool

    @property
    def hash_value(self) -> Optional[str]:
        """[DEPRECATED] Primary algorithm's digest, or None if unacquired.
        
        This property is strictly for temporary backward compatibility. 
        It safely returns None if the digests dictionary is empty (e.g. ACCESS_DENIED)
        and must never throw exceptions like StopIteration.
        """
        for digest in self.digests.values():
            return digest
        return None
```

### 2.1 Field Contracts
- **path:** The absolute path to the discovered filesystem object.
- **status:** The forensic state (`ACQUIRED`, `ACCESS_DENIED`, `LOCKED`, `NOT_FOUND`, `HASH_FAILED`, `UNSUPPORTED`, `PARTIAL`).
- **digests:** Mapping of algorithm display name to hexadecimal digest for **every** algorithm the acquisition was configured to compute (e.g. `{"MD5": "...", "SHA256": "..."}`). Empty (`{}`) if `status` is anything other than `ACQUIRED`. Insertion order matches the configured algorithm order, so the first entry is the primary algorithm.
- **bytes_read:** The exact number of bytes successfully read. `0` for failures.
- **acquisition_method:** The name of the reader plugin used (e.g., `"StandardReader"`, `"BackupPrivilegeReader"`).
- **error_code:** The native OS error code (e.g., `5` for ERROR_ACCESS_DENIED, `32` for ERROR_SHARING_VIOLATION).
- **error_message:** The localized or system error description.
- **retry_recommended:** A boolean indicating whether elevating privileges or utilizing a stronger acquisition method (e.g., VSS) is likely to succeed.

### 2.2 Contract Revision — `digests` replaces `hash_value` (Phase 1A Revision)
The original contract carried a single `hash_value: Optional[str]`. It was revised **before** the framework was wired into production code, upon discovering that live scans compute **multiple** algorithms per file and the entire downstream pipeline (Duplicate Detection, Verification, Export Engine — CSV/JSON/HTML/PDF, Hash Details Dialog, Results Table, History) consumes the full per-algorithm map via `HashResult.digests`.

A single `hash_value` would have caused **irreversible data loss** at the compatibility bridge: every secondary algorithm's digest would be silently dropped, blanking export columns and table cells for multi-algorithm scans.

**Resolution:**
- `hash_value` (field) → replaced by `digests: dict[str, str]` carrying every configured algorithm.
- `hash_value` is retained as a **read-only derived property** (the primary algorithm's digest = first entry) so callers needing one representative digest keep working. The authoritative source of truth is now `digests`.
- `StandardReader` computes and preserves every configured algorithm.
- The compatibility bridge (`to_hash_result`) copies the full `digests` map verbatim into `HashResult.digests`; **no digest is discarded.**

**Rationale for timing:** the acquisition framework was not yet consumed by any production code, making this the safest possible moment to correct the data contract (no downstream migration required).

### 2.3 Strict Implementation Rules
1. **Algorithm Ordering:** The `StandardReader` **MUST** preserve algorithm order exactly as selected by the user. No sorting. No alphabetizing. No reordering. The order must propagate unchanged into the `AcquisitionResult`, the compatibility bridge, the Export Engine, and the UI.
2. **Deprecation of `hash_value`:** Every new subsystem MUST consume `AcquisitionResult.digests` and never `hash_value`. The `hash_value` property exists only for temporary backward compatibility and will be removed in future iterations to prevent silent data loss.
3. **Immutability Limits:** While the `AcquisitionResult` dataclass is frozen, the standard Python `Dict` remains mutable. The long-term architectural recommendation is to transition `digests` to `MappingProxyType` or a `tuple` of tuples for true immutability. For Phase 1, a standard `dict` is accepted, provided no subsystem mutates it downstream.

## 3. Mandatory Release Validation
The architecture requires strict end-to-end regression testing before the framework is considered production-ready. No release may occur without validating multi-hash support across the entire stack.

**Mandatory Test Matrix:**
- Scan (Multi-algorithm support and algorithm ordering)
- Duplicate Detection (Cross-referencing secondary hashes)
- Verify (Strict verification of multi-algorithm manifests)
- Manifest (JSON structure correctness)
- Export PDF, DOCX, CSV, JSON, HTML (Column generation for all algorithms)
- Session Cache (SQLite serialization of the digests dictionary)
- History (Deserialization and UI restoration)

## 4. Acquisition Summary
At the conclusion of a scan session, all individual `AcquisitionResult` objects are aggregated into a single, immutable `AcquisitionSummary`.

```python
@dataclass(frozen=True)
class AcquisitionSummary:
    """Aggregate statistics for an entire acquisition session."""
    
    total_discovered: int
    total_acquired: int
    total_hashed: int
    total_access_denied: int
    total_locked: int
    total_missing: int
    primary_reader_used: str
    administrator_mode: bool
    retry_recommended: bool
```

### 3.1 Downstream Routing
The `AcquisitionSummary` is passed directly into:
1. **Report Engine:** To populate the evidence summary tables.
2. **Export Engine:** To serialize the metadata into PDF/JSON exports.
3. **Audit Logger:** To record a scan-completion event in the application log.
4. **History Service:** To persist the session context.
5. **UI Layer:** To render the final "Scan Complete" dialog.

## 4. Lifecycle & Ownership
1. **Creation:** The Evidence Acquisition Layer is the sole creator of the `AcquisitionResult`.
2. **Immutability:** Once returned, no component may alter the `AcquisitionResult`.
3. **Transmission:** The result is passed strictly down the pipeline (Discovery -> Acquisition -> Hashing -> Manifest).
4. **Aggregation:** The core orchestrator reduces the stream of results into the final `AcquisitionSummary`.
