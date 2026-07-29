"""Digital forensics report generation for FolderHash CLI.

Produces investigation-grade reports containing chain-of-custody metadata
(case ID, examiner, evidence name, acquisition date, tool version, machine
information) alongside the full hash results.

Supported output formats: HTML, JSON, TXT.
"""

from __future__ import annotations

import json
import platform
import socket
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any, Sequence

from folderhash.config import CLI_VERSION, PRODUCT_NAME, SEPARATOR_WIDTH
from folderhash.models import FileStatus, HashResult, ScanSummary
from folderhash.utils import format_duration, format_size


@dataclass
class ForensicsMetadata:
    """Chain-of-custody and investigation metadata.

    Attributes:
        case_id: Investigation case identifier.
        examiner: Name of the examiner.
        evidence_name: Name or label for the evidence.
        acquisition_date: When the acquisition was performed.
        tool_version: Version of the tool used.
        notes: Optional free-form notes.
    """

    case_id: str = ""
    examiner: str = ""
    evidence_name: str = ""
    acquisition_date: str = ""
    tool_version: str = CLI_VERSION
    notes: str = ""

    def machine_info(self) -> dict[str, str]:
        """Collect current machine information."""
        return {
            "hostname": socket.gethostname(),
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "processor": platform.processor() or "unknown",
            "architecture": " ".join(platform.architecture()),
        }


