"""Reusable placeholder view for not-yet-implemented features.

Future-phase views (Verify, Report, Export, Duplicates) render this so the
application already looks complete and navigable while only Folder Hash Scan is
functional (per the project brief: "It should already look like a professional
application even though only one feature is functional"). No fake data is shown
-- just a clear, professional "coming in a future version" message.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from app.ui.icons import make_icon


class PlaceholderView(QWidget):
    """A centered, icon-led placeholder for a future feature."""

    def __init__(self, title: str, description: str, icon_name: str, parent=None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 72, 48, 48)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Icon circle background.
        icon_frame = QFrame()
        icon_frame.setFixedSize(80, 80)
        icon_frame.setStyleSheet(
            "border-radius: 40px; background-color: palette(midlight);"
        )
        icon_inner = QVBoxLayout(icon_frame)
        icon_inner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label = QLabel()
        icon_label.setPixmap(make_icon(icon_name, tone="muted", size=36).pixmap(36, 36))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_inner.addWidget(icon_label)

        # Center the icon frame.
        icon_container = QWidget()
        icon_container_layout = QVBoxLayout(icon_container)
        icon_container_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_container_layout.addWidget(icon_frame)
        layout.addWidget(icon_container)

        layout.addSpacing(20)

        heading = QLabel(title)
        heading.setProperty("role", "h2")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        layout.addSpacing(8)

        body = QLabel(description)
        body.setProperty("role", "secondary")
        body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.setWordWrap(True)
        body.setMaximumWidth(420)
        layout.addWidget(body, 0, Qt.AlignmentFlag.AlignCenter)

        layout.addSpacing(16)

        badge = QLabel("Coming in a future version")
        badge.setProperty("role", "chip")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignCenter)
