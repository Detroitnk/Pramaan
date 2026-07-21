"""Unit tests for AppState and WindowGeometry models."""

from __future__ import annotations

from app.models.app_state import AppState, WindowGeometry
from app.models.scan_session import ScanSession


class TestWindowGeometry:
    def test_construction(self):
        geom = WindowGeometry(x=100, y=200, width=1280, height=800)
        assert geom.x == 100
        assert geom.y == 200
        assert geom.width == 1280
        assert geom.height == 800
        assert not geom.maximized

    def test_maximized(self):
        geom = WindowGeometry(x=0, y=0, width=1920, height=1080, maximized=True)
        assert geom.maximized


class TestAppState:
    def test_default_values(self):
        state = AppState()
        assert state.current_view == "dashboard"
        assert state.active_scan is None
        assert state.recent_scans == []
        assert state.pinned_folders == []
        assert state.favorites == []
        assert state.window_geometry is None

    def test_with_active_scan(self):
        session = ScanSession(folder="/x", algorithms=["SHA256"])
        state = AppState(active_scan=session)
        assert state.active_scan is session
        assert state.active_scan.folder == "/x"

    def test_pinned_folders(self):
        state = AppState(pinned_folders=["C:/Evidence", "D:/Backup"])
        assert len(state.pinned_folders) == 2
        assert "C:/Evidence" in state.pinned_folders

    def test_with_geometry(self):
        geom = WindowGeometry(x=50, y=50, width=1024, height=768)
        state = AppState(window_geometry=geom)
        assert state.window_geometry is not None
        assert state.window_geometry.width == 1024
