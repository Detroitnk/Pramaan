"""Layout Engine for the Export Engine v2.

Translates semantic ReportData into a continuous sequence of RenderableBlocks
following the approved reference document structure:

    1. Case & Scan Overview   (label/value table + KPI strip)
    2. About This Report      (fixed explanatory copy)
    3. File Integrity Ledger  (intro + one card per file)
    Sign-off                  (italic verification statement)

Does not handle pagination or page size calculations.
"""
from app.services.export.models import ReportData
from app.services.export import design
from app import constants
from app.services.export.layout.blocks import (
    RenderableBlock,
    HeadingBlock,
    ParagraphBlock,
    SpacerBlock,
    FileCardBlock,
    KeyValueTableBlock,
    KpiStripBlock,
)
from folderhash.utils import format_size, format_duration


def _display(iso_str: str | None) -> str:
    """Format an ISO timestamp per the app Display Policy for report tables.

    Falls back to the raw string on parse failure and 'N/A' when empty.
    """
    if not iso_str:
        return "N/A"
    try:
        from app.utils import time_utils
        return time_utils.format_display_datetime(iso_str)
    except ValueError:
        return iso_str


class LayoutEngine:
    """Transforms ReportData into a stream of RenderableBlocks."""

    def build(self, data: ReportData) -> list[RenderableBlock]:
        """Build the full sequence of document blocks."""
        blocks: list[RenderableBlock] = []
        blocks.extend(self._build_overview(data))
        blocks.extend(self._build_about(data))
        blocks.extend(self._build_ledger(data))
        blocks.extend(self._build_signoff())
        return blocks

    def _build_overview(self, data: ReportData) -> list[RenderableBlock]:
        pairs = [
            ("Source Folder", data.case_folder or "N/A"),
            ("Session ID", data.session_id or "N/A"),
            ("Hash Algorithms", ", ".join(data.algorithms_used) or "N/A"),
            ("Scan Started", _display(data.scan_started_at)),
            ("Scan Completed", _display(data.scan_completed_at)),
            ("Export Generated", _display(data.generated_at_iso)),
            ("Application", f"{constants.PRODUCT_NAME} v{constants.DESKTOP_VERSION}"),
            ("Hash Engine", f"PRAMAAN CLI v{constants.ENGINE_VERSION}"),
            ("Elapsed Time", format_duration(data.elapsed_seconds)),
        ]
        if data.case_details is not None:
            cd = data.case_details
            case_pairs = [
                (f"{cd.identifier_type} Number", cd.identifier_value),
                ("Date", cd.date),
                ("Section", cd.section),
                ("Police Station", cd.police_station),
                ("Investigating Officer", cd.investigating_officer),
            ]
            pairs = case_pairs + pairs
        kpis = [
            (f"{data.total_files_discovered:,}", "FILES DISCOVERED"),
            (f"{data.total_files_hashed:,}", "FILES HASHED"),
            (f"{data.total_files_skipped:,}", "FILES SKIPPED"),
            (f"{data.total_errors:,}", "ERRORS"),
        ]
        return [
            HeadingBlock("1.  Case & Scan Overview", level=1),
            KeyValueTableBlock(pairs=pairs),
            SpacerBlock(10),
            KpiStripBlock(items=kpis),
            SpacerBlock(14),
        ]

    def _build_about(self, data: ReportData) -> list[RenderableBlock]:
        blocks: list[RenderableBlock] = [
            HeadingBlock("2.  About This Report", level=1),
        ]
        for text in design.ABOUT_PARAGRAPHS:
            blocks.append(ParagraphBlock(text))
        blocks.append(SpacerBlock(14))
        return blocks

    def _build_ledger(self, data: ReportData) -> list[RenderableBlock]:
        count = len(data.file_records)
        blocks: list[RenderableBlock] = [
            HeadingBlock(
                f"3.  File Integrity Ledger ({count:,} Files)", level=1
            ),
            ParagraphBlock(design.ledger_intro(data.algorithms_used)),
            SpacerBlock(4),
        ]
        for record in data.file_records:
            blocks.append(
                FileCardBlock(
                    filename=record.relative_path.split("/")[-1]
                    if "/" in record.relative_path else record.relative_path,
                    relative_path=record.relative_path,
                    size_bytes=record.size_bytes,
                    status=record.status,
                    hashes=record.hashes,
                    error=record.error,
                )
            )
            blocks.append(SpacerBlock(10))
        return blocks

    def _build_signoff(self) -> list[RenderableBlock]:
        return [
            SpacerBlock(8),
            ParagraphBlock(design.SIGNOFF_TEXT, style="signoff"),
        ]
