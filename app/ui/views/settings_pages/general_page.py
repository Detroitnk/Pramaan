"""General & Appearance settings page."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QCheckBox,
)

from app.config import DesktopConfig, VALID_THEMES
from app.ui.views.settings_view import BaseSettingsPage


class GeneralPage(BaseSettingsPage):
    """Settings page for Appearance, Startup, Behavior, and History."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._history_service = None
        self._build_ui()
        
        # Internal flag to prevent signal loops during load
        self._loading = False
        
    def set_history_service(self, history_service) -> None:
        self._history_service = history_service

    def _build_ui(self) -> None:
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setProperty("role", "transparent")

        container = QWidget()
        container.setProperty("role", "transparent")
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(0, 0, 16, 0)
        main_layout.setSpacing(t.spacing.section_spacing)

        # Appearance Group
        appearance_group = QGroupBox("Appearance")
        appearance_group.setProperty("role", "card")
        app_layout = QFormLayout(appearance_group)

        self._theme_combo = QComboBox()
        self._theme_combo.addItems([t.title() for t in VALID_THEMES])
        self._theme_combo.currentIndexChanged.connect(self._on_changed)
        app_layout.addRow("Theme:", self._theme_combo)

        self._density_combo = QComboBox()
        self._density_combo.addItems(["Comfortable", "Compact"])
        self._density_combo.currentIndexChanged.connect(self._on_changed)
        app_layout.addRow("UI Density:", self._density_combo)

        self._font_spin = QSpinBox()
        self._font_spin.setRange(9, 24)
        self._font_spin.setSuffix(" pt")
        self._font_spin.valueChanged.connect(self._on_changed)
        app_layout.addRow("Font Size:", self._font_spin)

        self._lang_combo = QComboBox()
        self._lang_combo.addItems(["English", "French (Placeholder)", "Spanish (Placeholder)"])
        self._lang_combo.currentIndexChanged.connect(self._on_changed)
        # SET-001: localization is not yet implemented, so this control does not
        # affect runtime behavior. Disable it until translations ship.
        self._lang_combo.setEnabled(False)
        self._lang_combo.setToolTip("Additional languages are coming in a future release.")
        app_layout.addRow("Language:", self._lang_combo)

        main_layout.addWidget(appearance_group)

        # Startup & Behavior Group
        behavior_group = QGroupBox("Startup & Behavior")
        behavior_group.setProperty("role", "card")
        beh_layout = QVBoxLayout(behavior_group)

        self._chk_min_tray = QCheckBox("Minimize to system tray")
        self._chk_min_tray.stateChanged.connect(self._on_changed)
        beh_layout.addWidget(self._chk_min_tray)

        self._chk_start_min = QCheckBox("Start minimized")
        self._chk_start_min.stateChanged.connect(self._on_changed)
        beh_layout.addWidget(self._chk_start_min)

        self._chk_updates = QCheckBox("Check for updates on startup")
        self._chk_updates.stateChanged.connect(self._on_changed)
        beh_layout.addWidget(self._chk_updates)

        self._chk_confirm_exit = QCheckBox("Confirm before exiting")
        self._chk_confirm_exit.stateChanged.connect(self._on_changed)
        beh_layout.addWidget(self._chk_confirm_exit)

        main_layout.addWidget(behavior_group)

        # History Group
        history_group = QGroupBox("History Limits")
        history_group.setProperty("role", "card")
        hist_layout = QFormLayout(history_group)

        self._scan_hist_spin = QSpinBox()
        self._scan_hist_spin.setRange(1, 500)
        self._scan_hist_spin.valueChanged.connect(self._on_changed)
        hist_layout.addRow("Recent Scans to keep:", self._scan_hist_spin)

        # SET-001: "Recent Locations to keep" removed — the limit was never
        # enforced anywhere in the app, so exposing it was misleading.

        from PySide6.QtWidgets import QPushButton
        self._btn_clear_history = QPushButton("Clear History")
        self._btn_clear_history.clicked.connect(self._on_clear_history)
        hist_layout.addRow("", self._btn_clear_history)

        main_layout.addWidget(history_group)

        main_layout.addStretch()
        
        scroll.setWidget(container)
        
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)

    def _on_changed(self) -> None:
        if not self._loading:
            self.changed.emit()

    def _on_clear_history(self) -> None:
        if not self._history_service:
            return
        from app.ui.dialogs.confirm_dialog import ConfirmDialog
        if ConfirmDialog.ask(
            self,
            "Clear History",
            "Are you sure you want to clear all recent scan history? Pinned folders will not be affected.",
            confirm_text="Clear",
            cancel_text="Cancel",
        ):
            self._history_service.clear_recent()

    def load_config(self, config: DesktopConfig) -> None:
        self._loading = True
        try:
            # Appearance
            theme_idx = self._theme_combo.findText(config.theme.title())
            if theme_idx >= 0:
                self._theme_combo.setCurrentIndex(theme_idx)
            
            density_idx = self._density_combo.findText(config.ui_density.title())
            if density_idx >= 0:
                self._density_combo.setCurrentIndex(density_idx)
                
            lang_idx = 0
            if config.language == "fr": lang_idx = 1
            elif config.language == "es": lang_idx = 2
            self._lang_combo.setCurrentIndex(lang_idx)
                
            self._font_spin.setValue(config.font_size)

            # Behavior
            self._chk_min_tray.setChecked(config.minimize_to_tray)
            self._chk_start_min.setChecked(config.start_minimized)
            self._chk_updates.setChecked(config.check_updates)
            self._chk_confirm_exit.setChecked(config.confirm_on_exit)

            # History
            self._scan_hist_spin.setValue(config.max_recent_scans)
        finally:
            self._loading = False

    def save_config(self, config: DesktopConfig) -> None:
        # Appearance
        config.theme = self._theme_combo.currentText().lower()
        config.ui_density = self._density_combo.currentText().lower()
        
        if self._lang_combo.currentIndex() == 1:
            config.language = "fr"
        elif self._lang_combo.currentIndex() == 2:
            config.language = "es"
        else:
            config.language = "en"
            
        config.font_size = self._font_spin.value()

        # Behavior
        config.minimize_to_tray = self._chk_min_tray.isChecked()
        config.start_minimized = self._chk_start_min.isChecked()
        config.check_updates = self._chk_updates.isChecked()
        config.confirm_on_exit = self._chk_confirm_exit.isChecked()

        # History
        config.max_recent_scans = self._scan_hist_spin.value()
