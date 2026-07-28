"""Theme manager -- compiles a :class:`Theme` into a premium Qt stylesheet.

Applies a theme application-wide at runtime (no restart), remembers the active
theme so components can query tokens, and updates the icon palette so icons
recolor with the theme. The generated QSS aims for a modern, product-grade look:
white/neutral surfaces, hairline borders, rounded controls, restrained accent,
and clean hover/press states.

Soft shadows are *not* expressed here (Qt QSS has no ``box-shadow``); they are
applied by :mod:`app.ui.effects`. Keeping :meth:`build_stylesheet` free of any Qt
import also lets it be unit-tested headlessly.

Global accessor
~~~~~~~~~~~~~~~
After the first :meth:`ThemeManager.apply` call, layout and component code can
retrieve the active theme anywhere via::

    from app.ui.themes.theme_manager import current_theme
    s = current_theme().spacing

This avoids passing the theme through every constructor while keeping a single
source of truth.
"""

from __future__ import annotations

import logging

from app.ui.themes.base import Theme
from app.ui.themes.dark import DARK_THEME
from app.ui.themes.light import LIGHT_THEME

logger = logging.getLogger(__name__)

_THEMES: dict[str, Theme] = {"dark": DARK_THEME, "light": LIGHT_THEME}

# ---------------------------------------------------------------------------
# Module-level theme accessor
# ---------------------------------------------------------------------------

_current_theme: Theme = LIGHT_THEME


def current_theme() -> Theme:
    """Return the currently active theme.

    Safe to call from any layout or component code.  Returns ``LIGHT_THEME``
    until :meth:`ThemeManager.apply` has been called at least once.
    """
    return _current_theme


