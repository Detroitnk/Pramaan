"""Semantic version parsing and comparison for the update subsystem.

Versions are compared **numerically**, component by component -- never as
strings -- so that, e.g., ``1.0.10`` is correctly newer than ``1.0.9`` (a
lexicographic compare would get this wrong). Supports the strict
``MAJOR.MINOR.PATCH`` core used throughout PRAMAAN (matching the build system's
version contract in ``pyproject.toml``), tolerating a leading ``v`` prefix as
found in GitHub tag names (``v1.2.0``).

Public helpers:
    * :func:`parse_version` -- string -> :class:`SemanticVersion`
    * :func:`compare_versions` -- ``-1 / 0 / 1`` ordering of two strings
    * :func:`is_newer` -- is the candidate strictly newer than the baseline?

This module depends only on :mod:`app.services.update.exceptions`; it has no
knowledge of HTTP, models, or configuration.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.update.exceptions import VersionParseError

#: Strict semantic-version core with an optional leading ``v`` (e.g. ``v1.2.0``).
#: Pre-release / build-metadata suffixes are intentionally not accepted: PRAMAAN
#: ships strict MAJOR.MINOR.PATCH releases (see the build system's version gate).
_VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


@dataclass(frozen=True, order=True)
class SemanticVersion:
    """An immutable, orderable ``MAJOR.MINOR.PATCH`` version.

    Ordering is derived from the numeric field tuple (``order=True`` compares
    ``major``, then ``minor``, then ``patch``), guaranteeing numeric semantics.
    """

    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


def parse_version(value: str) -> SemanticVersion:
    """Parse *value* into a :class:`SemanticVersion`.

    A single leading ``v`` (GitHub tag convention) and surrounding whitespace
    are tolerated.

    Raises:
        VersionParseError: If *value* is not a strict ``MAJOR.MINOR.PATCH``
            version (optionally ``v``-prefixed).
    """
    if not isinstance(value, str):
        raise VersionParseError(f"Version must be a string, got {type(value).__name__}")

    match = _VERSION_RE.match(value.strip())
    if not match:
        raise VersionParseError(
            f"Invalid semantic version: {value!r} (expected MAJOR.MINOR.PATCH)"
        )
    major, minor, patch = (int(part) for part in match.groups())
    return SemanticVersion(major, minor, patch)


def compare_versions(left: str, right: str) -> int:
    """Compare two version strings numerically.

    Returns:
        ``-1`` if *left* < *right*, ``0`` if equal, ``1`` if *left* > *right*.

    Raises:
        VersionParseError: If either string is not a valid semantic version.
    """
    left_version = parse_version(left)
    right_version = parse_version(right)
    if left_version < right_version:
        return -1
    if left_version > right_version:
        return 1
    return 0


def is_newer(candidate: str, baseline: str) -> bool:
    """Return ``True`` if *candidate* is strictly newer than *baseline*.

    Raises:
        VersionParseError: If either string is not a valid semantic version.
    """
    return compare_versions(candidate, baseline) > 0
