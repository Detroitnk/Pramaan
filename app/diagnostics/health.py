"""Health aggregation — orchestrates all diagnostic probes.

:class:`HealthChecker` runs every probe module and produces a
:class:`HealthReport` with per-section results and an overall status.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import Any

from app.diagnostics.report import CheckResult


@dataclass
class HealthReport:
    """Aggregated health report from all diagnostic sections.

    Attributes:
        overall: Worst status across all sections (``"pass"``/``"warn"``/``"fail"``).
        sections: Mapping of section name → list of :class:`CheckResult`.
        system_info: Raw system information dictionary.
        timestamp: ISO-8601 timestamp of report generation.
    """

    overall: str  # "pass" | "warn" | "fail"
    sections: dict[str, list[CheckResult]]
    system_info: dict[str, Any]
    timestamp: str


class HealthChecker:
    """Orchestrates all diagnostic probes and produces a :class:`HealthReport`."""

    def run(self) -> HealthReport:
        """Execute all probes and return an aggregated report."""
        from app.diagnostics.system_info import (
            collect_system_info,
            run_system_info_checks,
        )
        from app.diagnostics.dependencies import run_dependency_checks
        from app.diagnostics.assets import run_asset_checks
        from app.diagnostics.permissions import run_permission_checks
        from app.diagnostics.network import run_network_diagnostics
        from app.diagnostics.export_test import run_export_self_test

        system_info = collect_system_info()

        sections: dict[str, list[CheckResult]] = {
            "system_info": run_system_info_checks(),
            "dependencies": run_dependency_checks(),
            "assets": run_asset_checks(),
            "permissions": run_permission_checks(),
            "network": run_network_diagnostics(),
            "export": run_export_self_test(),
        }

        # Determine overall status (worst across all sections)
        overall = "pass"
        for section_results in sections.values():
            for result in section_results:
                if result.status == "fail":
                    overall = "fail"
                elif result.status == "warn" and overall != "fail":
                    overall = "warn"

        return HealthReport(
            overall=overall,
            sections=sections,
            system_info=system_info,
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        )
