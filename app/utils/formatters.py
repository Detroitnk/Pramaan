"""Desktop-specific formatting helpers.

The engine's :func:`folderhash.utils.format_size` and
:func:`folderhash.utils.format_duration` are reused for sizes and durations --
never reimplemented. This module adds only presentation helpers the desktop UI
needs (ETA, throughput, path shortening, status labels, hash display) that the
engine does not provide.

All table models use these formatters for consistency. Never embed formatting
logic inside a model — always call a formatter helper.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtGui import QColor

# Reuse the engine's formatters rather than duplicating them.
from folderhash.utils import format_duration, format_size

if TYPE_CHECKING:
    from folderhash.models import FileStatus

__all__ = [
    "format_size",
    "format_duration",
    "format_eta",
    "format_throughput",
    "shorten_path",
    "format_hash",
    "format_status_label",
    "format_status_color",
    "format_forensic_status_label",
    "format_forensic_status_color",
    "format_digests_tooltip",
    "format_path_display",
]

#: Display labels for file statuses. Maps FileStatus enum to (label, color_role).
_STATUS_LABELS = {
    "HASHED": ("Hashed", "success"),
    "SKIPPED": ("Skipped", "neutral"),
    "ERROR": ("Error", "error"),
}

#: Color mapping for status roles. These match the project's semantic color tokens.
_STATUS_COLORS = {
    "success": QColor("#16a34a"),    # Green for successful hashing
    "neutral": QColor("#71717a"),    # Gray for neutral/skipped
    "error": QColor("#dc2626"),      # Red for errors
    "warning": QColor("#ea580c"),    # Orange for warnings (e.g., wasted space)
}

#: Display labels for the Phase 1E forensic acquisition states (keyed by the
#: lowercase ``HashResult.display_status`` value). Maps to (label, color_role).
#: These let the Results table and reports show the specific reason a file was
#: not acquired instead of a generic "Error". Access-denied / locked are shown
#: as warnings (recoverable by elevating), the rest as errors.
_FORENSIC_STATUS_LABELS = {
    "acquired": ("Hashed", "success"),
    "access_denied": ("Access Denied", "warning"),
    "locked": ("Locked", "warning"),
    "not_found": ("Missing", "error"),
    "hash_failed": ("Hash Failed", "error"),
    "unsupported": ("Unsupported", "error"),
    "partial": ("Partial", "warning"),
}


def format_eta(seconds: float) -> str:
    """Render an ETA. Returns ``"--"`` when unknown (negative)."""
    if seconds < 0:
        return "--"
    return format_duration(seconds)


def format_throughput(bytes_per_second: float) -> str:
    """Render a byte-rate as e.g. ``"12.5 MB/s"``."""
    if bytes_per_second <= 0:
        return "0 B/s"
    return f"{format_size(int(bytes_per_second))}/s"


def shorten_path(path: str, max_length: int = 60) -> str:
    """Middle-truncate a long path with an ellipsis for compact display.

    The tooltip in the UI should always show the full path; this is display
    text only.
    """
    if len(path) <= max_length:
        return path
    keep = max_length - 3
    head = keep // 2
    tail = keep - head
    return f"{path[:head]}...{path[-tail:]}"


def format_hash(hash_str: str, max_length: int = 16) -> str:
    """Truncate a hash string with ellipsis for compact display.
    
    The full hash is shown in tooltip; this is display text only.
    
    Args:
        hash_str: The hash string (e.g., SHA256 digest)
        max_length: Maximum length before truncation (default 16)
    
    Returns:
        Truncated hash with "..." if longer than max_length, or original if shorter.
    """
    if len(hash_str) <= max_length:
        return hash_str
    return f"{hash_str[:max_length]}..."


def format_status_label(status: FileStatus | str) -> str:
    """Convert a file status to a human-readable label.

    Args:
        status: A FileStatus enum or its string value (e.g., "HASHED", "SKIPPED", "ERROR")

    Returns:
        Display label (e.g., "Hashed", "Skipped", "Error")
    """
    # Fast path for strings vs Enum. Bypasses expensive hasattr/split overhead
    # when heavily invoked by QSortFilterProxyModel.
    if isinstance(status, str):
        status_str = status.split(".")[-1] if "." in status else status
    else:
        status_str = status.name

    label, _ = _STATUS_LABELS.get(status_str, (str(status), "neutral"))
    return label


def format_status_color(status: FileStatus | str) -> QColor:
    """Get the semantic color for a file status.

    Args:
        status: A FileStatus enum or its string value

    Returns:
        QColor for the status role (success=green, error=red, neutral=gray)
    """
    # Fast path for strings vs Enum. Bypasses expensive hasattr/split overhead
    # when heavily invoked by QSortFilterProxyModel.
    if isinstance(status, str):
        status_str = status.split(".")[-1] if "." in status else status
    else:
        status_str = status.name

    _, color_role = _STATUS_LABELS.get(status_str, ("", "neutral"))
    return _STATUS_COLORS.get(color_role, _STATUS_COLORS["neutral"])


def format_forensic_status_label(display_status: str) -> str:
    """Human-readable label for a forensic acquisition state.

    Args:
        display_status: A ``HashResult.display_status`` value -- either a legacy
            status (``"hashed"``, ``"error"``, ``"skipped"``) or a Phase 1E
            forensic state (``"access_denied"``, ``"locked"``, ...).

    Returns:
        A display label. Forensic states map to specific labels
        ("Access Denied", "Locked", "Missing", ...); a plain hashed file returns
        "Hashed" so successful rows are unchanged. Unknown values fall back to
        the legacy label mapping, then to a title-cased form.
    """
    key = str(display_status).lower()
    if key in _FORENSIC_STATUS_LABELS:
        return _FORENSIC_STATUS_LABELS[key][0]
    # Fall back to the legacy enum-name mapping for HASHED/SKIPPED/ERROR.
    label, _ = _STATUS_LABELS.get(key.upper(), (key.replace("_", " ").title(), "neutral"))
    return label


def format_forensic_status_color(display_status: str) -> QColor:
    """Semantic color for a forensic acquisition state.

    Mirrors :func:`format_forensic_status_label`: forensic states resolve to
    their color role, hashed files stay green, and unknown values fall back to
    the legacy mapping (then neutral).
    """
    key = str(display_status).lower()
    if key in _FORENSIC_STATUS_LABELS:
        return _STATUS_COLORS.get(_FORENSIC_STATUS_LABELS[key][1], _STATUS_COLORS["neutral"])
    _, color_role = _STATUS_LABELS.get(key.upper(), ("", "neutral"))
    return _STATUS_COLORS.get(color_role, _STATUS_COLORS["neutral"])


def format_digests_tooltip(digests: dict[str, str]) -> str:
    """Format all digests for display in a tooltip.
    
    Args:
        digests: Dictionary of algorithm names to hash digests
    
    Returns:
        Newline-separated digest lines (e.g., "SHA256: abc123\nMD5: def456")
    """
    return "\n".join(f"{k}: {v}" for k, v in digests.items())


def format_path_display(relative_path: str | None, absolute_path: str | None) -> str:
    """Choose which path to display (prefers relative if available).
    
    Args:
        relative_path: Relative path (if available)
        absolute_path: Absolute path (fallback)
    
    Returns:
        Relative path as string if available, otherwise absolute path.
    """
    if relative_path:
        return str(relative_path)
    return str(absolute_path) if absolute_path else ""
