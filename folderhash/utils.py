"""Small shared helpers for FolderHash CLI."""

from __future__ import annotations

_SIZE_UNITS = ("B", "KB", "MB", "GB", "TB", "PB")


def format_size(size: int | None) -> str:
    """Render a byte count as a human-readable string.

    Args:
        size: Size in bytes, or ``None`` when unknown.

    Returns:
        A string such as ``"2.4 MB"``, ``"512 B"``, or ``"unknown"``.
    """
    if size is None:
        return "unknown"
    value = float(size)
    for unit in _SIZE_UNITS:
        if value < 1024 or unit == _SIZE_UNITS[-1]:
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{int(size)} B"  # Unreachable; keeps type-checkers satisfied.


def format_duration(seconds: float) -> str:
    """Render an elapsed time as a human-readable string.

    Args:
        seconds: Elapsed time in seconds.

    Returns:
        A string such as ``"0.42 s"`` or ``"2 min 05 s"``.
    """
    if seconds < 60:
        return f"{seconds:.2f} s"
    minutes, remainder = divmod(seconds, 60)
    return f"{int(minutes)} min {remainder:04.1f} s"
