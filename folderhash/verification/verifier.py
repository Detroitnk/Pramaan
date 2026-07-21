"""Integrity verification engine for FolderHash CLI.

Compares current file hashes against a previously generated manifest,
detecting missing files, modified files, new files, and hash mismatches.
The original manifest is never modified.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from folderhash.algorithms import HashAlgorithm, HashRegistry, build_default_registry
from folderhash.hasher import hash_path


class FileVerifyStatus(Enum):
    """Outcome of verifying a single file against the manifest."""

    OK = "ok"
    MISSING = "missing"
    MODIFIED = "modified"
    HASH_MISMATCH = "hash_mismatch"
    NEW = "new"
    ERROR = "error"


@dataclass(frozen=True)
class FileVerifyResult:
    """Verification result for a single file.

    Attributes:
        path: Relative path from the manifest.
        status: Verification outcome.
        details: Human-readable explanation for non-OK statuses.
        expected_hashes: Hashes from the manifest (empty for NEW files).
        actual_hashes: Hashes computed now (empty for MISSING files).
    """

    path: str
    status: FileVerifyStatus
    details: str = ""
    expected_hashes: dict[str, str] = field(default_factory=dict)
    actual_hashes: dict[str, str] = field(default_factory=dict)


@dataclass
class VerificationReport:
    """Aggregate results of verifying an entire manifest.

    Attributes:
        root: The directory verified.
        total_files: Total files checked (manifest + new).
        ok: Files that passed verification.
        missing: Files in the manifest but absent from disk.
        modified: Files whose size or modification time changed.
        hash_mismatches: Files whose hashes differ from the manifest.
        new_files: Files on disk but not in the manifest.
        errors: Files that could not be read during verification.
        results: Individual per-file results.
    """

    root: str = ""
    total_files: int = 0
    ok: int = 0
    missing: int = 0
    modified: int = 0
    hash_mismatches: int = 0
    new_files: int = 0
    errors: int = 0
    results: list[FileVerifyResult] = field(default_factory=list)


class ManifestVerifier:
    """Verifies file integrity against a manifest.

    Args:
        registry: Hash algorithm registry.  Defaults to the standard set.
    """

    def __init__(self, registry: HashRegistry | None = None) -> None:
        self._registry = registry or build_default_registry()

    def verify(self, manifest: dict[str, Any]) -> VerificationReport:
        """Compare current disk state against *manifest*.

        The manifest dict must have been loaded (and validated) by
        :class:`~folderhash.manifest.ManifestLoader`.

        Args:
            manifest: The parsed manifest dictionary.

        Returns:
            A :class:`VerificationReport` summarizing the comparison.
        """
        root = Path(manifest["root"])
        algo_names: list[str] = manifest["algorithms"]
        algorithms = self._resolve_algorithms(algo_names)
        manifest_files: list[dict[str, Any]] = manifest["files"]

        report = VerificationReport(root=str(root))

        # Track which relative paths are in the manifest so we can detect
        # new files afterward.
        manifest_paths: set[str] = set()

        for entry in manifest_files:
            rel_path = entry["path"]
            manifest_paths.add(rel_path)
            full_path = root / rel_path

            result = self._verify_entry(entry, full_path, algorithms)
            report.results.append(result)
            self._count(report, result.status)

        # Detect new files not in the manifest.
        if root.is_dir():
            for disk_path in self._walk_files(root):
                rel = disk_path.relative_to(root).as_posix()
                if rel not in manifest_paths:
                    report.results.append(
                        FileVerifyResult(
                            path=rel,
                            status=FileVerifyStatus.NEW,
                            details="File not present in manifest",
                        )
                    )
                    report.new_files += 1

        report.total_files = len(report.results)
        return report

    def _verify_entry(
        self,
        entry: dict[str, Any],
        full_path: Path,
        algorithms: list[HashAlgorithm],
        ignore_timestamps: bool = False,
    ) -> FileVerifyResult:
        """Verify a single manifest entry against disk."""
        rel_path = entry["path"]
        expected_hashes = entry.get("hashes", {})

        if not full_path.exists():
            return FileVerifyResult(
                path=rel_path,
                status=FileVerifyStatus.MISSING,
                details="File no longer exists on disk",
                expected_hashes=expected_hashes,
            )

        # Check size and modification time for quick modification detection.
        expected_size = entry.get("size")
        expected_modified = entry.get("modified")
        try:
            stat = full_path.stat()
            actual_size = stat.st_size
            import os
            from datetime import datetime, timezone
            try:
                actual_modified = datetime.fromtimestamp(os.path.getmtime(full_path), tz=timezone.utc).isoformat()
            except OSError:
                actual_modified = None
        except OSError as exc:
            return FileVerifyResult(
                path=rel_path,
                status=FileVerifyStatus.ERROR,
                details=str(exc),
                expected_hashes=expected_hashes,
            )

        # Hash the file with the same algorithms used in the manifest.
        try:
            actual_hashes = hash_path(full_path, algorithms)
        except OSError as exc:
            return FileVerifyResult(
                path=rel_path,
                status=FileVerifyStatus.ERROR,
                details=f"Could not hash: {exc}",
                expected_hashes=expected_hashes,
            )

        # Compare hashes.
        mismatched: list[str] = []
        for algo_name, expected_digest in expected_hashes.items():
            actual_digest = actual_hashes.get(algo_name, "")
            if actual_digest != expected_digest:
                mismatched.append(algo_name)

        if mismatched:
            return FileVerifyResult(
                path=rel_path,
                status=FileVerifyStatus.HASH_MISMATCH,
                details=f"Hash mismatch for: {', '.join(mismatched)}",
                expected_hashes=expected_hashes,
                actual_hashes=actual_hashes,
            )

        # Size change without hash change is unusual but possible (sparse files);
        # report as modified.
        if expected_size is not None and actual_size != expected_size:
            return FileVerifyResult(
                path=rel_path,
                status=FileVerifyStatus.MODIFIED,
                details=f"Size changed: {expected_size} → {actual_size}",
                expected_hashes=expected_hashes,
                actual_hashes=actual_hashes,
            )
            
        # Timestamp change without hash change
        if not ignore_timestamps and expected_modified is not None and actual_modified is not None:
            # We can allow minor differences, but here we just do a string comparison or strict equality.
            # To be safe with precision, we can slice off microseconds, or just rely on what's there.
            if actual_modified != expected_modified:
                return FileVerifyResult(
                    path=rel_path,
                    status=FileVerifyStatus.MODIFIED,
                    details=f"Timestamp changed: {expected_modified} → {actual_modified}",
                    expected_hashes=expected_hashes,
                    actual_hashes=actual_hashes,
                )

        return FileVerifyResult(
            path=rel_path,
            status=FileVerifyStatus.OK,
            expected_hashes=expected_hashes,
            actual_hashes=actual_hashes,
        )

    def _resolve_algorithms(
        self, algo_names: list[str]
    ) -> list[HashAlgorithm]:
        """Map algorithm names from the manifest to registry entries."""
        resolved: list[HashAlgorithm] = []
        for name in algo_names:
            try:
                resolved.append(self._registry.get(name))
            except Exception:
                # If the algorithm is unknown, skip it rather than aborting
                # the whole verification.
                pass
        return resolved

    @staticmethod
    def _walk_files(root: Path) -> list[Path]:
        """Return all regular files under *root*, sorted for determinism."""
        files: list[Path] = []
        for dirpath, _dirnames, filenames in os.walk(root):
            for fn in sorted(filenames):
                files.append(Path(dirpath) / fn)
        files.sort()
        return files

    @staticmethod
    def _count(report: VerificationReport, status: FileVerifyStatus) -> None:
        """Increment the appropriate counter on *report*."""
        if status is FileVerifyStatus.OK:
            report.ok += 1
        elif status is FileVerifyStatus.MISSING:
            report.missing += 1
        elif status is FileVerifyStatus.MODIFIED:
            report.modified += 1
        elif status is FileVerifyStatus.HASH_MISMATCH:
            report.hash_mismatches += 1
        elif status is FileVerifyStatus.ERROR:
            report.errors += 1
