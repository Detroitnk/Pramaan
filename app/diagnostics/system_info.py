"""System information probe.

Collects OS, CPU, RAM, disk, GPU, Python, Qt, and bundle details.
Uses ``psutil`` for hardware metrics with graceful fallback.

All ``psutil`` calls are wrapped in ``try/except`` so the module degrades
to ``"unknown"`` if psutil is unavailable.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import time
from typing import Any

from app.diagnostics.report import CheckResult


def _get_psutil_info() -> dict[str, Any]:
    """Gather CPU, RAM, and disk metrics via psutil."""
    info: dict[str, Any] = {}
    try:
        import psutil

        # CPU
        info["cpu_count_logical"] = psutil.cpu_count(logical=True)
        info["cpu_count_physical"] = psutil.cpu_count(logical=False)
        try:
            freq = psutil.cpu_freq()
            if freq:
                info["cpu_freq_mhz"] = round(freq.current, 1)
        except Exception:  # noqa: BLE001
            info["cpu_freq_mhz"] = "unknown"

        # RAM
        try:
            mem = psutil.virtual_memory()
            info["ram_total_mb"] = round(mem.total / (1024 * 1024), 1)
            info["ram_available_mb"] = round(mem.available / (1024 * 1024), 1)
            info["ram_percent_used"] = mem.percent
        except Exception:  # noqa: BLE001
            info["ram_total_mb"] = "unknown"

        # Disk (for the app data partition)
        try:
            from app.platform import paths

            data = paths.data_dir()
            disk = psutil.disk_usage(str(data))
            info["disk_total_gb"] = round(disk.total / (1024**3), 2)
            info["disk_free_gb"] = round(disk.free / (1024**3), 2)
            info["disk_percent_used"] = disk.percent
        except Exception:  # noqa: BLE001
            pass

    except ImportError:
        info["psutil"] = "not_installed"
    except Exception:  # noqa: BLE001
        info["psutil"] = "error"

    return info


def _get_disk_fallback() -> dict[str, Any]:
    """Fallback disk info using ``shutil.disk_usage``."""
    info: dict[str, Any] = {}
    try:
        from app.platform import paths

        usage = shutil.disk_usage(str(paths.data_dir()))
        info["disk_total_gb"] = round(usage.total / (1024**3), 2)
        info["disk_free_gb"] = round(usage.free / (1024**3), 2)
    except Exception:  # noqa: BLE001
        pass
    return info


def _get_gpu_info() -> str:
    """Best-effort GPU detection (Windows WMIC / nvidia-smi)."""
    # Try WMIC first (available on all Windows)
    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["wmic", "path", "win32_videocontroller", "get", "name"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if result.returncode == 0:
                lines = [
                    line.strip()
                    for line in result.stdout.strip().splitlines()
                    if line.strip() and line.strip().lower() != "name"
                ]
                if lines:
                    return "; ".join(lines)
        except Exception:  # noqa: BLE001
            pass

    # Try nvidia-smi as fallback
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except Exception:  # noqa: BLE001
        pass

    return "unknown"


def _get_qt_version() -> str:
    """Return the Qt runtime version, or ``'not_available'``."""
    try:
        from PySide6.QtCore import qVersion

        return qVersion()
    except Exception:  # noqa: BLE001
        return "not_available"


def _get_pyside6_version() -> str:
    """Return the PySide6 Python binding version."""
    try:
        import PySide6

        return getattr(PySide6, "__version__", "unknown")
    except Exception:  # noqa: BLE001
        return "not_available"


def collect_system_info() -> dict[str, Any]:
    """Collect all system information into a dictionary."""
    info: dict[str, Any] = {
        # OS
        "os_system": platform.system(),
        "os_release": platform.release(),
        "os_version": platform.version(),
        "os_machine": platform.machine(),
        "os_platform": platform.platform(),
        # Python
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
        # Bundle
        "frozen": getattr(sys, "frozen", False),
        "meipass": getattr(sys, "_MEIPASS", None),
    }

    # Qt / PySide6
    info["qt_version"] = _get_qt_version()
    info["pyside6_version"] = _get_pyside6_version()

    # GPU
    info["gpu"] = _get_gpu_info()

    # psutil-based metrics
    psutil_info = _get_psutil_info()
    if "disk_total_gb" not in psutil_info:
        # Use shutil fallback for disk info
        psutil_info.update(_get_disk_fallback())
    info.update(psutil_info)

    return info


def run_system_info_checks() -> list[CheckResult]:
    """Run system info as diagnostic checks and return :class:`CheckResult` list."""
    results: list[CheckResult] = []

    t0 = time.perf_counter()
    info = collect_system_info()
    elapsed = (time.perf_counter() - t0) * 1000

    # OS check
    results.append(CheckResult(
        name="operating_system",
        status="pass",
        detail=f"{info['os_system']} {info['os_release']} ({info['os_machine']})",
        elapsed_ms=elapsed,
        data={
            "system": info["os_system"],
            "release": info["os_release"],
            "version": info["os_version"],
            "platform": info["os_platform"],
        },
    ))

    # Python check
    results.append(CheckResult(
        name="python_runtime",
        status="pass",
        detail=f"Python {info['python_version']} ({info['python_implementation']})",
        elapsed_ms=0.0,
        data={
            "version": info["python_version"],
            "implementation": info["python_implementation"],
            "executable": info["python_executable"],
        },
    ))

    # Qt check
    qt_status = "pass" if info["qt_version"] != "not_available" else "warn"
    results.append(CheckResult(
        name="qt_runtime",
        status=qt_status,
        detail=f"Qt {info['qt_version']}, PySide6 {info['pyside6_version']}",
        elapsed_ms=0.0,
        data={"qt": info["qt_version"], "pyside6": info["pyside6_version"]},
    ))

    # RAM check
    ram_total = info.get("ram_total_mb", "unknown")
    if isinstance(ram_total, (int, float)):
        ram_avail = info.get("ram_available_mb", "?")
        ram_status = "pass" if ram_total >= 2048 else "warn"
        results.append(CheckResult(
            name="memory",
            status=ram_status,
            detail=f"{ram_total:.0f} MB total, {ram_avail} MB available",
            elapsed_ms=0.0,
            data={
                "total_mb": ram_total,
                "available_mb": ram_avail,
                "percent_used": info.get("ram_percent_used"),
            },
        ))
    else:
        results.append(CheckResult(
            name="memory",
            status="warn",
            detail="Could not determine RAM (psutil unavailable)",
            elapsed_ms=0.0,
        ))

    # Disk check
    disk_free = info.get("disk_free_gb")
    if isinstance(disk_free, (int, float)):
        disk_total = info.get("disk_total_gb", "?")
        disk_status = "pass" if disk_free >= 1.0 else ("warn" if disk_free >= 0.1 else "fail")
        results.append(CheckResult(
            name="disk_space",
            status=disk_status,
            detail=f"{disk_free:.1f} GB free of {disk_total} GB",
            elapsed_ms=0.0,
            data={
                "free_gb": disk_free,
                "total_gb": disk_total,
                "percent_used": info.get("disk_percent_used"),
            },
        ))
    else:
        results.append(CheckResult(
            name="disk_space",
            status="warn",
            detail="Could not determine disk space",
            elapsed_ms=0.0,
        ))

    # GPU check
    gpu = info.get("gpu", "unknown")
    results.append(CheckResult(
        name="gpu",
        status="pass" if gpu != "unknown" else "warn",
        detail=gpu,
        elapsed_ms=0.0,
        data={"gpu": gpu},
    ))

    # Bundle check
    frozen = info.get("frozen", False)
    results.append(CheckResult(
        name="bundle_type",
        status="pass",
        detail="PyInstaller bundle" if frozen else "Source (development)",
        elapsed_ms=0.0,
        data={"frozen": frozen, "meipass": info.get("meipass")},
    ))

    return results
