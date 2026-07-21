"""Acquisition reporting helpers (Phase 1F).

Purpose:
    Derive the forensic acquisition view (an :class:`AcquisitionSummary`, a
    per-state breakdown, and an aggregated human-readable warning) from a
    completed scan's ``HashResult`` stream, so the desktop UI and exports can
    surface *already-computed* acquisition information without recalculating
    totals in each widget.

Why derive from ``HashResult``:
    The live scan pipeline flows through the compatibility bridge and stores
    ``folderhash.models.HashResult`` objects on the session (each carrying the
    Phase 1E ``acquisition_status`` for non-hashed forensic states). This module
    reconstructs the forensic summary from those results. It does **not** modify
    the frozen ``AcquisitionResult`` / ``AcquisitionSummary`` models or the
    reader/bridge — it only reads what the pipeline already produced.

Backward compatibility:
    A ``HashResult`` predating Phase 1E has no ``acquisition_status`` (attribute
    access falls back to ``None``); such a non-hashed result is reported under
    the generic ``hash_failed`` bucket only if it is an error, otherwise it maps
    cleanly. Nothing here requires a migration.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from folderhash.models import FileStatus as LegacyFileStatus, HashResult

from app.models.acquisition import AcquisitionSummary
from app.models.status import FileStatus as AcquisitionFileStatus

#: Human-readable labels for each forensic acquisition state, for warnings.
_STATE_LABELS: dict[AcquisitionFileStatus, str] = {
    AcquisitionFileStatus.ACCESS_DENIED: "Access Denied",
    AcquisitionFileStatus.LOCKED: "Locked",
    AcquisitionFileStatus.NOT_FOUND: "Missing",
    AcquisitionFileStatus.HASH_FAILED: "Read Error",
    AcquisitionFileStatus.UNSUPPORTED: "Unsupported",
    AcquisitionFileStatus.PARTIAL: "Partial",
}

#: Order used when listing reasons in an aggregated warning.
_WARNING_ORDER: tuple[AcquisitionFileStatus, ...] = (
    AcquisitionFileStatus.ACCESS_DENIED,
    AcquisitionFileStatus.LOCKED,
    AcquisitionFileStatus.NOT_FOUND,
    AcquisitionFileStatus.HASH_FAILED,
    AcquisitionFileStatus.UNSUPPORTED,
    AcquisitionFileStatus.PARTIAL,
)

#: States for which elevating privileges is likely to help.
_RETRY_STATES = frozenset(
    {AcquisitionFileStatus.ACCESS_DENIED, AcquisitionFileStatus.LOCKED}
)


def _acquisition_state(result: HashResult) -> AcquisitionFileStatus:
    """Resolve one ``HashResult`` to its forensic acquisition state.

    A successfully hashed file is ``ACQUIRED``. Otherwise the Phase 1E
    ``acquisition_status`` string (when present) selects the specific state;
    absent that, a non-hashed result falls back to ``HASH_FAILED`` (the generic
    "could not acquire" bucket), which keeps pre-1E results classifiable.
    """
    if result.status is LegacyFileStatus.HASHED:
        return AcquisitionFileStatus.ACQUIRED

    raw = getattr(result, "acquisition_status", None)
    if raw:
        try:
            return AcquisitionFileStatus(raw)
        except ValueError:
            pass
    return AcquisitionFileStatus.HASH_FAILED


def acquisition_breakdown(
    results: Iterable[HashResult],
) -> dict[AcquisitionFileStatus, int]:
    """Count results per forensic acquisition state.

    Returns a dict keyed by every :class:`AcquisitionFileStatus`, with zero for
    states that did not occur (stable keys simplify downstream formatting).
    """
    counts: dict[AcquisitionFileStatus, int] = {s: 0 for s in AcquisitionFileStatus}
    for result in results:
        counts[_acquisition_state(result)] += 1
    return counts


def summarize_hash_results(
    results: Sequence[HashResult],
    *,
    total_discovered: int | None = None,
    administrator_mode: bool = False,
    primary_reader_used: str = "StandardReader",
) -> AcquisitionSummary:
    """Build an :class:`AcquisitionSummary` from a session's hash results.

    Args:
        results: The per-file ``HashResult`` objects collected during the scan.
        total_discovered: Files discovered by the enumerator. Defaults to the
            number of results (every discovered file yields one result).
        administrator_mode: Whether the process ran elevated.
        primary_reader_used: Reader that produced the results (the desktop scan
            path uses ``StandardReader`` via ``ReaderHashEngine``).

    Returns:
        An immutable :class:`AcquisitionSummary`. ``total_acquired`` counts
        successfully-read files (equated with hashed here, since the desktop
        pipeline hashes every acquired file), and ``retry_recommended`` is set
        when any file is in a state elevation could resolve.
    """
    counts = acquisition_breakdown(results)
    total = len(results) if total_discovered is None else total_discovered

    hashed = counts[AcquisitionFileStatus.ACQUIRED]
    access_denied = counts[AcquisitionFileStatus.ACCESS_DENIED]
    locked = counts[AcquisitionFileStatus.LOCKED]
    missing = counts[AcquisitionFileStatus.NOT_FOUND]

    retry_recommended = (access_denied + locked) > 0

    return AcquisitionSummary(
        total_discovered=total,
        total_acquired=hashed,
        total_hashed=hashed,
        total_access_denied=access_denied,
        total_locked=locked,
        total_missing=missing,
        primary_reader_used=primary_reader_used,
        administrator_mode=administrator_mode,
        retry_recommended=retry_recommended,
    )


def evidence_completeness(summary: AcquisitionSummary) -> float:
    """Percentage of discovered files that were successfully hashed (0-100).

    Returns ``100.0`` when nothing was discovered (an empty scan is trivially
    complete), avoiding a division by zero.
    """
    if summary.total_discovered <= 0:
        return 100.0
    return round(summary.total_hashed / summary.total_discovered * 100, 1)


def total_unacquired(summary: AcquisitionSummary) -> int:
    """Number of discovered files that were not successfully hashed."""
    return max(0, summary.total_discovered - summary.total_hashed)


def build_acquisition_warning(results: Sequence[HashResult]) -> str | None:
    """Build a single aggregated post-scan warning, or ``None`` if not needed.

    Returns ``None`` when every discovered file was acquired (so a clean scan
    shows no warning at all). Otherwise returns one consolidated message
    enumerating how many files fell into each non-acquired state, e.g.::

        3 files could not be fully acquired.
        Reasons:
        • 2 Access Denied
        • 1 Locked
        Some evidence may require Administrator privileges.

    This is intentionally one aggregated string — never one message per file.
    """
    counts = acquisition_breakdown(results)
    unacquired = {
        state: n
        for state, n in counts.items()
        if state is not AcquisitionFileStatus.ACQUIRED and n > 0
    }
    if not unacquired:
        return None

    total = sum(unacquired.values())
    lines = [
        f"{total} file{'s' if total != 1 else ''} could not be fully acquired.",
        "Reasons:",
    ]
    for state in _WARNING_ORDER:
        n = unacquired.get(state, 0)
        if n:
            lines.append(f"• {n} {_STATE_LABELS[state]}")

    if any(state in _RETRY_STATES for state in unacquired):
        lines.append("Some evidence may require Administrator privileges.")

    return "\n".join(lines)
