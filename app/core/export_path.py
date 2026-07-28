"""Export filename and path manipulation utilities."""

from pathlib import Path

from app.core.export_metadata import ExportFormatMetadata, all_known_extensions


def normalize_export_path(path_str: str, metadata: ExportFormatMetadata) -> str:
    """Normalize a user-provided file path to ensure it has the correct extension.

    This function is pure Python, interacting with no UI or filesystem components.
    It isolates the filename from the directory, ensuring directory names are never modified.
    
    It handles:
    - Stripping trailing dots/spaces from the filename
    - Preserving existing valid extensions (case-insensitive)
    - Replacing incorrect known extensions with the correct one
    - Appending the default extension if missing
    - Handling compound extensions (e.g., .manifest.json) accurately
    """
    if not path_str:
        return path_str

    path = Path(path_str)
    filename = path.name
    
    # Strip trailing dots/spaces from the filename only
    normalized_name = filename.rstrip(" .")
    if not normalized_name:
        return path_str

    # If the filename already has a supported extension for the requested format, preserve it.
    for ext in metadata.extensions:
        if normalized_name.lower().endswith(ext.lower()):
            return str(path.with_name(normalized_name))

    # If it ends with an incorrect *known* extension (e.g., user selected PDF but typed .docx), replace it.
    # all_known_extensions() returns them sorted by length descending so compound extensions match first.
    for ext in all_known_extensions():
        if normalized_name.lower().endswith(ext.lower()):
            new_name = normalized_name[: -len(ext)] + metadata.default_extension
            return str(path.with_name(new_name))

    # If it has no known extension (or an unknown one like .tar), just append.
    new_name = normalized_name + metadata.default_extension
    return str(path.with_name(new_name))


def update_export_extension(path_str: str, metadata: ExportFormatMetadata) -> str:
    """Update a file path to match a newly selected export format.
    
    This is used when the user switches formats in the UI and the destination
    path needs to be updated to match the new format's extension.
    Internally, this leverages normalization to safely swap known extensions
    without mangling dots in the filename (e.g., 'Report.v2.pdf' -> 'Report.v2.docx').
    """
    return normalize_export_path(path_str, metadata)
