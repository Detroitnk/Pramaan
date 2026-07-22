"""Installer launcher for verified updates (Phase 9).

Launches the *verified* installer only after the application has exited
gracefully. Pure service layer: no Qt imports, no UI -- the graceful-close
request is an injected callable, so this module never knows about windows or
dialogs.

Sequence (``launch_after_exit``):

    1. Validate the installer path (must exist, must be an ``.exe``).
    2. Arm a detached helper process that waits for THIS process id to exit
       and only then starts the installer (``Wait-Process`` -> ``Start-Process``
       via PowerShell). Arming first lets launch failures surface as typed
       exceptions while the UI is still alive to display them.
    3. Invoke the injected ``request_close`` callable -- the application's own
       graceful shutdown path (confirmation dialogs, config persistence). The
       application is NEVER terminated forcibly.
    4. If the user declines to close, the armed helper is disarmed (the helper
       is ours to stop; the application itself is untouched) and ``False`` is
       returned.

The installer therefore runs only once the process has truly exited, which is
exactly what NSIS needs to replace ``Pramaan.exe`` on disk.

No silent-install flags and no rollback logic (explicitly out of scope).
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

from app.services.update.exceptions import InstallerLaunchError

logger = logging.getLogger(__name__)

#: Injected graceful-close request. Returns True when the application accepted
#: the close (it is now shutting down), False when the user declined.
RequestClose = Callable[[], bool]


class InstallerLauncher:
    """Arms a verified installer to run after the application exits."""

    def launch_after_exit(self, installer_path: Path, request_close: RequestClose) -> bool:
        """Arm *installer_path* and ask the application to close gracefully.

        Args:
            installer_path: Path to the SHA-verified installer executable. Only
                pass paths produced by the verified download workflow.
            request_close: Callable that asks the application to shut down
                gracefully and reports whether the close was accepted.

        Returns:
            ``True`` if the application accepted the close (the installer will
            start as soon as the process exits); ``False`` if the user declined
            (the armed helper has been disarmed, nothing will launch).

        Raises:
            InstallerLaunchError: If the platform is unsupported, the installer
                path is invalid, or the helper process could not be started.
        """
        self._validate(installer_path)
        helper = self._arm_helper(installer_path)

        logger.info("Installer armed; requesting graceful application close.")
        try:
            accepted = request_close()
        except Exception as exc:
            self._disarm(helper)
            raise InstallerLaunchError(
                f"The application could not process the close request: {exc}"
            ) from exc

        if not accepted:
            logger.info("Close declined by user; disarming installer helper.")
            self._disarm(helper)
            return False

        logger.info(
            "Application closing; installer will start after exit: %s",
            installer_path,
        )
        return True

    # -- internals ------------------------------------------------------------
    @staticmethod
    def _validate(installer_path: Path) -> None:
        """Reject unsupported platforms and implausible installer paths."""
        if sys.platform != "win32":
            raise InstallerLaunchError(
                "Automatic installation is only supported on Windows."
            )
        if not installer_path.is_file():
            raise InstallerLaunchError(
                f"Installer not found: {installer_path}"
            )
        if installer_path.suffix.lower() != ".exe":
            raise InstallerLaunchError(
                f"Not an executable installer: {installer_path.name}"
            )

    @staticmethod
    def _arm_helper(installer_path: Path) -> subprocess.Popen:
        """Start the detached wait-then-install helper process.

        The helper outlives this process (Windows does not kill children on
        parent exit): it blocks in ``Wait-Process`` until our PID disappears,
        then starts the installer.
        """
        # Single-quoted PowerShell string; embedded quotes doubled per PS rules.
        quoted = str(installer_path).replace("'", "''")
        command = (
            f"Wait-Process -Id {os.getpid()} -ErrorAction SilentlyContinue; "
            f"Start-Process -FilePath '{quoted}'"
        )
        try:
            return subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-WindowStyle", "Hidden",
                    "-Command", command,
                ],
                creationflags=(
                    subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
                ),
                close_fds=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            raise InstallerLaunchError(
                f"Could not start the installer helper: {exc}"
            ) from exc

    @staticmethod
    def _disarm(helper: subprocess.Popen) -> None:
        """Stop the helper so the installer will NOT run (close was declined).

        This terminates only our own helper process -- never the application.
        """
        try:
            helper.terminate()
            helper.wait(timeout=5)
        except Exception:  # noqa: BLE001 - best effort; must never crash the UI
            logger.warning(
                "Could not stop the installer helper (pid %s); the installer "
                "may start when the application eventually exits.",
                helper.pid,
            )
