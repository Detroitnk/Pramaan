"""Update panel widget -- the Phase 6 "Check for Updates" UI.

Embedded in the About dialog, this panel is the presentation layer for the
update backend. It communicates ONLY with
:class:`~app.services.update.update_service.UpdateService` and renders the
:class:`~app.services.update.models.UpdateCheckResult` it returns -- it never
touches the GitHub client, parses JSON, or compares versions.

Threading follows the application's established dialog-local pattern (see
``ExportWorker`` in ``app/ui/dialogs/export_dialog.py``): a one-shot
:class:`~PySide6.QtCore.QThread` runs the service call off the UI thread and
delivers the result back via a Qt signal, so the UI never freezes.

Scope (Phase 6): display only. Downloading, installing, and ignore-version
actions arrive in later phases and will extend this panel.
"""

from __future__ import annotations

import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.ui.themes.theme_manager import current_theme

from app.services.update import (
    DownloadProgress,
    ReleaseInfo,
    UpdateCheckResult,
    UpdateError,
    UpdateService,
)

logger = logging.getLogger(__name__)

#: Placeholder shown for values that are unknown until a check has run.
_UNKNOWN = "—"  # em dash

#: Friendly, traceback-free message per UpdateCheckResult.error_kind.
#: New kinds added by the diagnostics sub-classification (v1.8.0) degrade
#: gracefully via the ``_ERROR_MESSAGES.get(..., _ERROR_MESSAGES["unknown"])``
#: fallback in ``_render_error``.
_ERROR_MESSAGES: dict[str, tuple[str, str]] = {
    # kind -> (short status, detailed friendly message)
    "offline": (
        "Offline",
        "No internet connection. Please check your network and try again.",
    ),
    "dns_failure": (
        "DNS error",
        "Could not resolve the update server hostname. Check your DNS settings or try again.",
    ),
    "cert_failure": (
        "Certificate error",
        "The server's security certificate could not be verified. "
        "Check your system date/time and network security settings.",
    ),
    "tls_failure": (
        "TLS error",
        "A secure connection could not be established. "
        "Your network or firewall may be blocking encrypted traffic.",
    ),
    "timeout": (
        "Timed out",
        "The connection timed out. The server may be slow or unreachable right now.",
    ),
    "connection_refused": (
        "Connection refused",
        "The server actively refused the connection. A firewall or proxy may be blocking access.",
    ),
    "proxy_error": (
        "Proxy error",
        "A proxy is configured but the connection failed. "
        "Check your proxy settings or try a direct connection.",
    ),
    "rate_limit": (
        "Rate limited",
        "GitHub's request limit was reached. Please try again in a little while.",
    ),
    "github": (
        "GitHub error",
        "GitHub could not be reached or returned an error. Please try again later.",
    ),
    "invalid": (
        "Invalid release",
        "The release information could not be read. Please try again later.",
    ),
    "unknown": (
        "Error",
        "An unexpected error occurred while checking for updates.",
    ),
}


class UpdateCheckWorker(QThread):
    """One-shot background worker running a single update check.

    Mirrors the existing dialog-local ``ExportWorker`` pattern: the service call
    executes in :meth:`run` and the result is delivered via a signal, which Qt
    marshals onto the UI thread.
    """

    #: Emits the UpdateCheckResult when the check completes.
    finished_check = Signal(object)

    def __init__(self, service: UpdateService, parent=None) -> None:
        super().__init__(parent)
        self._service = service

    def run(self) -> None:  # noqa: D102 - QThread entry point
        try:
            result = self._service.check_for_updates()
        except Exception as exc:  # noqa: BLE001 - UI boundary: never crash a worker
            # check_for_updates() captures all expected failures itself; this is
            # the last-resort guard that powers the "Unexpected Error" state.
            logger.exception("Unexpected error during update check")
            result = UpdateCheckResult(
                update_available=False,
                current_version=self._service.get_current_version(),
                error=str(exc),
                error_kind="unknown",
            )
        self.finished_check.emit(result)


