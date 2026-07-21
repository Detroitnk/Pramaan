"""Cross-cutting utilities for FolderHash Desktop.

Small, dependency-light helpers used across layers: logging configuration,
input validation, and Desktop-specific formatting. These never import from the
UI or service layers to keep the dependency graph acyclic.
"""

from __future__ import annotations
