"""Synthetic ReportData factory for Export Engine v2 profiling/benchmarking.

Builds a fully populated, immutable ``ReportData`` DTO (and a matching
manifest dict that passes ``ReportValidator`` and ``IntegrityValidator``)
WITHOUT a live scan or ScanSession. This lets the benchmark/profiler drive
the real engine pipeline (Validate -> Layout -> Paginate -> Render ->
Integrity -> Embed) deterministically at arbitrary scale.

The digests are deterministic per-index so runs are repeatable and the
same synthetic dataset can be regenerated identically.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from app.services.export.models import (
    ReportData,
    EvidenceRecord,
    ReportFileRecord,
)

#: Algorithms mirrored into every file record + the manifest. SHA3-512 and
#: BLAKE2b are 128 hex chars (two 64-char wrapped lines) so the multi-line
#: hash rendering path is exercised, not just single-line SHA-256.
ALGORITHMS = ["SHA256", "SHA3-512"]


def _digest(seed: str, nbytes: int) -> str:
    """Deterministic hex digest of *nbytes* raw bytes (2*nbytes hex chars)."""
    return hashlib.blake2b(seed.encode("utf-8"), digest_size=nbytes).hexdigest()


def make_file_records(n: int) -> list[ReportFileRecord]:
    """Build *n* deterministic HASHED file records."""
    records: list[ReportFileRecord] = []
    append = records.append
    for i in range(n):
        rel = f"evidence/subdir_{i % 64}/file_{i:07d}.bin"
        append(
            ReportFileRecord(
                relative_path=rel,
                absolute_path=f"C:/cases/case-001/{rel}",
                size_bytes=(i * 5077) % 9_000_000,
                status="HASHED",
                hashes={
                    "SHA256": _digest(f"{i}-sha256", 32),
                    "SHA3-512": _digest(f"{i}-sha3", 64),
                },
                error=None,
            )
        )
    return records


def make_manifest(records: list[ReportFileRecord]) -> dict[str, Any]:
    """Build a manifest dict aligned with the HASHED records (counts must
    match exactly or ReportValidator/IntegrityValidator will reject it)."""
    files = [
        {
            "path": r.relative_path,
            "size": r.size_bytes,
            "modified": "2026-07-19T00:00:00+00:00",
            "hashes": dict(r.hashes),
        }
        for r in records
        if r.status.upper() == "HASHED"
    ]
    return {
        "manifest_version": "1.0",
        "tool": "Pramaan",
        "tool_version": "2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": "C:/cases/case-001",
        "algorithms": list(ALGORITHMS),
        "files": files,
    }


def make_report_data(n: int) -> ReportData:
    """Assemble a complete ReportData DTO for *n* files."""
    records = make_file_records(n)
    manifest = make_manifest(records)
    return ReportData(
        spec_version="1.0",
        report_title="Pramaan Integrity Report",
        tool_name="Pramaan",
        tool_version="2.0",
        generated_at_iso=datetime.now(timezone.utc).isoformat(),
        case_folder="C:/cases/case-001",
        session_id="bench-session-0001",
        algorithms_used=list(ALGORITHMS),
        scan_started_at="2026-07-19T00:00:00+00:00",
        scan_completed_at="2026-07-19T00:05:00+00:00",
        total_files_discovered=n,
        total_files_hashed=n,
        total_files_skipped=0,
        total_errors=0,
        elapsed_seconds=300.0,
        evidence_records=[EvidenceRecord(case_number="case-001")],
        file_records=records,
        manifest_dict=manifest,
    )
