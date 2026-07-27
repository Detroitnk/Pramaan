"""Export & Verify settings page."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.config import DesktopConfig
from app.ui.views.settings_view import BaseSettingsPage
from app.ui.themes.theme_manager import current_theme


class ExportVerifyPage(BaseSettingsPage):
    """Settings page for Export Center and Verify Center behavior."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._loading = False

    def _build_ui(self) -> None:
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

        # Export Settings Group
        export_group = QGroupBox("Export Settings")
        export_group.setProperty("role", "card")
        export_layout = QFormLayout(export_group)
        
        # Default Export Folder
        folder_layout = QHBoxLayout()
        self._folder_edit = QLineEdit()
        self._folder_edit.setPlaceholderText("Default export folder path")
        self._folder_edit.textChanged.connect(self._on_changed)
        
        self._btn_browse = QPushButton("Browse...")
        self._btn_browse.clicked.connect(self._on_browse_clicked)
        
        folder_layout.addWidget(self._folder_edit)
        folder_layout.addWidget(self._btn_browse)
        export_layout.addRow("Default Folder:", folder_layout)

        # Export Naming Pattern
        self._pattern_edit = QLineEdit()
        self._pattern_edit.setPlaceholderText("e.g. pramaan_export_{date}_{time}")
        self._pattern_edit.textChanged.connect(self._on_changed)
        export_layout.addRow("Naming Pattern:", self._pattern_edit)
        
        # Preferred Formats
        formats_layout = QVBoxLayout()
        self._chk_csv = QCheckBox("CSV")
        self._chk_json = QCheckBox("JSON")
        self._chk_html = QCheckBox("HTML")
        self._chk_txt = QCheckBox("TXT")
        self._chk_manifest = QCheckBox("Manifest")
        
        for chk in (self._chk_csv, self._chk_json, self._chk_html, self._chk_txt, self._chk_manifest):
            chk.stateChanged.connect(self._on_changed)
            formats_layout.addWidget(chk)
            
        export_layout.addRow("Formats:", formats_layout)
        main_layout.addWidget(export_group)

        # Verify Settings Group
        verify_group = QGroupBox("Verify Settings")
        verify_group.setProperty("role", "card")
        verify_layout = QFormLayout(verify_group)
        
        # Manifest Author
        self._author_edit = QLineEdit()
        self._author_edit.setPlaceholderText("Author name to embed in generated manifests")
        self._author_edit.textChanged.connect(self._on_changed)
        verify_layout.addRow("Manifest Author:", self._author_edit)

        # Save History
        # SET-003: verification history persistence is not yet wired to the
        # verify pipeline, so this control is intentionally disabled to avoid
        # exposing a setting that has no runtime effect.
        self._chk_save_history = QCheckBox("Save verification results to history")
        self._chk_save_history.setEnabled(False)
        self._chk_save_history.setToolTip(
            "Verification history is not available yet. This option will be "
            "enabled in a future release."
        )
        self._chk_save_history.stateChanged.connect(self._on_changed)
        verify_layout.addRow("", self._chk_save_history)

        # Strict & Timestamps
        self._chk_strict = QCheckBox("Strict Verification (reject extra files)")
        self._chk_strict.stateChanged.connect(self._on_changed)
        verify_layout.addRow("", self._chk_strict)

        self._chk_ignore_timestamps = QCheckBox("Ignore Timestamp changes")
        self._chk_ignore_timestamps.stateChanged.connect(self._on_changed)
        verify_layout.addRow("", self._chk_ignore_timestamps)
        
        # Default Verify Algorithms
        valgos_layout = QVBoxLayout()
        self._chk_v_md5 = QCheckBox("MD5")
        self._chk_v_sha1 = QCheckBox("SHA-1")
        self._chk_v_sha256 = QCheckBox("SHA-256")
        self._chk_v_sha512 = QCheckBox("SHA-512")
        
        for chk in (self._chk_v_md5, self._chk_v_sha1, self._chk_v_sha256, self._chk_v_sha512):
            chk.stateChanged.connect(self._on_changed)
            valgos_layout.addWidget(chk)
            
        verify_layout.addRow("Algorithms:", valgos_layout)

        main_layout.addWidget(verify_group)

        main_layout.addStretch()
        
        scroll.setWidget(container)
        
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)

    def _on_browse_clicked(self) -> None:
        start_dir = self._folder_edit.text()
        folder = QFileDialog.getExistingDirectory(
            self.window(),
            "Select Default Export Folder",
            dir=start_dir
        )
        if folder:
            self._folder_edit.setText(folder)
            self._on_changed()

    def _on_changed(self) -> None:
        if not self._loading:
            self.changed.emit()

    def load_config(self, config: DesktopConfig) -> None:
        self._loading = True
        try:
            # Export
            self._folder_edit.setText(config.default_export_folder or "")
            self._pattern_edit.setText(config.export_naming_pattern or "")
            
            formats = config.preferred_export_formats or []
            self._chk_csv.setChecked("csv" in formats)
            self._chk_json.setChecked("json" in formats)
            self._chk_html.setChecked("html" in formats)
            self._chk_txt.setChecked("txt" in formats)
            self._chk_manifest.setChecked("manifest" in formats)

            # Verify
            self._author_edit.setText(config.manifest_author or "")
            self._chk_save_history.setChecked(config.save_verification_history)
            self._chk_strict.setChecked(config.strict_verification)
            self._chk_ignore_timestamps.setChecked(config.ignore_timestamps)
            
            valgos = config.default_verify_algorithms or []
            self._chk_v_md5.setChecked("MD5" in valgos)
            self._chk_v_sha1.setChecked("SHA1" in valgos)
            self._chk_v_sha256.setChecked("SHA256" in valgos)
            self._chk_v_sha512.setChecked("SHA512" in valgos)

        finally:
            self._loading = False

    def save_config(self, config: DesktopConfig) -> None:
        # Export
        config.default_export_folder = self._folder_edit.text().strip()
        config.export_naming_pattern = self._pattern_edit.text().strip()
        
        formats = []
        if self._chk_csv.isChecked(): formats.append("csv")
        if self._chk_json.isChecked(): formats.append("json")
        if self._chk_html.isChecked(): formats.append("html")
        if self._chk_txt.isChecked(): formats.append("txt")
        if self._chk_manifest.isChecked(): formats.append("manifest")
        
        if not formats:
            formats = ["csv"]  # fallback safety
        config.preferred_export_formats = formats

        # Verify
        config.manifest_author = self._author_edit.text().strip()
        config.save_verification_history = self._chk_save_history.isChecked()
        config.strict_verification = self._chk_strict.isChecked()
        config.ignore_timestamps = self._chk_ignore_timestamps.isChecked()
        
        valgos = []
        if self._chk_v_md5.isChecked(): valgos.append("MD5")
        if self._chk_v_sha1.isChecked(): valgos.append("SHA1")
        if self._chk_v_sha256.isChecked(): valgos.append("SHA256")
        if self._chk_v_sha512.isChecked(): valgos.append("SHA512")
        
        if not valgos:
            valgos = ["SHA256"]  # fallback safety
        config.default_verify_algorithms = valgos
