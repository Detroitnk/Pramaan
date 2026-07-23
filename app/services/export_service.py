"""Export service — professional export framework for FolderHash Desktop.

Provides a reusable export framework with strategy-pattern format exporters,
rich metadata options, duplicate analysis export, and background-thread
execution.  The service is UI-agnostic (per AD-003) — the dialog collects
user options into an :class:`ExportRequest`, and this service performs all
generation.

Architecture decisions:
    - AD-016: Strategy pattern for export formats
    - AD-017: ExportService as reusable framework
    - AD-018: Desktop enriched exporters (extend, never modify CLI engine)

Thread Safety:
    :meth:`export_async` runs on a daemon thread.  The ``on_complete`` callback
    is invoked on the **calling thread** — callers should use ``EventBus``
    or ``QMetaObject.invokeMethod`` to marshal back to the UI thread.
"""

from __future__ import annotations

import csv
import io
import json
import logging
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from html import escape
from pathlib import Path
from typing import Any, Callable, Sequence

from folderhash.models import FileStatus, HashResult, ScanSummary
from folderhash.utils import format_duration, format_size

from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from app.models.scan_session import ScanSession
from app.services.export.models import CaseDetails

logger = logging.getLogger(__name__)

# Diagnostic checkpoint logging (v1.8.0). Pure no-op when --diagnostic is off.
from app.diagnostics import runtime as _diag_runtime

def _diag(msg: str, **fields: object) -> None:
    """Log a diagnostic checkpoint if diagnostic mode is active."""
    if _diag_runtime.is_diagnostic_mode():
        logging.getLogger("pramaan.diagnostics").debug(msg, extra=fields)


# ---------------------------------------------------------------------------
# Enums & data models
# ---------------------------------------------------------------------------

class ExportSource(Enum):
    """What data to include in the export."""

    ENTIRE_SCAN = "entire_scan"
    DUPLICATE_ANALYSIS = "duplicate_analysis"
    SELECTED_FILES = "selected_files"
    SELECTED_DUPLICATE_GROUP = "selected_duplicate_group"
    FILTERED_RESULTS = "filtered_results"


class ExportFormat(Enum):
    """Output file format."""

    TXT = "txt"
    CSV = "csv"
    JSON = "json"
    HTML = "html"
    MANIFEST = "manifest"
    PDF = "pdf"
    DOCX = "docx"


@dataclass
class ExportMetadata:
    """Flags controlling which metadata sections to include.

    All default to ``True`` for a comprehensive export.
    """

    scan_info: bool = True
    algorithms: bool = True
    timestamps: bool = True
    duplicate_summary: bool = True
    file_sizes: bool = True
    relative_paths: bool = True
    absolute_paths: bool = True
    errors: bool = True
    warnings: bool = True


@dataclass
class ExportRequest:
    """Everything the export service needs to perform an export.

    Built by the UI dialog and handed to :meth:`ExportService.export`.
    """

    session: ScanSession
    source: ExportSource
    format: ExportFormat
    metadata: ExportMetadata
    destination: Path

    # Optional: only used for SELECTED_FILES / SELECTED_DUPLICATE_GROUP
    selected_results: list[HashResult] = field(default_factory=list)
    selected_group: DuplicateGroup | None = None

    # Optional: author name embedded in generated manifests/reports (SET-003).
    author: str = ""

    # Optional: mandatory case metadata (single source of truth).
    case_details: CaseDetails | None = None


@dataclass(frozen=True)
class ExportResult:
    """Outcome of an export operation."""

    success: bool
    file_path: Path
    file_count: int = 0
    file_size_bytes: int = 0
    error: str | None = None
    format_name: str = ""
    request: ExportRequest | None = None


# ---------------------------------------------------------------------------
# Export Service
# ---------------------------------------------------------------------------

