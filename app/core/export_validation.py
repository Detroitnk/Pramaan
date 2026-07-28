"""Export validation utilities."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ExportValidationResult:
    """Structured result of export destination validation."""
    
    valid: bool
    existing_files: list[Path] = field(default_factory=list)
    duplicate_paths: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def validate_export_destinations(destinations: list[Path]) -> ExportValidationResult:
    """Validate a list of intended export destinations before exporting.

    Responsibilities:
    - Detect existing files that will be overwritten
    - Detect duplicate output paths (if multiple formats target the same path)
    - (Future) Detect invalid characters, reserved names, permissions
    """
    existing_files: list[Path] = []
    duplicate_paths: list[Path] = []
    errors: list[str] = []
    seen: set[Path] = set()

    for dest in destinations:
        # Check for duplicates in the current batch
        if dest in seen:
            if dest not in duplicate_paths:
                duplicate_paths.append(dest)
        seen.add(dest)

        # Check for existing files
        if dest.exists() and dest not in existing_files:
            existing_files.append(dest)

    valid = len(duplicate_paths) == 0 and len(errors) == 0
    return ExportValidationResult(
        valid=valid,
        existing_files=existing_files,
        duplicate_paths=duplicate_paths,
        errors=errors,
    )
