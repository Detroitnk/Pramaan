"""Diagnostics subsystem for Pramaan Desktop.

Provides self-diagnostic capability, system health checks, network probes,
export round-trip tests, and diagnostic ZIP generation for support.

**Isolation rule:** This package may only import from ``app.platform.paths``,
``app.constants``, ``app.services.update`` (lazily), ``app.services.export_service``
(lazily), and stdlib/psutil.  Zero imports from scan, hash, verify, or
acquisition subsystems.
"""
