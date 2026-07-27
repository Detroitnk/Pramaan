"""Support & Diagnostics settings page.

Provides a comprehensive diagnostic dashboard following the exact
:class:`~app.ui.views.settings_view.BaseSettingsPage` pattern.

Sections:
    1. System Health Dashboard — status cards populated by HealthChecker
    2. Self Test — run full self-test with expandable results
    3. Network Diagnostics — run network checks
    4. Export System Test — test all 7 export formats
    5. Log Viewer — open/copy/export log actions
    6. Repair Tools — repair config, clear cache, reset preferences
    7. Diagnostic Report — generate diagnostic ZIP

Threading: All checks run on daemon threads. Results are marshaled back
to the UI thread via Qt signals.

``load_config`` and ``save_config`` are no-ops — this page has no
persisted settings.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.config import DesktopConfig
from app.ui.views.settings_view import BaseSettingsPage

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Thread-safe signal bridge
# ---------------------------------------------------------------------------

class _SignalBridge(QObject):
    """Emit signals from background threads to the UI thread."""

    health_done = Signal(object)   # HealthReport
    self_test_done = Signal(object)  # DiagnosticReport
    network_done = Signal(list)    # list[CheckResult]
    export_done = Signal(list)     # list[CheckResult]
    zip_done = Signal(str)         # path string


# ---------------------------------------------------------------------------
# Status card widget
# ---------------------------------------------------------------------------

class _StatusCard(QWidget):
    """Small card showing a label and status indicator."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(t.spacing.md, t.spacing.sm, t.spacing.md, t.spacing.sm)
        layout.setSpacing(t.spacing.xs)

        self._label = QLabel(label)
        self._label.setProperty("role", "caption")
        layout.addWidget(self._label)

        self._value = QLabel("—")
        self._value.setProperty("role", "bodyStrong")
        layout.addWidget(self._value)

        self.setProperty("role", "tile")
        self.setMinimumWidth(120)

    def set_status(self, text: str, status: str = "pass") -> None:
        status_map = {"pass": "success", "warn": "warning", "fail": "error", "pending": "neutral"}
        self._value.setText(text)
        self._value.setProperty("status", status_map.get(status, "neutral"))
        self._value.style().unpolish(self._value)
        self._value.style().polish(self._value)


# ---------------------------------------------------------------------------
# Check result list widget
# ---------------------------------------------------------------------------

class _ResultRow(QWidget):
    """Single row showing a check result."""

    _ICONS = {"pass": "[PASS]", "warn": "[WARN]", "fail": "[FAIL]"}

    def __init__(self, name: str, status: str, detail: str, elapsed_ms: float, parent=None):
        super().__init__(parent)
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(t.spacing.sm, t.spacing.xs, t.spacing.sm, t.spacing.xs)
        layout.setSpacing(t.spacing.sm)

        status_map = {"pass": "success", "warn": "warning", "fail": "error"}
        icon = self._ICONS.get(status, "[?]")

        status_label = QLabel(icon)
        status_label.setProperty("status", status_map.get(status, "neutral"))
        status_label.setFixedWidth(50)
        layout.addWidget(status_label)

        detail_label = QLabel(f"{name}: {detail}")
        detail_label.setWordWrap(True)
        layout.addWidget(detail_label, 1)

        time_label = QLabel(f"{elapsed_ms:.0f}ms")
        time_label.setProperty("role", "caption")
        time_label.setFixedWidth(60)
        time_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(time_label)


# ---------------------------------------------------------------------------
# SupportPage
# ---------------------------------------------------------------------------

