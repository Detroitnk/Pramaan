"""PyInstaller hook for the bundled ``folderhash`` engine.

The engine loads its exporters and subcommand modules dynamically, so
PyInstaller's static analysis can miss them. This hook collects the full
``folderhash`` submodule tree as hidden imports so nothing is dropped from the
frozen bundle (see ``.ai-docs/WINDOWS_PACKAGING.md`` -- Spec File Structure).
"""

from __future__ import annotations

from PyInstaller.utils.hooks import collect_submodules

hiddenimports = collect_submodules("folderhash")
