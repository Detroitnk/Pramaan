"""Theme definitions and management.

Provides design tokens (colors, spacing, typography, sizing, radius, elevation,
animation) for the dark and light themes described in
``docs/UI_STYLE_GUIDE.md`` and a manager that compiles them into a Qt stylesheet
and applies it at runtime without a restart.
"""

from __future__ import annotations

from app.ui.themes.base import (
    Animation,
    Elevation,
    Radius,
    Sizing,
    Spacing,
    Theme,
    ThemeColors,
    Typography,
)
from app.ui.themes.dark import DARK_THEME
from app.ui.themes.light import LIGHT_THEME
from app.ui.themes.theme_manager import ThemeManager, current_theme

__all__ = [
    "Animation",
    "Elevation",
    "Radius",
    "Sizing",
    "Spacing",
    "Theme",
    "ThemeColors",
    "Typography",
    "DARK_THEME",
    "LIGHT_THEME",
    "ThemeManager",
    "current_theme",
]
