from pathlib import Path

from app.services.export.contracts import ExportFormat, ExportSource
from app.models.scan_session import ScanSession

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

    from app.core.export_metadata import get_metadata
    try:
        ext = get_metadata(fmt).default_extension
    except KeyError:
        ext = ".txt"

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
