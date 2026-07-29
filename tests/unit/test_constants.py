"""Unit tests for application constants."""

from __future__ import annotations

from app import constants


class TestIdentity:
    def test_app_name(self):
        assert constants.APP_NAME == "Pramaan"

    def test_app_id(self):
        assert constants.APP_ID == "Pramaan"

    def test_org_name(self):
        assert constants.ORG_NAME == "Pramaan"


class TestVersioning:
    def test_desktop_version_format(self):
        parts = constants.DESKTOP_VERSION.split(".")
        assert len(parts) == 3
        for part in parts:
            assert part.isdigit()

    def test_engine_version_exists(self):
        assert constants.ENGINE_VERSION
        assert isinstance(constants.ENGINE_VERSION, str)

    def test_desktop_version_matches_source_of_truth(self):
        import tomllib
        from pathlib import Path
        from app.version import get_version

        pyproject = Path(__file__).resolve().parent.parent.parent / "pyproject.toml"
        with open(pyproject, "rb") as f:
            expected = tomllib.load(f)["project"]["version"]

        assert get_version() == expected
        assert constants.DESKTOP_VERSION == expected


class TestWindowDimensions:
    def test_defaults(self):
        assert constants.DEFAULT_WINDOW_WIDTH == 1280
        assert constants.DEFAULT_WINDOW_HEIGHT == 800

    def test_minimums(self):
        assert constants.MIN_WINDOW_WIDTH == 800
        assert constants.MIN_WINDOW_HEIGHT == 600

    def test_sidebar(self):
        assert constants.MIN_SIDEBAR_WIDTH < constants.DEFAULT_SIDEBAR_WIDTH
        assert constants.DEFAULT_SIDEBAR_WIDTH < constants.MAX_SIDEBAR_WIDTH


class TestNavItems:
    def test_nav_items_count(self):
        assert len(constants.NAV_ITEMS) == 6

    def test_nav_items_are_tuples(self):
        for item in constants.NAV_ITEMS:
            assert len(item) == 2
            view_id, label = item
            assert isinstance(view_id, str)
            assert isinstance(label, str)

    def test_dashboard_is_first(self):
        assert constants.NAV_ITEMS[0][0] == constants.VIEW_DASHBOARD

    def test_all_view_ids_unique(self):
        ids = [item[0] for item in constants.NAV_ITEMS]
        assert len(ids) == len(set(ids))


class TestEventTypes:
    def test_scan_events(self):
        assert constants.EVT_SCAN_STARTED == "scan.started"
        assert constants.EVT_SCAN_PROGRESS == "scan.progress"
        assert constants.EVT_SCAN_COMPLETE == "scan.complete"
        assert constants.EVT_SCAN_ERROR == "scan.error"
        assert constants.EVT_SCAN_CANCELLED == "scan.cancelled"

    def test_config_event(self):
        assert constants.EVT_CONFIG_CHANGED == "config.changed"

    def test_theme_event(self):
        assert constants.EVT_THEME_CHANGED == "theme.changed"


class TestExitCodes:
    def test_success_is_zero(self):
        assert constants.EXIT_SUCCESS == 0

    def test_codes_are_distinct(self):
        codes = {
            constants.EXIT_SUCCESS,
            constants.EXIT_ERROR,
            constants.EXIT_RESTART,
            constants.EXIT_CRASH,
        }
        assert len(codes) == 4
