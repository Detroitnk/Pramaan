"""Theme definitions and management.

Provides design tokens (colors, spacing, typography) for the dark and light
themes described in ``.ai-docs/UI_DESIGN_SYSTEM.md`` and a manager that compiles
them into a Qt stylesheet and applies it at runtime without a restart.
"""

from __future__ import annotations

from app.ui.themes.base import Theme, ThemeColors
from app.ui.themes.dark import DARK_THEME
from app.ui.themes.light import LIGHT_THEME
from app.ui.themes.theme_manager import ThemeManager

__all__ = ["Theme", "ThemeColors", "DARK_THEME", "LIGHT_THEME", "ThemeManager"]
