"""Pagination UI component and state.

Provides `PaginationState` for tracking pages and `PaginationPanel` for the UI
controls (Previous, Next, and Page X of Y).
"""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from app.ui.icons import make_icon
from app.ui.themes.theme_manager import current_theme


@dataclass
class PaginationState:
    """In-memory state for UI pagination."""

    current_page: int = 1
    items_per_page: int = 10
    total_items: int = 0

    @property
    def total_pages(self) -> int:
        if self.total_items == 0:
            return 1
        return ceil(self.total_items / self.items_per_page)

    @property
    def is_first_page(self) -> bool:
        return self.current_page <= 1

    @property
    def is_last_page(self) -> bool:
        return self.current_page >= self.total_pages

    @property
    def offset(self) -> int:
        return (self.current_page - 1) * self.items_per_page


class PaginationPanel(QWidget):
    """Reusable pagination controls.
    
    Emits `page_changed(int)` when the user navigates.
    """

    page_changed = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        t = current_theme()
        self.state = PaginationState()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(t.spacing.sm)

        # Previous button
        self.prev_btn = QPushButton("Previous")
        self.prev_btn.setProperty("variant", "ghost")
        self.prev_btn.setIcon(make_icon("chevron-left", tone="muted", size=t.sizing.icon_sm))
        self.prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prev_btn.clicked.connect(self._on_prev)
        layout.addWidget(self.prev_btn)

        layout.addStretch()

        # Label: Page X of Y
        self.page_label = QLabel("Page 1 of 1")
        self.page_label.setProperty("role", "muted")
        layout.addWidget(self.page_label)

        layout.addStretch()

        # Next button
        self.next_btn = QPushButton("Next")
        self.next_btn.setProperty("variant", "ghost")
        self.next_btn.setIcon(make_icon("chevron-right", tone="muted", size=t.sizing.icon_sm))
        self.next_btn.setLayoutDirection(Qt.LayoutDirection.RightToLeft) # icon on right
        self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_btn.clicked.connect(self._on_next)
        layout.addWidget(self.next_btn)

        self._update_ui()

    def update_state(self, total_items: int, items_per_page: int = 10) -> None:
        """Update total items and refresh UI."""
        self.state.total_items = total_items
        self.state.items_per_page = items_per_page
        
        # Enforce bounds
        if self.state.current_page > self.state.total_pages:
            self.state.current_page = max(1, self.state.total_pages)
            
        self._update_ui()

    def set_page(self, page: int) -> None:
        """Jump to a specific page."""
        target = max(1, min(page, self.state.total_pages))
        if self.state.current_page != target:
            self.state.current_page = target
            self._update_ui()
            self.page_changed.emit(self.state.current_page)

    def _on_prev(self) -> None:
        if not self.state.is_first_page:
            self.set_page(self.state.current_page - 1)

    def _on_next(self) -> None:
        if not self.state.is_last_page:
            self.set_page(self.state.current_page + 1)

    def _update_ui(self) -> None:
        self.page_label.setText(f"Page {self.state.current_page} of {self.state.total_pages}")
        
        # Handle empty/single page gracefully
        if self.state.total_items == 0 or self.state.total_pages == 1:
            self.prev_btn.setEnabled(False)
            self.next_btn.setEnabled(False)
        else:
            self.prev_btn.setEnabled(not self.state.is_first_page)
            self.next_btn.setEnabled(not self.state.is_last_page)
