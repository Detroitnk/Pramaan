"""Recursive directory traversal for FolderHash CLI.

The scanner walks a directory tree of unlimited depth and yields
:class:`~folderhash.models.FileRecord` objects for every regular file found.
It never raises for individual unreadable entries; problems are reported
through the ``on_error`` callback and traversal continues.

Symbolic links to directories are not followed, which prevents infinite
recursion through link loops. Broken symlinks are reported as errors and
skipped.
"""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from typing import Callable, Iterator

from folderhash.exceptions import InvalidTargetError
from folderhash.models import FileRecord

#: Callback invoked as ``on_error(path, reason)`` for entries that cannot
#: be scanned. Traversal always continues afterwards.
ErrorCallback = Callable[[Path, str], None]


class FolderScanner:
    """Recursively discovers files under a root directory.

    Attributes:
        root: The directory being scanned (resolved to an absolute path).
        folders_scanned: Number of directories visited so far.
    """

    def __init__(
        self,
        root: Path,
        on_error: ErrorCallback | None = None,
        exclude_patterns: list[str] | None = None,
        follow_symlinks: bool = False,
        scan_hidden_files: bool = True,
        max_file_size: int = 0,
    ) -> None:
        """Initialize the scanner.

        Args:
            root: Directory to scan.
            on_error: Optional callback for unreadable entries.
            exclude_patterns: Optional list of glob patterns (e.g.
                ``["*.tmp", "node_modules"]``).  Matched entries are
                silently skipped.  ``None`` means no filtering.
            follow_symlinks: Whether to traverse directory symlinks.
            scan_hidden_files: Whether to process hidden files/directories.
            max_file_size: Skip files larger than this (bytes). 0 means no limit.

        Raises:
            InvalidTargetError: If ``root`` does not exist or is not a
                directory.
        """
        if not root.exists():
            raise InvalidTargetError(f"Path does not exist: {root}")
        if not root.is_dir():
            raise InvalidTargetError(f"Path is not a directory: {root}")
        self.root = root.resolve()
        self.folders_scanned = 0
        self._on_error = on_error or (lambda path, reason: None)
        self._exclude_patterns: list[str] = exclude_patterns or []
        self._follow_symlinks = follow_symlinks
        self._scan_hidden_files = scan_hidden_files
        self._max_file_size = max_file_size
        self._visited_inodes: set[tuple[int, int]] = set()

    def _is_hidden(self, entry: os.DirEntry[str]) -> bool:
        if entry.name.startswith("."):
            return True
        try:
            st = entry.stat(follow_symlinks=False)
            if hasattr(st, "st_file_attributes"):
                import stat
                if st.st_file_attributes & stat.FILE_ATTRIBUTE_HIDDEN:
                    return True
        except OSError:
            pass
        return False

    def scan(self) -> Iterator[FileRecord]:
        """Yield a :class:`FileRecord` for every regular file under the root.

        Directories are traversed depth-first with deterministic (sorted)
        ordering so output is stable across runs and platforms. Entries
        that cannot be accessed are reported via ``on_error`` and skipped.
        """
        yield from self._scan_directory(self.root)

    def _scan_directory(self, directory: Path) -> Iterator[FileRecord]:
        """Scan one directory, recursing into subdirectories."""
        self.folders_scanned += 1
        
        if self._follow_symlinks:
            try:
                st = directory.stat()
                inode = (st.st_dev, st.st_ino)
                if inode in self._visited_inodes:
                    return
                self._visited_inodes.add(inode)
            except OSError:
                pass

        try:
            entries = sorted(os.scandir(directory), key=lambda e: e.name)
        except OSError as exc:
            self._on_error(directory, _describe_os_error(exc))
            return

        for entry in entries:
            if not self._scan_hidden_files and self._is_hidden(entry):
                continue
                
            entry_path = Path(entry.path)
            if self._is_excluded(entry.name, entry_path):
                continue
            try:
                is_dir = entry.is_dir(follow_symlinks=self._follow_symlinks)
                is_file = entry.is_file(follow_symlinks=self._follow_symlinks)
                is_symlink = entry.is_symlink()
                
                if is_dir:
                    if is_symlink and not self._follow_symlinks:
                        if not entry_path.exists():
                            self._on_error(entry_path, "Broken symbolic link")
                    else:
                        yield from self._scan_directory(entry_path)
                elif is_file:
                    record = self._make_record(entry_path, entry)
                    if self._max_file_size > 0 and record.size is not None and record.size > self._max_file_size:
                        continue
                    yield record
                elif is_symlink:
                    # Broken or un-followed symlink
                    if not entry_path.exists():
                        self._on_error(entry_path, "Broken symbolic link")
            except OSError as exc:
                self._on_error(entry_path, _describe_os_error(exc))

    def _is_excluded(self, name: str, path: Path) -> bool:
        """Return ``True`` if *name* or relative path matches any exclude pattern."""
        if not self._exclude_patterns:
            return False
        relative = path.relative_to(self.root).as_posix()
        for pattern in self._exclude_patterns:
            if fnmatch.fnmatch(name, pattern):
                return True
            if fnmatch.fnmatch(relative, pattern):
                return True
        return False

    def _make_record(self, path: Path, entry: os.DirEntry[str]) -> FileRecord:
        """Build a :class:`FileRecord`, tolerating stat failures."""
        try:
            size: int | None = entry.stat(follow_symlinks=self._follow_symlinks).st_size
        except OSError:
            size = None
        return FileRecord(
            path=path,
            relative_path=path.relative_to(self.root),
            size=size,
        )


def _describe_os_error(exc: OSError) -> str:
    """Return a short human-readable description of an ``OSError``."""
    if isinstance(exc, PermissionError):
        return "Permission denied"
    return exc.strerror or str(exc)
