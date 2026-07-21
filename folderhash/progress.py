"""Lightweight progress bar for FolderHash CLI.

Uses only the standard library.  Automatically disables itself when stderr
is not connected to a TTY (i.e., when output is redirected or piped),
and when quiet mode is active.
"""

from __future__ import annotations

import shutil
import sys


class ProgressBar:
    """A simple terminal progress bar written to stderr.

    Updates are in-place (carriage return) so they don't pollute stdout.
    """

    def __init__(self, total: int, bar_width: int | None = None) -> None:
        self._total = max(total, 1)
        self._current = 0
        self._bar_width = bar_width or min(
            40, shutil.get_terminal_size((80, 24)).columns - 40
        )

    def update(self, current: int, filename: str = "") -> None:
        """Redraw the progress bar at position *current*."""
        self._current = current
        fraction = current / self._total
        filled = int(self._bar_width * fraction)
        bar = "█" * filled + "░" * (self._bar_width - filled)
        pct = fraction * 100

        # Truncate filename to fit.
        max_name = 25
        if len(filename) > max_name:
            filename = "…" + filename[-(max_name - 1) :]

        line = f"\r  [{bar}] {pct:5.1f}%  {filename}"
        # Pad to clear previous longer lines.
        term_width = shutil.get_terminal_size((80, 24)).columns
        line = line[: term_width - 1].ljust(term_width - 1)
        sys.stderr.write(line)
        sys.stderr.flush()

    def finish(self) -> None:
        """Clear the progress bar line."""
        term_width = shutil.get_terminal_size((80, 24)).columns
        sys.stderr.write("\r" + " " * (term_width - 1) + "\r")
        sys.stderr.flush()


class NullProgressBar:
    """A no-op progress bar for quiet mode or non-TTY output."""

    def __init__(self, total: int = 0, **kwargs: object) -> None:
        pass

    def update(self, current: int, filename: str = "") -> None:
        pass

    def finish(self) -> None:
        pass


def create_progress_bar(
    total: int, *, quiet: bool = False
) -> ProgressBar | NullProgressBar:
    """Factory that returns a real or null progress bar.

    Returns a :class:`NullProgressBar` when:
    - *quiet* is ``True``
    - stderr is not a TTY (output is redirected)

    Args:
        total: Total number of items to process.
        quiet: Whether quiet mode is active.
    """
    if quiet or not sys.stderr.isatty():
        return NullProgressBar(total)
    return ProgressBar(total)
