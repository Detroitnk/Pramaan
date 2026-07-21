"""CLI handler for the ``verify`` subcommand.

Loads a manifest, runs verification, and prints a clear report showing
missing, modified, new, and mismatched files.
"""

from __future__ import annotations

import sys
from pathlib import Path

from folderhash.config import EXIT_FATAL_ERROR, EXIT_PARTIAL_ERRORS, EXIT_SUCCESS, SEPARATOR_WIDTH
from folderhash.manifest import ManifestLoader
from folderhash.verification.verifier import FileVerifyStatus, ManifestVerifier


def run_verify(manifest_path: Path) -> int:
    """Execute manifest verification and print results.

    Args:
        manifest_path: Path to the manifest JSON file.

    Returns:
        An exit code: ``EXIT_SUCCESS`` when everything matches,
        ``EXIT_PARTIAL_ERRORS`` when there are discrepancies,
        ``EXIT_FATAL_ERROR`` on load failure.
    """
    loader = ManifestLoader()
    try:
        manifest = loader.load(manifest_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_FATAL_ERROR

    verifier = ManifestVerifier()
    report = verifier.verify(manifest)

    separator = "-" * SEPARATOR_WIDTH

    print()
    print(f"Verification of: {report.root}")
    print(f"Manifest: {manifest_path}")
    print(separator)

    has_issues = False

    for result in report.results:
        if result.status is FileVerifyStatus.OK:
            continue
        has_issues = True
        status_label = result.status.value.upper().replace("_", " ")
        print(f"  [{status_label}] {result.path}")
        if result.details:
            print(f"    {result.details}")
        if result.status is FileVerifyStatus.HASH_MISMATCH:
            for algo, expected in result.expected_hashes.items():
                actual = result.actual_hashes.get(algo, "N/A")
                if expected != actual:
                    print(f"    {algo}: expected {expected}")
                    print(f"    {algo}: got      {actual}")

    if not has_issues:
        print("  All files verified successfully.")

    print()
    print("Verification Summary")
    print(separator)
    print(f"Total files      : {report.total_files}")
    print(f"OK               : {report.ok}")
    print(f"Missing          : {report.missing}")
    print(f"Modified         : {report.modified}")
    print(f"Hash mismatches  : {report.hash_mismatches}")
    print(f"New files        : {report.new_files}")
    print(f"Errors           : {report.errors}")
    print(separator)

    if report.missing or report.hash_mismatches or report.errors:
        return EXIT_PARTIAL_ERRORS
    return EXIT_SUCCESS
