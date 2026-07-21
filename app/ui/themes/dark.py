"""Dark theme.

A Blue Eclipse palette targeting a professional digital forensics appearance.
Data only; rendering is the manager's job.
"""

from __future__ import annotations

from app.ui.themes.base import Theme, ThemeColors

DARK_THEME = Theme(
    name="dark",
    is_dark=True,
    colors=ThemeColors(
        # Surfaces.
        bg_app="#0F0E47",          # Main Background
        bg_surface="#272757",      # Panels
        bg_subtle="#3B3B6D",       # Deeper subtle background for recessed elements
        bg_hover="#464673",        # Calmer hover feedback
        bg_active="#555584",       # Tactile active state
        bg_elevated="#464673",     # Popovers, tooltips
        # Text.
        text_primary="#FFFFFF",    # White
        text_secondary="#D1D5DB",  # Light Gray
        text_muted="#A7AFC0",      # Slightly lightened muted text for contrast
        text_on_accent="#FFFFFF",  # White
        # Accent -- Muted Indigo.
        accent="#8686AC",
        accent_hover="#A1A1CC",    # Light Indigo
        accent_subtle="#32325A",   # Tinted background wash
        # Lines.
        border="#2C2C5E",          # Subtle hairline border
        border_strong="#424275",   # Clear section delineators
        focus_ring="#8686AC",
        # Shadow.
        shadow="rgba(0, 0, 0, 0.50)", # Slightly deeper shadow for physical separation
        # Status backgrounds tuned for dark surfaces.
        status_success_bg="#16281D",
        status_warning_bg="#2A2113",
        status_error_bg="#2C1719",
        status_info_bg="#17223A",
        status_neutral_bg="#3B3B6D",
    ),
)