class SupportPage(BaseSettingsPage):
    """Support & Diagnostics settings page."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bridge = _SignalBridge(self)
        self._build_ui()
        self._wire_signals()

    # -- BaseSettingsPage interface (no-ops) --------------------------------

    def load_config(self, config: DesktopConfig) -> None:
        """No persisted settings on this page."""

    def save_config(self, config: DesktopConfig) -> None:
        """No persisted settings on this page."""

    # -- UI construction ----------------------------------------------------

    def _build_ui(self) -> None:
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setProperty("role", "transparent")

        container = QWidget()
        container.setProperty("role", "transparent")
        main = QVBoxLayout(container)
        main.setContentsMargins(0, 0, 16, 0)
        main.setSpacing(t.spacing.section_spacing)

        # 1. System Health Dashboard
        main.addWidget(self._build_health_section())

        # 2. Self Test
        main.addWidget(self._build_self_test_section())

        # 3. Network Diagnostics
        main.addWidget(self._build_network_section())

        # 4. Export System Test
        main.addWidget(self._build_export_section())

        # 5. Log Viewer
        main.addWidget(self._build_log_section())

        # 6. Repair Tools
        main.addWidget(self._build_repair_section())

        # 7. Diagnostic Report
        main.addWidget(self._build_zip_section())

        main.addStretch(1)

        scroll.setWidget(container)
        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addWidget(scroll)

    def _add_section(self, main_layout: QVBoxLayout, title: str,
                     description: str, widgets: list[QWidget]) -> QVBoxLayout:
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        # Create a unified visual card for each section
        card = QGroupBox(title)
        card.setProperty("role", "card")
        cards_layout = QVBoxLayout(card)
        cards_layout.setSpacing(t.spacing.sm)
        return cards_layout

    # -- Section 1: Health Dashboard ----------------------------------------

    def _build_health_section(self) -> QGroupBox:
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        group = QGroupBox("System Health Dashboard")
        group.setProperty("role", "card")
        layout = QVBoxLayout(group)

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(t.spacing.sm)

        self._health_cards: dict[str, _StatusCard] = {}
        for key, label in [
            ("os", "OS"),
            ("python", "Python"),
            ("qt", "Qt"),
            ("memory", "RAM"),
            ("disk", "Disk"),
            ("gpu", "GPU"),
            ("deps", "Dependencies"),
            ("network", "Network"),
            ("export", "Export"),
            ("permissions", "Permissions"),
        ]:
            card = _StatusCard(label)
            self._health_cards[key] = card
            cards_layout.addWidget(card)

        layout.addLayout(cards_layout)

        btn_row = QHBoxLayout()
        self._health_btn = QPushButton("Run Health Check")
        self._health_btn.clicked.connect(self._run_health_check)
        btn_row.addWidget(self._health_btn)
        btn_row.addStretch(1)
        self._health_status = QLabel("")
        self._health_status.setProperty("role", "caption")
        btn_row.addWidget(self._health_status)
        layout.addLayout(btn_row)

        return group

    # -- Section 2: Self Test -----------------------------------------------

    def _build_self_test_section(self) -> QGroupBox:
        group = QGroupBox("Self Test")
        group.setProperty("role", "card")
        layout = QVBoxLayout(group)

        btn_row = QHBoxLayout()
        self._test_btn = QPushButton("Run Self Test")
        self._test_btn.clicked.connect(self._run_self_test)
        btn_row.addWidget(self._test_btn)
        btn_row.addStretch(1)
        self._test_status = QLabel("")
        self._test_status.setProperty("role", "caption")
        btn_row.addWidget(self._test_status)
        layout.addLayout(btn_row)

        self._test_results_container = QVBoxLayout()
        layout.addLayout(self._test_results_container)

        return group

    # -- Section 3: Network Diagnostics -------------------------------------

    def _build_network_section(self) -> QGroupBox:
        group = QGroupBox("Network Diagnostics")
        group.setProperty("role", "card")
        layout = QVBoxLayout(group)

        btn_row = QHBoxLayout()
        self._net_btn = QPushButton("Run Network Test")
        self._net_btn.clicked.connect(self._run_network_test)
        btn_row.addWidget(self._net_btn)
        btn_row.addStretch(1)
        self._net_status = QLabel("")
        self._net_status.setProperty("role", "caption")
        btn_row.addWidget(self._net_status)
        layout.addLayout(btn_row)

        self._net_results_container = QVBoxLayout()
        layout.addLayout(self._net_results_container)

        return group

    # -- Section 4: Export System Test --------------------------------------

    def _build_export_section(self) -> QGroupBox:
        group = QGroupBox("Export System Test")
        group.setProperty("role", "card")
        layout = QVBoxLayout(group)

        btn_row = QHBoxLayout()
        self._export_btn = QPushButton("Test Export System")
        self._export_btn.clicked.connect(self._run_export_test)
        btn_row.addWidget(self._export_btn)
        btn_row.addStretch(1)
        self._export_status = QLabel("")
        self._export_status.setProperty("role", "caption")
        btn_row.addWidget(self._export_status)
        layout.addLayout(btn_row)

        self._export_results_container = QVBoxLayout()
        layout.addLayout(self._export_results_container)

        return group

    # -- Section 5: Log Viewer ----------------------------------------------

    def _build_log_section(self) -> QGroupBox:
        group = QGroupBox("Log Viewer")
        group.setProperty("role", "card")
        layout = QVBoxLayout(group)

        btn_row = QHBoxLayout()
        for text, slot in [
            ("Open Logs Folder", self._open_logs_folder),
            ("Copy Latest Log", self._copy_latest_log),
            ("Clear Old Logs", self._clear_old_logs),
        ]:
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            btn_row.addWidget(btn)

        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        self._log_status = QLabel("")
        self._log_status.setProperty("role", "caption")
        layout.addWidget(self._log_status)

        return group

    # -- Section 6: Repair Tools --------------------------------------------

    def _build_repair_section(self) -> QGroupBox:
        group = QGroupBox("Repair Tools")
        group.setProperty("role", "card")
        layout = QVBoxLayout(group)

        desc = QLabel(
            "These actions may help resolve persistent issues. "
            "A confirmation dialog will appear before each action."
        )
        desc.setWordWrap(True)
        desc.setProperty("role", "caption")
        layout.addWidget(desc)

        btn_row = QHBoxLayout()
        for text, slot in [
            ("Repair Configuration", self._repair_config),
            ("Clear Cache", self._clear_cache),
            ("Reset Export History", self._reset_export_history),
            ("Verify Assets", self._verify_assets),
        ]:
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            btn_row.addWidget(btn)

        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        self._repair_status = QLabel("")
        self._repair_status.setProperty("role", "caption")
        layout.addWidget(self._repair_status)

        return group

    # -- Section 7: Diagnostic Report ---------------------------------------

    def _build_zip_section(self) -> QGroupBox:
        group = QGroupBox("Diagnostic Report")
        group.setProperty("role", "card")
        layout = QVBoxLayout(group)

        desc = QLabel(
            "Generate a diagnostic ZIP file containing system information, "
            "health check results, and redacted log files. "
            "Share this file with support for troubleshooting."
        )
        desc.setWordWrap(True)
        desc.setProperty("role", "caption")
        layout.addWidget(desc)

        btn_row = QHBoxLayout()
        self._zip_btn = QPushButton("Generate Diagnostic ZIP")
        self._zip_btn.clicked.connect(self._generate_zip)
        btn_row.addWidget(self._zip_btn)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        self._zip_status = QLabel("")
        self._zip_status.setProperty("role", "caption")
        self._zip_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self._zip_status)

        return group

    # -- Signal wiring ------------------------------------------------------

    def _wire_signals(self) -> None:
        self._bridge.health_done.connect(self._on_health_done)
        self._bridge.self_test_done.connect(self._on_self_test_done)
        self._bridge.network_done.connect(self._on_network_done)
        self._bridge.export_done.connect(self._on_export_done)
        self._bridge.zip_done.connect(self._on_zip_done)

    # -- Helpers ------------------------------------------------------------

    @staticmethod
    def _clear_layout(layout) -> None:
        """Remove all widgets from a layout."""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _add_results(self, container, results) -> None:
        """Populate a results container with check result rows."""
        self._clear_layout(container)
        for r in results:
            container.addWidget(_ResultRow(r.name, r.status, r.detail, r.elapsed_ms))

    # -- Section 1 slots: Health Check --------------------------------------

    def _run_health_check(self) -> None:
        self._health_btn.setEnabled(False)
        self._health_status.setText("Running health checks...")

        def _worker():
            from app.diagnostics.health import HealthChecker
            report = HealthChecker().run()
            self._bridge.health_done.emit(report)

        threading.Thread(target=_worker, daemon=True, name="health-check").start()

    def _on_health_done(self, report) -> None:
        self._health_btn.setEnabled(True)
        self._health_status.setText(f"Overall: {report.overall.upper()}")

        # Map section summaries to cards
        section_card_map = {
            "system_info": [("os", 0), ("python", 1), ("qt", 2), ("memory", 3),
                            ("disk", 4), ("gpu", 5)],
            "dependencies": [("deps", None)],
            "network": [("network", None)],
            "export": [("export", None)],
            "permissions": [("permissions", None)],
        }

        for section_name, mappings in section_card_map.items():
            results = report.sections.get(section_name, [])
            for card_key, idx in mappings:
                card = self._health_cards.get(card_key)
                if not card:
                    continue
                if idx is not None and idx < len(results):
                    r = results[idx]
                    card.set_status(r.status.upper(), r.status)
                elif results:
                    # Aggregate: worst status
                    worst = "pass"
                    for r in results:
                        if r.status == "fail":
                            worst = "fail"
                        elif r.status == "warn" and worst != "fail":
                            worst = "warn"
                    pass_count = sum(1 for r in results if r.status == "pass")
                    card.set_status(f"{pass_count}/{len(results)}", worst)

    # -- Section 2 slots: Self Test -----------------------------------------

    def _run_self_test(self) -> None:
        self._test_btn.setEnabled(False)
        self._test_status.setText("Running self test...")

        def _worker():
            from app.diagnostics.self_test import SelfTestRunner
            report = SelfTestRunner().run()
            self._bridge.self_test_done.emit(report)

        threading.Thread(target=_worker, daemon=True, name="self-test").start()

    def _on_self_test_done(self, report) -> None:
        self._test_btn.setEnabled(True)
        self._test_status.setText(f"Overall: {report.overall.upper()}")

        self._clear_layout(self._test_results_container)
        for section_name, results in report.sections.items():
            # Section header
            header = QLabel(f"  [{section_name.upper()}]")
            header.setProperty("role", "bodyStrong")
            self._test_results_container.addWidget(header)
            for r in results:
                self._test_results_container.addWidget(
                    _ResultRow(r.name, r.status, r.detail, r.elapsed_ms)
                )

    # -- Section 3 slots: Network Test --------------------------------------

    def _run_network_test(self) -> None:
        self._net_btn.setEnabled(False)
        self._net_status.setText("Running network diagnostics...")

        def _worker():
            from app.diagnostics.network import run_network_diagnostics
            results = run_network_diagnostics()
            self._bridge.network_done.emit(results)

        threading.Thread(target=_worker, daemon=True, name="network-test").start()

    def _on_network_done(self, results) -> None:
        self._net_btn.setEnabled(True)
        fails = sum(1 for r in results if r.status == "fail")
        warns = sum(1 for r in results if r.status == "warn")
        if fails:
            self._net_status.setText(f"{fails} failed, {warns} warnings")
        elif warns:
            self._net_status.setText(f"All connected, {warns} warnings")
        else:
            self._net_status.setText("All checks passed")
        self._add_results(self._net_results_container, results)

    # -- Section 4 slots: Export Test ---------------------------------------

    def _run_export_test(self) -> None:
        self._export_btn.setEnabled(False)
        self._export_status.setText("Testing export formats...")

        def _worker():
            from app.diagnostics.export_test import run_export_self_test
            results = run_export_self_test()
            self._bridge.export_done.emit(results)

        threading.Thread(target=_worker, daemon=True, name="export-test").start()

    def _on_export_done(self, results) -> None:
        self._export_btn.setEnabled(True)
        passed = sum(1 for r in results if r.status == "pass")
        self._export_status.setText(f"{passed}/{len(results)} formats OK")
        self._add_results(self._export_results_container, results)

    # -- Section 5 slots: Log Viewer ----------------------------------------

    def _open_logs_folder(self) -> None:
        from app.platform import paths
        logs = paths.logs_dir()
        logs.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(str(logs))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(logs)])
            else:
                subprocess.Popen(["xdg-open", str(logs)])
            self._log_status.setText(f"Opened: {logs}")
        except Exception as exc:  # noqa: BLE001
            self._log_status.setText(f"Error: {exc}")

    def _copy_latest_log(self) -> None:
        from app.platform import paths

        logs_dir = paths.logs_dir()
        if not logs_dir.exists():
            self._log_status.setText("No logs directory found")
            return

        log_files = sorted(
            (f for f in logs_dir.iterdir() if f.is_file() and f.suffix == ".log"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )
        if not log_files:
            self._log_status.setText("No log files found")
            return

        try:
            from PySide6.QtWidgets import QApplication
            content = log_files[0].read_text(encoding="utf-8", errors="replace")
            clipboard = QApplication.clipboard()
            if clipboard:
                clipboard.setText(content)
                self._log_status.setText(f"Copied {log_files[0].name} to clipboard")
        except Exception as exc:  # noqa: BLE001
            self._log_status.setText(f"Error: {exc}")

    def _clear_old_logs(self) -> None:
        from app.ui.dialogs import ConfirmDialog
        if not ConfirmDialog.ask(self, "Clear Old Logs",
                                 "Delete all log files except the current one?"):
            return

        from app.platform import paths
        logs_dir = paths.logs_dir()
        if not logs_dir.exists():
            return

        log_files = sorted(
            (f for f in logs_dir.iterdir() if f.is_file() and f.suffix == ".log"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )
        deleted = 0
        for f in log_files[1:]:  # Keep the newest
            try:
                f.unlink()
                deleted += 1
            except OSError:
                pass
        self._log_status.setText(f"Deleted {deleted} old log file(s)")

    # -- Section 6 slots: Repair Tools --------------------------------------

    def _repair_config(self) -> None:
        from app.ui.dialogs import ConfirmDialog
        if not ConfirmDialog.ask(self, "Repair Configuration",
                                 "Reset configuration to defaults? Your current settings will be backed up."):
            return

        try:
            from app.platform import paths
            config_path = paths.config_file()
            if config_path.exists():
                backup = paths.config_backup_file()
                shutil.copy2(str(config_path), str(backup))
                config_path.unlink()
                self._repair_status.setText("Configuration reset. Backup saved. Restart to apply.")
            else:
                self._repair_status.setText("No configuration file found.")
        except Exception as exc:  # noqa: BLE001
            self._repair_status.setText(f"Error: {exc}")

    def _clear_cache(self) -> None:
        from app.ui.dialogs import ConfirmDialog
        if not ConfirmDialog.ask(self, "Clear Cache",
                                 "Clear the session cache? Cached sessions will be rebuilt on next startup."):
            return

        try:
            from app.platform import paths
            cache = paths.sessions_cache_file()
            if cache.exists():
                cache.unlink()
                self._repair_status.setText("Session cache cleared. Restart to rebuild.")
            else:
                self._repair_status.setText("No cache file found.")
        except Exception as exc:  # noqa: BLE001
            self._repair_status.setText(f"Error: {exc}")

    def _reset_export_history(self) -> None:
        from app.ui.dialogs import ConfirmDialog
        if not ConfirmDialog.ask(self, "Reset Export History",
                                 "Clear all export history entries?"):
            return

        try:
            from app.platform import paths
            export_hist = paths.export_history_file()
            if export_hist.exists():
                export_hist.unlink()
                self._repair_status.setText("Export history cleared.")
            else:
                self._repair_status.setText("No export history file found.")
        except Exception as exc:  # noqa: BLE001
            self._repair_status.setText(f"Error: {exc}")

    def _verify_assets(self) -> None:
        from app.diagnostics.assets import run_asset_checks

        results = run_asset_checks()
        passed = sum(1 for r in results if r.status == "pass")
        failed = sum(1 for r in results if r.status == "fail")
        if failed:
            self._repair_status.setText(f"Asset verification: {failed} missing, {passed} OK")
        else:
            self._repair_status.setText(f"All {passed} assets verified OK")

    # -- Section 7 slots: Diagnostic ZIP ------------------------------------

    def _generate_zip(self) -> None:
        self._zip_btn.setEnabled(False)
        self._zip_status.setText("Generating diagnostic report...")

        def _worker():
            from app.diagnostics.diagnostics_zip import build_diagnostic_zip
            path = build_diagnostic_zip()
            self._bridge.zip_done.emit(str(path))

        threading.Thread(target=_worker, daemon=True, name="diag-zip").start()

    def _on_zip_done(self, path_str: str) -> None:
        self._zip_btn.setEnabled(True)
        self._zip_status.setText(f"Saved: {path_str}")