class ExportService:
    """Professional export framework.

    Reusable by Reports, Verify, and Enterprise modules.  The service accepts
    an :class:`ExportRequest` and produces an :class:`ExportResult`.  Format
    selection is handled via the strategy pattern — each format has its own
    exporter method.
    """

    # Maps ExportFormat → method name
    _FORMAT_METHODS: dict[ExportFormat, str] = {
        ExportFormat.TXT: "_export_txt",
        ExportFormat.CSV: "_export_csv",
        ExportFormat.JSON: "_export_json",
        ExportFormat.HTML: "_export_html",
        ExportFormat.MANIFEST: "_export_manifest",
        ExportFormat.PDF: "_export_pdf",
        ExportFormat.DOCX: "_export_docx",
    }

    def export(self, request: ExportRequest) -> ExportResult:
        """Perform an export synchronously.

        Args:
            request: Fully specified export request.

        Returns:
            Result describing success/failure and file metrics.
        """
        try:
            results = self._resolve_results(request)
            method_name = self._FORMAT_METHODS[request.format]
            method = getattr(self, method_name)
            content = method(request, results)

            # Write to disk.  Binary formats (PDF, DOCX) write directly and
            # return None; text formats return a string to be written here.
            request.destination.parent.mkdir(parents=True, exist_ok=True)
            if content is not None:
                request.destination.write_text(content, encoding="utf-8-sig" if request.format is ExportFormat.CSV else "utf-8")

            file_size = request.destination.stat().st_size

            logger.info(
                "Export complete",
                extra={
                    "format": request.format.value,
                    "file_count": len(results),
                    "file_size": file_size,
                    "path": str(request.destination),
                },
            )

            return ExportResult(
                success=True,
                file_path=request.destination,
                file_count=len(results),
                file_size_bytes=file_size,
                format_name=request.format.value.upper(),
                request=request,
            )

        except Exception as exc:  # noqa: BLE001
            logger.error("Export failed: %s", exc, exc_info=True)
            return ExportResult(
                success=False,
                file_path=request.destination,
                error=str(exc),
                format_name=request.format.value.upper(),
                request=request,
            )

    def export_async(
        self,
        request: ExportRequest,
        on_complete: Callable[[ExportResult], None] | None = None,
    ) -> None:
        """Run the export on a background thread.

        Args:
            request: Fully specified export request.
            on_complete: Called with the result when done.  **Not** marshaled
                to the UI thread — caller is responsible for that.
        """

        def _worker() -> None:
            result = self.export(request)
            if on_complete is not None:
                on_complete(result)

        thread = threading.Thread(target=_worker, daemon=True, name="export-worker")
        thread.start()

    # -- Result resolution ---------------------------------------------------

    def _resolve_results(self, request: ExportRequest) -> list[HashResult]:
        """Pick the right set of results for the export source."""
        source = request.source
        session = request.session

        if source is ExportSource.ENTIRE_SCAN:
            base_results = session.results
        elif source is ExportSource.DUPLICATE_ANALYSIS:
            if session.duplicate_analysis is None:
                base_results = []
            else:
                all_files: list[HashResult] = []
                for group in session.duplicate_analysis.duplicate_groups:
                    all_files.extend(group.files)
                base_results = all_files
        elif source is ExportSource.SELECTED_FILES:
            base_results = list(request.selected_results)
        elif source is ExportSource.SELECTED_DUPLICATE_GROUP:
            if request.selected_group is not None:
                base_results = list(request.selected_group.files)
            else:
                base_results = []
        elif source is ExportSource.FILTERED_RESULTS:
            base_results = list(request.selected_results)
        else:
            base_results = session.results

        # Adapt FileVerifyResult into a HashResult-compatible interface for formatting
        if getattr(session, "session_type", "scan") == "verification":
            class RecordMock:
                def __init__(self, path_str):
                    self.path = Path(path_str)
                    self.relative_path = self.path
                    self.size = None
            
            class VerifyResultAdapter:
                def __init__(self, res):
                    self._r = res
                    self.status = res.status
                    self.error = res.details or ""
                    self.record = RecordMock(res.path)
                    
                    self.digests = {}
                    if hasattr(res, "actual_hashes"):
                        self.digests.update(res.actual_hashes)
                    if hasattr(res, "expected_hashes"):
                        for k, v in res.expected_hashes.items():
                            if k not in self.digests:
                                self.digests[k] = v

            return [VerifyResultAdapter(r) if hasattr(r, "expected_hashes") else r for r in base_results]
        
        return base_results

    # -- Metadata helpers ----------------------------------------------------

    def _build_metadata_info(self, request: ExportRequest) -> dict[str, Any]:
        """Route to the correct metadata builder based on session type."""
        if getattr(request.session, "session_type", "scan") == "verification":
            return self._build_verification_info(request)
        return self._build_scan_info(request)

    def _build_verification_info(self, request: ExportRequest) -> dict[str, Any]:
        """Gather metadata about the verification run for export headers."""
        session = request.session
        meta = request.metadata
        info: dict[str, Any] = {}

        if meta.scan_info:
            info["folder"] = session.folder
            info["session_id"] = session.session_id

        if meta.algorithms:
            info["algorithms"] = list(session.algorithms)

        if meta.timestamps:
            info["started_at"] = session.started_at or ""
            info["completed_at"] = session.completed_at or ""
            info["exported_at"] = datetime.now(timezone.utc).isoformat()

        if session.summary and meta.scan_info:
            s = session.summary
            info["verify_summary"] = {
                "total_files": getattr(s, "total_files", 0),
                "verified_files": getattr(s, "verified_files", 0),
                "modified_files": getattr(s, "modified_files", 0),
                "missing_files": getattr(s, "missing_files", 0),
                "added_files": getattr(s, "added_files", 0),
                "errors": getattr(s, "errors", 0),
                "elapsed_seconds": round(s.elapsed_seconds, 4),
                "elapsed_display": format_duration(s.elapsed_seconds),
            }

        return info

    def _build_scan_info(self, request: ExportRequest) -> dict[str, Any]:
        """Gather metadata about the scan for export headers."""
        session = request.session
        meta = request.metadata
        info: dict[str, Any] = {}

        if meta.scan_info:
            info["folder"] = session.folder
            info["session_id"] = session.session_id

        if meta.algorithms:
            info["algorithms"] = list(session.algorithms)

        if meta.timestamps:
            info["started_at"] = session.started_at or ""
            info["completed_at"] = session.completed_at or ""
            info["exported_at"] = datetime.now(timezone.utc).isoformat()

        if session.summary and meta.scan_info:
            s = session.summary
            info["scan_summary"] = {
                "folders_scanned": s.folders_scanned,
                "files_discovered": s.files_discovered,
                "files_hashed": s.files_hashed,
                "files_skipped": s.files_skipped,
                "errors": s.errors,
                "elapsed_seconds": round(s.elapsed_seconds, 4),
                "elapsed_display": format_duration(s.elapsed_seconds),
            }

        if meta.duplicate_summary and session.duplicate_analysis and not session.duplicate_analysis.is_empty():
            da = session.duplicate_analysis
            info["duplicate_analysis"] = {
                "duplicate_groups": da.duplicate_group_count,
                "duplicate_files": da.duplicate_file_count,
                "wasted_space": da.total_wasted_space,
                "wasted_space_display": format_size(da.total_wasted_space),
                "primary_algorithm": da.primary_algorithm,
            }

        return info

    def _format_result_row(self, result: HashResult, meta: ExportMetadata) -> dict[str, Any]:
        """Format a single HashResult into a serializable dict."""
        row: dict[str, Any] = {}
        row["file"] = result.record.relative_path.as_posix()

        if meta.absolute_paths:
            row["absolute_path"] = str(result.record.path)

        if meta.file_sizes:
            row["size"] = result.record.size
            row["size_display"] = format_size(result.record.size)

        row["status"] = getattr(result, "display_status", result.status.value)

        if result.digests:
            row["hashes"] = dict(result.digests)

        if meta.errors and result.error:
            row["error"] = result.error

        return row

    # -- Strategy: TXT -------------------------------------------------------



    def _export_txt(self, request: ExportRequest, results: list[HashResult]) -> str:
        """Produce a readable forensic-style text report."""
        meta = request.metadata
        session = request.session
        sep = "=" * 72
        thin = "-" * 72
        lines: list[str] = []

        # Header.
        lines.append(sep)
        lines.append("  Pramaan — Export Report")
        lines.append(sep)
        lines.append("")

        # Scan info.
        info = self._build_metadata_info(request)
        if "folder" in info:
            lines.append(f"  Folder             : {info['folder']}")
        if "algorithms" in info:
            lines.append(f"  Algorithms         : {', '.join(info['algorithms'])}")
        if "started_at" in info:
            lines.append(f"  Scan Started       : {info['started_at']}")
        if "completed_at" in info:
            lines.append(f"  Scan Completed     : {info['completed_at']}")
        if "exported_at" in info:
            lines.append(f"  Export Generated   : {info['exported_at']}")
        if "session_id" in info:
            lines.append(f"  Session ID         : {info['session_id']}")

        if "scan_summary" in info:
            s = info["scan_summary"]
            lines.append("")
            lines.append(thin)
            lines.append("  Scan Summary")
            lines.append(thin)
            lines.append(f"  Folders Scanned    : {s['folders_scanned']}")
            lines.append(f"  Files Discovered   : {s['files_discovered']}")
            lines.append(f"  Files Hashed       : {s['files_hashed']}")
            lines.append(f"  Files Skipped      : {s['files_skipped']}")
            lines.append(f"  Errors             : {s['errors']}")
            lines.append(f"  Elapsed            : {s['elapsed_display']}")
            
        if "verify_summary" in info:
            s = info["verify_summary"]
            lines.append("")
            lines.append(thin)
            lines.append("  Verification Summary")
            lines.append(thin)
            lines.append(f"  Total Files        : {s['total_files']}")
            lines.append(f"  Verified Files     : {s['verified_files']}")
            lines.append(f"  Modified Files     : {s['modified_files']}")
            lines.append(f"  Missing Files      : {s['missing_files']}")
            lines.append(f"  Added Files        : {s['added_files']}")
            lines.append(f"  Errors             : {s['errors']}")
            lines.append(f"  Elapsed            : {s['elapsed_display']}")

        if "duplicate_analysis" in info:
            da = info["duplicate_analysis"]
            lines.append("")
            lines.append(thin)
            lines.append("  Duplicate Analysis")
            lines.append(thin)
            lines.append(f"  Duplicate Groups   : {da['duplicate_groups']}")
            lines.append(f"  Duplicate Files    : {da['duplicate_files']}")
            lines.append(f"  Wasted Space       : {da['wasted_space_display']}")
            lines.append(f"  Algorithm          : {da['primary_algorithm']}")

        lines.append("")
        lines.append(sep)
        lines.append(f"  File Results ({len(results):,} files)")
        lines.append(sep)
        lines.append("")

        # File results.
        for result in results:
            rel = result.record.relative_path.as_posix()
            if result.status is FileStatus.HASHED:
                lines.append(f"  {rel}")
                if meta.file_sizes and result.record.size is not None:
                    lines.append(f"    Size: {format_size(result.record.size)}")
                if meta.absolute_paths:
                    lines.append(f"    Path: {result.record.path}")
                for algo, digest in result.digests.items():
                    lines.append(f"    {algo}: {digest}")
            else:
                lines.append(f"  {rel}  [{result.status.value.upper()}]")
                if result.error and meta.errors:
                    lines.append(f"    Reason: {result.error}")
            lines.append("")

        lines.append(sep)
        lines.append(f"  End of report — {len(results):,} files exported")
        lines.append(sep)
        lines.append("")

        return "\n".join(lines) + "\n"

    def _export_manifest(self, request: ExportRequest, results: list[HashResult]) -> str:
        """Format results as a FolderHash Manifest JSON."""
        from folderhash.manifest import ManifestGenerator
        import json
        
        session = request.session
        root_path = Path(session.folder)
        algorithms = session.algorithms
        
        generator = ManifestGenerator()
        doc = generator.generate_dict(results, root_path, algorithms, author=request.author, include_all_statuses=True)

        return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"

    # -- Strategy: CSV -------------------------------------------------------

    def _export_csv(self, request: ExportRequest, results: list[HashResult]) -> str:
        """Produce a professional CSV with headers and metadata rows."""
        meta = request.metadata
        session = request.session
        buf = io.StringIO()
        writer = csv.writer(buf)

        # Determine algorithm columns from session or from results.
        algo_names = list(session.algorithms)

        # Header row.
        header = ["File"]
        if meta.relative_paths:
            header.append("Relative Path")
        if meta.absolute_paths:
            header.append("Absolute Path")
        if meta.file_sizes:
            header.append("Size (bytes)")
            header.append("Size")
        header.append("Status")
        header.extend(algo_names)
        if meta.errors:
            header.append("Error")
        writer.writerow(header)

        # Data rows.
        for result in results:
            row: list[str] = [result.record.relative_path.name]
            if meta.relative_paths:
                row.append(result.record.relative_path.as_posix())
            if meta.absolute_paths:
                row.append(str(result.record.path))
            if meta.file_sizes:
                row.append(str(result.record.size or ""))
                row.append(format_size(result.record.size))
            row.append(getattr(result, "display_status", result.status.value))
            for algo in algo_names:
                row.append(result.digests.get(algo, ""))
            if meta.errors:
                row.append(result.error or "")
            writer.writerow(row)

        return buf.getvalue()

    # -- Strategy: JSON ------------------------------------------------------

    def _export_json(self, request: ExportRequest, results: list[HashResult]) -> str:
        """Produce a structured JSON document with metadata and results."""
        meta = request.metadata

        doc: dict[str, Any] = {
            "tool": "Pramaan",
            "export_version": "1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        # Scan metadata.
        scan_info = self._build_metadata_info(request)
        if scan_info:
            doc["scan"] = scan_info

        # Source info.
        doc["export_source"] = request.source.value
        doc["export_format"] = request.format.value

        # Results.
        doc["file_count"] = len(results)
        doc["files"] = [self._format_result_row(r, meta) for r in results]

        # Duplicate groups (if exporting duplicate analysis).
        if request.source in (ExportSource.DUPLICATE_ANALYSIS, ExportSource.SELECTED_DUPLICATE_GROUP):
            self._add_duplicate_groups_to_json(doc, request)

        return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"

    def _add_duplicate_groups_to_json(self, doc: dict[str, Any], request: ExportRequest) -> None:
        """Add structured duplicate group data to a JSON document."""
        groups: list[DuplicateGroup] = []
        if request.source is ExportSource.SELECTED_DUPLICATE_GROUP and request.selected_group:
            groups = [request.selected_group]
        elif request.session.duplicate_analysis:
            groups = request.session.duplicate_analysis.duplicate_groups

        doc["duplicate_groups"] = [
            {
                "digest": g.digest,
                "algorithm": g.algorithm,
                "file_count": g.file_count,
                "total_size": g.total_size,
                "total_size_display": format_size(g.total_size),
                "wasted_space": g.wasted_space,
                "wasted_space_display": format_size(g.wasted_space),
                "files": [
                    {
                        "path": f.record.relative_path.as_posix(),
                        "absolute_path": str(f.record.path),
                        "size": f.record.size,
                    }
                    for f in g.files
                ],
            }
            for g in groups
        ]

    # -- Strategy: HTML ------------------------------------------------------

    def _export_html(self, request: ExportRequest, results: list[HashResult]) -> str:
        """Produce a professional, standalone HTML forensic report."""
        meta = request.metadata
        session = request.session
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        scan_info = self._build_metadata_info(request)

        parts: list[str] = []
        parts.append("<!DOCTYPE html>")
        parts.append('<html lang="en"><head><meta charset="utf-8">')
        parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
        parts.append("<title>Pramaan — Export Report</title>")
        parts.append(f"<style>{self._html_css()}</style>")
        parts.append("</head><body>")

        # Header.
        parts.append('<div class="container">')
        parts.append('<header class="header">')
        parts.append('<div class="brand">')
        parts.append('<div class="brand-icon">&#x1F6E1;</div>')
        parts.append("<h1>Pramaan</h1>")
        parts.append('<p class="subtitle">File Integrity Export Report</p>')
        parts.append("</div>")
        parts.append(f'<div class="timestamp">{escape(now)}</div>')
        parts.append("</header>")

        # Scan info cards.
        if scan_info:
            parts.append('<section class="info-grid">')
            if "folder" in scan_info:
                parts.append(self._html_info_card("Scan Target", escape(scan_info["folder"]), "&#128193;"))
            if "algorithms" in scan_info:
                algo_text = ", ".join(scan_info["algorithms"])
                parts.append(self._html_info_card("Algorithms", escape(algo_text), "&#128272;"))
            
            if "scan_summary" in scan_info:
                s = scan_info["scan_summary"]
                summary_text = (
                    f'{s["files_hashed"]:,} hashed · '
                    f'{s["files_skipped"]:,} skipped · '
                    f'{s["errors"]} errors · '
                    f'{s["elapsed_display"]}'
                )
                parts.append(self._html_info_card("Scan Summary", summary_text, "&#9889;"))
                
            if "verify_summary" in scan_info:
                s = scan_info["verify_summary"]
                summary_text = (
                    f'{s["verified_files"]:,} verified · '
                    f'{s["modified_files"]:,} modified · '
                    f'{s["missing_files"]:,} missing · '
                    f'{s["elapsed_display"]}'
                )
                parts.append(self._html_info_card("Verify Summary", summary_text, "&#9889;"))
            if "duplicate_analysis" in scan_info:
                da = scan_info["duplicate_analysis"]
                dup_text = (
                    f'{da["duplicate_groups"]} groups · '
                    f'{da["duplicate_files"]} files · '
                    f'{da["wasted_space_display"]} wasted'
                )
                parts.append(self._html_info_card("Duplicates", dup_text, "&#128203;"))
            parts.append("</section>")

        # Results table.
        algo_names = list(session.algorithms)
        parts.append(f'<section class="results">')
        parts.append(f'<h2>File Results <span class="badge">{len(results):,}</span></h2>')
        parts.append('<div class="table-wrap"><table><thead><tr>')
        parts.append("<th>#</th><th>File</th>")
        if meta.file_sizes:
            parts.append("<th>Size</th>")
        parts.append("<th>Status</th>")
        for algo in algo_names:
            parts.append(f"<th>{escape(algo)}</th>")
        if meta.errors:
            parts.append("<th>Error</th>")
        parts.append("</tr></thead><tbody>")

        for idx, result in enumerate(results, 1):
            rel = escape(result.record.relative_path.as_posix())
            status = result.status.value
            status_class = f"status-{status}"
            display = getattr(result, "display_status", status)
            parts.append("<tr>")
            parts.append(f"<td>{idx}</td>")
            parts.append(f'<td class="file-cell">{rel}</td>')
            if meta.file_sizes:
                parts.append(f"<td>{escape(format_size(result.record.size))}</td>")
            parts.append(f'<td class="{status_class}">{escape(display)}</td>')
            for algo in algo_names:
                digest = result.digests.get(algo, "")
                parts.append(f'<td class="hash-cell">{escape(digest)}</td>')
            if meta.errors:
                parts.append(f"<td>{escape(result.error or '')}</td>")
            parts.append("</tr>")

        parts.append("</tbody></table></div>")
        parts.append("</section>")

        # Duplicate groups section (if applicable).
        if request.source in (ExportSource.DUPLICATE_ANALYSIS, ExportSource.SELECTED_DUPLICATE_GROUP):
            parts.append(self._html_duplicate_section(request))

        # Footer.
        parts.append('<footer>')
        parts.append(f'Generated by Pramaan on {escape(now)}')
        parts.append('</footer>')
        parts.append("</div></body></html>")

        return "\n".join(parts) + "\n"

    def _html_info_card(self, title: str, value: str, icon: str) -> str:
        """Render a single info card for the HTML report."""
        return (
            f'<div class="info-card">'
            f'<div class="info-icon">{icon}</div>'
            f'<div class="info-content">'
            f'<div class="info-title">{escape(title)}</div>'
            f'<div class="info-value">{value}</div>'
            f'</div></div>'
        )

    def _html_duplicate_section(self, request: ExportRequest) -> str:
        """Render the duplicate groups section for HTML export."""
        groups: list[DuplicateGroup] = []
        if request.source is ExportSource.SELECTED_DUPLICATE_GROUP and request.selected_group:
            groups = [request.selected_group]
        elif request.session.duplicate_analysis:
            groups = request.session.duplicate_analysis.duplicate_groups

        if not groups:
            return ""

        parts: list[str] = []
        parts.append('<section class="duplicates">')
        parts.append(f'<h2>Duplicate Groups <span class="badge">{len(groups)}</span></h2>')

        for i, group in enumerate(groups, 1):
            parts.append(f'<div class="dup-group">')
            parts.append(f'<div class="dup-header">')
            parts.append(f'<strong>Group {i}</strong>')
            parts.append(f'<span class="dup-meta">')
            parts.append(f'{group.file_count} files · ')
            parts.append(f'{escape(format_size(group.total_size))} total · ')
            parts.append(f'{escape(format_size(group.wasted_space))} wasted')
            parts.append(f'</span></div>')
            parts.append(f'<div class="dup-hash">{escape(group.algorithm)}: {escape(group.digest)}</div>')
            parts.append("<ul>")
            for f in group.files:
                parts.append(f"<li>{escape(f.record.relative_path.as_posix())} ({escape(format_size(f.record.size))})</li>")
            parts.append("</ul></div>")

        parts.append("</section>")
        return "\n".join(parts)

    @staticmethod
    def _html_css() -> str:
        """Return the embedded CSS for the HTML report."""
        return """\
:root {
  --bg: #ffffff; --surface: #f8f9fa; --border: #e5e7eb;
  --text: #1f2937; --text-secondary: #6b7280; --text-muted: #9ca3af;
  --accent: #4f6bed; --accent-light: #eef1fe;
  --success: #16a34a; --error: #dc2626; --warning: #ea580c;
  --radius: 12px; --radius-sm: 8px;
  --shadow: 0 1px 3px rgba(0,0,0,.06), 0 1px 2px rgba(0,0,0,.04);
  --shadow-md: 0 4px 6px rgba(0,0,0,.05), 0 2px 4px rgba(0,0,0,.03);
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: 'Segoe UI Variable', 'Segoe UI', Inter, -apple-system, sans-serif;
  background: var(--bg); color: var(--text);
  line-height: 1.6; font-size: 14px;
}
.container { max-width: 1200px; margin: 0 auto; padding: 2rem; }
.header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 1.5rem 2rem; background: var(--surface);
  border: 1px solid var(--border); border-radius: var(--radius);
  margin-bottom: 1.5rem; box-shadow: var(--shadow);
}
.brand { display: flex; align-items: center; gap: 1rem; }
.brand-icon { font-size: 2rem; }
h1 { font-size: 1.5rem; font-weight: 700; letter-spacing: -0.02em; }
.subtitle { color: var(--text-secondary); font-size: 0.875rem; margin-top: 2px; }
.timestamp { color: var(--text-muted); font-size: 0.8rem; font-family: 'Cascadia Code', monospace; }
.info-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 1rem; margin-bottom: 1.5rem;
}
.info-card {
  display: flex; align-items: flex-start; gap: 0.75rem;
  padding: 1rem 1.25rem; background: var(--surface);
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  box-shadow: var(--shadow);
}
.info-icon { font-size: 1.4rem; margin-top: 2px; }
.info-title { font-size: 0.75rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; }
.info-value { font-size: 0.875rem; color: var(--text); margin-top: 2px; word-break: break-all; }
.results, .duplicates { margin-bottom: 1.5rem; }
h2 { font-size: 1.1rem; font-weight: 600; margin-bottom: 0.75rem; display: flex; align-items: center; gap: 0.5rem; }
.badge {
  display: inline-flex; align-items: center; justify-content: center;
  background: var(--accent-light); color: var(--accent);
  font-size: 0.75rem; font-weight: 600; padding: 2px 10px;
  border-radius: 20px;
}
.table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: var(--radius-sm); box-shadow: var(--shadow); }
table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
th {
  background: var(--surface); color: var(--text-muted);
  padding: 0.6rem 0.75rem; text-align: left; font-weight: 600;
  font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.04em;
  border-bottom: 2px solid var(--border); position: sticky; top: 0; white-space: nowrap;
}
td { padding: 0.5rem 0.75rem; border-bottom: 1px solid var(--border); vertical-align: top; }
tr:hover td { background: #f3f4f6; }
.file-cell { word-break: break-all; max-width: 300px; }
.hash-cell { font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 0.78rem; word-break: break-all; color: var(--text-secondary); }
.status-hashed { color: var(--success); font-weight: 500; }
.status-error { color: var(--error); font-weight: 500; }
.status-skipped { color: var(--warning); font-weight: 500; }
.dup-group {
  padding: 1rem 1.25rem; background: var(--surface);
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  margin-bottom: 0.75rem; box-shadow: var(--shadow);
}
.dup-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.4rem; }
.dup-meta { font-size: 0.8rem; color: var(--text-secondary); }
.dup-hash { font-family: 'Cascadia Code', monospace; font-size: 0.78rem; color: var(--text-muted); margin-bottom: 0.5rem; word-break: break-all; }
.dup-group ul { list-style: none; padding-left: 0; }
.dup-group li { font-size: 0.82rem; padding: 2px 0; color: var(--text-secondary); }
.dup-group li::before { content: '›'; margin-right: 0.5rem; color: var(--accent); font-weight: 700; }
footer {
  text-align: center; padding: 1.5rem; color: var(--text-muted);
  font-size: 0.75rem; border-top: 1px solid var(--border);
}
@media print {
  body { font-size: 11px; }
  .container { max-width: 100%; padding: 0.5rem; }
  .header, .info-card, .dup-group { box-shadow: none; break-inside: avoid; }
  .table-wrap { box-shadow: none; }
  th { background: #f0f0f0 !important; }
  tr:hover td { background: transparent; }
}
@media (max-width: 768px) {
  .container { padding: 1rem; }
  .header { flex-direction: column; align-items: flex-start; gap: 0.5rem; }
  .info-grid { grid-template-columns: 1fr; }
}"""


    # -- Strategy: PDF -------------------------------------------------------

    def _export_pdf(self, request: ExportRequest, results: list[HashResult]) -> None:
        """Generate a PDF report with an embedded canonical manifest.

        The method writes the binary PDF directly and returns ``None`` to
        signal that the caller should skip the default ``write_text`` path.
        """
        _diag("pdf.import.start")
        from folderhash.manifest import ManifestGenerator
        from app.services.report_renderer import PdfReportRenderer, ReportMetadata
        _diag("pdf.import.ok")

        session = request.session
        manifest_dict = ManifestGenerator().generate_dict(
            results,
            Path(session.folder),
            list(session.algorithms),
            author=request.author,
            include_all_statuses=True,
        )

        metadata = self._build_report_metadata(request)
        _diag("pdf.render.start", destination=str(request.destination))
        PdfReportRenderer().render(manifest_dict, metadata, request.destination)
        _diag("pdf.render.ok", destination=str(request.destination))
        return None

    # -- Strategy: DOCX ------------------------------------------------------

    def _export_docx(self, request: ExportRequest, results: list[HashResult]) -> None:
        """Generate a DOCX report with an embedded canonical manifest.

        The method writes the binary DOCX directly and returns ``None`` to
        signal that the caller should skip the default ``write_text`` path.
        """
        _diag("docx.import.start")
        from folderhash.manifest import ManifestGenerator
        from app.services.report_renderer import DocxReportRenderer, ReportMetadata
        _diag("docx.import.ok")

        session = request.session
        manifest_dict = ManifestGenerator().generate_dict(
            results,
            Path(session.folder),
            list(session.algorithms),
            author=request.author,
            include_all_statuses=True,
        )

        metadata = self._build_report_metadata(request)
        _diag("docx.render.start", destination=str(request.destination))
        DocxReportRenderer().render(manifest_dict, metadata, request.destination)
        _diag("docx.render.ok", destination=str(request.destination))
        return None

    # -- Report metadata helper ----------------------------------------------

    def _build_report_metadata(self, request: ExportRequest) -> "ReportMetadata":
        """Build a ReportMetadata from the session for report renderers."""
        from app.services.report_renderer import ReportMetadata

        session = request.session
        summary = session.summary
        da = session.duplicate_analysis

        # Phase 1F: reuse the session's AcquisitionSummary rather than
        # recomputing totals. Fall back to deriving it from the results (older
        # cached sessions) so the report still populates sensibly.
        from app.services.acquisition.reporting import (
            evidence_completeness,
            summarize_hash_results,
            total_unacquired,
        )

        acq = getattr(session, "acquisition_summary", None)
        if acq is None:
            results = session.results
            acq = summarize_hash_results(results) if results else None

        if acq is not None:
            files_discovered = acq.total_discovered
            files_acquired = acq.total_acquired
            files_unacquired = total_unacquired(acq)
            completeness = evidence_completeness(acq)
        else:
            files_discovered = summary.files_discovered if summary else 0
            files_acquired = summary.files_hashed if summary else 0
            files_unacquired = 0
            completeness = 100.0

        return ReportMetadata(
            title="Pramaan Integrity Report",
            folder=session.folder,
            author=request.author,
            algorithms=list(session.algorithms),
            started_at=session.started_at or "",
            completed_at=session.completed_at or "",
            session_id=session.session_id,
            files_hashed=summary.files_hashed if summary else 0,
            files_skipped=summary.files_skipped if summary else 0,
            errors=summary.errors if summary else 0,
            elapsed_seconds=summary.elapsed_seconds if summary else 0.0,
            duplicate_groups=da.duplicate_group_count if da and not da.is_empty() else 0,
            duplicate_files=da.duplicate_file_count if da and not da.is_empty() else 0,
            wasted_space=da.total_wasted_space if da and not da.is_empty() else 0,
            files_discovered=files_discovered,
            files_acquired=files_acquired,
            files_unacquired=files_unacquired,
            evidence_completeness=completeness,
        )


# ---------------------------------------------------------------------------
# Utility: filename generation
# ---------------------------------------------------------------------------

def generate_export_filename(
    session: ScanSession,
    fmt: ExportFormat,
    source: ExportSource,
    pattern: str | None = None,
) -> str:
    """Generate a descriptive export filename.

    Example: ``pramaan_MyFolder_scan_2026-07-13_143000.csv``

    When *pattern* is provided (from ``config.export_naming_pattern``), it is
    formatted with the ``{date}``, ``{time}``, ``{folder}`` and ``{source}``
    placeholders and used as the filename stem (SET-003). Unknown placeholders
    or malformed patterns fall back to the default naming scheme so an invalid
    setting can never break exporting.
    """
    folder_name = Path(session.folder).name or "export"
    # Sanitize folder name.
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in folder_name)[:30]
    from app.utils import time_utils
    # Filename represents the unique point in time this export was created
    timestamp = time_utils.format_filename(time_utils.now_utc())
    # {date}/{time} placeholders for SET-003 naming patterns.
    date, time = timestamp.split("_")

    source_tag = {
        ExportSource.ENTIRE_SCAN: "scan",
        ExportSource.DUPLICATE_ANALYSIS: "duplicates",
        ExportSource.SELECTED_FILES: "selected",
        ExportSource.SELECTED_DUPLICATE_GROUP: "dup_group",
        ExportSource.FILTERED_RESULTS: "filtered",
    }.get(source, "export")

    ext = {
        ExportFormat.TXT: ".txt",
        ExportFormat.CSV: ".csv",
        ExportFormat.JSON: ".json",
        ExportFormat.HTML: ".html",
        ExportFormat.MANIFEST: ".manifest.json",
        ExportFormat.PDF: ".pdf",
        ExportFormat.DOCX: ".docx",
    }.get(fmt, ".txt")

    if pattern and pattern.strip():
        try:
            stem = pattern.format(
                date=date,
                time=time,
                folder=safe_name,
                source=source_tag,
            )
            # Sanitize the formatted stem to keep the filename filesystem-safe.
            stem = "".join(
                c if c.isalnum() or c in "-_." else "_" for c in stem
            ).strip("_")
            if stem:
                return f"{stem}{ext}"
        except (KeyError, IndexError, ValueError):
            # Unknown placeholder or malformed pattern; fall back to default.
            pass

    return f"pramaan_{safe_name}_{source_tag}_{timestamp}{ext}"
