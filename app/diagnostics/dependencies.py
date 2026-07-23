"""Runtime dependency probe.

Uses :func:`importlib.import_module` to verify that every expected runtime
dependency is importable and report its version.  Never raises on
``ImportError`` — missing deps are reported as ``"warn"`` results.
"""

from __future__ import annotations

import importlib
import time
from typing import Any

from app.diagnostics.report import CheckResult

#: (display_name, import_name, version_attr) — version_attr can be a dotted
#: path or ``None`` when the package lacks a ``__version__``.
_RUNTIME_DEPS: list[tuple[str, str, str | None]] = [
    ("PySide6", "PySide6", "__version__"),
    ("reportlab", "reportlab", "Version"),
    ("pikepdf", "pikepdf", "__version__"),
    ("python-docx", "docx", "__version__"),
    ("Pillow", "PIL", "__version__"),
    ("lxml", "lxml.etree", "LXML_VERSION"),
    ("defusedxml", "defusedxml", "__version__"),
    ("pyphen", "pyphen", "__version__"),
    ("uharfbuzz", "uharfbuzz", "__version__"),
    ("psutil", "psutil", "__version__"),
    ("packaging", "packaging", "__version__"),
]


def _get_version(module: object, version_attr: str | None) -> str:
    """Extract a version string from a module, returning ``'unknown'`` on failure."""
    if version_attr is None:
        return "unknown"
    try:
        obj = module
        for part in version_attr.split("."):
            obj = getattr(obj, part)
        # Some packages use tuples (e.g. lxml's LXML_VERSION)
        if isinstance(obj, tuple):
            return ".".join(str(x) for x in obj)
        return str(obj)
    except Exception:  # noqa: BLE001
        return "unknown"


def check_dependency(
    display_name: str,
    import_name: str,
    version_attr: str | None,
) -> CheckResult:
    """Check whether a single dependency is importable and report its version."""
    t0 = time.perf_counter()
    try:
        module = importlib.import_module(import_name)
        version = _get_version(module, version_attr)
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name=f"dep_{display_name}",
            status="pass",
            detail=f"{display_name} {version}",
            elapsed_ms=elapsed,
            data={
                "name": display_name,
                "import": import_name,
                "importable": True,
                "version": version,
            },
        )
    except ImportError as exc:
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name=f"dep_{display_name}",
            status="warn",
            detail=f"{display_name} not found: {exc}",
            elapsed_ms=elapsed,
            data={
                "name": display_name,
                "import": import_name,
                "importable": False,
                "error": str(exc),
            },
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - t0) * 1000
        return CheckResult(
            name=f"dep_{display_name}",
            status="warn",
            detail=f"{display_name} import error: {exc}",
            elapsed_ms=elapsed,
            data={
                "name": display_name,
                "import": import_name,
                "importable": False,
                "error": str(exc),
            },
        )


def run_dependency_checks() -> list[CheckResult]:
    """Check all runtime dependencies and return a list of :class:`CheckResult`."""
    return [
        check_dependency(name, imp, ver)
        for name, imp, ver in _RUNTIME_DEPS
    ]
