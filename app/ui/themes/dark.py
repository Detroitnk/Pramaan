"""Dark theme.

A neutral graphite palette (in the spirit of GitHub Desktop / Linear dark mode)
paired with a single vivid "verified" teal accent -- calibrated to read as a
serious, trustworthy digital-forensics tool rather than a generic app skin.
Shares its accent hue with the light theme so the brand feels like one product
in either mode. Data only; rendering is the manager's job.
"""

from __future__ import annotations

from app.ui.themes.base import Theme, ThemeColors

DARK_THEME = Theme(
    name="dark",
    is_dark=True,
    colors=ThemeColors(
        # Surfaces -- neutral graphite, not tinted navy/purple.
        bg_app="#0D1117",          # Window backdrop
        bg_surface="#161B22",      # Panels, cards
        bg_subtle="#1C222B",       # Inputs, recessed / zebra rows
        bg_hover="#232B35",        # Hover wash
        bg_active="#2B3440",       # Pressed / selected fill
        bg_elevated="#1C222B",     # Menus, popovers, tooltips
        # Text.
        text_primary="#F2F4F7",    # Near-white, softer than pure white
        text_secondary="#B7C0CC",  # Light gray
        text_muted="#7C8798",      # Muted gray, still legible
        text_on_accent="#052A22",  # Deep ink -- reads clearly on the bright accent
        # Accent -- Verified Teal (bright variant for legibility on dark surfaces).
        accent="#2EDCB4",
        accent_hover="#59E6C4",
        accent_subtle="#132A24",   # Tinted background wash
        # Lines.
        border="#232A33",          # Subtle hairline border
        border_strong="#333D4A",   # Clear section delineators
        focus_ring="#2EDCB4",
        # Shadow.
        shadow="rgba(0, 0, 0, 0.55)",
        # Status backgrounds tuned for dark surfaces.
        status_success_bg="#122B1F",
        status_warning_bg="#2E2411",
        status_error_bg="#301619",
        status_info_bg="#132239",
        status_neutral_bg="#1C222B",
    ),
)
