"""Light theme -- the default.

A white-first, neutral-gray palette transitioning to a Honeycomb theme.
Soft Cream background with Honey Gold accents.
Data only; rendering is the manager's job.
"""

from __future__ import annotations

from app.ui.themes.base import Theme, ThemeColors

LIGHT_THEME = Theme(
    name="light",
    is_dark=False,
    colors=ThemeColors(
        # Surfaces.
        bg_app="#FFFDD0",          # Soft Cream
        bg_surface="#FFFFFF",      # Clean white for cards
        bg_subtle="#FFF8E7",       # Neutral warm off-white
        bg_hover="#F7E6B4",        # Soft warm hover
        bg_active="#EED27F",       # Deeper active gold
        bg_elevated="#FFFFFF",
        # Text.
        text_primary="#000000",    # Black
        text_secondary="#4B5563",  # Dark Gray
        text_muted="#757575",      # Reliable dark grey for contrast
        text_on_accent="#000000",  # Black text/icons on Honey Gold accent
        # Accent -- Honey Gold.
        accent="#FFC107",
        accent_hover="#895129",    # Strong Brown
        accent_subtle="#FFF4CC",   # Very light yellow wash
        # Lines.
        border="#EBE0C5",          # Soft subtle divider
        border_strong="#D8B55F",   # Crisp focus/strong divider
        focus_ring="#FFC107",
        # Shadow (cool, diffuse).
        shadow="rgba(137, 81, 41, 0.15)", # Slightly stronger tinted brown shadow
    ),
)
