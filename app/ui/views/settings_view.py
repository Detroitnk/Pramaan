"""Settings view and configuration framework."""

from __future__ import annotations

import logging
from typing import Callable, Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpacerItem,
    QSizePolicy,
)

from app.config import DesktopConfig
from app.services.config_service import ConfigService

logger = logging.getLogger(__name__)


class BaseSettingsPage(QWidget):
    """Base class for all settings category pages."""

    # Emitted when any setting on this page is changed by the user.
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

    def load_config(self, config: DesktopConfig) -> None:
        """Load values from the provided DesktopConfig into the UI."""
        pass

    def save_config(self, config: DesktopConfig) -> None:
        """Save values from the UI back into the provided DesktopConfig."""
        pass


class SettingsView(QWidget):
    """The main settings framework view with categories and action bar."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._dirty = False
        self._config_service: ConfigService | None = None
        self._working_config = DesktopConfig()

        self._build_ui()
        self._wire_signals()
        
        from app.ui.views.settings_pages.general_page import GeneralPage
        from app.ui.views.settings_pages.scan_page import ScanPage
        from app.ui.views.settings_pages.export_verify_page import ExportVerifyPage
        from app.ui.views.settings_pages.performance_page import PerformancePage
        from app.ui.views.settings_pages.support_page import SupportPage
        
        self.add_page("General & Appearance", GeneralPage())
        self.add_page("Scan Configuration", ScanPage())
        self.add_page("Export & Verify", ExportVerifyPage())
        self.add_page("Performance & Advanced", PerformancePage())
        self.add_page("Support & Diagnostics", SupportPage())
        
    def set_config_service(self, config_service: ConfigService) -> None:
        """Inject the config service and perform initial load."""
        self._config_service = config_service
        self._load_from_service()
        
    def set_history_service(self, history_service) -> None:
        """Inject the history service and pass it to pages."""
        for i in range(self._stack.count()):
            page = self._stack.widget(i)
            if hasattr(page, 'set_history_service'):
                page.set_history_service(history_service)

    def _load_from_service(self) -> None:
        if self._config_service:
            import copy
            self._working_config = copy.deepcopy(self._config_service.config)
            
            # Broadcast load to all pages
            for i in range(self._stack.count()):
                page = self._stack.widget(i)
                if isinstance(page, BaseSettingsPage):
                    page.load_config(self._working_config)
                    
            self._dirty = False
            self._update_actions()

    def _build_ui(self) -> None:
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(t.spacing.content_margin, t.spacing.content_margin, t.spacing.content_margin, t.spacing.content_margin)
        layout.setSpacing(t.spacing.section_gap)

        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Settings")
        title.setProperty("role", "h1")
        header_layout.addWidget(title)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        # Body: sidebar + content
        body_layout = QHBoxLayout()
        body_layout.setSpacing(t.spacing.section_gap)

        self._sidebar = QListWidget()
        self._sidebar.setProperty("role", "sidebar")
        self._sidebar.setFixedWidth(200)
        body_layout.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        self._stack.setProperty("role", "card")
        body_layout.addWidget(self._stack, 1)

        layout.addLayout(body_layout, 1)

        # Footer Actions
        footer_layout = QHBoxLayout()
        self._btn_restore = QPushButton("Restore Defaults")
        self._btn_restore.setToolTip("Reset all settings to their default values.")
        
        self._btn_cancel = QPushButton("Cancel")
        self._btn_apply = QPushButton("Apply")
        self._btn_apply.setProperty("variant", "primary")
        
        # DPI and font-aware minimum sizing for form action buttons
        fm = self.fontMetrics()
        std_width = fm.horizontalAdvance("X") * 12
        self._btn_restore.setMinimumWidth(std_width)
        self._btn_cancel.setMinimumWidth(std_width)
        self._btn_apply.setMinimumWidth(std_width)
        
        footer_layout.addWidget(self._btn_restore)
        footer_layout.addStretch()
        footer_layout.addWidget(self._btn_cancel)
        footer_layout.addWidget(self._btn_apply)
        layout.addLayout(footer_layout)
        
        self._update_actions()

        # Explicit accessibility tab order
        QWidget.setTabOrder(self._sidebar, self._stack)
        QWidget.setTabOrder(self._stack, self._btn_restore)
        QWidget.setTabOrder(self._btn_restore, self._btn_cancel)
        QWidget.setTabOrder(self._btn_cancel, self._btn_apply)

    def _wire_signals(self) -> None:
        self._sidebar.currentRowChanged.connect(self._stack.setCurrentIndex)
        self._btn_restore.clicked.connect(self._on_restore_defaults)
        self._btn_cancel.clicked.connect(self._on_cancel)
        self._btn_apply.clicked.connect(self._on_apply)

    def add_page(self, title: str, page: BaseSettingsPage) -> None:
        """Register a new settings page."""
        self._stack.addWidget(page)
        item = QListWidgetItem(title)
        self._sidebar.addItem(item)
        page.changed.connect(self._mark_dirty)
        if self._sidebar.count() == 1:
            self._sidebar.setCurrentRow(0)
            
        # If we already have a loaded config, push it to the newly added page
        if self._config_service:
            page.load_config(self._working_config)

    def has_unsaved_changes(self) -> bool:
        """Called by MainWindow to intercept navigation if dirty."""
        return self._dirty

    def _mark_dirty(self) -> None:
        if not self._dirty:
            self._dirty = True
            self._update_actions()

    def _update_actions(self) -> None:
        self._btn_apply.setEnabled(self._dirty)
        self._btn_cancel.setEnabled(self._dirty)

    def _on_restore_defaults(self) -> None:
        from app.ui.dialogs.confirm_dialog import ConfirmDialog
        if ConfirmDialog.ask(
            self,
            "Restore Defaults",
            "Are you sure you want to restore all settings to their factory defaults? This cannot be undone.",
            confirm_text="Restore",
            cancel_text="Cancel",
        ):
            if self._config_service:
                self._config_service.reset()
                self._load_from_service()
                logger.info("Settings restored to defaults via UI.")

    def _on_cancel(self) -> None:
        self._load_from_service()

    def _on_apply(self) -> None:
        if not self._config_service:
            return
            
        # Collect values from all pages
        for i in range(self._stack.count()):
            page = self._stack.widget(i)
            if isinstance(page, BaseSettingsPage):
                page.save_config(self._working_config)
                
        # Persist through service
        self._config_service.save(self._working_config)
        self._dirty = False
        self._update_actions()
        
        logger.info("Settings saved successfully.")
