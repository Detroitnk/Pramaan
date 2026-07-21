"""Unit tests for app.utils.time_utils (Timestamp Phase 1)."""

from __future__ import annotations

import re
from datetime import datetime, timezone

from app.utils.time_utils import (
    format_display_date,
    format_display_datetime,
    format_display_time,
    format_filename,
    now_utc,
    parse_iso,
)

_SAMPLE = "2026-07-20T14:30:00+00:00"


class TestNowUtc:
    def test_returns_utc_iso8601(self):
        value = now_utc()
        dt = datetime.fromisoformat(value)
        assert dt.tzinfo is not None
        assert dt.utcoffset() == timezone.utc.utcoffset(None)


class TestParseIso:
    def test_parses_z_suffix(self):
        dt = parse_iso("2026-07-20T14:30:00Z")
        assert dt.tzinfo is not None
        assert dt.astimezone(timezone.utc).hour == 14

    def test_parses_offset_suffix(self):
        dt = parse_iso(_SAMPLE)
        assert dt.tzinfo is not None
        assert dt.astimezone(timezone.utc).minute == 30


class TestDisplayFormatting:
    def test_display_datetime_has_label(self):
        text = format_display_datetime(_SAMPLE)
        local = parse_iso(_SAMPLE).astimezone()
        assert text.startswith(local.strftime("%Y-%m-%d %H:%M:%S"))
        # Explicit timezone label appended (name or offset).
        assert len(text.split(" ")) == 3

    def test_display_date(self):
        local = parse_iso(_SAMPLE).astimezone()
        assert format_display_date(_SAMPLE) == local.strftime("%Y-%m-%d")

    def test_display_time(self):
        text = format_display_time(_SAMPLE)
        local = parse_iso(_SAMPLE).astimezone()
        assert text.startswith(local.strftime("%I:%M %p"))
        assert len(text.split(" ")) == 3


class TestFilenameFormatting:
    def test_filename_is_filesystem_safe(self):
        text = format_filename(_SAMPLE)
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{6}", text)
