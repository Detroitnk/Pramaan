"""Single source of truth for export format metadata."""

from dataclasses import dataclass

from app.services.export.contracts import ExportFormat


__all__ = (
    "ExportFormatMetadata",
    "get_metadata",
    "default_extension",
    "supported_extensions",
    "build_dialog_filter",
    "selected_filter",
    "all_known_extensions",
)


@dataclass(frozen=True)
class ExportFormatMetadata:
    """Immutable metadata for export formats."""

    display_name: str
    extensions: tuple[str, ...]
    default_extension: str
    dialog_filter: str
    mime: str


_METADATA_MAP: dict[ExportFormat, ExportFormatMetadata] = {
    ExportFormat.TXT: ExportFormatMetadata(
        display_name="Text Document",
        extensions=(".txt",),
        default_extension=".txt",
        dialog_filter="Text Document (*.txt)",
        mime="text/plain",
    ),
    ExportFormat.CSV: ExportFormatMetadata(
        display_name="CSV Document",
        extensions=(".csv",),
        default_extension=".csv",
        dialog_filter="CSV Document (*.csv)",
        mime="text/csv",
    ),
    ExportFormat.JSON: ExportFormatMetadata(
        display_name="JSON File",
        extensions=(".json",),
        default_extension=".json",
        dialog_filter="JSON File (*.json)",
        mime="application/json",
    ),
    ExportFormat.HTML: ExportFormatMetadata(
        display_name="HTML Document",
        extensions=(".html", ".htm"),
        default_extension=".html",
        dialog_filter="HTML Document (*.html *.htm)",
        mime="text/html",
    ),
    ExportFormat.MANIFEST: ExportFormatMetadata(
        display_name="PRAMAAN Manifest",
        extensions=(".manifest.json",),
        default_extension=".manifest.json",
        dialog_filter="Manifest File (*.manifest.json)",
        mime="application/json",
    ),
    ExportFormat.PDF: ExportFormatMetadata(
        display_name="PDF Document",
        extensions=(".pdf",),
        default_extension=".pdf",
        dialog_filter="PDF Document (*.pdf)",
        mime="application/pdf",
    ),
    ExportFormat.DOCX: ExportFormatMetadata(
        display_name="Word Document",
        extensions=(".docx",),
        default_extension=".docx",
        dialog_filter="Word Document (*.docx)",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
}

# Pre-computed tuple of all known extensions, sorted by length descending so that
# compound extensions (like .manifest.json) match before simpler ones (.json).
_ALL_KNOWN_EXTENSIONS = tuple(
    sorted(
        (ext for meta in _METADATA_MAP.values() for ext in meta.extensions),
        key=len,
        reverse=True
    )
)


def get_metadata(fmt: ExportFormat) -> ExportFormatMetadata:
    """Retrieve metadata for a given export format."""
    return _METADATA_MAP[fmt]


def default_extension(fmt: ExportFormat) -> str:
    """Retrieve the default file extension for the given format."""
    return get_metadata(fmt).default_extension


def supported_extensions(fmt: ExportFormat) -> tuple[str, ...]:
    """Retrieve all supported file extensions for the given format."""
    return get_metadata(fmt).extensions


def build_dialog_filter(meta: ExportFormatMetadata) -> str:
    """Build the dialog filter string with an 'All Files' fallback."""
    return f"{meta.dialog_filter};;All Files (*.*)"


def selected_filter(meta: ExportFormatMetadata) -> str:
    """Retrieve the selected dialog filter string."""
    return meta.dialog_filter


def all_known_extensions() -> tuple[str, ...]:
    """Retrieve all known extensions across all formats, sorted by length descending."""
    return _ALL_KNOWN_EXTENSIONS
