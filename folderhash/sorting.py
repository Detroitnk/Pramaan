"""Result sorting for FolderHash CLI.

Provides post-scan sorting of :class:`~folderhash.models.HashResult` lists
by name, path, size, or modification time.  When no sort key is specified,
scan order is preserved (stable behavior).
"""

from __future__ import annotations

import os
from typing import Sequence

from folderhash.models import HashResult

#: Valid sort key names.
VALID_SORT_KEYS = ("name", "path", "size", "modified")


def sort_results(
    results: Sequence[HashResult], key: str | None
) -> list[HashResult]:
    """Sort *results* by the given *key*.

    Args:
        results: Hash results to sort.
        key: One of ``"name"``, ``"path"``, ``"size"``, ``"modified"``,
            or ``None`` for no sorting (original order preserved).

    Returns:
        A new sorted list (the input is not mutated).

    Raises:
        ValueError: If *key* is not a recognized sort key.
    """
    if key is None:
        return list(results)

    key_lower = key.lower()
    if key_lower not in VALID_SORT_KEYS:
        raise ValueError(
            f"Unknown sort key: '{key}'. "
            f"Valid keys: {', '.join(VALID_SORT_KEYS)}"
        )

    if key_lower == "name":
        return sorted(results, key=lambda r: r.record.relative_path.name.lower())
    elif key_lower == "path":
        return sorted(results, key=lambda r: r.record.relative_path.as_posix().lower())
    elif key_lower == "size":
        return sorted(results, key=lambda r: r.record.size or 0)
    elif key_lower == "modified":
        return sorted(results, key=lambda r: _get_mtime(r))
    else:  # pragma: no cover
        return list(results)


def _get_mtime(result: HashResult) -> float:
    """Return the file's modification time, or 0.0 on error."""
    try:
        return os.path.getmtime(result.record.path)
    except OSError:
        return 0.0
