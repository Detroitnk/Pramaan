"""Input and configuration validation.

Every value that crosses the trust boundary -- user-entered paths, algorithm
names, config values -- is validated here before the trusted zone (services,
engine) sees it. See ``.ai-docs/SECURITY_MODEL.md`` -- Input Validation.

Phase 1.0.0 scope: path and algorithm validation plus config-value clamping.
The validators are pure functions with no side effects.
"""

from __future__ import annotations

from pathlib import Path

from app.config import (
    MAX_CHUNK_SIZE,
    MAX_FONT_SIZE,
    MIN_CHUNK_SIZE,
    MIN_FONT_SIZE,
    VALID_ANIMATION_SPEEDS,
    VALID_SORT_KEYS,
    VALID_THEMES,
)

#: Windows extended-path maximum; used as a sanity bound on all platforms.
MAX_PATH_LENGTH: int = 32767


class ValidationError(ValueError):
    """Raised when a value fails validation. Carries a user-facing message."""


def validate_folder(path: str) -> Path:
    """Validate a folder path selected for scanning.

    Args:
        path: The raw path string from the UI or a dropped folder.

    Returns:
        The resolved absolute :class:`Path`.

    Raises:
        ValidationError: If the path is empty, malformed, too long, contains a
            null byte, does not exist, or is not a directory.
    """
    if not path or not path.strip():
        raise ValidationError("No folder was selected.")
    if "\x00" in path:
        raise ValidationError("The folder path contains an invalid character.")
    if len(path) > MAX_PATH_LENGTH:
        raise ValidationError("The folder path is too long.")
    try:
        resolved = Path(path).expanduser().resolve()
    except (OSError, RuntimeError) as exc:
        raise ValidationError(f"The folder path is invalid: {exc}") from exc
    if not resolved.exists():
        raise ValidationError("The selected folder does not exist.")
    if not resolved.is_dir():
        raise ValidationError("The selected path is not a folder.")
    return resolved


def validate_scan_target(path: str) -> Path:
    """Validate a scan target, which may be a single file or a folder.

    Shares the same malformed/length/existence checks as
    :func:`validate_folder`, but accepts a regular file as a valid target
    (SCAN-001).

    Args:
        path: The raw path string from the UI or a dropped item.

    Returns:
        The resolved absolute :class:`Path`.

    Raises:
        ValidationError: If the path is empty, malformed, too long, contains a
            null byte, does not exist, or is neither a file nor a directory.
    """
    if not path or not path.strip():
        raise ValidationError("No file or folder was selected.")
    if "\x00" in path:
        raise ValidationError("The path contains an invalid character.")
    if len(path) > MAX_PATH_LENGTH:
        raise ValidationError("The path is too long.")
    try:
        resolved = Path(path).expanduser().resolve()
    except (OSError, RuntimeError) as exc:
        raise ValidationError(f"The path is invalid: {exc}") from exc
    if not resolved.exists():
        raise ValidationError("The selected file or folder does not exist.")
    if not (resolved.is_dir() or resolved.is_file()):
        raise ValidationError("The selected path is neither a file nor a folder.")
    return resolved


def validate_manifest_file(path: str) -> Path:
    """Validate a manifest file selected for verification.

    Args:
        path: The raw path string from the UI or a dropped file.

    Returns:
        The resolved absolute :class:`Path`.

    Raises:
        ValidationError: If the path is empty, malformed, too long, does not exist,
            or is not a file.
    """
    if not path or not path.strip():
        raise ValidationError("No manifest file was selected.")
    if "\x00" in path:
        raise ValidationError("The file path contains an invalid character.")
    if len(path) > MAX_PATH_LENGTH:
        raise ValidationError("The file path is too long.")
    try:
        resolved = Path(path).expanduser().resolve()
    except (OSError, RuntimeError) as exc:
        raise ValidationError(f"The file path is invalid: {exc}") from exc
    if not resolved.exists():
        raise ValidationError("The selected manifest file does not exist.")
    if not resolved.is_file():
        raise ValidationError("The selected path is not a file.")
    return resolved


def validate_algorithms(
    selected: list[str], available: list[str]
) -> list[str]:
    """Validate a list of selected algorithm names against the registry.

    Args:
        selected: Algorithm names chosen in the UI.
        available: Canonical algorithm names from the engine registry.

    Returns:
        The validated list (order preserved).

    Raises:
        ValidationError: If none are selected or any name is unknown.
    """
    if not selected:
        raise ValidationError("Select at least one hash algorithm.")
    available_set = set(available)
    unknown = [name for name in selected if name not in available_set]
    if unknown:
        raise ValidationError(f"Unknown algorithm(s): {', '.join(unknown)}")
    return list(selected)


def clamp_chunk_size(value: int) -> int:
    """Clamp a chunk size into the supported range."""
    try:
        value = int(value)
    except (TypeError, ValueError):
        return MIN_CHUNK_SIZE
    return max(MIN_CHUNK_SIZE, min(MAX_CHUNK_SIZE, value))


def clamp_font_size(value: int) -> int:
    """Clamp a font size into the supported range."""
    try:
        value = int(value)
    except (TypeError, ValueError):
        return MIN_FONT_SIZE
    return max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, value))


def normalize_theme(value: str) -> str:
    """Return a valid theme name, defaulting to ``"dark"`` when invalid."""
    return value if value in VALID_THEMES else "dark"


def normalize_animation_speed(value: str) -> str:
    """Return a valid animation-speed name, defaulting to ``"normal"``."""
    return value if value in VALID_ANIMATION_SPEEDS else "normal"


def normalize_sort_key(value: str) -> str:
    """Return a valid sort key, defaulting to ``"name"`` when invalid."""
    return value if value in VALID_SORT_KEYS else "name"
