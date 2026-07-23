"""Self-test runner for headless and UI-driven diagnostics.

:class:`SelfTestRunner` orchestrates all available diagnostic probes and
produces a :class:`~app.diagnostics.report.DiagnosticReport`.

:func:`run_headless` is the ``--self-test`` entry point — it deliberately
skips the migration barrier (read-only diagnostic, not an application boot)
and never imports Qt.
"""

from __future__ import annotations

import datetime
import logging
import sys
import time
from typing import TYPE_CHECKING

from app.diagnostics.report import CheckResult, DiagnosticReport

if TYPE_CHECKING:
    pass

logger = logging.getLogger("pramaan.diagnostics")


class SelfTestRunner:
    """Orchestrates diagnostic probes and builds a :class:`DiagnosticReport`.

    Used by both the ``--self-test`` CLI path and the Support & Diagnostics
    settings page (Phase 7).
    """

    def run(self) -> DiagnosticReport:
        """Execute all registered probes and return an aggregated report."""
        from app import constants

        sections: dict[str, list[CheckResult]] = {}
        overall = "pass"

        # --- Basic self-checks ---
        basic_results: list[CheckResult] = []

        # Check 1: Python version
        t0 = time.perf_counter()
        py_version = sys.version.split()[0]
        basic_results.append(CheckResult(
            name="python_version",
            status="pass",
            detail=f"Python {py_version}",
            elapsed_ms=(time.perf_counter() - t0) * 1000,
            data={"version": py_version},
        ))

        # Check 2: App constants importable
        t0 = time.perf_counter()
        try:
            _ = constants.DESKTOP_VERSION
            basic_results.append(CheckResult(
                name="app_constants",
                status="pass",
                detail=f"Desktop v{constants.DESKTOP_VERSION}, Engine v{constants.ENGINE_VERSION}",
                elapsed_ms=(time.perf_counter() - t0) * 1000,
                data={
                    "desktop_version": constants.DESKTOP_VERSION,
                    "engine_version": constants.ENGINE_VERSION,
                },
            ))
        except Exception as exc:
            basic_results.append(CheckResult(
                name="app_constants",
                status="fail",
                detail=f"Failed to read constants: {exc}",
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            ))

        # Check 3: Data directories exist and are writable
        t0 = time.perf_counter()
        try:
            from app.platform import paths
            data = paths.data_dir()
            if data.exists():
                basic_results.append(CheckResult(
                    name="data_directory",
                    status="pass",
                    detail=f"Data directory exists: {data}",
                    elapsed_ms=(time.perf_counter() - t0) * 1000,
                    data={"path": str(data)},
                ))
            else:
                basic_results.append(CheckResult(
                    name="data_directory",
                    status="warn",
                    detail=f"Data directory does not exist yet: {data}",
                    elapsed_ms=(time.perf_counter() - t0) * 1000,
                    data={"path": str(data)},
                ))
        except Exception as exc:
            basic_results.append(CheckResult(
                name="data_directory",
                status="fail",
                detail=f"Cannot resolve data directory: {exc}",
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            ))

        # Check 4: Engine importable
        t0 = time.perf_counter()
        try:
            import folderhash.config as _engine_cfg  # noqa: F401
            basic_results.append(CheckResult(
                name="engine_import",
                status="pass",
                detail="folderhash engine importable",
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            ))
        except ImportError as exc:
            basic_results.append(CheckResult(
                name="engine_import",
                status="fail",
                detail=f"Cannot import folderhash engine: {exc}",
                elapsed_ms=(time.perf_counter() - t0) * 1000,
            ))

        sections["basic"] = basic_results

        # --- Phase 2: Environmental probes ---
        from app.diagnostics.system_info import run_system_info_checks
        from app.diagnostics.dependencies import run_dependency_checks
        from app.diagnostics.assets import run_asset_checks
        from app.diagnostics.permissions import run_permission_checks

        sections["system_info"] = run_system_info_checks()
        sections["dependencies"] = run_dependency_checks()
        sections["assets"] = run_asset_checks()
        sections["permissions"] = run_permission_checks()

        # --- Phase 3: Network diagnostics ---
        from app.diagnostics.network import run_network_diagnostics

        sections["network"] = run_network_diagnostics()

        # --- Phase 5: Export self-test ---
        from app.diagnostics.export_test import run_export_self_test

        sections["export"] = run_export_self_test()

        # Roll up overall status
        for section_results in sections.values():
            for result in section_results:
                if result.status == "fail":
                    overall = "fail"
                elif result.status == "warn" and overall != "fail":
                    overall = "warn"

        return DiagnosticReport(
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            app_version=constants.DESKTOP_VERSION,
            sections=sections,
            overall=overall,
        )


def run_headless() -> int:
    """Entry point for ``--self-test``.  Never imports Qt.

    1. Ensures directories + configures logging (NO migration barrier).
    2. Instantiates :class:`SelfTestRunner`, calls :meth:`~SelfTestRunner.run`.
    3. Prints a human-readable summary to stdout.
    4. Returns 0 (all pass), 1 (warnings), 2 (any fail).
    """
    from app.platform import paths
    from app.utils.logging_setup import configure_logging
    from app.diagnostics.logging import configure_diagnostic_logging

    # Minimal bootstrap — directories + logging, no migration barrier.
    paths.ensure_directories()
    configure_logging(paths.logs_dir(), level=logging.INFO, console=False)
    configure_diagnostic_logging(paths.logs_dir())

    runner = SelfTestRunner()
    report = runner.run()

    # Print human-readable summary
    _print_report(report)

    if report.overall == "fail":
        return 2
    if report.overall == "warn":
        return 1
    return 0


def _print_report(report: DiagnosticReport) -> None:
    """Print a human-readable diagnostic report to stdout."""
    status_icons = {"pass": "[PASS]", "warn": "[WARN]", "fail": "[FAIL]"}

    print(f"\nPramaan Self-Test Report  (v{report.app_version})")
    print(f"Timestamp: {report.timestamp}")
    print("=" * 60)

    for section_name, results in report.sections.items():
        print(f"\n  [{section_name.upper()}]")
        for r in results:
            icon = status_icons.get(r.status, "?")
            print(f"    {icon} {r.name}: {r.detail}  ({r.elapsed_ms:.1f}ms)")

    overall_icon = status_icons.get(report.overall, "?")
    print(f"\n{'=' * 60}")
    print(f"  Overall: {overall_icon} {report.overall.upper()}")
    print()
