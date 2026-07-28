"""Unit tests for the theme system (headless -- no Qt required)."""

from __future__ import annotations

from app.ui.themes.base import Spacing, Theme, ThemeColors, Typography
from app.ui.themes.dark import DARK_THEME
from app.ui.themes.light import LIGHT_THEME


class TestThemeTokens:
    def test_dark_theme_exists(self):
        assert DARK_THEME.name == "dark"
        assert DARK_THEME.is_dark is True

    def test_light_theme_exists(self):
        assert LIGHT_THEME.name == "light"
        assert LIGHT_THEME.is_dark is False

    def test_dark_theme_colors(self):
        c = DARK_THEME.colors
        assert c.bg_app.startswith("#")
        assert c.accent.startswith("#")
        assert c.text_primary.startswith("#")

    def test_light_theme_colors(self):
        c = LIGHT_THEME.colors
        assert c.bg_app.startswith("#")
        assert c.accent.startswith("#")

    def test_themes_have_different_backgrounds(self):
        assert DARK_THEME.colors.bg_app != LIGHT_THEME.colors.bg_app

    def test_status_colors_present(self):
        for theme in (DARK_THEME, LIGHT_THEME):
            assert theme.colors.status_success
            assert theme.colors.status_warning
            assert theme.colors.status_error
            assert theme.colors.status_info
            assert theme.colors.status_neutral


class TestTypography:
    def test_default_typography(self):
        t = Typography()
        assert t.body == 13
        assert t.heading_1 == 22
        assert "sans-serif" in t.font_family
        assert "monospace" in t.mono_family


class TestSpacing:
    def test_default_spacing(self):
        s = Spacing()
        assert s.xs == 4
        assert s.sm == 8
        assert s.md == 12
        assert s.lg == 16


class TestTheme:
    def test_theme_frozen(self):
        import dataclasses

        assert dataclasses.is_dataclass(DARK_THEME)
        try:
            DARK_THEME.name = "neon"  # type: ignore[misc]
            assert False, "Should have raised"
        except (AttributeError, dataclasses.FrozenInstanceError):
            pass

    def test_theme_radius(self):
        assert DARK_THEME.radius.md == 12
        assert DARK_THEME.radius.sm == 8


class TestThemeManagerHeadless:
    """Tests that don't require a QApplication."""

    def test_resolve_dark(self):
        from app.ui.themes.theme_manager import ThemeManager

        manager = ThemeManager("dark")
        assert manager.theme.name == "dark"

    def test_resolve_light(self):
        from app.ui.themes.theme_manager import ThemeManager

        manager = ThemeManager("light")
        theme = manager.resolve("light")
        assert theme.name == "light"

    def test_resolve_system_uses_os_theme(self):
        from app.ui.themes.theme_manager import ThemeManager
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtCore import Qt

        manager = ThemeManager()
        theme = manager.resolve("system")
        
        expected = "light"
        app = QGuiApplication.instance()
        if app and hasattr(app, "styleHints"):
            if app.styleHints().colorScheme() == Qt.ColorScheme.Dark:
                expected = "dark"
                
        assert theme.name == expected

    def test_resolve_unknown_defaults_to_light(self):
        from app.ui.themes.theme_manager import ThemeManager

        manager = ThemeManager()
        theme = manager.resolve("neon")
        assert theme.name == "light"

    def test_build_stylesheet_produces_css(self):
        from app.ui.themes.theme_manager import ThemeManager

        manager = ThemeManager("dark")
        css = manager.build_stylesheet(DARK_THEME)
        assert "background-color" in css
        assert DARK_THEME.colors.bg_app in css
        assert DARK_THEME.colors.accent in css
