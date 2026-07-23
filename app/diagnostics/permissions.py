"""Filesystem permissions probe.

For each key application directory (temp, data, crash, logs), creates a probe
file via :func:`tempfile.mkstemp`, writes, renames, and deletes it — reporting
read/write/delete/rename capability per directory.

All operations are wrapped in ``try/finally`` to ensure cleanup even on crash.
"""

from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

from app.diagnostics.report import CheckResult


def _probe_directory(directory: Path, label: str) -> CheckResult:
    """Test read/write/delete/rename permissions on *directory*.

    Creates a small probe file, writes to it, renames it, reads it back,
    and deletes it.  Reports which operations succeeded.
    """
    t0 = time.perf_counter()
    ops: dict[str, bool] = {
        "exists": False,
        "writable": False,
        "readable": False,
        "renamable": False,
        "deletable": False,
    }
    probe_fd = None
    probe_path: str | None = None
    renamed_path: str | None = None

    try:
        # Check existence
        if not directory.exists():
            return CheckResult(
                name=f"perm_{label}",
                status="fail",
                detail=f"{label}: directory does not exist ({directory})",
                elapsed_ms=(time.perf_counter() - t0) * 1000,
                data={"directory": str(directory), "label": label, **ops},
            )
        ops["exists"] = True

        # Write probe
        try:
            probe_fd, probe_path = tempfile.mkstemp(
                prefix="pramaan_diag_",
                suffix=".probe",
                dir=str(directory),
            )
            os.write(probe_fd, b"pramaan-diagnostic-probe")
            os.close(probe_fd)
            probe_fd = None  # mark as closed
            ops["writable"] = True
        except OSError:
            if probe_fd is not None:
                try:
                    os.close(probe_fd)
                except OSError:
                    pass
                probe_fd = None
            # Cannot write — report and bail
            return CheckResult(
                name=f"perm_{label}",
                status="fail",
                detail=f"{label}: cannot write to {directory}",
                elapsed_ms=(time.perf_counter() - t0) * 1000,
                data={"directory": str(directory), "label": label, **ops},
            )

        # Read probe
        try:
            content = Path(probe_path).read_bytes()
            ops["readable"] = content == b"pramaan-diagnostic-probe"
        except OSError:
            pass

        # Rename probe
        renamed_path = probe_path + ".renamed"
        try:
            os.rename(probe_path, renamed_path)
            ops["renamable"] = True
            probe_path = renamed_path  # update so cleanup targets the right file
            renamed_path = None
        except OSError:
            renamed_path = None  # rename failed, original still at probe_path

        # Delete probe
        try:
            if probe_path and os.path.exists(probe_path):
                os.unlink(probe_path)
                ops["deletable"] = True
                probe_path = None
        except OSError:
            pass

    finally:
        # Cleanup: ensure no probe files are left behind
        if probe_fd is not None:
            try:
                os.close(probe_fd)
            except OSError:
                pass
        for p in (probe_path, renamed_path):
            if p and os.path.exists(p):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    # Determine status
    all_ok = all(ops.values())
    if all_ok:
        status = "pass"
        detail = f"{label}: all permissions OK"
    else:
        failed = [k for k, v in ops.items() if not v]
        status = "fail"
        detail = f"{label}: failed — {', '.join(failed)}"

    return CheckResult(
        name=f"perm_{label}",
        status=status,
        detail=detail,
        elapsed_ms=(time.perf_counter() - t0) * 1000,
        data={"directory": str(directory), "label": label, **ops},
    )


def run_permission_checks() -> list[CheckResult]:
    """Probe permissions on all key application directories."""
    from app.platform import paths

    directories = [
        (paths.temp_dir(), "temp"),
        (paths.data_dir(), "data"),
        (paths.crash_dir(), "crash"),
        (paths.logs_dir(), "logs"),
    ]

    return [_probe_directory(d, label) for d, label in directories]
