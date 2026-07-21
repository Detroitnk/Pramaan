"""Unit tests for the logging setup module."""

from __future__ import annotations

import json
import logging

from app.utils.logging_setup import (
    ConsoleFormatter,
    JsonLineFormatter,
    configure_logging,
    sanitize_path,
)


class TestJsonLineFormatter:
    def _make_record(self, msg="hello", level=logging.INFO, **kwargs):
        """Create a LogRecord using the logging module's factory."""
        logger = logging.getLogger("test.formatter")
        record = logger.makeRecord(
            name="test.formatter",
            level=level,
            fn="",
            lno=0,
            msg=msg,
            args=(),
            exc_info=kwargs.get("exc_info"),
        )
        for k, v in kwargs.items():
            if k != "exc_info":
                setattr(record, k, v)
        return record

    def test_produces_valid_json(self):
        formatter = JsonLineFormatter()
        record = self._make_record("hello world")
        line = formatter.format(record)
        parsed = json.loads(line)
        assert parsed["msg"] == "hello world"
        assert parsed["level"] == "INFO"
        assert parsed["logger"] == "test.formatter"

    def test_extra_fields_included(self):
        formatter = JsonLineFormatter()
        record = self._make_record("test", level=logging.WARNING, code="FH-1000")
        line = formatter.format(record)
        parsed = json.loads(line)
        assert parsed["code"] == "FH-1000"

    def test_exception_info_included(self):
        formatter = JsonLineFormatter()
        try:
            raise ValueError("boom")
        except ValueError:
            import sys
            exc_info = sys.exc_info()

        record = self._make_record("error", level=logging.ERROR, exc_info=exc_info)
        line = formatter.format(record)
        parsed = json.loads(line)
        assert "exc" in parsed
        assert "ValueError" in parsed["exc"]


class TestConsoleFormatter:
    def test_produces_string(self):
        formatter = ConsoleFormatter()
        logger = logging.getLogger("test.console")
        record = logger.makeRecord(
            name="test.console", level=logging.INFO, fn="", lno=0,
            msg="hello", args=(), exc_info=None,
        )
        line = formatter.format(record)
        assert "hello" in line
        assert "INFO" in line


class TestSanitizePath:
    def test_returns_basename_without_base(self):
        result = sanitize_path("/long/absolute/path/file.txt")
        assert result == "file.txt"

    def test_returns_relative_with_base(self):
        result = sanitize_path("/base/sub/file.txt", base_path="/base")
        assert result == "sub/file.txt" or result == "sub\\file.txt"

    def test_returns_basename_when_not_relative(self):
        result = sanitize_path("/other/path/file.txt", base_path="/base")
        assert result == "file.txt"


class TestConfigureLogging:
    def test_creates_log_directory(self, tmp_path):
        log_dir = tmp_path / "logs"
        # Reset the module-level guard so we can test configure_logging.
        import app.utils.logging_setup as mod
        orig = mod._configured
        mod._configured = False
        try:
            configure_logging(log_dir, level=logging.DEBUG, console=False)
            assert log_dir.exists()
            assert (log_dir / "pramaan.log").exists()
        finally:
            mod._configured = orig
            # Clean up handlers to avoid leaking into other tests.
            root = logging.getLogger()
            for handler in root.handlers[:]:
                if hasattr(handler, "baseFilename") and "pramaan.log" in str(
                    getattr(handler, "baseFilename", "")
                ):
                    root.removeHandler(handler)
                    handler.close()
