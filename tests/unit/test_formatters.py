"""Unit tests for desktop formatting helpers."""

from __future__ import annotations

from app.utils.formatters import format_eta, format_throughput, shorten_path


class TestFormatEta:
    def test_negative_returns_placeholder(self):
        assert format_eta(-1.0) == "--"
        assert format_eta(-0.1) == "--"

    def test_zero_seconds(self):
        result = format_eta(0.0)
        assert result  # should return some string (engine's format_duration)

    def test_positive_seconds(self):
        result = format_eta(65.0)
        assert isinstance(result, str)
        assert result != "--"


class TestFormatThroughput:
    def test_zero_returns_zero(self):
        assert format_throughput(0.0) == "0 B/s"

    def test_negative_returns_zero(self):
        assert format_throughput(-10.0) == "0 B/s"

    def test_positive_rate(self):
        result = format_throughput(1048576.0)
        assert "/s" in result

    def test_small_rate(self):
        result = format_throughput(100.0)
        assert "/s" in result


class TestShortenPath:
    def test_short_path_unchanged(self):
        assert shorten_path("abc.txt") == "abc.txt"

    def test_long_path_truncated(self):
        path = "A" * 100
        result = shorten_path(path, max_length=60)
        assert len(result) <= 60
        assert "..." in result

    def test_exact_max_length_unchanged(self):
        path = "X" * 60
        assert shorten_path(path, max_length=60) == path

    def test_custom_max_length(self):
        path = "Y" * 30
        result = shorten_path(path, max_length=20)
        assert len(result) <= 20
        assert "..." in result

    def test_empty_string(self):
        assert shorten_path("") == ""
