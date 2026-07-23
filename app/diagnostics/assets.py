"""Bundled asset verification probe.

Verifies that all expected bundled assets (icons, logos, splash, branding)
exist and are readable.  Uses :func:`app.platform.resources.resource_root`
to locate the asset root, then checks a known manifest of required files.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from app.diagnostics.report import CheckResult

#: Manifest of expected assets relative to the ``assets/`` directory.
#: Each entry is (relative_path, required).  Required assets produce ``"fail"``
#: when missing; optional ones produce ``"warn"``.
_ASSET_MANIFEST: list[tuple[str, bool]] = [
    # Icons (required)
    ("icons/icon.ico", True),
    ("icons/icon.svg", True),
    ("icons/icon-16.png", True),
    ("icons/icon-32.png", True),
    ("icons/icon-48.png", True),
    ("icons/icon-256.png", True),
    ("icons/tray-icon.ico", False),
    # Branding
    ("branding/logo.svg", True),
    ("branding/report_logo.png", True),
    ("branding/sidebar_logo.png", True),
    ("branding/TextLogo.png", True),
    ("branding/splash_artwork.png", False),
    # Splash
    ("splash/splash.png", True),
]


def _check_single_asset(
    asset_root: Path,
    relative_path: str,
    required: bool,
) -> CheckResult:
    """Check a single asset file for existence and readability."""
    t0 = time.perf_counter()
    full_path = asset_root / relative_path

    if not full_path.exists():
        status = "fail" if required else "warn"
        return CheckResult(
            name=f"asset_{relative_path.replace('/', '_')}",
            status=status,
            detail=f"{'Missing' if required else 'Optional, missing'}: {relative_path}",
            elapsed_ms=(time.perf_counter() - t0) * 1000,
            data={"path": str(full_path), "exists": False, "required": required},
        )

    readable = os.access(str(full_path), os.R_OK)
    if not readable:
        return CheckResult(
            name=f"asset_{relative_path.replace('/', '_')}",
            status="fail",
            detail=f"Not readable: {relative_path}",
            elapsed_ms=(time.perf_counter() - t0) * 1000,
            data={"path": str(full_path), "exists": True, "readable": False},
        )

    size = full_path.stat().st_size
    return CheckResult(
        name=f"asset_{relative_path.replace('/', '_')}",
        status="pass",
        detail=f"{relative_path} ({size:,} bytes)",
        elapsed_ms=(time.perf_counter() - t0) * 1000,
        data={
            "path": str(full_path),
            "exists": True,
            "readable": True,
            "size_bytes": size,
        },
    )


def run_asset_checks() -> list[CheckResult]:
    """Verify all expected bundled assets and return check results."""
    from app.platform.resources import resource_root

    asset_root = resource_root() / "assets"
    results: list[CheckResult] = []

    # First check that the asset root itself exists
    t0 = time.perf_counter()
    if not asset_root.exists():
        results.append(CheckResult(
            name="asset_root",
            status="fail",
            detail=f"Asset root directory missing: {asset_root}",
            elapsed_ms=(time.perf_counter() - t0) * 1000,
            data={"path": str(asset_root), "exists": False},
        ))
        return results

    results.append(CheckResult(
        name="asset_root",
        status="pass",
        detail=f"Asset root found: {asset_root}",
        elapsed_ms=(time.perf_counter() - t0) * 1000,
        data={"path": str(asset_root), "exists": True},
    ))

    # Check each asset in the manifest
    for relative_path, required in _ASSET_MANIFEST:
        results.append(_check_single_asset(asset_root, relative_path, required))

    return results
