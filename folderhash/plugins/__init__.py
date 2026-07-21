"""Plugin system (future).

Reserved for Phase 3+: third-party extensions such as metadata extractors,
YARA scanning, and VirusTotal lookups. Plugins will register against the
existing registries (e.g. :class:`folderhash.algorithms.HashRegistry`) rather
than modifying core modules.

No plugin system is implemented in Phase 1.
"""
