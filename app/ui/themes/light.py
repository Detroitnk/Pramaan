"""Light theme -- the default.

A white-first, neutral-gray palette (in the spirit of Linear / GitHub Desktop /
1Password light mode) paired with a single deep "verified" teal accent -- the
same hue family as the dark theme so the product feels cohesive in either mode.
Data only; rendering is the manager's job.
"""

from __future__ import annotations

from app.ui.themes.base import Theme, ThemeColors

LIGHT_THEME = Theme(
    name="light",
    is_dark=False,
    colors=ThemeColors(
        # Surfaces -- neutral, not tinted.
        bg_app="#F5F6F8",          # Soft neutral backdrop (easier on the eyes than stark white)
        bg_surface="#FFFFFF",      # Clean white for cards / panels
        bg_subtle="#F0F2F5",       # Inputs, recessed / zebra rows
        bg_hover="#E9ECF0",        # Hover wash
        bg_active="#DEE2E8",       # Pressed / selected fill
        bg_elevated="#FFFFFF",
        # Text.
        text_primary="#161A20",    # Near-black, softer than pure black
        text_secondary="#4B5563",  # Dark gray
        text_muted="#69707C",      # Muted gray, WCAG AA legible at caption size
        text_on_accent="#FFFFFF",  # White reads clearly on the deep accent
        # Accent -- Verified Teal (deep variant for legibility on light surfaces).
        accent="#0C7A61",
        accent_hover="#0A6552",
        accent_subtle="#E3F5EF",   # Soft tinted wash
        # Lines.
        border="#E3E6EB",          # Soft subtle divider
        border_strong="#CBD1DA",   # Crisp focus/strong divider
        focus_ring="#0C7A61",
        # Shadow (cool, diffuse).
        shadow="rgba(16, 24, 40, 0.10)",
    ),
)
