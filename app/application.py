"""Application class -- lifecycle owner for FolderHash Desktop.

:class:`FolderHashApp` wires the whole application together following
``.ai-docs/APPLICATION_LIFECYCLE.md``:

    configure logging -> install the global exception handler -> ensure data
    directories -> load config -> platform setup -> create the QApplication,
    event bus, services, and main window -> apply the theme -> show the window.

It also owns shutdown: capturing window geometry, persisting config, cancelling
running scans, and cleaning up. The event bus's UI dispatch is bound to the Qt
event loop here (via ``QTimer.singleShot(0, ...)``) so background callbacks run
on the UI thread (see ``.ai-docs/THREADING_MODEL.md``).
"""

from __future__ import annotations

import logging
import sys
import threading
from typing import Callable

from app import constants
from app.config import DesktopConfig
from app.platform import paths, windows
from app.services.config_service import ConfigService
from app.services.event_bus import EventBus
from app.services.history_service import HistoryService
from app.services.scan_service import DesktopScanService
from app.services.session_cache_service import SessionCacheService
from app.services.export_history_service import ExportHistoryService
from app.utils.logging_setup import configure_logging

logger = logging.getLogger(__name__)


class _Dispatcher:
    """Thread-safe callable dispatcher that marshals functions to the main thread.

    ``QTimer.singleShot(0, func)`` is **not** safe to call from a thread that
    lacks a Qt event loop (e.g. a plain ``threading.Thread``).  The timer is
    created in the *calling* thread's context and, with no event loop running
    there, the callback is silently dropped.

    This dispatcher uses ``QMetaObject.invokeMethod`` with
    ``Qt.QueuedConnection`` to post the callable onto the main-thread event
    loop regardless of which thread calls :meth:`dispatch`.
    """

    def __init__(self, app: object) -> None:
        from PySide6.QtCore import QObject, Signal, Slot, Qt

        class _Receiver(QObject):
            """Helper QObject living in the main thread."""
            _invoke = Signal(object)

            def __init__(self) -> None:
                super().__init__()
                self._invoke.connect(self._run, Qt.ConnectionType.QueuedConnection)

            @Slot(object)
            def _run(self, func: object) -> None:
                func()  # type: ignore[operator]

        self._receiver = _Receiver()

    def dispatch(self, func: Callable[[], None]) -> None:
        """Schedule *func* to run on the main (GUI) thread."""
        self._receiver._invoke.emit(func)


