"""Base theme interface and design tokens.

A :class:`Theme` bundles a premium, product-grade palette plus typography,
spacing, radius, and elevation tokens. The visual language targets the quality
of modern professional desktop apps (Linear, GitHub Desktop, 1Password): white /
neutral-gray surfaces, minimal borders, soft shadows, generous whitespace, and a
single restrained accent.

Themes are pure data. The theme manager compiles a :class:`Theme` into a Qt
stylesheet, and the shadow helper reads the elevation tokens -- so the palette is
the single source of truth for the look and new themes are added by defining
tokens, never by editing widget code.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ThemeColors:
    """Semantic color tokens (hex strings) for one theme.

    The names describe *roles*, not literal colors, so light and dark themes map
    the same widget to different values. ``accent`` is deliberately the only
    chromatic token in heavy use; everything else is neutral.
    """

    # Surfaces (from furthest-back to closest-to-user).
    bg_app: str          # window backdrop (very light gray / near-black)
    bg_surface: str      # cards, panels, primary content surfaces (white / raised)
    bg_subtle: str       # inputs, table zebra, secondary fills
    bg_hover: str        # hover wash on interactive rows/items
    bg_active: str       # pressed / selected fill
    bg_elevated: str     # menus, popovers, tooltips

    # Text.
    text_primary: str
    text_secondary: str
    text_muted: str
    text_on_accent: str

    # Accent (single restrained brand color; used sparingly).
    accent: str
    accent_hover: str
    accent_subtle: str   # tinted background wash for accent contexts

    # Lines.
    border: str          # default hairline border
    border_strong: str   # emphasized border (focus-adjacent, dividers)
    focus_ring: str

    # Status (kept consistent across themes for scannability).
    status_success: str = "#16a34a"
    status_warning: str = "#d97706"
    status_error: str = "#dc2626"
    status_info: str = "#2563eb"
    status_neutral: str = "#71717a"

    # Tinted status backgrounds for pills/badges.
    status_success_bg: str = "#dcfce7"
    status_warning_bg: str = "#fef3c7"
    status_error_bg: str = "#fee2e2"
    status_info_bg: str = "#dbeafe"
    status_neutral_bg: str = "#f4f4f5"

    # Shadow color (rgba string ready for QSS-adjacent use).
    shadow: str = "rgba(16, 24, 40, 0.10)"


@dataclass(frozen=True)
class Typography:
    """Font-family and size tokens tuned for desktop UI proportions."""

    font_family: str = '"Segoe UI Variable", "Segoe UI", "Inter", -apple-system, sans-serif'
    mono_family: str = '"Cascadia Code", "JetBrains Mono", "SF Mono", "Consolas", monospace'
    # Sizes (px).
    display: int = 28
    heading_1: int = 22
    heading_2: int = 17
    heading_3: int = 15
    body: int = 13
    body_small: int = 12
    caption: int = 11
    mono: int = 12
    # Weights.
    weight_regular: int = 400
    weight_medium: int = 500
    weight_semibold: int = 600
    weight_bold: int = 700


@dataclass(frozen=True)
class Spacing:
    """4px-based spacing scale (generous, premium proportions)."""

    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32
    xxxl: int = 48


@dataclass(frozen=True)
class Elevation:
    """Soft-shadow tokens for :class:`QGraphicsDropShadowEffect`.

    Each level is (blur_radius, y_offset, alpha 0-255). Shadows are subtle and
    diffuse -- the hallmark of premium UI, never hard drop shadows.
    """

    card: tuple[int, int, int] = (16, 4, 30)
    raised: tuple[int, int, int] = (32, 8, 40)
    overlay: tuple[int, int, int] = (48, 12, 50)


@dataclass(frozen=True)
class Theme:
    """A complete visual theme: identity, colors, typography, spacing, shape."""

    name: str  # "dark" | "light"
    is_dark: bool
    colors: ThemeColors
    typography: Typography = field(default_factory=Typography)
    spacing: Spacing = field(default_factory=Spacing)
    elevation: Elevation = field(default_factory=Elevation)
    # Corner radii (px) -- premium apps use larger radii.
    radius_sm: int = 8
    radius: int = 12
    radius_lg: int = 16
    radius_pill: int = 999