class ForensicsReportGenerator:
    """Generates forensics investigation reports in multiple formats."""

    def generate(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
        metadata: ForensicsMetadata,
        output_path: Path,
        report_format: str = "html",
    ) -> None:
        """Generate a forensics report.

        Args:
            results: Hash results from a scan.
            summary: Scan summary statistics.
            root: The scanned directory root.
            algorithm_names: Algorithm names used in the scan.
            metadata: Investigation metadata.
            output_path: Where to write the report.
            report_format: One of ``"html"``, ``"json"``, ``"txt"``.

        Raises:
            ValueError: If *report_format* is unknown.
        """
        fmt = report_format.lower()
        if fmt == "html":
            content = self._render_html(results, summary, root, algorithm_names, metadata)
        elif fmt == "json":
            content = self._render_json(results, summary, root, algorithm_names, metadata)
        elif fmt == "txt":
            content = self._render_txt(results, summary, root, algorithm_names, metadata)
        else:
            raise ValueError(
                f"Unknown forensics report format: '{report_format}'. "
                "Supported: html, json, txt"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")

    # ------------------------------------------------------------------
    #  JSON
    # ------------------------------------------------------------------

    def _render_json(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
        metadata: ForensicsMetadata,
    ) -> str:
        doc: dict[str, Any] = {
            "forensics_report": {
                "case_id": metadata.case_id,
                "examiner": metadata.examiner,
                "evidence_name": metadata.evidence_name,
                "acquisition_date": metadata.acquisition_date or datetime.now(timezone.utc).isoformat(),
                "tool": PRODUCT_NAME,
                "tool_version": metadata.tool_version,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "machine": metadata.machine_info(),
            },
            "scan": {
                "root": str(root),
                "algorithms": algorithm_names,
                "files": [self._result_to_dict(r) for r in results],
                "summary": {
                    "folders_scanned": summary.folders_scanned,
                    "files_discovered": summary.files_discovered,
                    "files_hashed": summary.files_hashed,
                    "files_skipped": summary.files_skipped,
                    "errors": summary.errors,
                    "elapsed_seconds": round(summary.elapsed_seconds, 4),
                },
            },
        }
        return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"

    @staticmethod
    def _result_to_dict(result: HashResult) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "path": result.record.relative_path.as_posix(),
            "size": result.record.size,
            "status": result.status.value,
        }
        if result.digests:
            entry["hashes"] = dict(result.digests)
        if result.error:
            entry["error"] = result.error
        return entry

    # ------------------------------------------------------------------
    #  TXT
    # ------------------------------------------------------------------

    def _render_txt(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
        metadata: ForensicsMetadata,
    ) -> str:
        sep = "=" * SEPARATOR_WIDTH
        lines: list[str] = []
        lines.append(sep)
        lines.append("DIGITAL FORENSICS REPORT")
        lines.append(sep)
        lines.append(f"Case ID          : {metadata.case_id}")
        lines.append(f"Examiner         : {metadata.examiner}")
        lines.append(f"Evidence Name    : {metadata.evidence_name}")
        lines.append(
            f"Acquisition Date : "
            f"{metadata.acquisition_date or datetime.now(timezone.utc).isoformat()}"
        )
        lines.append(f"Tool             : {PRODUCT_NAME}")
        lines.append(f"Tool Version     : {metadata.tool_version}")
        lines.append(
            f"Generated        : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"
        )

        machine = metadata.machine_info()
        lines.append(f"Hostname         : {machine['hostname']}")
        lines.append(f"Platform         : {machine['platform']}")
        lines.append(sep)
        lines.append("")
        lines.append(f"Scan Root: {root}")
        lines.append(f"Algorithms: {', '.join(algorithm_names)}")
        lines.append("-" * SEPARATOR_WIDTH)

        for result in results:
            relative = result.record.relative_path.as_posix()
            if result.status is FileStatus.HASHED:
                lines.append(relative)
                lines.append(f"  Size: {format_size(result.record.size)}")
                for name, digest in result.digests.items():
                    lines.append(f"  {name}: {digest}")
            else:
                lines.append(f"{relative}  [{result.status.value.upper()}]")
                lines.append(f"  Reason: {result.error}")
            lines.append("")

        lines.append(sep)
        lines.append("SUMMARY")
        lines.append(f"  Folders scanned    : {summary.folders_scanned}")
        lines.append(f"  Files discovered   : {summary.files_discovered}")
        lines.append(f"  Successfully hashed: {summary.files_hashed}")
        lines.append(f"  Skipped            : {summary.files_skipped}")
        lines.append(f"  Errors             : {summary.errors}")
        lines.append(f"  Elapsed time       : {format_duration(summary.elapsed_seconds)}")
        lines.append(sep)

        return "\n".join(lines) + "\n"

    # ------------------------------------------------------------------
    #  HTML
    # ------------------------------------------------------------------

    _CSS = """\
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
       background: #0d1117; color: #c9d1d9; padding: 2rem; }
h1 { color: #58a6ff; margin-bottom: 0.2rem; }
h2 { color: #79c0ff; margin: 1.5rem 0 0.5rem; font-size: 1.1rem; }
.meta-grid { display: grid; grid-template-columns: 1fr 1fr;
             gap: 0.3rem 2rem; margin-bottom: 1.5rem; font-size: 0.9rem; }
.meta-grid dt { color: #8b949e; }
.meta-grid dd { color: #c9d1d9; margin-left: 0; }
table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
th { background: #161b22; color: #58a6ff; padding: 0.6rem 0.8rem;
     text-align: left; font-weight: 600; position: sticky; top: 0; }
td { padding: 0.5rem 0.8rem; border-bottom: 1px solid #21262d;
     word-break: break-all; font-size: 0.85rem; }
tr:hover td { background: #161b22; }
.ok { color: #3fb950; } .error { color: #f85149; }
.summary-table { width: auto; margin-top: 1rem; }
.summary-table td { padding: 0.3rem 1rem; border-bottom: none; }
.summary-table td:first-child { color: #8b949e; }
.badge { display: inline-block; padding: 0.15rem 0.5rem; border-radius: 4px;
         font-size: 0.75rem; font-weight: 600; }
.badge-case { background: #1f6feb33; color: #58a6ff; border: 1px solid #1f6feb; }
footer { margin-top: 2rem; color: #484f58; font-size: 0.75rem; }
"""

    def _render_html(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
        metadata: ForensicsMetadata,
    ) -> str:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        machine = metadata.machine_info()
        acq = metadata.acquisition_date or now
        p: list[str] = []
        p.append("<!DOCTYPE html>")
        p.append('<html lang="en"><head><meta charset="utf-8">')
        p.append(f"<title>Forensics Report — {escape(metadata.case_id or 'N/A')}</title>")
        p.append(f"<style>{self._CSS}</style>")
        p.append("</head><body>")
        p.append(f"<h1>Digital Forensics Report</h1>")
        if metadata.case_id:
            p.append(f'<span class="badge badge-case">Case {escape(metadata.case_id)}</span>')

        p.append("<h2>Investigation Metadata</h2>")
        p.append('<dl class="meta-grid">')
        for label, value in [
            ("Case ID", metadata.case_id or "N/A"),
            ("Examiner", metadata.examiner or "N/A"),
            ("Evidence Name", metadata.evidence_name or "N/A"),
            ("Acquisition Date", acq),
            ("Tool", f"{PRODUCT_NAME} v{metadata.tool_version}"),
            ("Generated", now),
            ("Hostname", machine["hostname"]),
            ("Platform", machine["platform"]),
        ]:
            p.append(f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>")
        p.append("</dl>")

        p.append(f"<h2>Scan Results — {escape(str(root))}</h2>")
        p.append("<table><thead><tr><th>File</th><th>Size</th><th>Status</th>")
        for algo in algorithm_names:
            p.append(f"<th>{escape(algo)}</th>")
        p.append("</tr></thead><tbody>")

        for result in results:
            rel = escape(result.record.relative_path.as_posix())
            size = escape(format_size(result.record.size))
            status = result.status.value
            css = "ok" if status == "hashed" else "error"
            p.append(f'<tr><td>{rel}</td><td>{size}</td><td class="{css}">{escape(status)}</td>')
            for algo in algorithm_names:
                digest = result.digests.get(algo, "")
                p.append(f"<td>{escape(digest)}</td>")
            p.append("</tr>")
        p.append("</tbody></table>")

        p.append("<h2>Summary</h2>")
        p.append('<table class="summary-table">')
        for label, value in [
            ("Folders scanned", str(summary.folders_scanned)),
            ("Files discovered", str(summary.files_discovered)),
            ("Successfully hashed", str(summary.files_hashed)),
            ("Skipped", str(summary.files_skipped)),
            ("Errors", str(summary.errors)),
            ("Elapsed time", format_duration(summary.elapsed_seconds)),
        ]:
            p.append(f"<tr><td>{escape(label)}</td><td>{escape(value)}</td></tr>")
        p.append("</table>")

        p.append(f"<footer>Generated by {escape(PRODUCT_NAME)} v{escape(CLI_VERSION)} on {now}</footer>")
        p.append("</body></html>")
        return "\n".join(p) + "\n"
