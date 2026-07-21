"""Platform tests for the Windows integration module.

These tests verify that the Windows platform module (DPI awareness,
AppUserModelID) works on Windows and gracefully no-ops on other platforms.
"""

from __future__ import annotations

import sys

import pytest

from app.platform import windows


class TestSetDpiAwareness:
    def test_does_not_crash(self):
        """set_dpi_awareness should never raise, on any platform."""
        windows.set_dpi_awareness()

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
    def test_returns_on_windows(self):
        # Should succeed silently on Windows.
        windows.set_dpi_awareness()


class TestSetAppUserModelId:
    def test_does_not_crash(self):
        """set_app_user_model_id should never raise, on any platform."""
        windows.set_app_user_model_id()

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
    def test_sets_on_windows(self):
        # Should succeed silently on Windows.
        windows.set_app_user_model_id()


class TestInitialize:
    def test_does_not_crash(self):
        """initialize() runs all platform steps without raising."""
        windows.initialize()


class TestPlatformNoOps:
    """Ensure that platform functions are safe to call on non-Windows systems."""

    @pytest.mark.skipif(sys.platform == "win32", reason="Non-Windows only")
    def test_dpi_noop_on_non_windows(self):
        windows.set_dpi_awareness()

    @pytest.mark.skipif(sys.platform == "win32", reason="Non-Windows only")
    def test_app_id_noop_on_non_windows(self):
        windows.set_app_user_model_id()
