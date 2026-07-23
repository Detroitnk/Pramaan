"""FolderHash Desktop -- application entry point.

Launches the desktop application. The bundled ``folderhash/`` engine (a copy of
``folderhash-cli/folderhash/``) is preferred; for mono-repo development the
sibling ``folderhash-cli/`` directory is added to ``sys.path`` as a fallback --
the identical import strategy the GUI already uses (see
``.ai-docs/DEPENDENCY_GRAPH.md`` -- Import Mechanism).

Usage:
    python main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# -- Make the CLI engine importable ------------------------------------------
# Priority 1: the bundled folderhash/ inside this project (used for distribution
#             and normally already importable because it sits next to main.py).
# Priority 2: the sibling folderhash-cli/ directory (mono-repo development).
_HERE = Path(__file__).resolve().parent
_BUNDLED_ENGINE = _HERE / "folderhash"
_SIBLING_ENGINE = _HERE.parent / "folderhash-cli"

if _BUNDLED_ENGINE.is_dir():
    if str(_HERE) not in sys.path:
        sys.path.insert(0, str(_HERE))
elif _SIBLING_ENGINE.is_dir():  # pragma: no cover - dev fallback
    if str(_SIBLING_ENGINE) not in sys.path:
        sys.path.insert(0, str(_SIBLING_ENGINE))

# Ensure this project root is importable so ``import app`` works when launched
# from any working directory.
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))


def _parse_args() -> "argparse.Namespace":
    """Parse CLI flags, stripping them from ``sys.argv`` for QApplication."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="pramaan",
        description="Pramaan — Digital Integrity Suite",
        add_help=False,  # avoid conflict with Qt's own --help
    )
    parser.add_argument(
        "--safe-mode",
        action="store_true",
        default=False,
        help="Start in safe mode (skip update check, disable auto-features).",
    )
    parser.add_argument(
        "--diagnostic",
        action="store_true",
        default=False,
        help="Enable diagnostic checkpoint logging to diagnostics.log.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        default=False,
        help="Run headless self-diagnostics and exit (0=pass, 1=warn, 2=fail).",
    )

    args, remaining = parser.parse_known_args()
    # Replace sys.argv so QApplication(sys.argv) never sees our flags.
    sys.argv = [sys.argv[0]] + remaining
    return args


def main() -> int:
    """Construct and run the application. Returns the process exit code."""
    args = _parse_args()

    # Set global runtime flags immediately (before any app imports that
    # might query them).
    from app.diagnostics.runtime import set_safe_mode, set_diagnostic_mode

    set_safe_mode(args.safe_mode)
    set_diagnostic_mode(args.diagnostic)

    # --self-test: headless path — never imports Qt.
    if args.self_test:
        from app.diagnostics.self_test import run_headless

        return run_headless()

    from app.application import FolderHashApp
    from app.constants import EXIT_CRASH

    application = FolderHashApp(
        safe_mode=args.safe_mode,
        diagnostic=args.diagnostic,
    )
    try:
        return application.run()
    except SystemExit as exc:  # allow clean sys.exit() to pass through
        return int(exc.code) if isinstance(exc.code, int) else 0
    except Exception:  # noqa: BLE001 - top-level safety net
        import logging

        logging.getLogger(__name__).critical("Fatal error in main", exc_info=True)
        return EXIT_CRASH


if __name__ == "__main__":
    sys.exit(main())
