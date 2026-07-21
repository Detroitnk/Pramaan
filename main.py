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


def main() -> int:
    """Construct and run the application. Returns the process exit code."""
    from app.application import FolderHashApp
    from app.constants import EXIT_CRASH

    application = FolderHashApp()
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
