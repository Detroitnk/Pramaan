"""UI smoke tests.

These require PySide6 and a display; they are skipped automatically otherwise so
the suite stays green in headless CI. They verify the main window and views can
be constructed and the theme QSS applies without error.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")

pytestmark = pytest.mark.ui


@pytest.fixture(scope="module")
def qapp():
    if not os.environ.get("DISPLAY") and os.name != "nt":
        pytest.skip("no display available")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app


def test_theme_builds_and_applies(qapp):
    from app.ui.themes.theme_manager import ThemeManager

    manager = ThemeManager("dark")
    theme = manager.apply(qapp, "dark")
    assert theme.name == "dark"
    assert qapp.styleSheet()


def test_main_window_constructs(qapp, temp_appdata):
    from app.config import DesktopConfig
    from app.services.event_bus import EventBus
    from app.services.scan_service import DesktopScanService
    from app.ui.main_window import MainWindow

    service = DesktopScanService(EventBus())
    window = MainWindow(service, DesktopConfig())
    # All seven navigation views should be registered.
    from app.constants import NAV_ITEMS

    assert len(window._views) == len(NAV_ITEMS)
    window.navigate("scan")
    window.close()
