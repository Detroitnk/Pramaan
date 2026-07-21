"""Centralized date/time utilities.

All timestamps are stored canonically as UTC ISO 8601 strings. Display
formatting follows the approved Display Policy (Timestamp/00_STATUS.md,
Option 2): system local time with an explicit timezone label.
"""

from __future__ import annotations

from datetime import datetime, timezone


def now_utc() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_iso(iso_str: str) -> datetime:
    """Parse an ISO 8601 string into a timezone-aware datetime.

    Handles the "Z" suffix for Python < 3.11 compatibility. Naive strings
    are assumed to be UTC (the canonical storage timezone).
    """
    if iso_str.endswith("Z"):
        iso_str = iso_str[:-1] + "+00:00"
    dt = datetime.fromisoformat(iso_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _to_local(iso_str: str) -> datetime:
    """Parse and convert to system local time (Display Policy: Option 2)."""
    return parse_iso(iso_str).astimezone()


def _tz_label(dt: datetime) -> str:
    """Return an explicit timezone label for a local datetime.

    Windows reports full names ("India Standard Time"); abbreviate to
    initials ("IST") per the Display Policy examples. Falls back to the
    UTC offset when no name is available.
    """
    name = dt.strftime("%Z")
    if not name:
        return dt.strftime("%z")
    parts = name.split()
    if len(parts) > 1:
        return "".join(p[0] for p in parts).upper()
    return name


def format_display_datetime(iso_str: str) -> str:
    """Format an ISO string for UI display in local time with tz label."""
    local = _to_local(iso_str)
    return f"{local.strftime('%Y-%m-%d %H:%M:%S')} {_tz_label(local)}"


def format_display_date(iso_str: str) -> str:
    """Return just the date portion in local time."""
    return _to_local(iso_str).strftime("%Y-%m-%d")


def format_display_time(iso_str: str) -> str:
    """Return just the time portion in local time with tz label."""
    local = _to_local(iso_str)
    return f"{local.strftime('%I:%M %p')} {_tz_label(local)}"


def format_filename(iso_str: str) -> str:
    """Format an ISO string for safe inclusion in filenames.

    Always UTC (canonical), no timezone symbols — filenames must be
    deterministic and comparable across workstations.
    """
    return parse_iso(iso_str).astimezone(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
