"""Navigation sidebar.

A premium left navigation panel inspired by GitHub Desktop, Cursor, and Raycast:
a small product brand at the top, primary nav items with pill highlights,
collapsible Pinned Folders and Recent Scans sections populated from
:class:`~app.services.history_service.HistoryService`, and utility nav at the
bottom. Emits :attr:`navigate` with a view id for the main window.

v1.1.0: Live Pinned Folders and Recent Scans sections with context menus.
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.constants import (
    DESKTOP_VERSION,
    NAV_ITEMS,
    VIEW_DASHBOARD,
    VIEW_DUPLICATES,
    VIEW_EXPORT,
    VIEW_SCAN,
    VIEW_SETTINGS,
    VIEW_VERIFY,
)
from app.models.history import PinnedFolder, ScanHistoryEntry
from app.ui.icons import make_icon, make_pixmap
from app.utils.formatters import format_duration
from app.ui.themes.theme_manager import current_theme

#: Icon per navigation view.
_NAV_ICONS: dict[str, str] = {
    VIEW_DASHBOARD: "home",
    VIEW_SCAN: "folder-scan",
    VIEW_VERIFY: "shield-check",
    VIEW_EXPORT: "download",
    VIEW_DUPLICATES: "copy",
    VIEW_SETTINGS: "settings",
}

#: Primary nav items (top group) vs secondary (bottom group).
_PRIMARY_VIEWS = {VIEW_DASHBOARD, VIEW_SCAN}
_SECONDARY_VIEWS = {VIEW_VERIFY, VIEW_EXPORT, VIEW_DUPLICATES}
_UTILITY_VIEWS = {VIEW_SETTINGS}

#: Max recent items shown in sidebar (full list in history).
_MAX_SIDEBAR_RECENT = 8


class Sidebar(QFrame):
    """Vertical navigation with brand header, pinned folders, and recent scans."""

    navigate = Signal(str)
    #: Request to scan a specific folder (emitted from pinned/recent context).
    scan_folder_requested = Signal(str)
    #: Request to pin a folder.
    pin_requested = Signal(str)
    #: Request to unpin a folder.
    unpin_requested = Signal(str)
    #: Request to rename a pinned folder (path, new_name).
    rename_pinned_requested = Signal(str, str)
    #: Request to remove a recent scan entry (folder path).
    remove_recent_requested = Signal(str)
    #: Request a toast message.
    toast_requested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("role", "sidebar")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Scrollable content.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_content = QWidget()
        scroll.setWidget(scroll_content)
        root.addWidget(scroll)

        layout = QVBoxLayout(scroll_content)
        t = current_theme()
        layout.setContentsMargins(t.spacing.lg, t.spacing.xl, t.spacing.lg, t.spacing.lg)
        layout.setSpacing(t.spacing.xs)

        layout.addWidget(self._brand())
        layout.addSpacing(t.spacing.section_spacing)

        self._buttons: dict[str, QPushButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        # -- Primary navigation (Dashboard, Scan) --
        for view_id, label in NAV_ITEMS:
            if view_id not in _PRIMARY_VIEWS:
                continue
            btn = self._nav_button(view_id, label)
            self._group.addButton(btn)
            self._buttons[view_id] = btn
            layout.addWidget(btn)

        layout.addSpacing(t.spacing.sm)
        layout.addWidget(self._thin_separator())
        layout.addSpacing(t.spacing.xs)

        # -- Section: Tools --
        layout.addWidget(self._section("Tools"))
        for view_id, label in NAV_ITEMS:
            if view_id not in _SECONDARY_VIEWS:
                continue
            btn = self._nav_button(view_id, label)
            self._group.addButton(btn)
            self._buttons[view_id] = btn
            layout.addWidget(btn)

        layout.addSpacing(t.spacing.sm)
        layout.addWidget(self._thin_separator())
        layout.addSpacing(t.spacing.xs)

        # -- Section: Pinned Folders --
        layout.addWidget(self._section("Pinned Folders"))
        self._pinned_container = QVBoxLayout()
        self._pinned_container.setContentsMargins(0, 0, 0, 0)
        self._pinned_container.setSpacing(t.spacing.xs)
        layout.addLayout(self._pinned_container)
        self._pinned_placeholder = self._placeholder("No pinned folders")
        self._pinned_container.addWidget(self._pinned_placeholder)

        layout.addSpacing(t.spacing.sm)
        layout.addWidget(self._thin_separator())
        layout.addSpacing(t.spacing.xs)

        # -- Section: Recent Scans --
        layout.addWidget(self._section("Recent Scans"))
        self._recent_container = QVBoxLayout()
        self._recent_container.setContentsMargins(0, 0, 0, 0)
        self._recent_container.setSpacing(t.spacing.xs)
        layout.addLayout(self._recent_container)
        self._recent_placeholder = self._placeholder("No recent scans")
        self._recent_container.addWidget(self._recent_placeholder)

        layout.addStretch(1)

        # -- Bottom: Settings + version --
        layout.addWidget(self._thin_separator())
        layout.addSpacing(t.spacing.xs)
        for view_id, label in NAV_ITEMS:
            if view_id not in _UTILITY_VIEWS:
                continue
            btn = self._nav_button(view_id, label)
            self._group.addButton(btn)
            self._buttons[view_id] = btn
            layout.addWidget(btn)

        layout.addSpacing(t.spacing.xs)
        version = QLabel(f"v{DESKTOP_VERSION}")
        version.setProperty("role", "muted")
        version.setContentsMargins(t.spacing.md, 0, 0, t.spacing.xs)
        layout.addWidget(version)

    # -- Public API -----------------------------------------------------------
    def set_pinned_folders(self, folders: list[PinnedFolder]) -> None:
        """Populate the Pinned Folders section."""
        self._clear_layout(self._pinned_container)
        if not folders:
            self._pinned_placeholder = self._placeholder("No pinned folders")
            self._pinned_container.addWidget(self._pinned_placeholder)
            return
        for pf in folders:
            btn = self._folder_button(pf.display_name, pf.path, "pin")
            btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            btn.customContextMenuRequested.connect(
                lambda pos, p=pf, b=btn: self._pinned_context_menu(pos, p, b)
            )
            btn.clicked.connect(
                lambda _=False, path=pf.path: self.scan_folder_requested.emit(path)
            )
            self._pinned_container.addWidget(btn)

    def set_recent_scans(self, scans: list[ScanHistoryEntry]) -> None:
        """Populate the Recent Scans section."""
        self._clear_layout(self._recent_container)
        shown = scans[:_MAX_SIDEBAR_RECENT]
        if not shown:
            self._recent_placeholder = self._placeholder("No recent scans")
            self._recent_container.addWidget(self._recent_placeholder)
            return
        for entry in shown:
            label = entry.folder_name or Path(entry.folder).name
            btn = self._folder_button(label, entry.folder, "clock")
            btn.setToolTip(
                f"{entry.folder}\n"
                f"{entry.files_hashed:,} files · {format_duration(entry.elapsed_seconds)}\n"
                f"{', '.join(entry.algorithms)}"
            )
            btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            btn.customContextMenuRequested.connect(
                lambda pos, e=entry, b=btn: self._recent_context_menu(pos, e, b)
            )
            btn.clicked.connect(
                lambda _=False, path=entry.folder: self.scan_folder_requested.emit(path)
            )
            self._recent_container.addWidget(btn)

    # -- Builders -------------------------------------------------------------
    def _brand(self) -> QWidget:
        t = current_theme()
        row = QWidget(self)
        box = QHBoxLayout(row)
        box.setContentsMargins(t.spacing.xs, t.spacing.xs, t.spacing.xs, t.spacing.xs)
        box.setSpacing(t.spacing.md)
        mark = QLabel()
        from app.platform.resources import asset_path
        from PySide6.QtGui import QPixmap
        pix = QPixmap(str(asset_path("branding", "sidebar_logo.png")))
        mark.setPixmap(pix.scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        name = QLabel("Pramaan")
        name.setProperty("role", "brand")
        box.addWidget(mark)
        box.addWidget(name)
        box.addStretch(1)
        return row

    def _nav_button(self, view_id: str, label: str) -> QPushButton:
        t = current_theme()
        btn = QPushButton(f"  {label}")
        btn.setProperty("role", "nav")
        btn.setCheckable(True)
        btn.setIcon(make_icon(_NAV_ICONS.get(view_id, "home"), tone="muted", size=t.sizing.icon_ml))
        btn.setIconSize(QSize(t.sizing.icon_ml, t.sizing.icon_ml))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        btn.setAccessibleName(label)
        btn.setAccessibleDescription(f"Navigate to {label}")
        btn.clicked.connect(lambda _=False, v=view_id: self.navigate.emit(v))
        return btn

    def _folder_button(self, label: str, path: str, icon_name: str) -> QPushButton:
        """A compact sidebar button for a folder entry."""
        t = current_theme()
        btn = QPushButton(f"  {label}")
        btn.setProperty("role", "nav")
        btn.setIcon(make_icon(icon_name, tone="muted", size=t.sizing.icon_md))
        btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip(path)
        return btn

    def _section(self, text: str) -> QLabel:
        label = QLabel(text.upper())
        label.setProperty("role", "nav-section")
        return label

    def _placeholder(self, text: str) -> QLabel:
        t = current_theme()
        label = QLabel(text)
        label.setProperty("role", "muted")
        label.setContentsMargins(t.spacing.md, 2, 0, 2)
        return label

    def _thin_separator(self) -> QFrame:
        line = QFrame(self)
        line.setProperty("role", "separator")
        line.setFixedHeight(1)
        return line

    # -- Context menus --------------------------------------------------------
    def _pinned_context_menu(self, pos, pinned: PinnedFolder, button: QPushButton) -> None:
        t = current_theme()
        menu = QMenu(button)

        scan = QAction("Scan Now", menu)
        scan.setIcon(make_icon("folder-scan", size=t.sizing.icon_md))
        scan.triggered.connect(lambda: self.scan_folder_requested.emit(pinned.path))
        menu.addAction(scan)

        open_f = QAction("Open Folder", menu)
        open_f.setIcon(make_icon("folder-open", size=t.sizing.icon_md))
        open_f.triggered.connect(lambda: self._open_folder(pinned.path))
        menu.addAction(open_f)

        menu.addSeparator()

        rename = QAction("Rename", menu)
        rename.triggered.connect(lambda: self._rename_pinned(pinned))
        menu.addAction(rename)

        unpin = QAction("Unpin", menu)
        unpin.triggered.connect(lambda: self.unpin_requested.emit(pinned.path))
        menu.addAction(unpin)

        menu.exec(button.mapToGlobal(pos))

    def _recent_context_menu(self, pos, entry: ScanHistoryEntry, button: QPushButton) -> None:
        t = current_theme()
        menu = QMenu(button)

        scan = QAction("Scan Again", menu)
        scan.setIcon(make_icon("folder-scan", size=t.sizing.icon_md))
        scan.triggered.connect(lambda: self.scan_folder_requested.emit(entry.folder))
        menu.addAction(scan)

        pin = QAction("Pin", menu)
        pin.setIcon(make_icon("pin", size=t.sizing.icon_md))
        pin.triggered.connect(lambda: self.pin_requested.emit(entry.folder))
        menu.addAction(pin)

        open_f = QAction("Open Folder", menu)
        open_f.setIcon(make_icon("folder-open", size=t.sizing.icon_md))
        open_f.triggered.connect(lambda: self._open_folder(entry.folder))
        menu.addAction(open_f)

        menu.addSeparator()

        remove = QAction("Remove from History", menu)
        remove.triggered.connect(lambda: self.remove_recent_requested.emit(entry.folder))
        menu.addAction(remove)

        menu.exec(button.mapToGlobal(pos))

    def _rename_pinned(self, pinned: PinnedFolder) -> None:
        new_name, ok = QInputDialog.getText(
            self.window(), "Rename Pinned Folder", "Display name:", text=pinned.display_name,
        )
        if ok and new_name.strip():
            self.rename_pinned_requested.emit(pinned.path, new_name.strip())

    @staticmethod
    def _open_folder(folder_path: str) -> None:
        p = Path(folder_path)
        if p.exists():
            os.startfile(str(p))  # noqa: S606

    # -- State ----------------------------------------------------------------
    def set_active(self, view_id: str) -> None:
        """Mark ``view_id`` active: apply the pill highlight + accent icon."""
        t = current_theme()
        for vid, btn in self._buttons.items():
            active = vid == view_id
            btn.setChecked(active)
            btn.setProperty("active", "true" if active else "false")
            btn.setIcon(
                make_icon(
                    _NAV_ICONS.get(vid, "home"),
                    tone="accent" if active else "muted",
                    size=t.sizing.icon_ml,
                )
            )
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    # -- Helpers --------------------------------------------------------------
    @staticmethod
    def _clear_layout(layout: QVBoxLayout) -> None:
        """Remove all widgets from a layout."""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
