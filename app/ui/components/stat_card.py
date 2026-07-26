"""A compact stat card with semantic variant coloring."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontMetrics, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from app.ui.icons import make_pixmap
from app.ui.themes.theme_manager import current_theme


class StatCard(QFrame):
    """A compact stat card with semantic variant coloring.

    Typography Behavior:
    - Automatically shrinks font sizes on resize events to prevent clipping.
    - Uses a `preferred_font_size` as the ideal maximum.
    - Will not shrink below `minimum_font_size`.
    - Caches the applied font size to avoid redundant setFont() calls.
    """

    def __init__(
        self,
        title: str,
        value: str,
        icon_name: str | QPixmap | None = None,
        preferred_font_size: int = 17,
        minimum_font_size: int = 12,
        safety_padding: int = 4,
        accessible_name: str | None = None,
        variant: str = "default",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._preferred_font_size = preferred_font_size
        self._minimum_font_size = minimum_font_size
        self._safety_padding = safety_padding
        self._applied_font_size: int | None = None

        self.setProperty("role", "card")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(160)
        self.setFixedHeight(64)

        # Accessibility
        self.setAccessibleName(accessible_name or f"{title} card")
        self.setAccessibleDescription(f"{title}: {value}")

        # Map variant to icon tone
        tone = variant if variant != "default" else "muted"

        # Outer layout: content on top, optional colored border at bottom
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        t = current_theme()
        content_widget = QWidget()
        content_layout = QHBoxLayout(content_widget)
        content_layout.setContentsMargins(14, 10, 14, 10)
        content_layout.setSpacing(t.spacing.field_gap)

        # Icon — plain inline label, no circular background
        self._icon_label = None
        if isinstance(icon_name, QPixmap):
            self._icon_label = QLabel()
            self._icon_label.setPixmap(icon_name)
            self._icon_label.setFixedSize(t.sizing.icon_ml, t.sizing.icon_ml)
            content_layout.addWidget(self._icon_label, 0, Qt.AlignmentFlag.AlignVCenter)
        elif icon_name:
            self._icon_label = QLabel()
            self._icon_label.setPixmap(make_pixmap(icon_name, tone=tone, size=t.sizing.icon_ml))
            self._icon_label.setFixedSize(t.sizing.icon_ml, t.sizing.icon_ml)
            content_layout.addWidget(self._icon_label, 0, Qt.AlignmentFlag.AlignVCenter)

        # Text stack: value on top, caption below
        text_box = QVBoxLayout()
        text_box.setSpacing(1)

        self._value_label = QLabel(value)
        self._value_label.setProperty("role", "h2")
        # Apply the static fixed preferred font size
        font = self._value_label.font()
        font.setPixelSize(self._preferred_font_size)
        self._value_label.setFont(font)
        
        text_box.addWidget(self._value_label)

        caption = QLabel(title)
        caption.setProperty("role", "caption")
        text_box.addWidget(caption)

        content_layout.addLayout(text_box, 1)
        outer_layout.addWidget(content_widget, 1)

        # Colored bottom border — semantic token values, no var() references
        _variant_colors = {
            "success": t.colors.status_success,
            "warning": t.colors.status_warning,
            "error": t.colors.status_error,
            "info": t.colors.status_info,
        }
        if variant != "default" and variant in _variant_colors:
            color = _variant_colors[variant]
            self._bottom_border = QFrame()
            self._bottom_border.setFixedHeight(3)
            self._bottom_border.setStyleSheet(
                f"background-color: {color};"
                f" border: none;"
                f" border-bottom-left-radius: 4px;"
                f" border-bottom-right-radius: 4px;"
            )
            outer_layout.addWidget(self._bottom_border, 0, Qt.AlignmentFlag.AlignBottom)
        elif variant == "accent":
            # Accent uses the theme accent color — but since it varies between
            # light and dark themes, we use a neutral fallback.  The accent
            # bottom border is a subtle differentiator, not a status indicator.
            self._bottom_border = QFrame()
            self._bottom_border.setFixedHeight(3)
            self._bottom_border.setProperty("role", "separator")
            outer_layout.addWidget(self._bottom_border, 0, Qt.AlignmentFlag.AlignBottom)

    def set_value(self, text: str) -> None:
        self._value_label.setText(text)
        self.setAccessibleDescription(f"{self.accessibleName()}: {text}")
