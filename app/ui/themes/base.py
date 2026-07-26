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

Token taxonomy
~~~~~~~~~~~~~~
* **Theme-specific** values (colors, shadow color) live in ``dark.py`` /
  ``light.py`` — they vary per mode.
* **Design tokens** (spacing, typography, radius, sizing, animation) are
  theme-*independent* defaults defined here.  They can be overridden per-theme,
  but typically remain identical across light/dark so the app has a consistent
  spatial feel regardless of mode.
"""

from __future__ import annotations

from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Colors (theme-specific — overridden in dark.py / light.py)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Typography:
    """Font-family stacks, size scale, and weight scale.

    Roles
    ~~~~~
    ==================  =====================================================
    ``display``         Hero metrics / large stat numbers
    ``heading_1``       Page-level titles
    ``heading_2``       Section titles
    ``heading_3``       Card headers, sidebar headings
    ``title``           Prominent inline labels (between h3 and body)
    ``body``            Default UI text
    ``body_strong``     Emphasized body text (same size, heavier weight)
    ``body_small``      Compact body text
    ``caption``         Secondary labels, table column headers
    ``overline``        Uppercase section labels, chip text
    ``mono``            Hashes, file paths, log entries, manifest data
    ==================  =====================================================

    Widgets set ``role="mono"`` (or ``role="caption"`` etc.) and the QSS engine
    applies the correct font-family and size.  No widget should ever reference a
    font family directly.
    """

    font_family: str = '"Segoe UI Variable", "Segoe UI", "Inter", -apple-system, sans-serif'
    mono_family: str = '"Cascadia Code", "JetBrains Mono", "SF Mono", "Consolas", monospace'

    # Size scale (px).
    display: int = 28
    heading_1: int = 22
    heading_2: int = 17
    heading_3: int = 15
    title: int = 14
    body: int = 13
    body_strong: int = 13   # same size as body, distinguished by weight
    body_small: int = 12
    caption: int = 11
    overline: int = 10
    mono: int = 12

    # Weight scale.
    weight_regular: int = 400
    weight_medium: int = 500
    weight_semibold: int = 600
    weight_bold: int = 700


# ---------------------------------------------------------------------------
# Spacing
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Spacing:
    """4px-based spacing scale (generous, premium proportions).

    The *primitive* scale (``xs`` .. ``xxxl``) feeds the QSS engine and acts as
    the vocabulary for the *semantic* layout constants below.  Layouts should
    prefer the semantic names so intent is clear; primitives are available when
    no semantic name fits.

    Semantic layout tokens
    ~~~~~~~~~~~~~~~~~~~~~~
    ======================  =====  ============================================
    Token                   Value  Typical usage
    ======================  =====  ============================================
    ``content_margin``       28    Outer padding of view content areas
    ``card_padding_h``       24    Horizontal padding inside cards
    ``card_padding_v``       20    Vertical padding inside cards
    ``section_spacing``      20    Space between major page-level components
    ``section_gap``          16    Space between major sections within a view
    ``field_gap``            10    Space between related form fields / rows
    ``inline_gap``            6    Space between inline elements like text/badges
    ``dialog_margin``        24    Outer padding inside dialogs
    ``table_cell_h``         16    Horizontal padding in table cells
    ``table_cell_v``         12    Vertical padding in table cells
    ======================  =====  ============================================
    """

    # Primitive scale.
    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32
    xxxl: int = 48

    # Semantic layout tokens.
    content_margin: int = 28
    card_padding_h: int = 24
    card_padding_v: int = 20
    section_spacing: int = 20
    section_gap: int = 16
    field_gap: int = 10
    inline_gap: int = 6
    dialog_margin: int = 24
    table_cell_h: int = 16
    table_cell_v: int = 12


# ---------------------------------------------------------------------------
# Radius
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Radius:
    """Corner-radius scale (px).  Premium apps use larger radii.

    =====  ======  =============================================
    Token  px      Typical usage
    =====  ======  =============================================
    xs      4      Small badges, pills
    sm      8      Buttons, inputs, checkboxes
    md     12      Cards, menus, tiles
    lg     16      Elevated panels, hero cards
    xl     20      Modal dialogs, large panels
    pill   999     Fully rounded chips / toggles
    =====  ======  =============================================
    """

    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 20
    pill: int = 999


# ---------------------------------------------------------------------------
# Elevation (shadow)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Elevation:
    """Soft-shadow tokens for :class:`QGraphicsDropShadowEffect`.

    Each level is ``(blur_radius, y_offset, alpha 0-255)``. Shadows are subtle
    and diffuse — the hallmark of premium UI, never hard drop shadows.

    ==========  ====  ========  =====  ====================================
    Level       Blur  Y-offset  Alpha  Typical usage
    ==========  ====  ========  =====  ====================================
    ``none``       0         0      0  Flat surfaces
    ``sm``        12         2     20  Subtle lift (buttons, inputs on hover)
    ``md``        16         4     30  Cards, panels
    ``lg``        32         8     40  Raised elements (FABs, popovers)
    ``overlay``   48        12     50  Modals, dialogs, menus
    ==========  ====  ========  =====  ====================================
    """

    none: tuple[int, int, int] = (0, 0, 0)
    sm: tuple[int, int, int] = (12, 2, 20)
    md: tuple[int, int, int] = (16, 4, 30)
    lg: tuple[int, int, int] = (32, 8, 40)
    overlay: tuple[int, int, int] = (48, 12, 50)

    # Legacy aliases (backward compatibility with existing code).
    @property
    def card(self) -> tuple[int, int, int]:
        """Alias for ``md`` — matches the old ``card`` token."""
        return self.md

    @property
    def raised(self) -> tuple[int, int, int]:
        """Alias for ``lg`` — matches the old ``raised`` token."""
        return self.lg


# ---------------------------------------------------------------------------
# Component sizing
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Sizing:
    """Semantic component size tokens (px).

    Avoids magic numbers like ``24``, ``32``, ``40`` scattered through views.
    Widgets and layout code reference these instead so dimensions are consistent,
    documented, and trivially adjustable.
    """

    # Icons.
    icon_xs: int = 12
    icon_sm: int = 14
    icon_md: int = 16
    icon_ml: int = 18
    icon_lg: int = 20
    icon_xl: int = 24
    icon_xxl: int = 48

    # Interactive controls.
    button_height: int = 36
    input_height: int = 36
    checkbox_size: int = 18
    scrollbar_width: int = 10

    # Layout fixtures.
    sidebar_width: int = 240
    toolbar_height: int = 48
    statusbar_height: int = 32

    # Table rows.
    table_row_height: int = 44
    table_header_height: int = 40

    # Progress bar.
    progress_height: int = 8

    # Special states.
    empty_state_height: int = 150


# ---------------------------------------------------------------------------
# Animation / motion
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Animation:
    """Motion timing tokens (milliseconds).

    Consistent motion timing across the app.  Tokens are defined now so they are
    available when Phase 5 (Motion) adds transitions.

    ==========  ====  ==========================================
    Token        ms   Typical usage
    ==========  ====  ==========================================
    ``fast``    100   Micro-interactions (hover, press feedback)
    ``normal``  160   Standard transitions (fade-in, slide)
    ``dialog``  220   Dialog open/close
    ``theme``   250   Theme switch cross-fade
    ``slow``    400   Page transitions, onboarding
    ==========  ====  ==========================================
    """

    fast: int = 100
    normal: int = 160
    dialog: int = 220
    theme: int = 250
    slow: int = 400


# ---------------------------------------------------------------------------
# Theme (composite root)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Theme:
    """A complete visual theme: identity, colors, typography, spacing, shape."""

    name: str  # "dark" | "light"
    is_dark: bool
    colors: ThemeColors
    typography: Typography = field(default_factory=Typography)
    spacing: Spacing = field(default_factory=Spacing)
    elevation: Elevation = field(default_factory=Elevation)
    radius: Radius = field(default_factory=Radius)
    sizing: Sizing = field(default_factory=Sizing)
    animation: Animation = field(default_factory=Animation)
