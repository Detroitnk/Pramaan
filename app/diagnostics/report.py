"""Data classes for diagnostic check results and reports.

Used by every probe module and aggregated by :class:`HealthChecker`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CheckResult:
    """Outcome of a single diagnostic check.

    Attributes:
        name: Human-readable check name (e.g. ``"dns_resolution"``).
        status: One of ``"pass"``, ``"warn"``, or ``"fail"``.
        detail: Short description of the result for display.
        elapsed_ms: Wall-clock time the check took, in milliseconds.
        data: Arbitrary structured data for debugging / ZIP inclusion.
    """

    name: str
    status: str  # "pass" | "warn" | "fail"
    detail: str
    elapsed_ms: float
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class DiagnosticReport:
    """Aggregated result of one or more diagnostic sections.

    Attributes:
        timestamp: ISO-8601 timestamp of report generation.
        app_version: Desktop application version string.
        sections: Mapping of section name → list of :class:`CheckResult`.
        overall: Worst status across all sections (``"pass"``/``"warn"``/``"fail"``).
    """

    timestamp: str
    app_version: str
    sections: dict[str, list[CheckResult]]
    overall: str  # "pass" | "warn" | "fail"

    def to_dict(self) -> dict[str, Any]:
        """Serialise the report to a plain dictionary."""
        return {
            "timestamp": self.timestamp,
            "app_version": self.app_version,
            "overall": self.overall,
            "sections": {
                section: [
                    {
                        "name": r.name,
                        "status": r.status,
                        "detail": r.detail,
                        "elapsed_ms": r.elapsed_ms,
                        "data": r.data,
                    }
                    for r in results
                ]
                for section, results in self.sections.items()
            },
        }

    def to_json(self) -> str:
        """Serialise to a formatted JSON string."""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False, default=str)
