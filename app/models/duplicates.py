"""Duplicate detection models.

Represents groups of files with identical hash digests and aggregate statistics.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from folderhash.models import HashResult


@dataclass(frozen=True)
class DuplicateGroup:
    """A group of files sharing the same primary hash digest.

    Attributes:
        digest: The hash digest (primary algorithm) shared by all files.
        algorithm: The algorithm that produced this digest (e.g., "SHA256").
        files: List of HashResult objects for files with this digest.
        file_count: Number of files in the group.
        total_size: Total bytes consumed by all files in the group.
        wasted_space: Total bytes wasted by redundant copies (total_size - single_size).
    """

    digest: str
    algorithm: str
    files: list[HashResult] = field(default_factory=list)

    @property
    def file_count(self) -> int:
        """Number of files in this duplicate group."""
        return len(self.files)

    @property
    def total_size(self) -> int:
        """Total bytes consumed by all files (including the first copy)."""
        return sum(f.record.size or 0 for f in self.files)

    @property
    def wasted_space(self) -> int:
        """Bytes wasted by redundant copies (all copies except the first)."""
        if self.file_count <= 1:
            return 0
        single_size = self.files[0].record.size or 0
        return self.total_size - single_size


@dataclass
class DuplicateAnalysis:
    """Aggregate statistics for duplicate detection in a scan.

    Attributes:
        duplicate_groups: List of DuplicateGroup objects (only groups with 2+ files).
        duplicate_file_count: Total number of files in duplicate groups.
        duplicate_group_count: Number of groups with 2+ files.
        total_wasted_space: Total bytes wasted by redundancy.
        primary_algorithm: The algorithm used to group duplicates (e.g., "SHA256").
    """

    duplicate_groups: list[DuplicateGroup] = field(default_factory=list)
    primary_algorithm: str = "SHA256"

    @property
    def duplicate_group_count(self) -> int:
        """Number of duplicate groups."""
        return len(self.duplicate_groups)

    @property
    def duplicate_file_count(self) -> int:
        """Total number of files in duplicate groups."""
        return sum(g.file_count for g in self.duplicate_groups)

    @property
    def total_wasted_space(self) -> int:
        """Total wasted space across all duplicate groups."""
        return sum(g.wasted_space for g in self.duplicate_groups)

    def is_empty(self) -> bool:
        """Return True if there are no duplicates."""
        return len(self.duplicate_groups) == 0
