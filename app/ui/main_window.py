"""Main application window.

Assembles the full chrome described in the project brief and
``.ai-docs/DESKTOP_ARCHITECTURE.md``: a menu bar (File/View/Tools/Help), a large
toolbar, a navigation sidebar, a stacked content area (one widget per view), and
a status bar. It owns view instances, routes navigation, and reflects scan
lifecycle into the dashboard and status bar.

The window is a coordinator: it wires signals between components and services but
contains no hashing logic itself.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import DesktopConfig
from app.constants import (
    APP_NAME,
    DEFAULT_SIDEBAR_WIDTH,
    DOCUMENTATION_URL,
    GITHUB_URL,
    MAX_SIDEBAR_WIDTH,
    MIN_SIDEBAR_WIDTH,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    PRODUCT_NAME,
    NAV_ITEMS,
    VIEW_DASHBOARD,
    VIEW_DUPLICATES,
    VIEW_EXPORT,
    VIEW_SCAN,
    VIEW_SETTINGS,
    VIEW_VERIFY,
)
from app.models.progress import ProgressEvent
from app.models.scan_session import ScanSession
from app.services.history_service import HistoryService
from app.services.scan_service import DesktopScanService
from app.services.session_cache_service import SessionCacheService
from app.services.export_history_service import ExportHistoryService
from app.services.verification_service import VerificationService
from app.ui.components.sidebar import Sidebar
from app.ui.components.status_bar import StatusBar
from app.ui.components.toast import ToastManager
from app.ui.dialogs.about_dialog import AboutDialog
from app.ui.views.dashboard_view import DashboardView
from app.ui.views.duplicates_view import DuplicatesView
from app.ui.dialogs.export_dialog import ExportDialog
from app.ui.views.export_view import ExportView
from app.ui.views.placeholder_view import PlaceholderView
from app.ui.views.scan_view import ScanView
from app.ui.views.settings_view import SettingsView
from app.ui.views.verify_view import VerifyView
from app.utils.formatters import format_duration

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """The primary application window and view coordinator."""

    def __init__(
        self,
        scan_service: DesktopScanService,
        config: DesktopConfig,
        history_service: HistoryService | None = None,
        session_cache_service: SessionCacheService | None = None,
        export_history_service: ExportHistoryService | None = None,
        verification_service: VerificationService | None = None,
        config_service=None,
        update_service=None,
        on_close=None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._scan_service = scan_service
        self._config = config
        self._history = history_service
        self._session_cache = session_cache_service
        self._export_history = export_history_service
        self._verification_service = verification_service
        self._config_service = config_service
        self._update_service = update_service
        self._on_close = on_close
        self._views: dict[str, QWidget] = {}

        self.setWindowTitle(PRODUCT_NAME)
        self.setMinimumSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        self._build_central()
        self._build_menus()
        self._create_views()
        self._restore_window_state()
        self._refresh_sidebar()
        self.navigate(VIEW_DASHBOARD)

        # Listen for history changes to refresh sidebar.
        if self._history:
            self._history.add_listener(self._refresh_sidebar)
            self.destroyed.connect(self._cleanup_listener)

    def _cleanup_listener(self) -> None:
        """Deregister the history listener when the main window is destroyed."""
        if self._history:
            self._history.remove_listener(self._refresh_sidebar)

    # -- Layout ---------------------------------------------------------------
    def _build_central(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Body: sidebar + content.
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self._sidebar = Sidebar()
        self._sidebar.setFixedWidth(
            max(MIN_SIDEBAR_WIDTH, min(MAX_SIDEBAR_WIDTH, self._config.window.sidebar_width))
        )
        self._sidebar.navigate.connect(self.navigate)
        self._sidebar.scan_folder_requested.connect(self._on_scan_folder)
        self._sidebar.pin_requested.connect(self._on_pin_folder)
        self._sidebar.unpin_requested.connect(self._on_unpin_folder)
        self._sidebar.rename_pinned_requested.connect(self._on_rename_pinned)
        self._sidebar.remove_recent_requested.connect(self._on_remove_recent)
        self._sidebar.toast_requested.connect(self._show_toast)
        body.addWidget(self._sidebar)

        self._content = QStackedWidget()
        body.addWidget(self._content, 1)

        body_widget = QWidget()
        body_widget.setLayout(body)
        outer.addWidget(body_widget, 1)

        # Status bar (custom widget, not QMainWindow's default).
        self._status_bar = StatusBar()
        self._status_bar.set_algorithm(
            self._config.default_algorithms[0] if self._config.default_algorithms else ""
        )
        outer.addWidget(self._status_bar)

    def _build_menus(self) -> None:
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")
        self._add_action(file_menu, "New Scan", self._on_new_scan, "Ctrl+N")
        self._add_action(file_menu, "Open Folder...", self._on_open_folder, "Ctrl+O")
        file_menu.addSeparator()
        self._add_action(file_menu, "Settings", lambda: self.navigate(VIEW_SETTINGS), "Ctrl+,")
        file_menu.addSeparator()
        self._add_action(file_menu, "Exit", self.close, "Ctrl+Q")

        view_menu = menubar.addMenu("&View")
        for index, (view_id, label) in enumerate(NAV_ITEMS, start=1):
            self._add_action(view_menu, label, lambda v=view_id: self.navigate(v), f"Alt+{index}")

        tools_menu = menubar.addMenu("&Tools")
        self._add_action(tools_menu, "Export Results...", self._on_open_export_center, "Ctrl+E")

        help_menu = menubar.addMenu("&Help")
        self._add_action(
            help_menu, "Documentation",
            lambda: QDesktopServices.openUrl(QUrl(DOCUMENTATION_URL)),
        )
        self._add_action(
            help_menu, "GitHub",
            lambda: QDesktopServices.openUrl(QUrl(GITHUB_URL)),
        )
        help_menu.addSeparator()
        self._add_action(help_menu, "About", self._show_about)

    def _add_action(self, menu, text, slot, shortcut: str | None = None) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(slot)
        menu.addAction(action)
        return action

    def _create_views(self) -> None:
        from folderhash.algorithms import build_default_registry
        
        self._dashboard = DashboardView(
            supported_algorithms=[algo.name for algo in build_default_registry().all()],
            history_service=self._history,
            export_history_service=self._export_history
        )
        self._dashboard.new_scan_requested.connect(self._on_new_scan)
        self._dashboard.verify_requested.connect(lambda: self.navigate(VIEW_VERIFY))
        self._dashboard.export_requested.connect(self._on_open_export_center)

        self._scan = ScanView(
            self._scan_service, 
            config=self._config,
            config_service=self._config_service
        )
        self._scan.scan_started.connect(self._on_scan_started)
        self._scan.scan_progressed.connect(self._on_scan_progressed)
        self._scan.scan_completed.connect(self._on_scan_completed)
        self._scan.toast_requested.connect(self._show_toast)
        self._scan.export_requested.connect(self._on_open_export_center)
        self._scan.navigate_requested.connect(self.navigate)

        self._register_view(VIEW_DASHBOARD, self._dashboard)
        self._register_view(VIEW_SCAN, self._scan)
        
        self._verify = VerifyView(self._verification_service, config=self._config)
        self._verify.export_requested.connect(self._on_open_export_center)
        self._register_view(VIEW_VERIFY, self._verify)
        self._export_view = ExportView(self._export_history)
        self._export_view.export_requested.connect(self._on_open_export_center)
        self._export_view.toast_requested.connect(self._show_toast)
        self._register_view(VIEW_EXPORT, self._export_view)
        self._duplicates = DuplicatesView()
        self._duplicates.toast_requested.connect(self._show_toast)
        self._duplicates.scan_requested.connect(lambda: self.navigate(VIEW_SCAN))
        self._register_view(VIEW_DUPLICATES, self._duplicates)
        
        settings_view = SettingsView()
        if self._config_service:
            settings_view.set_config_service(self._config_service)
        if self._history:
            settings_view.set_history_service(self._history)
        self._register_view(VIEW_SETTINGS, settings_view)

        # Toast notification manager (v1.1.0).
        self._toast = ToastManager(self)

    def update_config(self, config: DesktopConfig) -> None:
        """Called by EventBus when configuration changes."""
        self._config = config
        if hasattr(self, "_scan"):
            self._scan.update_config(config)
        if hasattr(self, "_verify"):
            self._verify.update_config(config)

    def _register_view(self, view_id: str, widget: QWidget) -> None:
        self._views[view_id] = widget
        self._content.addWidget(widget)

    # -- Navigation -----------------------------------------------------------
    def navigate(self, view_id: str) -> None:
        """Switch the content area to ``view_id`` and sync the sidebar."""
        widget = self._views.get(view_id)
        if widget is None:
            return

        current = self._content.currentWidget()
        if current is not None and hasattr(current, "has_unsaved_changes") and current.has_unsaved_changes():
            from app.ui.dialogs.confirm_dialog import ConfirmDialog
            confirmed = ConfirmDialog.ask(
                self,
                "Unsaved Changes",
                "You have unsaved changes. Are you sure you want to discard them?",
                confirm_text="Discard",
                cancel_text="Cancel"
            )
            if not confirmed:
                # Sync the sidebar back to the current view just in case
                for v_id, v_widget in self._views.items():
                    if v_widget is current:
                        self._sidebar.set_active(v_id)
                        break
                return

        self._content.setCurrentWidget(widget)
        self._sidebar.set_active(view_id)
        label = dict(NAV_ITEMS).get(view_id, view_id.title())
        self._status_bar.set_status(f"{label}")
        logger.debug("Navigated to view", extra={"view": view_id})

    def _on_new_scan(self) -> None:
        self.navigate(VIEW_SCAN)
        self._scan.prefill_and_focus()

    def _on_open_folder(self) -> None:
        from app.platform.file_dialogs import open_folder

        path = open_folder(self, "Open Folder for Scanning")
        if path:
            self.navigate(VIEW_SCAN)
            self._scan._drop_zone.path_edit.setText(path)  # noqa: SLF001

    # -- Scan lifecycle reflection -------------------------------------------
    def _on_scan_started(self, folder_name: str) -> None:
        self._status_bar.set_status(f"Scanning {folder_name}...")

    def _on_scan_progressed(self, event: ProgressEvent) -> None:
        self._status_bar.set_files(f"{event.processed:,} / {event.total:,} files")
        self._status_bar.set_elapsed(format_duration(event.elapsed_seconds))

    def _on_scan_completed(self, session: ScanSession) -> None:
        summary = session.summary
        if summary is not None:
            self._status_bar.set_files(f"{summary.files_hashed:,} files")
            self._status_bar.set_elapsed(format_duration(summary.elapsed_seconds))

            # Build toast message with duplicate info (v1.1.0 Milestone 3).
            toast_msg = f"Scan complete — {summary.files_hashed:,} files hashed"
            if session.duplicate_analysis and not session.duplicate_analysis.is_empty():
                dup_info = (
                    f"{session.duplicate_analysis.duplicate_group_count} duplicate groups"
                )
                toast_msg += f" · {dup_info}"

            self._show_toast(toast_msg, "success")

        # Cache session in in-memory SessionCacheService (AD-021, Sprint 2).
        if self._session_cache:
            self._session_cache.add_session(session)

        self._status_bar.set_status("Ready")
        self._dashboard.update_last_scan(session)
        self._duplicates.set_scan_session(session)
        self._export_view.set_scan_session(session)
        # Enable scan view's export button (v1.1.0 Milestone 4).
        self._scan._export_btn.setEnabled(True)  # noqa: SLF001
        self._scan._export_btn.setToolTip("Export scan results")  # noqa: SLF001
        # Record in history (v1.1.0).
        if self._history:
            self._history.add_scan(session)

    # -- Sidebar actions (v1.1.0) ---------------------------------------------
    def _on_scan_folder(self, folder_path: str) -> None:
        """Navigate to Scan view and prefill with the given folder."""
        self.navigate(VIEW_SCAN)
        self._scan._drop_zone.path_edit.setText(folder_path)  # noqa: SLF001

    def _on_pin_folder(self, folder_path: str) -> None:
        if self._history:
            self._history.pin_folder(folder_path)
            self._show_toast("Folder pinned")

    def _on_unpin_folder(self, folder_path: str) -> None:
        if self._history:
            self._history.unpin_folder(folder_path)
            self._show_toast("Folder unpinned")

    def _on_rename_pinned(self, folder_path: str, new_name: str) -> None:
        if self._history:
            self._history.rename_pinned(folder_path, new_name)
            self._show_toast("Folder renamed")

    def _on_remove_recent(self, folder_path: str) -> None:
        if self._history:
            self._history.remove_recent(folder_path)
            self._show_toast("Removed from history")

    def _refresh_sidebar(self) -> None:
        # Refresh the sidebar's pinned folders and recent scans.
        if self._history:
            self._sidebar.set_pinned_folders(self._history.pinned_folders)
            self._sidebar.set_recent_scans(self._history.recent_scans)

    # -- Export Center (v1.1.0 Milestone 4, M4.1 Sprint 1) ---------------------
    def _on_open_export_center(self) -> None:
        """Open the Export Center dialog with full selection context.

        v1.1.0 Milestone 4.1 Sprint 1: Collects selected files, selected
        duplicate group, and filtered results from the UI and passes them
        to the ExportDialog so all 5 export sources are functional.
        """
        session = None
        current_view = self._content.currentWidget()
        if current_view == self._verify:
            session = self._verify._session
        elif current_view == self._scan:
            session = self._scan._session  # noqa: SLF001
        else:
            session = self._export_view.session or self._scan._session  # noqa: SLF001

        # Collect selection context for all export sources (M4.1 Sprint 1).
        selected_results = self._scan._results_table.selected_results() if self._scan else []  # noqa: SLF001
        selected_group = self._duplicates.selected_group() if self._duplicates else None
        filtered_results = self._scan._results_table.filtered_results() if self._scan else []  # noqa: SLF001

        from app.ui.dialogs.export_dialog import ExportDialog
        advanced_mode = False
        target = None
        
        if hasattr(self._export_view, 'pending_format_text') and self._export_view.pending_format_text:
            target = self._export_view.pending_format_text
            self._export_view.pending_format_text = None
            if target == "Advanced":
                advanced_mode = True
                target = None

        dialog = ExportDialog(
            session=session,
            default_export_folder=self._config.default_export_folder,
            naming_pattern=self._config.export_naming_pattern,
            manifest_author=self._config.manifest_author,
            selected_results=selected_results,
            selected_group=selected_group,
            filtered_results=filtered_results,
            session_cache_service=self._session_cache,
            history_service=self._history,
            selector_mode=ExportDialog.SelectorMode.ADVANCED if advanced_mode else ExportDialog.SelectorMode.STANDARD,
            parent=self,
        )
        dialog.export_completed.connect(self._on_export_completed)
        
        # ERB-PHASE1-VERIFICATION-001: Pre-select format from cards
        if target:
            # Map UI card names to ExportDialog menu action texts
            if target == "CSV Export":
                target = "CSV"
                
            menu = dialog._format_btn.menu()
            # Search both primary and advanced menus
            actions = menu.actions()
            for a in actions:
                if a.menu():
                    actions.extend(a.menu().actions())
            
            for a in actions:
                if a.text() == target:
                    a.trigger()
                    break

        dialog.exec()

        # Persist last export location.
        if dialog.export_folder:
            self._config.default_export_folder = dialog.export_folder

    def _on_export_completed(self, result) -> None:
        """Handle export completion — show toast, record in view."""
        from app.services.export_service import ExportResult
        from app.models.export_history import ExportHistoryEntry
        from app.services.export_service import ExportSource

        # Support list of ExportResults (Sprint 2 multi-format)
        if isinstance(result, list):
            results = [r for r in result if isinstance(r, ExportResult)]
            if not results:
                return
            successes = [r for r in results if r.success]
            if len(successes) == len(results) and len(results) > 0:
                formats = ", ".join(r.format_name for r in successes)
                file_count = successes[0].file_count
                msg = f"{formats} exported — {file_count:,} files"
                self._show_toast(msg, "success")
                for r in successes:
                    self._export_view.add_recent_export(r)
                    # Add persistent entry to history
                    entry = ExportHistoryEntry(
                        session_id=r.request.session.session_id if (r.request and r.request.session) else self._scan._session.session_id,  # noqa: SLF001
                        source=r.request.source if r.request else ExportSource.ENTIRE_SCAN,
                        formats=[r.request.format] if r.request else [r.format],
                        destination=str(r.file_path.parent) if r.file_path else "",
                        filenames=[r.file_path.name] if r.file_path else [],
                        file_count=r.file_count,
                        total_size_bytes=r.file_size_bytes,
                        success=r.success,
                        error=r.error
                    )
                    if self._export_history:
                        self._export_history.add_entry(entry)
            else:
                # If some or all failed
                for r in results:
                    self._on_export_completed(r)
            return

        if not isinstance(result, ExportResult):
            return

        if result.success:
            msg = (
                f"{result.format_name} exported — "
                f"{result.file_count:,} files"
            )
            self._show_toast(msg, "success")
            self._export_view.add_recent_export(result)
            # Add persistent entry to history
            entry = ExportHistoryEntry(
                session_id=result.request.session.session_id if (result.request and result.request.session) else self._scan._session.session_id,  # noqa: SLF001
                source=result.request.source if result.request else ExportSource.ENTIRE_SCAN,
                formats=[result.request.format] if result.request else [result.format],
                destination=str(result.file_path.parent) if result.file_path else "",
                filenames=[result.file_path.name] if result.file_path else [],
                file_count=result.file_count,
                total_size_bytes=result.file_size_bytes,
                success=result.success,
                error=result.error
            )
            if self._export_history:
                self._export_history.add_entry(entry)
        else:
            self._show_toast(
                f"Export failed: {result.error or 'unknown error'}",
                "error",
            )

    # -- Dialogs --------------------------------------------------------------
    def _show_about(self) -> None:
        AboutDialog(
            self,
            update_service=self._update_service,
            request_close=self._request_graceful_close,
        ).exec()

    def _request_graceful_close(self) -> bool:
        """Graceful-close callable handed to the installer launcher.

        Runs the application's normal shutdown path (confirm + persist), then
        actually closes the window when accepted. Returns ``True`` if the
        application accepted the close (installer will run after exit).
        """
        if self._on_close is None:
            self.close()
            return True
        accepted = self._on_close()
        if accepted:
            # Detach the close handler so QMainWindow.close() does not run the
            # shutdown path a second time, then close for real.
            self._on_close = None
            self.close()
        return accepted

    def show_update_prompt(self, result) -> None:
        """Present the startup "update available" prompt (Phase 10).

        Called on the UI thread via the event bus when the background startup
        check finds a newer, non-skipped version. Offers three choices:

            * **Update Now** -- opens the About dialog's update panel, where the
              existing download -> verify -> install flow runs entirely through
              :class:`UpdateService`.
            * **Skip This Version** -- persists the version so it is not offered
              again (semantic skip, owned by the service/config).
            * **Later** -- dismisses; the user will be re-prompted next launch.

        The prompt is purely presentation; it holds no update logic itself.
        """
        from PySide6.QtWidgets import QMessageBox

        current = getattr(result, "current_version", "") or "?"
        latest = getattr(result, "latest_version", "") or "?"

        box = QMessageBox(self)
        from app.ui.effects import apply_shadow

        apply_shadow(box)
        box.setWindowTitle("Update Available")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"A new version of {PRODUCT_NAME} is available.")
        box.setInformativeText(f"You have {current}. Version {latest} is available.")
        update_btn = box.addButton("Update Now", QMessageBox.ButtonRole.AcceptRole)
        skip_btn = box.addButton("Skip This Version", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Later", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(update_btn)
        box.exec()

        clicked = box.clickedButton()
        if clicked is update_btn:
            # Route into the About dialog's update panel where the verified
            # download/install flow lives -- no duplicated update logic here.
            AboutDialog(
                self,
                update_service=self._update_service,
                request_close=self._request_graceful_close,
            ).exec()
        elif clicked is skip_btn:
            self._skip_update_version(latest)

    def _skip_update_version(self, version: str) -> None:
        """Persist *version* as skipped through the config service."""
        if not version or version == "?" or self._config_service is None:
            return
        try:
            self._config_service.set("skipped_update_version", version)
        except Exception:  # noqa: BLE001 - never let a preference write crash the UI
            logger.warning("Could not persist skipped update version", exc_info=True)


    def _show_toast(self, message: str, variant: str = "success") -> None:
        """Show a non-blocking toast notification."""
        self._toast.show_toast(message, variant)

    # -- Window state ---------------------------------------------------------
    def _restore_window_state(self) -> None:
        win = self._config.window
        self.resize(win.width, win.height)
        if win.x is not None and win.y is not None:
            self.move(win.x, win.y)
        if win.maximized:
            self.showMaximized()

    def capture_window_state(self) -> None:
        """Persist current geometry into the in-memory config object."""
        win = self._config.window
        win.maximized = self.isMaximized()
        if not self.isMaximized():
            win.width = self.width()
            win.height = self.height()
            win.x = self.x()
            win.y = self.y()
        win.sidebar_width = self._sidebar.width()

    def closeEvent(self, event) -> None:  # noqa: N802
        """Delegate close handling to the application (confirm + persist)."""
        if self._on_close is not None:
            allow = self._on_close()
            if not allow:
                event.ignore()
                return
        event.accept()
