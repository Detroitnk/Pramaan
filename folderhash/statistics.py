"""Performance statistics collection and reporting for FolderHash CLI.

Collects per-file timing and size data during a scan, then formats a
summary of throughput metrics.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from folderhash.config import SEPARATOR_WIDTH
from folderhash.utils import format_size


@dataclass(frozen=True)
class FilePerfRecord:
    """Timing data for a single hashed file."""

    relative_path: str
    size: int
    elapsed_seconds: float


class PerfCollector:
    """Accumulates per-file performance data during a scan."""

    def __init__(self) -> None:
        self._records: list[FilePerfRecord] = []

    def start(self) -> float:
        """Return the current high-resolution timestamp."""
        return time.perf_counter()

    def record(
        self, relative_path: str, size: int, started: float
    ) -> None:
        """Record timing for one file.

        Args:
            relative_path: Display path of the file.
            size: File size in bytes.
            started: Timestamp returned by :meth:`start`.
        """
        elapsed = time.perf_counter() - started
        self._records.append(
            FilePerfRecord(
                relative_path=relative_path,
                size=size,
                elapsed_seconds=elapsed,
            )
        )

    @property
    def records(self) -> list[FilePerfRecord]:
        """All recorded file performance entries."""
        return list(self._records)

    @property
    def total_bytes(self) -> int:
        """Total bytes processed."""
        return sum(r.size for r in self._records)

    @property
    def total_seconds(self) -> float:
        """Total hashing time (sum of per-file times)."""
        return sum(r.elapsed_seconds for r in self._records)

    @property
    def file_count(self) -> int:
        """Number of files recorded."""
        return len(self._records)


class PerfReporter:
    """Formats and prints performance statistics."""

    def __init__(self, emit: callable = print) -> None:
        self._emit = emit

    def report(self, collector: PerfCollector) -> None:
        """Print the performance summary.

        Args:
            collector: A :class:`PerfCollector` with accumulated data.
        """
        separator = "-" * SEPARATOR_WIDTH

        self._emit("")
        self._emit("Performance Statistics")
        self._emit(separator)

        total_bytes = collector.total_bytes
        total_seconds = collector.total_seconds
        file_count = collector.file_count

        total_mb = total_bytes / (1024 * 1024)
        avg_mbs = total_mb / total_seconds if total_seconds > 0 else 0.0
        files_per_sec = file_count / total_seconds if total_seconds > 0 else 0.0

        self._emit(f"Total data processed : {format_size(total_bytes)}")
        self._emit(f"Total hashing time   : {total_seconds:.4f} s")
        self._emit(f"Average throughput   : {avg_mbs:.2f} MB/s")
        self._emit(f"Files per second     : {files_per_sec:.1f}")
        self._emit(f"Files hashed         : {file_count}")

        # Per-file breakdown (top 10 slowest).
        if collector.records:
            self._emit("")
            self._emit("Slowest files:")
            slowest = sorted(
                collector.records,
                key=lambda r: r.elapsed_seconds,
                reverse=True,
            )[:10]
            for rec in slowest:
                size_str = format_size(rec.size)
                self._emit(
                    f"  {rec.elapsed_seconds:.4f}s  "
                    f"{size_str:>10s}  {rec.relative_path}"
                )

        self._emit(separator)
