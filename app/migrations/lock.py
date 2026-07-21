"""Cross-platform Migration Lock implementation."""

import datetime
import json
import logging
import os
import sys
import time
from pathlib import Path

from app.constants import DESKTOP_VERSION
from app.platform import paths

logger = logging.getLogger(__name__)


from app.migrations.exceptions import MigrationLockTimeoutError

def _show_native_error(message: str) -> None:
    """Show a native OS message box without initializing Qt."""
    if sys.platform == "win32":
        import ctypes
        MB_OK = 0x0
        MB_ICONERROR = 0x10
        ctypes.windll.user32.MessageBoxW(0, message, "Pramaan Migration", MB_OK | MB_ICONERROR)
    else:
        # Fallback for headless or non-Windows
        print(message, file=sys.stderr)


class MigrationLock:
    """Application-wide migration session mutex.
    
    Guarantees exclusive execution of migrations using cross-platform OS-level 
    file locking. Implements a 10s timeout with exponential backoff.
    ONLY the MigrationManager is permitted to acquire this lock.
    """

    def __init__(self) -> None:
        self._lock_file = paths.data_dir() / "migration.lock"
        self._info_file = paths.data_dir() / "migration.lock.info"
        self._fd: int | None = None
        self._max_wait_seconds = 10.0

    def acquire(self) -> None:
        """Acquire the OS-level lock, blocking up to 10s with exponential backoff.
        
        Raises:
            MigrationLockTimeoutError: If the lock cannot be acquired within 10s.
        """
        if self._fd is not None:
            return  # Already locked

        # Ensure directory exists before locking
        paths.ensure_directories()

        start_time = time.monotonic()
        backoff = 0.1

        while True:
            try:
                self._try_lock()
                self._write_diagnostics()
                logger.info("Migration lock acquired successfully.")
                return
            except (OSError, BlockingIOError):
                elapsed = time.monotonic() - start_time
                if elapsed >= self._max_wait_seconds:
                    self._handle_timeout()
                
                time.sleep(backoff)
                backoff = min(backoff * 1.5, 1.0)

    def _try_lock(self) -> None:
        """Attempt to acquire the OS file lock without blocking."""
        self._fd = os.open(self._lock_file, os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        try:
            if sys.platform == "win32":
                import msvcrt
                # Lock 1 byte non-blocking
                msvcrt.locking(self._fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (OSError, BlockingIOError):
            os.close(self._fd)
            self._fd = None
            raise

    def _write_diagnostics(self) -> None:
        """Write troubleshooting metadata to the sidecar file."""
        import platform
        try:
            payload = {
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "pid": os.getpid(),
                "hostname": platform.node(),
                "version": DESKTOP_VERSION,
            }
            self._info_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError as e:
            logger.warning("Could not write migration lock diagnostics: %s", e)

    def _read_diagnostics(self) -> dict:
        """Read troubleshooting metadata from the sidecar file."""
        try:
            if self._info_file.exists():
                return json.loads(self._info_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
        return {}

    def _handle_timeout(self) -> None:
        """Read diagnostics and raise a dedicated error."""
        info = self._read_diagnostics()
        pid = info.get("pid", "Unknown")
        
        msg = (
            f"Another instance of PRAMAAN (PID: {pid}) is currently updating the database.\n\n"
            "Please wait for it to finish before launching again."
        )
        logger.error("Migration lock timeout. Another instance (PID: %s) holds the lock.", pid)
        raise MigrationLockTimeoutError(msg, str(pid))

    def release(self) -> None:
        """Release the OS-level lock and cleanup diagnostic metadata."""
        if self._fd is not None:
            try:
                if sys.platform == "win32":
                    import msvcrt
                    os.lseek(self._fd, 0, os.SEEK_SET)
                    msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self._fd, fcntl.LOCK_UN)
            except OSError:
                pass
            finally:
                os.close(self._fd)
                self._fd = None
                
                # Cleanup lock file and diagnostics best-effort
                try:
                    if self._lock_file.exists():
                        self._lock_file.unlink()
                    if self._info_file.exists():
                        self._info_file.unlink()
                except OSError:
                    pass

    def is_locked(self) -> bool:
        """Return True if another process holds the lock."""
        if self._fd is not None:
            return True
            
        try:
            fd = os.open(self._lock_file, os.O_RDWR | os.O_CREAT)
            try:
                if sys.platform == "win32":
                    import msvcrt
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    fcntl.flock(fd, fcntl.LOCK_UN)
                return False
            finally:
                os.close(fd)
        except (OSError, BlockingIOError):
            return True

    def __enter__(self) -> 'MigrationLock':
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()
