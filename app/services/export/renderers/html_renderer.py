"""HTML Export Renderer (V2)."""

import time
from html import escape
from pathlib import Path
from typing import Any

from folderhash.utils import format_duration, format_size

from app.services.export.contracts import ExportMetadata
from app.services.export.models import ReportData
from app.services.export.renderers.base import BaseReportRenderer, PipelineType, ExportResult, ExportDiagnostics
from app.services.export.layout.blocks import PageBlock
from app.services.export.layout.pagination import RenderingContext


class HtmlRenderer(BaseReportRenderer):
    """Produces a professional, standalone HTML forensic report."""

    pipeline_type = PipelineType.DATA
    RENDERER_VERSION = "2.0.0"

    def render(
        self,
        pages: list[PageBlock] | None,
        destination: Path,
        context: RenderingContext | None,
        data: ReportData,
        options: ExportMetadata,
    ) -> tuple[ExportResult, ExportDiagnostics]:
        start_time = time.monotonic()
        parts: list[str] = []

        parts.append("<!DOCTYPE html>")
        parts.append('<html lang="en"><head><meta charset="utf-8">')
        parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
        parts.append("<title>Pramaan — Export Report</title>")
        parts.append(f"<style>{self._html_css()}</style>")
        parts.append("</head><body>")

        # Header
        parts.append('<div class="container">')
        parts.append('<header class="header">')
        parts.append('<div class="brand">')
        parts.append('<div class="brand-icon">&#x1F6E1;</div>')
        parts.append("<h1>Pramaan</h1>")
        parts.append('<p class="subtitle">File Integrity Export Report</p>')
        parts.append("</div>")
        parts.append(f'<div class="timestamp">{escape(data.generated_at_iso)}</div>')
        parts.append("</header>")

        # Scan info cards
        parts.append('<section class="info-grid">')
        parts.append(self._html_info_card("Scan Target", escape(data.case_folder), "&#128193;"))
        if data.algorithms_used:
            algo_text = ", ".join(data.algorithms_used)
            parts.append(self._html_info_card("Algorithms", escape(algo_text), "&#128272;"))
        
        if data.scan_summary:
            s = data.scan_summary
            summary_text = (
                f'{s.files_hashed:,} hashed · '
                f'{s.files_skipped:,} skipped · '
                f'{s.errors} errors · '
                f'{format_duration(s.elapsed_seconds)}'
            )
            parts.append(self._html_info_card("Scan Summary", summary_text, "&#9889;"))
            
        if data.verification_summary:
            v = data.verification_summary
            summary_text = (
                f'{v.verified_files:,} verified · '
                f'{v.modified_files:,} modified · '
                f'{v.missing_files:,} missing · '
                f'{format_duration(v.elapsed_seconds)}'
            )
            parts.append(self._html_info_card("Verify Summary", summary_text, "&#9889;"))
            
        if data.duplicate_analysis:
            da = data.duplicate_analysis
            dup_text = (
                f'{da.duplicate_groups_count} groups · '
                f'{da.duplicate_file_count} files · '
                f'{format_size(da.wasted_space)} wasted'
            )
            parts.append(self._html_info_card("Duplicates", dup_text, "&#128203;"))
            
        parts.append("</section>")

        # Results table
        algo_names = data.algorithms_used
        parts.append(f'<section class="results">')
        parts.append(f'<h2>File Results <span class="badge">{len(data.file_records):,}</span></h2>')
        parts.append('<div class="table-wrap"><table><thead><tr>')
        parts.append("<th>#</th><th>File</th>")
        if options.file_sizes:
            parts.append("<th>Size</th>")
        parts.append("<th>Status</th>")
        for algo in algo_names:
            parts.append(f"<th>{escape(algo)}</th>")
        if options.errors:
            parts.append("<th>Error</th>")
        parts.append("</tr></thead><tbody>")

        for idx, result in enumerate(data.file_records, 1):
            rel = escape(result.relative_path)
            status = result.status
            status_class = f"status-{status}"
            display = getattr(result, "display_status", status) if hasattr(result, "display_status") else status

            parts.append("<tr>")
            parts.append(f"<td>{idx}</td>")
            parts.append(f'<td class="file-cell">{rel}</td>')
            if options.file_sizes:
                parts.append(f"<td>{escape(format_size(result.size_bytes))}</td>")
            parts.append(f'<td class="{status_class}">{escape(display)}</td>')
            for algo in algo_names:
                digest = result.hashes.get(algo, "")
                parts.append(f'<td class="hash-cell">{escape(digest)}</td>')
            if options.errors:
                parts.append(f"<td>{escape(result.error or '')}</td>")
            parts.append("</tr>")

        parts.append("</tbody></table></div>")
        parts.append("</section>")

        # Duplicate groups section
        if data.duplicate_analysis and data.duplicate_analysis.groups:
            parts.append(self._html_duplicate_section(data.duplicate_analysis.groups))

        # Footer
        parts.append('<footer>')
        parts.append(f'Generated by Pramaan on {escape(data.generated_at_iso)}')
        parts.append('</footer>')
        parts.append("</div></body></html>")

        content = "\n".join(parts) + "\n"
        
        try:
            destination.write_text(content, encoding="utf-8")
        except Exception as e:
            return ExportResult(
                success=False,
                file_path=destination,
                error=str(e),
                format_name="HTML"
            ), ExportDiagnostics(
                duration_ms=int((time.monotonic() - start_time) * 1000),
                peak_memory_mb=0.0,
                pages_generated=0,
                renderer_version=self.RENDERER_VERSION,
                manifest_version=data.spec_version,
                hash_count=0,
                compression_ratio=1.0,
                warnings=[],
                errors=[str(e)],
                validation_result="Failed"
            )

        duration = int((time.monotonic() - start_time) * 1000)
        hash_count = sum(len(f.hashes) for f in data.file_records)
        file_size = destination.stat().st_size if destination.exists() else 0
        
        return ExportResult(
            success=True,
            file_path=destination,
            file_count=len(data.file_records),
            file_size_bytes=file_size,
            format_name="HTML"
        ), ExportDiagnostics(
            duration_ms=duration,
            peak_memory_mb=0.0,
            pages_generated=0,
            renderer_version=self.RENDERER_VERSION,
            manifest_version=data.spec_version,
            hash_count=hash_count,
            compression_ratio=1.0,
            warnings=[],
            errors=[],
            validation_result="Success"
        )

    def embed_manifest(self, destination: Path, manifest_bytes: bytes) -> None:
        """Data formats do not support embedded physical manifests."""
        pass

    def _html_info_card(self, title: str, value: str, icon: str) -> str:
        return (
            f'<div class="info-card">'
            f'<div class="info-icon">{icon}</div>'
            f'<div class="info-content">'
            f'<div class="info-title">{escape(title)}</div>'
            f'<div class="info-value">{value}</div>'
            f'</div></div>'
        )

    def _html_duplicate_section(self, groups: list[Any]) -> str:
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
                parts.append(f"<li>{escape(f.relative_path)} ({escape(format_size(f.size_bytes))})</li>")
            parts.append("</ul></div>")

        parts.append("</section>")
        return "\n".join(parts)

    def _html_css(self) -> str:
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
