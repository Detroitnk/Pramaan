"""Integrity Validation layer for the Export Engine v2.

Ensures that the drafted binary file matches the cryptographic manifest
before it is permanently embedded into the file. Never embed a bad manifest.
"""
import logging
from typing import Any

import json

logger = logging.getLogger(__name__)


class IntegrityValidator:
    """Validates that the rendered output metrics match the manifest exactly."""

    @classmethod
    def assert_integrity(
        cls,
        rendered_file_count: int,
        rendered_hash_count: int,
        manifest_dict: dict[str, Any]
    ) -> None:
        """Validate rendered counts against the manifest source of truth.

        The manifest is the complete record of the acquisition attempt: every
        discovered file appears, including files that were discovered but not
        acquired (e.g. ``ACCESS_DENIED``, ``LOCKED``, ``NOT_FOUND``). Such an
        unacquired file is a valid forensic state, **not** an integrity error:
        it carries an empty ``hashes`` map, so it counts as one *file* but
        contributes zero *hashes* -- exactly matching how the renderer emits its
        FileCard (one card, no hash rows). The equality checks below therefore
        still hold for mixed manifests; only a genuine pipeline inconsistency
        (a file or hash present on one side but not the other) fails.

        Args:
            rendered_file_count: Number of FileCard blocks rendered.
            rendered_hash_count: Number of total hashes rendered.
            manifest_dict: The original manifest dictionary.

        Raises:
            ExportError: If the counts do not perfectly align.
        """
        manifest_files = manifest_dict.get("files", [])
        manifest_file_count = len(manifest_files)

        manifest_hash_count = 0
        for f in manifest_files:
            manifest_hash_count += len(f.get("hashes", {}))

        if rendered_file_count != manifest_file_count:
            raise ValueError(
                f"Integrity Violation: Rendered file count ({rendered_file_count}) "
                f"does not match manifest file count ({manifest_file_count})."
            )

        if rendered_hash_count != manifest_hash_count:
            raise ValueError(
                f"Integrity Violation: Rendered hash count ({rendered_hash_count}) "
                f"does not match manifest hash count ({manifest_hash_count})."
            )

        logger.info(
            "Integrity Validation Passed: %d files and %d hashes match the manifest.",
            rendered_file_count, rendered_hash_count
        )