class ThemeManager:
    """Owns the active theme and applies its stylesheet + icon palette."""

    def __init__(self, initial: str = "light") -> None:
        self._theme: Theme = _THEMES.get(initial, LIGHT_THEME)

    @property
    def theme(self) -> Theme:
        """The currently active theme."""
        return self._theme

    def resolve(self, name: str) -> Theme:
        """Return the theme for ``name`` (``"system"`` uses OS setting)."""
        if name == "system":
            from PySide6.QtGui import QGuiApplication
            from PySide6.QtCore import Qt
            app = QGuiApplication.instance()
            if app and hasattr(app, "styleHints"):
                scheme = app.styleHints().colorScheme()
                if scheme == Qt.ColorScheme.Dark:
                    return DARK_THEME
            return LIGHT_THEME
        return _THEMES.get(name, LIGHT_THEME)

    def apply(self, app, name: str, font_size: int = 13, density: str = "comfortable") -> Theme:
        """Apply the named theme to the ``QApplication`` and return it.

        Also refreshes the icon palette so subsequently created icons match the
        theme (icons are built during window construction, which happens after
        this call in the startup sequence).
        """
        global _current_theme  # noqa: PLW0603

        theme = self.resolve(name)
        self._theme = theme
        _current_theme = theme
        app.setStyleSheet(self.build_stylesheet(theme, font_size, density))

        # Recolor icons to the theme (lazy import keeps this module Qt-free for
        # headless stylesheet tests).
        from app.ui.icons import set_palette

        set_palette(
            primary=theme.colors.text_secondary,
            muted=theme.colors.text_muted,
            accent=theme.colors.accent,
            on_accent=theme.colors.text_on_accent,
            status_success=theme.colors.status_success,
            status_warning=theme.colors.status_warning,
            status_error=theme.colors.status_error,
            status_info=theme.colors.status_info,
        )
        logger.info(
            "Theme changed\n"
            "  UI Typography\n"
            "    Primary : %s\n"
            "    Mono    : %s",
            theme.typography.font_family,
            theme.typography.mono_family,
            extra={"theme": theme.name}
        )

        # Invalidate cached shadows so we don't leak old theme pixmaps
        from app.ui.utils.shadows import ShadowManager
        ShadowManager().invalidate()

        return theme

    def build_stylesheet(self, theme: Theme, font_size: int = 13, density: str = "comfortable") -> str:
        """Compile the full application QSS from a theme's tokens."""
        c = theme.colors
        t = theme.typography
        s = theme.spacing
        rad = theme.radius
        sz = theme.sizing

        # Apply scaling based on density
        scale = 0.75 if density == "compact" else (1.25 if density == "spacious" else 1.0)
        s_xs = max(1, int(s.xs * scale))
        s_sm = max(2, int(s.sm * scale))
        s_md = max(4, int(s.md * scale))

        # Apply font size offsets
        font_diff = font_size - t.body
        t_body = max(1, font_size)
        t_display = max(1, t.display + font_diff)
        t_heading_1 = max(1, t.heading_1 + font_diff)
        t_heading_2 = max(1, t.heading_2 + font_diff)
        t_heading_3 = max(1, t.heading_3 + font_diff)
        t_title = max(1, t.title + font_diff)
        t_body_small = max(9, t.body_small + font_diff)
        t_caption = max(9, t.caption + font_diff)
        t_overline = max(8, t.overline + font_diff)
        t_mono = max(9, t.mono + font_diff)

        return f"""
/* ============================ Base ============================ */
* {{
    font-family: {t.font_family};
    font-size: {t_body}px;
    outline: none;
}}
QWidget {{
    background-color: {c.bg_app};
    color: {c.text_primary};
}}
QMainWindow, QDialog {{ background-color: {c.bg_app}; }}
QToolTip {{
    background-color: {c.bg_elevated};
    color: {c.text_primary};
    border: 1px solid {c.border};
    padding: {s_xs}px {s_sm}px;
    border-radius: {rad.sm}px;
}}

/* ---- Typographic roles ---- */
QLabel {{ background: transparent; }}
QLabel[role="display"]    {{ font-size: {t_display}px;   font-weight: {t.weight_bold}; }}
QLabel[role="h1"]         {{ font-size: {t_heading_1}px; font-weight: {t.weight_bold}; }}
QLabel[role="h2"]         {{ font-size: {t_heading_2}px; font-weight: {t.weight_semibold}; }}
QLabel[role="h3"]         {{ font-size: {t_heading_3}px; font-weight: {t.weight_semibold}; }}
QLabel[role="title"]      {{ font-size: {t_title}px;     font-weight: {t.weight_semibold}; }}
QLabel[role="bodyStrong"] {{ font-weight: {t.weight_semibold}; }}
QLabel[role="secondary"]  {{ color: {c.text_secondary}; }}
QLabel[role="muted"]      {{ color: {c.text_muted}; }}
QLabel[role="caption"]    {{ color: {c.text_muted}; font-size: {t_caption}px; font-weight: {t.weight_medium}; }}
QLabel[role="overline"]   {{ color: {c.text_muted}; font-size: {t_overline}px; font-weight: {t.weight_semibold}; letter-spacing: 1px; text-transform: uppercase; }}
QLabel[role="stat"]       {{ font-size: {t_display}px; font-weight: {t.weight_bold}; color: {c.text_primary}; }}
QLabel[role="mono"]       {{ font-family: {t.mono_family}; font-size: {t_mono}px; color: {c.text_secondary}; }}
QLabel[role="error"]      {{ font-size: {t_heading_3}px; font-weight: {t.weight_bold}; color: {c.status_error}; }}
QLabel[role="success"]    {{ font-size: {t_heading_3}px; font-weight: {t.weight_bold}; color: {c.status_success}; }}

/* ============================ Cards ============================ */
QFrame[role="card"], QFrame[role="panel"] {{
    background-color: {c.bg_surface};
    border: 1px solid {c.border};
    border-radius: {rad.lg}px;
}}
QFrame[role="tile"] {{
    background-color: {c.bg_surface};
    border: 1px solid {c.border};
    border-radius: {rad.md}px;
}}
QFrame[role="separator"] {{ background-color: {c.border}; max-height: 1px; border: none; }}

/* ============================ Export Center ============================ */
QFrame[role="source-option"] {{
    background-color: {c.bg_surface};
    border: 1px solid {c.border};
    border-radius: {rad.md}px;
}}
QFrame[role="source-option"]:hover {{ background-color: {c.bg_hover}; border-color: {c.border_strong}; }}
QFrame[role="source-option"][checked="true"] {{
    background-color: {c.accent_subtle};
    border: 2px solid {c.accent};
}}
QFrame[role="source-option"][disabled="true"] {{ background-color: {c.bg_subtle}; opacity: 0.5; }}

QPushButton[role="format-option"] {{
    background-color: {c.bg_surface};
    color: {c.text_primary};
    border: 1px solid {c.border};
    border-radius: {rad.lg}px;
    text-align: left;
    padding: 12px;
}}
QPushButton[role="format-option"]:hover {{ background-color: {c.bg_hover}; border-color: {c.border_strong}; }}
QPushButton[role="format-option"]:checked {{ background-color: {c.accent_subtle}; border: 2px solid {c.accent}; padding: 11px; }}
QPushButton[role="format-option"]:pressed {{ background-color: {c.bg_active}; }}
QPushButton[role="format-option"]:disabled {{ background-color: {c.bg_subtle}; color: {c.text_muted}; border-color: {c.border}; }}
QPushButton[role="format-option"]:focus {{ border-color: {c.focus_ring}; }}

QPushButton[role="algo-chip"] {{
    background-color: {c.bg_surface};
    color: {c.text_secondary};
    border: 1px solid {c.border};
    border-radius: {rad.md}px;
    padding: 6px 12px;
    text-align: left;
    font-weight: 500;
}}
QPushButton[role="algo-chip"]:hover {{ border-color: {c.border_strong}; }}
QPushButton[role="algo-chip"]:checked {{
    background-color: {c.accent};
    color: {c.text_on_accent};
    border: 1px solid {c.accent};
}}
QPushButton[role="algo-chip"]:disabled {{ opacity: 0.5; }}
QPushButton[role="algo-chip"]:focus {{ border-color: {c.focus_ring}; }}

QFrame[role="summary-card"] {{ background-color: {c.bg_subtle}; border: 1px solid {c.border}; border-radius: {rad.lg}px; }}
QFrame[role="preview-card"] {{ background-color: {c.bg_subtle}; border: 1px solid {c.border}; border-radius: {rad.lg}px; }}

/* ============================ Buttons ============================ */
QPushButton {{
    background-color: {c.bg_surface};
    color: {c.text_primary};
    border: 1px solid {c.border};
    border-radius: {rad.sm}px;
    padding: 8px 24px;
    font-weight: {t.weight_medium};
}}
QPushButton:hover {{ background-color: {c.bg_hover}; border-color: {c.border_strong}; }}
QPushButton:pressed {{ background-color: {c.bg_active}; border-color: {c.border_strong}; }}
QPushButton:focus {{ border: 2px solid {c.focus_ring}; padding: 7px 23px; }}
QPushButton:disabled {{ color: {c.text_muted}; background-color: {c.bg_subtle}; border-color: {c.border}; }}

QPushButton[variant="primary"] {{
    background-color: {c.accent};
    color: {c.text_on_accent};
    border: 1px solid {c.accent};
    border-radius: {rad.sm}px;
    padding: 8px 24px;
    font-weight: {t.weight_semibold};
}}
QPushButton[variant="primary"]:hover {{ background-color: {c.accent_hover}; border-color: {c.accent_hover}; }}
QPushButton[variant="primary"]:pressed {{ background-color: {c.accent_hover}; border-color: {c.accent_hover}; }}
QPushButton[variant="primary"]:focus {{ border: 2px solid {c.focus_ring}; padding: 7px 23px; }}
QPushButton[variant="primary"]:disabled {{ background-color: {c.bg_subtle}; color: {c.text_muted}; border-color: {c.bg_subtle}; }}

QPushButton[variant="ghost"] {{ background-color: transparent; border: 1px solid transparent; color: {c.text_secondary}; }}
QPushButton[variant="ghost"]:hover {{ background-color: {c.bg_hover}; color: {c.text_primary}; }}
QPushButton[variant="ghost"]:pressed {{ background-color: {c.bg_active}; }}
QPushButton[variant="ghost"]:focus {{ border: 2px solid {c.focus_ring}; padding: 7px 23px; }}

QPushButton[variant="danger"] {{
    background-color: transparent; color: {c.status_error};
    border: 1px solid {c.border};
}}
QPushButton[variant="danger"]:hover {{ background-color: {c.status_error_bg}; border-color: {c.status_error}; }}
QPushButton[variant="danger"]:pressed {{ background-color: {c.status_error_bg}; border-color: {c.status_error}; }}
QPushButton[variant="danger"]:focus {{ border: 2px solid {c.status_error}; padding: 7px 23px; }}

/* ============================ Toolbar ============================ */
QFrame[role="toolbar"] {{ background-color: {c.bg_surface}; border-bottom: 1px solid {c.border}; }}
QToolButton {{
    background-color: transparent;
    color: {c.text_secondary};
    border: 1px solid transparent;
    border-radius: {rad.sm}px;
    padding: 7px 12px;
    font-weight: {t.weight_medium};
}}
QToolButton:hover {{ background-color: {c.bg_hover}; color: {c.text_primary}; }}
QToolButton:pressed {{ background-color: {c.bg_active}; }}
QToolButton:disabled {{ color: {c.text_muted}; }}
QToolButton:focus {{ border-color: {c.focus_ring}; }}
QToolButton[accent="true"] {{
    background-color: {c.accent};
    color: {c.text_on_accent};
    border: none;
    font-weight: {t.weight_semibold};
    padding: 8px 14px;
}}
QToolButton[accent="true"]:hover {{ background-color: {c.accent_hover}; }}
QToolButton[accent="true"]:focus {{ border: 2px solid {c.focus_ring}; padding: 6px 12px; }}

/* ============================ Sidebar ============================ */
QFrame[role="sidebar"] {{ background-color: {c.bg_surface}; border-right: 1px solid {c.border}; }}
QLabel[role="brand"] {{ font-size: {t_heading_3}px; font-weight: {t.weight_bold}; color: {c.text_primary}; }}
QLabel[role="nav-section"] {{
    color: {c.text_muted}; font-size: {t_caption}px; font-weight: {t.weight_semibold};
    padding: {s_sm}px {s_md}px {s_xs}px {s_md}px;
    letter-spacing: 1px;
}}
QPushButton[role="nav"] {{
    background-color: transparent;
    color: {c.text_secondary};
    border: none;
    border-radius: {rad.sm}px;
    padding: 9px 12px;
    text-align: left;
    font-weight: {t.weight_medium};
}}
QPushButton[role="nav"]:hover {{ background-color: {c.bg_hover}; color: {c.text_primary}; }}
QPushButton[role="nav"][active="true"] {{
    background-color: {c.accent_subtle};
    color: {c.accent};
    font-weight: {t.weight_semibold};
}}
QPushButton[role="nav"]:focus {{ border: 2px solid {c.focus_ring}; padding: 7px 10px; }}

/* ============================ Inputs ============================ */
QLineEdit, QSpinBox, QComboBox {{
    background-color: {c.bg_subtle};
    color: {c.text_primary};
    border: 1px solid {c.border};
    border-radius: {rad.sm}px;
    padding: 9px 12px;
    selection-background-color: {c.accent};
    selection-color: {c.text_on_accent};
}}
QLineEdit:hover, QComboBox:hover {{ border-color: {c.border_strong}; }}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border: 2px solid {c.focus_ring}; padding: 8px 11px; background-color: {c.bg_surface}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{
    background-color: {c.bg_elevated};
    border: 1px solid {c.border};
    border-radius: {rad.sm}px;
    selection-background-color: {c.accent_subtle};
    selection-color: {c.accent};
    padding: {s_xs}px;
    outline: none;
}}

/* ============================ Checkboxes ============================ */
QCheckBox {{ spacing: {s_sm}px; color: {c.text_primary}; padding: 3px 0; }}
QCheckBox::indicator {{
    width: {sz.checkbox_size}px; height: {sz.checkbox_size}px;
    border: 1.5px solid {c.border_strong};
    border-radius: 5px;
    background-color: {c.bg_surface};
}}
QCheckBox::indicator:hover {{ border-color: {c.accent}; }}
QCheckBox::indicator:checked {{ background-color: {c.accent}; border-color: {c.accent}; }}
QCheckBox::indicator:disabled {{ border-color: {c.border}; background-color: {c.bg_subtle}; }}

/* ============================ Tables ============================ */
QTableView {{
    background-color: {c.bg_surface};
    alternate-background-color: {c.bg_subtle};
    color: {c.text_primary};
    border: none;
    gridline-color: transparent;
    selection-background-color: {c.accent_subtle};
    selection-color: {c.text_primary};
    outline: none;
}}
QTableView::item {{
    padding: {s.table_cell_v}px {s.table_cell_h}px;
    border: none;
    border-bottom: 1px solid {c.bg_subtle};
}}
QTableView::item:hover {{ background-color: {c.bg_hover}; }}
QTableView::item:selected {{ background-color: {c.accent_subtle}; color: {c.text_primary}; }}
QHeaderView {{ background-color: transparent; border: none; }}
QHeaderView::section {{
    background-color: {c.bg_surface};
    color: {c.text_muted};
    padding: {s.table_cell_v}px {s.table_cell_h}px;
    border: none;
    border-bottom: 1px solid {c.border_strong};
    border-right: 1px solid transparent;
    font-size: {t_caption}px;
    font-weight: {t.weight_semibold};
}}
QHeaderView::section:hover {{ color: {c.text_secondary}; background-color: {c.bg_hover}; }}
QTableCornerButton::section {{ background-color: {c.bg_surface}; border: none; }}

/* ============================ Progress ============================ */
QProgressBar {{
    background-color: {c.bg_subtle};
    border: none;
    border-radius: 5px;
    height: {sz.progress_height}px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{ background-color: {c.accent}; border-radius: 5px; }}
QProgressBar[variant="success"]::chunk {{ background-color: {c.status_success}; }}

/* ============================ Scrollbars ============================ */
QScrollBar:vertical {{ background: transparent; width: {sz.scrollbar_width}px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {c.border_strong}; border-radius: 3px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: {c.text_muted}; }}
QScrollBar::handle:vertical:pressed {{ background: {c.text_secondary}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: {sz.scrollbar_width}px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {c.border_strong}; border-radius: 3px; min-width: 28px; }}
QScrollBar::handle:horizontal:hover {{ background: {c.text_muted}; }}
QScrollBar::handle:horizontal:pressed {{ background: {c.text_secondary}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}

/* ============================ Menus ============================ */
QMenuBar {{ background-color: {c.bg_surface}; color: {c.text_secondary}; border-bottom: 1px solid {c.border}; padding: 2px 4px; }}
QMenuBar::item {{ background: transparent; padding: 6px 12px; border-radius: {rad.sm}px; }}
QMenuBar::item:selected {{ background-color: {c.bg_hover}; color: {c.text_primary}; }}
QMenu {{
    background-color: {c.bg_elevated};
    color: {c.text_primary};
    border: 1px solid {c.border};
    border-radius: {rad.md}px;
    padding: {s_xs}px;
}}
QMenu::item {{ padding: 8px 22px; border-radius: {rad.sm}px; }}
QMenu::item:selected {{ background-color: {c.accent_subtle}; color: {c.accent}; }}
QMenu::separator {{ height: 1px; background: {c.border}; margin: {s_xs}px {s_sm}px; }}

/* ============================ Status bar ============================ */
QFrame[role="statusbar"] {{ background-color: {c.bg_surface}; border-top: 1px solid {c.border}; }}

/* ============================ Status text/badges ============================ */
QLabel[status="success"] {{ color: {c.status_success}; font-weight: {t.weight_semibold}; }}
QLabel[status="warning"] {{ color: {c.status_warning}; font-weight: {t.weight_semibold}; }}
QLabel[status="error"]   {{ color: {c.status_error};   font-weight: {t.weight_semibold}; }}
QLabel[status="info"]    {{ color: {c.status_info};    font-weight: {t.weight_semibold}; }}
QLabel[status="neutral"] {{ color: {c.status_neutral}; font-weight: {t.weight_semibold}; }}

/* Status dot indicator (small colored pill). */
QLabel[dot="ready"]    {{ color: {c.status_success}; font-size: {t_title}px; }}
QLabel[dot="busy"]     {{ color: {c.accent};         font-size: {t_title}px; }}
QLabel[dot="error"]    {{ color: {c.status_error};   font-size: {t_title}px; }}
QLabel[dot="idle"]     {{ color: {c.text_muted};     font-size: {t_title}px; }}

/* Chip (algorithm family header / soft badge). */
QLabel[role="chip"] {{
    color: {c.accent};
    background-color: {c.accent_subtle};
    border-radius: {rad.sm}px;
    padding: 3px 10px;
    font-size: {t_caption}px;
    font-weight: {t.weight_semibold};
}}

/* ============================ Toasts ============================ */
QFrame[role="toast"] {{
    background-color: {c.bg_elevated};
    border: 1px solid {c.border_strong};
    border-radius: 10px;
}}
"""
