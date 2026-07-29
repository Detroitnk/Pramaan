"""Command-line argument parsing for FolderHash CLI.

This module owns the argument surface only. It builds the parser and returns
parsed arguments; it performs no scanning or hashing. Keeping parsing isolated
lets future subcommands (verify, export) be added as new parsers without
disturbing the engine.

Backward compatibility: bare ``folderhash <folder>`` still works identically
to v1.1.0.  The ``evidence`` and ``verify`` subcommands are additive.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from folderhash.config import APP_NAME, CLI_VERSION, DEFAULT_CHUNK_SIZE, PRODUCT_NAME


def build_parser() -> argparse.ArgumentParser:
    """Construct the top-level argument parser."""
    parser = argparse.ArgumentParser(
        prog="folderhash",
        description=(
            f"{PRODUCT_NAME} — recursively hash every file inside a folder."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{PRODUCT_NAME} {CLI_VERSION}",
    )

    subparsers = parser.add_subparsers(dest="command")

    # ------------------------------------------------------------------
    #  Default (legacy) scan — ``folderhash <folder>``
    # ------------------------------------------------------------------
    # This is handled via the fallback path: when ``command`` is ``None``
    # we treat the first positional as a folder path.  A hidden ``scan``
    # subcommand is also registered for explicitness.
    # ------------------------------------------------------------------
    scan_parser = subparsers.add_parser(
        "scan",
        help="Hash every file in a folder (default behavior).",
    )
    _add_common_args(scan_parser)

    # ------------------------------------------------------------------
    #  ``evidence`` subcommand
    # ------------------------------------------------------------------
    evidence_parser = subparsers.add_parser(
        "evidence",
        help="Extended scan with export, manifest, stats, and forensics.",
    )
    _add_common_args(evidence_parser)
    evidence_parser.add_argument(
        "--export",
        choices=["txt", "csv", "json", "html"],
        metavar="FORMAT",
        help="Export results in the given format.",
    )
    evidence_parser.add_argument(
        "--output",
        type=str,
        metavar="FILE",
        help="Output file path for export or report.",
    )
    evidence_parser.add_argument(
        "--manifest",
        type=str,
        metavar="FILE",
        help="Generate a JSON manifest at the given path.",
    )
    evidence_parser.add_argument(
        "--exclude",
        action="append",
        metavar="PATTERN",
        help="Exclude files/dirs matching glob pattern (repeatable).",
    )
    evidence_parser.add_argument(
        "--quiet",
        action="store_true",
        default=False,
        help="Suppress per-file output; only show summary.",
    )
    evidence_parser.add_argument(
        "--sort",
        choices=["name", "path", "size", "modified"],
        metavar="KEY",
        help="Sort results by the given key.",
    )
    evidence_parser.add_argument(
        "--stats",
        action="store_true",
        default=False,
        help="Show performance statistics after scan.",
    )
    evidence_parser.add_argument(
        "--case-id",
        type=str,
        default="",
        metavar="ID",
        help="Case identifier for forensics report.",
    )
    evidence_parser.add_argument(
        "--examiner",
        type=str,
        default="",
        metavar="NAME",
        help="Examiner name for forensics report.",
    )
    evidence_parser.add_argument(
        "--evidence-name",
        type=str,
        default="",
        metavar="NAME",
        help="Evidence name for forensics report.",
    )
    evidence_parser.add_argument(
        "--report-format",
        choices=["html", "json", "txt"],
        metavar="FORMAT",
        help="Generate a forensics report in the given format.",
    )

    # ------------------------------------------------------------------
    #  ``verify`` subcommand
    # ------------------------------------------------------------------
    verify_parser = subparsers.add_parser(
        "verify",
        help="Verify files against a previously generated manifest.",
    )
    verify_parser.add_argument(
        "manifest",
        type=Path,
        help="Path to the manifest JSON file to verify against.",
    )

    return parser


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    """Add arguments shared between ``scan`` and ``evidence``."""
    parser.add_argument(
        "folder",
        type=Path,
        help="Path to the folder to scan recursively.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=DEFAULT_CHUNK_SIZE,
        metavar="BYTES",
        help=(
            "Bytes read per iteration while hashing "
            f"(default: {DEFAULT_CHUNK_SIZE})."
        ),
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Backward compatibility: when no recognized subcommand is given,
    the first positional argument is treated as a folder path and the
    original scan behavior is invoked.

    Args:
        argv: Argument list (defaults to ``sys.argv[1:]`` when ``None``).

    Returns:
        The parsed argument namespace.
    """
    parser = build_parser()

    # Try parsing normally first.  If it fails because the user passed a
    # bare folder (no subcommand), fall back to the legacy path.
    # Python 3.14+ raises SystemExit when a positional doesn't match
    # any subcommand, so we must catch that for backward compatibility.
    try:
        args, remaining = parser.parse_known_args(argv)
    except SystemExit:
        args = argparse.Namespace(command=None)

    if args.command is None:
        # No subcommand recognized.  Treat the input as legacy
        # ``folderhash <folder> [--chunk-size N]``.
        legacy = argparse.ArgumentParser(
            prog="folderhash",
            description=(
                f"{PRODUCT_NAME} — recursively hash every file inside a folder."
            ),
        )
        legacy.add_argument(
            "folder",
            type=Path,
            help="Path to the folder to scan recursively.",
        )
        legacy.add_argument(
            "--chunk-size",
            type=int,
            default=DEFAULT_CHUNK_SIZE,
            metavar="BYTES",
            help=(
                "Bytes read per iteration while hashing "
                f"(default: {DEFAULT_CHUNK_SIZE})."
            ),
        )
        legacy.add_argument(
            "--version",
            action="version",
            version=f"{PRODUCT_NAME} {CLI_VERSION}",
        )
        raw = argv if argv is not None else sys.argv[1:]
        args = legacy.parse_args(raw)
        args.command = None  # Signal the default scan path.

    return args