class DownloadWorker(QThread):
    """Background worker that downloads and SHA-verifies an installer.

    Runs :meth:`UpdateService.download_and_verify` off the UI thread. Progress
    snapshots are relayed via the :attr:`progress` signal (Qt marshals them onto
    the UI thread); completion delivers either the verified installer path
    (:attr:`succeeded`) or a friendly error message (:attr:`failed`).

    The panel talks only to :class:`UpdateService`; this worker never touches the
    GitHub client, download manager, or verifier directly.
    """

    #: Emits a DownloadProgress snapshot during the transfer.
    progress = Signal(object)
    #: Emits the Path to the verified installer on success.
    succeeded = Signal(object)
    #: Emits a human-readable error message on failure/cancel.
    failed = Signal(str)

    def __init__(
        self,
        service: UpdateService,
        release: ReleaseInfo,
        cancel_event: threading.Event,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._release = release
        self._cancel_event = cancel_event

    def run(self) -> None:  # noqa: D102 - QThread entry point
        try:
            path = self._service.download_and_verify(
                self._release,
                progress_callback=self.progress.emit,
                cancel_event=self._cancel_event,
            )
        except UpdateError as exc:
            # Typed subsystem error -- already carries a user-safe message.
            self.failed.emit(str(exc))
            return
        except Exception as exc:  # noqa: BLE001 - UI boundary: never crash a worker
            logger.exception("Unexpected error during update download")
            self.failed.emit(str(exc))
            return
        self.succeeded.emit(path)


#: Strong references to in-flight workers. A worker must outlive the (modal)
#: About dialog: if the user closes the dialog mid-check, the panel and its
#: ``_worker`` reference are garbage collected, and without this set the running
#: QThread's Python wrapper would be collected too -- destroying a running
#: thread and crashing Qt. Workers remove themselves when finished.
_ACTIVE_WORKERS: set[QThread] = set()


class UpdatePanel(QWidget):
    """Displays update information and a manual "Check for Updates" action.

    States: Idle ("Not checked"), Checking, Up To Date, Update Available, and
    the friendly error states (offline / rate limit / GitHub error / invalid
    release / unexpected error), all derived from the ``UpdateCheckResult``.
    """

    def __init__(
        self,
        service: UpdateService | None = None,
        request_close: Callable[[], bool] | None = None,
        parent=None,
    ) -> None:
        """Create the panel.

        Args:
            service: Update service to use; a default-configured one is created
                when omitted. Injectable for testing. The panel routes ALL
                update actions (check, download, verify, install) through this
                single service -- it never touches the client/managers directly.
            request_close: Graceful-close callable handed to the service when
                launching the installer. Returns ``True`` if the application
                accepted the close. When ``None`` (e.g. the panel is shown
                outside the running app), the Install action is disabled.
            parent: Standard Qt parent widget.
        """
        super().__init__(parent)
        self._service = service if service is not None else UpdateService()
        self._request_close = request_close
        self._worker: UpdateCheckWorker | None = None
        self._download_worker: DownloadWorker | None = None
        self._cancel_event: threading.Event | None = None
        # Populated once a check reports an available update; drives download.
        self._available_release: ReleaseInfo | None = None
        # Set once a download+verify completes; drives install.
        self._verified_installer: Path | None = None
        self._build_ui()

    # -- UI construction ------------------------------------------------------
    def _build_ui(self) -> None:
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(t.spacing.sm)

        heading = QLabel("Software Updates")
        heading.setProperty("role", "secondary")
        layout.addWidget(heading)

        form = QFormLayout()
        form.setSpacing(t.spacing.sm)
        self._current_value = self._value(self._service.get_current_version())
        self._latest_value = self._value(_UNKNOWN)
        self._date_value = self._value(_UNKNOWN)
        self._repo_value = self._value(self._service.repository)
        self._status_value = self._value("Not checked")
        form.addRow(self._key("Current Version"), self._current_value)
        form.addRow(self._key("Latest Version"), self._latest_value)
        form.addRow(self._key("Release Date"), self._date_value)
        form.addRow(self._key("Repository"), self._repo_value)
        form.addRow(self._key("Status"), self._status_value)
        layout.addLayout(form)

        # Friendly state/detail message (also used for error explanations).
        self._message = QLabel("")
        self._message.setWordWrap(True)
        self._message.setVisible(False)
        layout.addWidget(self._message)

        # Release notes -- only visible when an update is available.
        self._notes = QTextEdit()
        self._notes.setReadOnly(True)
        self._notes.setMaximumHeight(150)
        self._notes.setVisible(False)
        layout.addWidget(self._notes)

        # Link to the GitHub release page -- only visible when available.
        self._release_link = QLabel("")
        self._release_link.setOpenExternalLinks(True)
        self._release_link.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextBrowserInteraction
        )
        self._release_link.setVisible(False)
        layout.addWidget(self._release_link)

        button_row = QHBoxLayout()
        self._check_button = QPushButton("Check for Updates")
        self._check_button.clicked.connect(self._on_check_clicked)
        button_row.addWidget(self._check_button)

        # Download / install actions -- hidden until an update is available.
        self._download_button = QPushButton("Download Update")
        self._download_button.clicked.connect(self._on_download_clicked)
        self._download_button.setVisible(False)
        button_row.addWidget(self._download_button)

        self._cancel_button = QPushButton("Cancel")
        self._cancel_button.clicked.connect(self._on_cancel_download)
        self._cancel_button.setVisible(False)
        button_row.addWidget(self._cancel_button)

        self._install_button = QPushButton("Restart & Install")
        self._install_button.clicked.connect(self._on_install_clicked)
        self._install_button.setVisible(False)
        button_row.addWidget(self._install_button)

        button_row.addStretch()
        layout.addLayout(button_row)

        # Download progress -- hidden until a download starts.
        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setVisible(False)
        layout.addWidget(self._progress)

    def _key(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setProperty("role", "secondary")
        return label

    def _value(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return label

    # -- Check lifecycle ------------------------------------------------------
    def _on_check_clicked(self) -> None:
        """Start a background update check (ignored if one is running)."""
        if self._worker is not None and self._worker.isRunning():
            return

        self._enter_checking_state()

        # Deliberately unparented so closing the About dialog mid-check never
        # destroys a running thread; _ACTIVE_WORKERS keeps it alive until done
        # and Qt safely drops the finished signal if this panel is gone.
        worker = UpdateCheckWorker(self._service)
        self._worker = worker
        _ACTIVE_WORKERS.add(worker)
        worker.finished_check.connect(self._on_check_finished)
        worker.finished.connect(lambda: _ACTIVE_WORKERS.discard(worker))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _enter_checking_state(self) -> None:
        self._check_button.setEnabled(False)
        self._status_value.setText("Checking…")
        self._show_message("Contacting the update server…")
        self._notes.setVisible(False)
        self._release_link.setVisible(False)
        # A fresh check invalidates any prior download/install offer.
        self._available_release = None
        self._verified_installer = None
        self._download_button.setVisible(False)
        self._install_button.setVisible(False)
        self._cancel_button.setVisible(False)
        self._progress.setVisible(False)

    def _on_check_finished(self, result: UpdateCheckResult) -> None:
        """Render the result on the UI thread."""
        self._worker = None
        self._check_button.setEnabled(True)

        if result.error is not None:
            self._render_error(result)
        elif result.update_available:
            self._render_update_available(result)
        else:
            self._render_up_to_date(result)

    # -- Download / verify / install lifecycle --------------------------------
    def _on_download_clicked(self) -> None:
        """Start the background download + SHA-256 verification of the update."""
        if self._available_release is None:
            return
        if self._download_worker is not None and self._download_worker.isRunning():
            return

        self._download_button.setVisible(False)
        self._install_button.setVisible(False)
        self._cancel_button.setVisible(True)
        self._check_button.setEnabled(False)
        self._progress.setValue(0)
        self._progress.setVisible(True)
        self._show_message("Downloading update…")

        self._cancel_event = threading.Event()
        worker = DownloadWorker(
            self._service, self._available_release, self._cancel_event
        )
        self._download_worker = worker
        _ACTIVE_WORKERS.add(worker)
        worker.progress.connect(self._on_download_progress)
        worker.succeeded.connect(self._on_download_succeeded)
        worker.failed.connect(self._on_download_failed)
        worker.finished.connect(lambda: _ACTIVE_WORKERS.discard(worker))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_cancel_download(self) -> None:
        """Signal the in-flight download to stop; the worker aborts promptly."""
        if self._cancel_event is not None:
            self._cancel_event.set()
        self._cancel_button.setEnabled(False)
        self._show_message("Cancelling…")

    def _on_download_progress(self, progress: DownloadProgress) -> None:
        """Render a progress snapshot (already on the UI thread via signal)."""
        self._progress.setValue(int(progress.percent))
        if progress.total_mb > 0:
            speed = progress.speed_bytes_per_sec / (1024 * 1024)
            self._show_message(
                f"Downloading… {progress.downloaded_mb:.1f} / "
                f"{progress.total_mb:.1f} MB ({speed:.1f} MB/s)"
            )

    def _on_download_succeeded(self, path: Path) -> None:
        """Download and verification passed; offer to install."""
        self._download_worker = None
        self._cancel_event = None
        self._verified_installer = path
        self._progress.setValue(100)
        self._progress.setVisible(False)
        self._cancel_button.setVisible(False)
        self._cancel_button.setEnabled(True)
        self._check_button.setEnabled(True)
        install_ready = self._request_close is not None
        self._install_button.setVisible(install_ready)
        if install_ready:
            self._show_message(
                "Update downloaded and verified. Restart to install."
            )
        else:
            self._show_message(
                f"Update downloaded and verified: {path.name}"
            )

    def _on_download_failed(self, message: str) -> None:
        """Render a download/verification failure (corrupt files are removed)."""
        self._download_worker = None
        self._cancel_event = None
        self._verified_installer = None
        self._progress.setVisible(False)
        self._cancel_button.setVisible(False)
        self._cancel_button.setEnabled(True)
        self._check_button.setEnabled(True)
        # Allow a retry from the available release.
        self._download_button.setVisible(self._available_release is not None)
        self._status_value.setText("Download failed")
        self._show_message(message)

    def _on_install_clicked(self) -> None:
        """Arm the verified installer and request a graceful application close.

        Delegates entirely to :meth:`UpdateService.launch_installer`; the panel
        supplies only the graceful-close callable.
        """
        if self._verified_installer is None or self._request_close is None:
            return
        self._install_button.setEnabled(False)
        self._show_message("Preparing to install… the app will close.")
        try:
            accepted = self._service.launch_installer(
                self._verified_installer, self._request_close
            )
        except UpdateError as exc:
            self._install_button.setEnabled(True)
            self._status_value.setText("Install failed")
            self._show_message(str(exc))
            return
        except Exception as exc:  # noqa: BLE001 - UI boundary
            logger.exception("Unexpected error launching installer")
            self._install_button.setEnabled(True)
            self._status_value.setText("Install failed")
            self._show_message(str(exc))
            return
        if not accepted:
            # User declined the close; the installer was disarmed by the service.
            self._install_button.setEnabled(True)
            self._show_message("Installation postponed. Restart later to install.")

    # -- State rendering ------------------------------------------------------
    def _render_up_to_date(self, result: UpdateCheckResult) -> None:
        self._latest_value.setText(result.latest_version or _UNKNOWN)
        if result.release is not None:
            self._date_value.setText(_format_date(result.release.published_at))
        self._status_value.setText("Up to date")
        self._show_message("You're running the latest version.")

    def _render_update_available(self, result: UpdateCheckResult) -> None:
        release = result.release
        self._latest_value.setText(result.latest_version or _UNKNOWN)
        self._status_value.setText("Update available")
        self._show_message(
            f"A new version is available: {result.current_version} → "
            f"{result.latest_version}."
        )
        if release is not None:
            self._date_value.setText(_format_date(release.published_at))
            if release.release_notes:
                self._notes.setMarkdown(release.release_notes)
                self._notes.setVisible(True)
            if release.html_url:
                self._release_link.setText(
                    f'<a href="{release.html_url}">View release on GitHub</a>'
                )
                self._release_link.setVisible(True)
        # Offer the download action; the release drives download_and_verify().
        self._available_release = release
        self._download_button.setVisible(release is not None)

    def _render_error(self, result: UpdateCheckResult) -> None:
        status, message = _ERROR_MESSAGES.get(
            result.error_kind or "unknown", _ERROR_MESSAGES["unknown"]
        )
        self._latest_value.setText(_UNKNOWN)
        self._date_value.setText(_UNKNOWN)
        self._status_value.setText(status)
        self._show_message(message)

    def _show_message(self, text: str) -> None:
        self._message.setText(text)
        self._message.setVisible(True)


def _format_date(published_at: str) -> str:
    """Format an ISO-8601 timestamp (e.g. ``2026-07-20T12:00:00Z``) for display.

    Falls back to the raw string (or a placeholder) if parsing fails -- the
    panel must never raise over cosmetic formatting.
    """
    if not published_at:
        return _UNKNOWN
    try:
        moment = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        return moment.strftime("%d %B %Y")
    except ValueError:
        return published_at
