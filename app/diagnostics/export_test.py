"""Round-trip export self-test.

Builds a minimal :class:`~app.models.scan_session.ScanSession` with one
synthetic :class:`~folderhash.models.HashResult`, then exercises every
:class:`~app.services.export_service.ExportFormat` by exporting to a temp
file, asserting the file exists and has size > 0, and deleting it.

Missing optional dependencies (``reportlab``, ``pikepdf``, ``python-docx``)
produce a ``"warn"`` result, not ``"fail"``, since those formats are optional
for basic operation.
"""

from __future__ import annotations

import time
from pathlib import Path

from app.diagnostics.report import CheckResult


#: Formats that depend on optional third-party libraries. A missing dep
#: downgrades the result from ``"fail"`` to ``"warn"``.
_OPTIONAL_FORMATS = {"PDF", "DOCX"}


def _build_synthetic_session() -> "ScanSession":
    """Build a minimal but real :class:`ScanSession` for export testing.

    Uses the real constructors (not mocks) so the test exercises the same
    code paths as a real export, including ``_build_report_metadata``.
    """
    from folderhash.models import FileRecord, FileStatus, HashResult, ScanSummary
    from app.models.scan_session import ScanSession, ScanSessionStatus
    from datetime import datetime, timezone

    # One synthetic hashed file
    record = FileRecord(
        path=Path("C:/diag_test/sample.txt"),
        relative_path=Path("sample.txt"),
        size=42,
    )
    result = HashResult(
        record=record,
        status=FileStatus.HASHED,
        digests={"SHA256": "a" * 64},
    )

    session = ScanSession(
        folder="C:/diag_test",
        algorithms=["SHA256"],
    )
    session.status = ScanSessionStatus.COMPLETE
    session.started_at = datetime.now(timezone.utc).isoformat()
    session.completed_at = datetime.now(timezone.utc).isoformat()
    session.summary = ScanSummary(
        folders_scanned=1,
        files_discovered=1,
        files_hashed=1,
        files_skipped=0,
        errors=0,
        elapsed_seconds=0.001,
    )
    session.add_result(result, 42)

    return session


def run_export_self_test() -> list[CheckResult]:
    """Exercise every export format and return check results."""
    from app.platform import paths
    from app.services.export.contracts import (
        ExportFormat,
        ExportMetadata,
        ExportRequest,
        ExportSource,
    )
    from app.services.export.facade import ExportFacade

    session = _build_synthetic_session()
    service = ExportFacade()
    temp_dir = paths.temp_dir()
    temp_dir.mkdir(parents=True, exist_ok=True)

    results: list[CheckResult] = []

    for fmt in ExportFormat:
        t0 = time.perf_counter()
        dest = temp_dir / f"diag_export_test.{fmt.value}"

        try:
            request = ExportRequest(
                session=session,
                source=ExportSource.ENTIRE_SCAN,
                format=fmt,
                metadata=ExportMetadata(),
                destination=dest,
            )

            export_result = service.export(request)

            if not export_result.success:
                # Check if this is an optional format with a missing dep
                is_optional = fmt.value.upper() in _OPTIONAL_FORMATS
                elapsed = (time.perf_counter() - t0) * 1000
                results.append(CheckResult(
                    name=f"export_{fmt.value}",
                    status="warn" if is_optional else "fail",
                    detail=f"{fmt.value.upper()} export failed: {export_result.error}",
                    elapsed_ms=elapsed,
                    data={
                        "format": fmt.value,
                        "error": export_result.error,
                        "optional": is_optional,
                    },
                ))
                continue

            # Verify file exists and has content
            if not dest.exists():
                elapsed = (time.perf_counter() - t0) * 1000
                results.append(CheckResult(
                    name=f"export_{fmt.value}",
                    status="fail",
                    detail=f"{fmt.value.upper()} export produced no file",
                    elapsed_ms=elapsed,
                    data={"format": fmt.value},
                ))
                continue

            file_size = dest.stat().st_size
            if file_size == 0:
                elapsed = (time.perf_counter() - t0) * 1000
                results.append(CheckResult(
                    name=f"export_{fmt.value}",
                    status="fail",
                    detail=f"{fmt.value.upper()} export produced empty file",
                    elapsed_ms=elapsed,
                    data={"format": fmt.value, "size": 0},
                ))
                continue

            elapsed = (time.perf_counter() - t0) * 1000
            results.append(CheckResult(
                name=f"export_{fmt.value}",
                status="pass",
                detail=f"{fmt.value.upper()} OK ({file_size:,} bytes, {elapsed:.0f}ms)",
                elapsed_ms=elapsed,
                data={"format": fmt.value, "size": file_size},
            ))

        except ImportError as exc:
            # Missing dependency for this format
            elapsed = (time.perf_counter() - t0) * 1000
            is_optional = fmt.value.upper() in _OPTIONAL_FORMATS
            results.append(CheckResult(
                name=f"export_{fmt.value}",
                status="warn" if is_optional else "fail",
                detail=f"{fmt.value.upper()} dependency missing: {exc}",
                elapsed_ms=elapsed,
                data={
                    "format": fmt.value,
                    "error": str(exc),
                    "optional": is_optional,
                },
            ))
        except Exception as exc:  # noqa: BLE001
            elapsed = (time.perf_counter() - t0) * 1000
            results.append(CheckResult(
                name=f"export_{fmt.value}",
                status="fail",
                detail=f"{fmt.value.upper()} export error: {exc}",
                elapsed_ms=elapsed,
                data={"format": fmt.value, "error": str(exc)},
            ))
        finally:
            # Clean up test file
            try:
                if dest.exists():
                    dest.unlink()
            except OSError:
                pass

    return results
