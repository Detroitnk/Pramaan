"""Entry point for FolderHash CLI.

Supports both ``python -m folderhash <folder>`` / ``python main.py <folder>``
and the installed ``folderhash`` console script. This module only handles
process-level concerns (argument parsing, top-level error handling, exit
codes) and delegates all real work to :class:`~folderhash.app.Application`
or the appropriate subcommand handler.
"""

from __future__ import annotations

import sys

from folderhash.app import Application
from folderhash.cli import parse_args
from folderhash.config import EXIT_FATAL_ERROR
from folderhash.exceptions import FolderHashError


def main(argv: list[str] | None = None) -> int:
    """Run FolderHash CLI.

    Args:
        argv: Optional argument list (defaults to the process arguments).

    Returns:
        A process exit code.
    """
    args = parse_args(argv)
    try:
        command = getattr(args, "command", None)

        if command == "verify":
            from folderhash.verification.verify_command import run_verify

            return run_verify(args.manifest)

        if command == "evidence":
            from folderhash.evidence_command import run_evidence

            return run_evidence(args)

        # Default path: original scan behavior (command is None or "scan").
        app = Application(chunk_size=args.chunk_size)
        return app.run(args.folder)

    except FolderHashError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_FATAL_ERROR
    except KeyboardInterrupt:
        print("\nInterrupted by user.", file=sys.stderr)
        return EXIT_FATAL_ERROR


if __name__ == "__main__":
    sys.exit(main())
