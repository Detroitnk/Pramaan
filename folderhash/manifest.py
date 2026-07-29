"""Manifest generation and loading for FolderHash CLI.

A manifest is a JSON file recording every file's path, size, modification
time, and hash digests.  Manifests are generated alongside a normal scan
and later consumed by the verification system.

The format is versioned so future changes remain backward-compatible.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from folderhash.config import APP_NAME, CLI_VERSION, PRODUCT_NAME
from folderhash.models import FileStatus, HashResult

#: Current manifest schema version.
MANIFEST_VERSION = 1


class ManifestGenerator:
    """Writes a hash manifest to disk."""

    def generate_dict(
        self,
        results: Sequence[HashResult],
        root: Path,
        algorithm_names: list[str],
        author: str = "",
        include_all_statuses: bool = False,
    ) -> dict[str, Any]:
        """Generate the dictionary representation of a manifest.

        Args:
            results: Hash results from a scan.
            root: The scanned directory root.
            algorithm_names: Ordered list of algorithm display names used.
            author: Optional author name embedded in the manifest (SET-003).
            include_all_statuses: When ``False`` (default) only successfully
                hashed files are written -- the historical "clean baseline"
                contract relied on by the CLI ``evidence`` command. When
                ``True`` **every** result is written with an explicit
                ``status`` field and its (possibly empty) ``hashes`` map, so
                the manifest represents the complete acquisition attempt: no
                discovered file is omitted. This is the forensic-completeness
                mode used by the desktop Evidence Acquisition pipeline (a file
                blocked by permissions is recorded as an unhashed entry rather
                than silently dropped). Schema-additive: the extra ``status``
                key is optional and ignored by the existing verifier.
        """
        files: list[dict[str, Any]] = []
        for result in results:
            if not include_all_statuses and result.status is not FileStatus.HASHED:
                continue
            entry: dict[str, Any] = {
                "path": result.record.relative_path.as_posix(),
                "size": result.record.size,
                "modified": self._get_mtime_iso(result.record.path),
                "hashes": dict(result.digests),
            }
            if include_all_statuses:
                # Record the forensic outcome so downstream consumers can
                # distinguish a genuinely-hashed file from one that was
                # discovered but not acquired. Prefer the finer-grained
                # acquisition state (e.g. ACCESS_DENIED / LOCKED) when the
                # Evidence Acquisition Layer supplied one, falling back to the
                # legacy status otherwise.
                entry["status"] = getattr(
                    result, "display_status", result.status.value
                )
            files.append(entry)

        doc: dict[str, Any] = {
            "manifest_version": MANIFEST_VERSION,
            "tool": PRODUCT_NAME,
            "tool_version": CLI_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "root": str(root),
            "algorithms": algorithm_names,
            "files": files,
        }
        if author:
            doc["author"] = author
        return doc

    def generate(
        self,
        results: Sequence[HashResult],
        root: Path,
        algorithm_names: list[str],
        output_path: Path,
    ) -> None:
        """Generate a manifest file at *output_path*.

        Only successfully hashed files are included.  Files that errored or
        were skipped are omitted so the manifest is a clean baseline.

        Args:
            results: Hash results from a scan.
            root: The scanned directory root.
            algorithm_names: Ordered list of algorithm display names used.
            output_path: Destination path for the manifest JSON.
        """
        doc = self.generate_dict(results, root, algorithm_names)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(doc, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _get_mtime_iso(path: Path) -> str | None:
        """Return the file's last-modified time as an ISO 8601 string."""
        try:
            mtime = os.path.getmtime(path)
            return datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()
        except OSError:
            return None


class ManifestModel:
    """Represents a validated and migrated hash manifest."""
    def __init__(
        self,
        manifest_version: int,
        tool: str,
        tool_version: str,
        generated_at: str,
        root: str,
        algorithms: list[str],
        files: list[dict[str, Any]],
    ) -> None:
        self.manifest_version = manifest_version
        self.tool = tool
        self.tool_version = tool_version
        self.generated_at = generated_at
        self.root = root
        self.algorithms = algorithms
        self.files = files


class ManifestValidator:
    """Validates manifest schema and compatibility."""

    @classmethod
    def validate(cls, doc: dict[str, Any]) -> None:
        """Validate the manifest document structure.
        
        Raises:
            ValidationError: If the schema is invalid.
            CompatibilityError: If the version is too new.
        """
        from folderhash.exceptions import ValidationError, CompatibilityError

        if not isinstance(doc, dict):
            raise ValidationError("Manifest", "Document must be a JSON object")

        version = doc.get("manifest_version")
        if version is None:
            raise ValidationError("Manifest", "Missing 'manifest_version'")
        if not isinstance(version, int):
            raise ValidationError("Manifest", "'manifest_version' must be an integer")
            
        if version > MANIFEST_VERSION:
            raise CompatibilityError(
                "Manifest", 
                f"Version {version} is newer than supported version {MANIFEST_VERSION}"
            )

        required_keys = ["root", "algorithms", "files"]
        for key in required_keys:
            if key not in doc:
                raise ValidationError("Manifest", f"Missing required key: '{key}'")
            if key == "files" and not isinstance(doc["files"], list):
                raise ValidationError("Manifest", "'files' must be a JSON array")


class ManifestLoader:
    """Reads, validates, and migrates a hash manifest from disk."""

    def load(self, path: Path) -> ManifestModel:
        """Load and validate a manifest file.

        Args:
            path: Path to the manifest JSON file.

        Returns:
            The parsed and validated ManifestModel.

        Raises:
            ManifestError: If the manifest does not exist or is malformed.
            ValidationError: If the schema is invalid.
            CompatibilityError: If the version is unsupported.
        """
        from folderhash.exceptions import ManifestError

        if not path.exists():
            raise ManifestError(str(path), "File not found")

        try:
            text = path.read_text(encoding="utf-8")
            doc = json.loads(text)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ManifestError(str(path), f"Invalid JSON encoding: {exc}") from exc

        # 1. Validation
        ManifestValidator.validate(doc)

        # 2. Migration (None needed yet as we only have MANIFEST_VERSION = 1)
        # If version == 0, we would do: doc = MigrationLayer.migrate_v0_to_v1(doc)

        # 3. Model construction
        return self._build_model(doc)

    def load_from_bytes(self, data: bytes) -> ManifestModel:
        """Load and validate a manifest from raw bytes.

        This supports extracting manifests embedded inside PDF/DOCX report
        files without requiring a temporary file on disk.

        Args:
            data: UTF-8 encoded JSON bytes containing a manifest document.

        Returns:
            The parsed and validated ManifestModel.

        Raises:
            ManifestError: If the bytes cannot be decoded or parsed as JSON.
            ValidationError: If the schema is invalid.
            CompatibilityError: If the version is unsupported.
        """
        from folderhash.exceptions import ManifestError

        try:
            text = data.decode("utf-8")
            doc = json.loads(text)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ManifestError("<embedded>", f"Invalid manifest data: {exc}") from exc

        ManifestValidator.validate(doc)
        return self._build_model(doc)

    @staticmethod
    def _build_model(doc: dict[str, Any]) -> ManifestModel:
        """Construct a ManifestModel from a validated document dict."""
        return ManifestModel(
            manifest_version=doc["manifest_version"],
            tool=doc.get("tool", "unknown"),
            tool_version=doc.get("tool_version", "0.0.0"),
            generated_at=doc.get("generated_at", ""),
            root=doc["root"],
            algorithms=doc["algorithms"],
            files=doc["files"]
        )