class FolderHashApp:
    """Owns application startup, the main window, and shutdown."""

    def __init__(
        self,
        safe_mode: bool = False,
        diagnostic: bool = False,
    ) -> None:
        self._safe_mode = safe_mode
        self._diagnostic = diagnostic
        self._qapp = None
        self._window = None
        self._config: DesktopConfig | None = None
        self._config_service = ConfigService()
        self._event_bus: EventBus | None = None
        self._scan_service: DesktopScanService | None = None
        self._verification_service = None
        self._history_service: HistoryService | None = None
        self._update_service = None
        # SET-004: cache is sized from config once it is loaded (see run()).
        self._session_cache_service = SessionCacheService()
        self._export_history_service = ExportHistoryService()

    # -- Startup --------------------------------------------------------------
    def bootstrap(self) -> None:
        """Perform pre-UI initialization (safe without a display)."""
        paths.ensure_directories()
        configure_logging(paths.logs_dir(), level=logging.INFO, console=True)

        # Diagnostic mode: set up the separate diagnostics.log handler.
        if self._diagnostic:
            from app.diagnostics.logging import configure_diagnostic_logging
            configure_diagnostic_logging(paths.logs_dir())

        from app.diagnostics.instrumentation import init_diagnostics, log_system_info
        init_diagnostics()

        sys.excepthook = self._global_exception_handler
        logger.info(
            "Application starting",
            extra={
                "version": constants.DESKTOP_VERSION,
                "engine": constants.ENGINE_VERSION,
                "python": sys.version.split()[0],
                "portable": paths.is_portable(),
                "safe_mode": self._safe_mode,
                "diagnostic": self._diagnostic,
            },
        )
        
        # Emit one-time configuration block for diagnostics
        log_system_info(version=constants.DESKTOP_VERSION, build_id="unknown")
        
        windows.initialize()
        
        # --- MIGRATION BARRIER ---
        # No background services, threads, or config loading may occur before 
        # this lock is acquired and released. Only the MigrationManager is 
        # permitted to operate within this lock.
        from app.migrations.lock import MigrationLock, _show_native_error
        from app.migrations.exceptions import MigrationLockTimeoutError
        from app.migrations.registry import MigrationRegistry
        from app.migrations.manager import MigrationManager, MigrationContext
        
        # Registry is initialized and validated outside the manager
        registry = MigrationRegistry()
        registry.discover()
        registry.validate()
        
        try:
            with MigrationLock():
                from app.migrations.metadata import JsonMetadataProvider
                from app.migrations.audit import FileMigrationLogger

                provider = JsonMetadataProvider(paths.migration_metadata_file())
                load_result = provider.load()
                
                audit_logger = FileMigrationLogger(paths.migration_audit_log_file())
                
                context = MigrationContext(
                    registry=registry, 
                    current_schemas=load_result.schemas,
                    metadata_provider=provider,
                    audit_logger=audit_logger
                )
                manager = MigrationManager(context)
                result = manager.run_migrations()
                
                # Commit Policy is fully owned by the Manager logic.
                if result.should_commit_metadata:
                    provider.save(result.updated_schemas)
                    
                if not result.success:
                    # Halt cleanly if a migration fails or a future schema is detected.
                    raise RuntimeError(f"Database migration failed: {result.error}")
        except MigrationLockTimeoutError as e:
            _show_native_error(str(e))
            sys.exit(1)
            
        self._config = self._config_service.load()
        self._apply_log_level(self._config)



    @staticmethod
    def _apply_log_level(config: DesktopConfig) -> None:
        """Set the root logger level from config (SET-004).

        Bound to ``config.updated`` so toggling verbose diagnostic logging in
        Settings takes effect immediately without a restart.
        """
        level_name = (config.log_level or "INFO").upper()
        level = getattr(logging, level_name, None)
        if isinstance(level, int):
            logging.getLogger().setLevel(level)

    def run(self) -> int:
        """Create the UI and enter the event loop. Returns the exit code."""
        self.bootstrap()

        # Import Qt only now so bootstrap stays importable in headless contexts.
        from PySide6.QtWidgets import QApplication

        from app.ui.main_window import MainWindow
        from app.ui.themes.theme_manager import ThemeManager
        from app.startup import StartupController, StartupStep

        self._qapp = QApplication.instance() or QApplication(sys.argv)
        self._qapp.setApplicationName(constants.APP_NAME)
        self._qapp.setApplicationVersion(constants.DESKTOP_VERSION)
        self._qapp.setOrganizationName(constants.ORG_NAME)

        # Application/taskbar/window icon (bundled multi-resolution .ico).
        from PySide6.QtGui import QIcon

        from app.platform.resources import app_icon_path

        icon_file = app_icon_path()
        if icon_file.exists():
            self._qapp.setWindowIcon(QIcon(str(icon_file)))

        # --- UI Asset Infrastructure (Phase 2) ---
        # Register bundled fonts, configure the icon pack/cache, and validate
        # asset health.  Must run before any widgets are created so fonts are
        # available to the QSS engine and icons resolve from the cache.
        from app.ui.assets import AssetManager

        self._asset_manager = AssetManager()
        self._asset_manager.initialize()

        # --- Splash Screen Integration ---
        controller = StartupController()
        controller.register_step(StartupStep("core", "Initializing...", 10))
        controller.register_step(StartupStep("services", "Initializing Services...", 20))
        controller.register_step(StartupStep("history", "Loading History...", 20))
        controller.register_step(StartupStep("theme", "Loading Theme...", 20))
        controller.register_step(StartupStep("window", "Creating Main Window...", 30))
        
        splash = None
        try:
            from app.ui.widgets.splash_screen import SplashScreen
            splash = SplashScreen()
            
            # Connect signals (using lambda to route simple arguments)
            controller.progress_changed.connect(
                lambda p, m: (splash.set_progress(p), splash.show_message(m))
            )
            controller.finished.connect(splash.finish)
            
            splash.show()
            splash.fade_in()
            self._qapp.processEvents()
        except Exception:
            logger.warning("Splash screen failed to initialize; booting headlessly.", exc_info=True)

        controller.begin_step("core")

        # Event bus dispatch -> Qt event loop (marshals to the UI thread).
        # Uses a signal-based dispatcher that is safe to call from any thread,
        # unlike QTimer.singleShot which only works within a Qt event loop.
        self._dispatcher = _Dispatcher(self._qapp)
        self._event_bus = EventBus(ui_dispatch=self._dispatcher.dispatch)
        self._config_service.set_event_bus(self._event_bus)
        
        controller.begin_step("services")
        
        self._scan_service = DesktopScanService(self._event_bus)
        
        from app.services.verification_service import VerificationService
        self._verification_service = VerificationService(self._event_bus)

        controller.begin_step("history")

        # History service (v1.1.0) — loads recent scans and pinned folders.
        self._history_service = HistoryService(
            max_recent=self._config.max_recent_scans,
        )
        self._history_service.load()
        self._export_history_service.load()
        # SET-001: apply recent-scan limit changes at runtime.
        self._event_bus.subscribe(
            "config.updated",
            lambda config: self._history_service.update_limit(config.max_recent_scans),
        )

        # SET-004: size the session cache from the Memory Cache Limit and keep
        # it in sync when the user changes it.
        self._session_cache_service.update_limits(
            max_cache_mb=self._config.max_cache_size_mb,
        )
        self._event_bus.subscribe(
            "config.updated",
            lambda config: self._session_cache_service.update_limits(
                max_cache_mb=config.max_cache_size_mb,
            ),
        )

        # SET-004: apply verbose-diagnostics (log level) changes at runtime.
        self._event_bus.subscribe("config.updated", self._apply_log_level)

        controller.begin_step("theme")

        self._theme_manager = ThemeManager(self._config.theme)
        self._theme_manager.apply(self._qapp, self._config.theme, self._config.font_size, self._config.ui_density)
        self._event_bus.subscribe(
            "config.updated",
            lambda config: self._theme_manager.apply(
                self._qapp, config.theme, config.font_size, config.ui_density
            ),
        )
        
        # Listen for OS theme changes for live "System" theme updates
        if hasattr(self._qapp, "styleHints"):
            self._qapp.styleHints().colorSchemeChanged.connect(
                self._on_system_theme_changed
            )

        controller.begin_step("window")

        # Phase 5-10: single update service instance (DI). Constructed here so
        # the same orchestrator is shared by the startup check and the About
        # dialog's UpdatePanel -- the UI never builds its own.
        from app.services.update import UpdateService

        self._update_service = UpdateService()

        self._window = MainWindow(
            scan_service=self._scan_service,
            config=self._config,
            history_service=self._history_service,
            session_cache_service=self._session_cache_service,
            export_history_service=self._export_history_service,
            verification_service=self._verification_service,
            config_service=self._config_service,
            update_service=self._update_service,
            on_close=self._on_close_requested,
        )
        self._event_bus.subscribe(
            "config.updated",
            self._window.update_config
        )
        
        controller.finish()
        
        if splash:
            def on_splash_closed():
                self._window.show()
                logger.info("Main window shown")
            splash.splash_closed.connect(on_splash_closed)
        else:
            self._window.show()
            logger.info("Main window shown")

        # Phase 10: optional automatic update check. Runs on a background
        # thread and notifies via the event bus (marshaled to the UI thread),
        # so startup is never blocked.
        self._event_bus.subscribe(
            constants.EVT_UPDATE_AVAILABLE,
            self._window.show_update_prompt,
        )
        # Safe mode: skip automatic update check at startup.
        if not self._safe_mode:
            self._start_startup_update_check()
        else:
            logger.info("Startup update check skipped (safe mode).")

        exit_code = self._qapp.exec()
        logger.info("Event loop exited", extra={"code": exit_code})
        return exit_code

    # -- Startup update check (Phase 10) --------------------------------------
    def _start_startup_update_check(self) -> None:
        """Kick off an optional background update check at startup.

        Gated on the ``check_updates`` preference. Runs the network call on a
        daemon thread so startup is never blocked, then -- only when a newer,
        non-skipped version exists -- emits :data:`constants.EVT_UPDATE_AVAILABLE`
        on the event bus, which the bus marshals onto the UI thread. All UI
        (the update prompt) happens in the subscriber, never here.
        """
        if self._config is None or not self._config.check_updates:
            logger.info("Startup update check disabled by preference.")
            return
        if self._update_service is None or self._event_bus is None:
            return

        def _worker() -> None:
            try:
                result = self._update_service.check_for_updates()
            except Exception:  # noqa: BLE001 - background thread must never crash
                logger.warning("Startup update check failed.", exc_info=True)
                return
            if result.error is not None or not result.update_available:
                return
            # Respect a version the user chose to skip. Semantic comparison is
            # owned by the service; the app never parses versions itself.
            skipped = self._config.skipped_update_version if self._config else ""
            if result.latest_version and self._update_service.is_version_skipped(
                result.latest_version, skipped
            ):
                logger.info("Update %s is skipped by preference.", result.latest_version)
                return
            self._event_bus.emit_async(constants.EVT_UPDATE_AVAILABLE, result)

        thread = threading.Thread(
            target=_worker, name="startup-update-check", daemon=True
        )
        thread.start()

    def _on_system_theme_changed(self, scheme) -> None:
        """Handle OS live theme changes if the app is set to System theme."""
        if self._config:
            if self._config.theme == "system":
                self._theme_manager.apply(
                    self._qapp, self._config.theme, self._config.font_size, self._config.ui_density
                )

    # -- Shutdown -------------------------------------------------------------
    def _on_close_requested(self) -> bool:
        """Called from the window's close event. Returns True to allow close.

        Confirms exit while a scan is running, cancels it, persists window
        geometry and config, and cleans up temp files.
        """
        from app.ui.dialogs.confirm_dialog import ConfirmDialog
        import os


        if self._scan_service is not None and self._scan_service.is_scanning():
            confirmed = ConfirmDialog.ask(
                self._window,
                "Scan in progress",
                "A scan is still running. Cancel it and exit?",
                confirm_text="Cancel scan and exit",
                cancel_text="Keep scanning",
            )
            if not confirmed:
                return False
            self._cancel_all_scans()
        elif self._config is not None and self._config.confirm_on_exit:
            confirmed = ConfirmDialog.ask(
                self._window,
                "Exit Pramaan",
                "Are you sure you want to exit?",
                confirm_text="Exit",
                cancel_text="Cancel",
            )
            if not confirmed:
                return False

        self._shutdown()
        return True

    def _cancel_all_scans(self) -> None:
        """Request cancellation of any running scan (best effort)."""
        try:
            if self._scan_service is not None:
                # There is at most one active scan in Version 1.1.0.
                for session_id, session in list(self._scan_service._sessions.items()):  # noqa: SLF001
                    self._scan_service.cancel_scan(session_id)
        except Exception:  # noqa: BLE001 - never block shutdown
            logger.warning("Error cancelling scans during shutdown", exc_info=True)

    def _shutdown(self) -> None:
        """Persist state and clean up. Never raises."""
        try:
            if self._window is not None and self._config is not None:
                self._window.capture_window_state()
                self._config_service.save(self._config)
        except Exception:  # noqa: BLE001
            logger.warning("Error saving state on shutdown", exc_info=True)
        self._clean_temp()
        
        try:
            from app.diagnostics.instrumentation import generate_diagnostic_package
            generate_diagnostic_package()
        except Exception:
            logger.debug("Failed to generate diagnostic package", exc_info=True)
            
        logging.shutdown()

    @staticmethod
    def _clean_temp() -> None:
        """Remove temp files (best effort)."""
        try:
            temp = paths.temp_dir()
            if temp.exists():
                for entry in temp.iterdir():
                    try:
                        if entry.is_file():
                            entry.unlink()
                    except OSError:
                        pass
        except Exception:  # noqa: BLE001
            logger.debug("Temp cleanup skipped", exc_info=True)

    # -- Global exception handling -------------------------------------------
    def _global_exception_handler(self, exc_type, exc_value, exc_traceback) -> None:
        """Last-resort handler: log the crash and show a dialog if possible.

        Keyboard interrupts pass through to the default handler.
        """
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return

        logger.critical(
            "Unhandled exception",
            exc_info=(exc_type, exc_value, exc_traceback),
            extra={"code": "FH-9000"},
        )
        self._write_crash_report(exc_type, exc_value, exc_traceback)

        try:
            from app.ui.dialogs.error_dialog import ErrorDialog

            if self._qapp is not None:
                ErrorDialog.show_error(
                    self._window,
                    message="Pramaan encountered an unexpected error.",
                    detail=str(exc_value),
                    recovery="The error has been logged. Please try again or restart the application.",
                    code="FH-9000",
                )
        except Exception:  # noqa: BLE001 - dialog must never mask the crash
            logger.debug("Could not show crash dialog", exc_info=True)

    @staticmethod
    def _write_crash_report(exc_type, exc_value, exc_traceback) -> None:
        """Write a crash report file (no memory dumps, just the traceback)."""
        import traceback

        try:
            crash_dir = paths.crash_dir()
            crash_dir.mkdir(parents=True, exist_ok=True)
            # No Date.now equivalents in the engine; use a monotonic-free name
            # via the process id to avoid collisions without wall-clock deps.
            report_path = crash_dir / f"crash_{id(exc_value):x}.txt"
            lines = [
                "Pramaan Crash Report",
                "=" * 40,
                f"Version: {constants.DESKTOP_VERSION}",
                f"Engine:  {constants.ENGINE_VERSION}",
                f"Python:  {sys.version.split()[0]}",
                f"Exception: {exc_type.__name__}",
                f"Message: {exc_value}",
                "",
                "Traceback:",
                "".join(traceback.format_exception(exc_type, exc_value, exc_traceback)),
            ]
            report_path.write_text("\n".join(lines), encoding="utf-8")
        except Exception:  # noqa: BLE001
            logger.debug("Could not write crash report", exc_info=True)
