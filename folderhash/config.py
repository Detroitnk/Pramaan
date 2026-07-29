"""Application-wide constants and configuration defaults for FolderHash CLI.

Centralizing configuration here keeps magic numbers out of the codebase and
gives future versions (config files, profiles) a single integration point.
"""

from __future__ import annotations

#: Application identity (used for legacy compatibility).
APP_NAME: str = "FolderHash"

#: User-facing Product Name.
PRODUCT_NAME: str = "PRAMAAN CLI"

#: Independent CLI version.
#: This does NOT follow the Desktop application version.
#: Change only when the CLI interface itself changes.
CLI_VERSION: str = "1.1.0"

#: Number of bytes read per iteration while hashing (1 MiB).
#: Files are never loaded into memory in full.
DEFAULT_CHUNK_SIZE: int = 1024 * 1024

#: Width of the horizontal separator lines in terminal output.
SEPARATOR_WIDTH: int = 40

#: Exit codes for scripting-friendly behavior.
EXIT_SUCCESS: int = 0
EXIT_PARTIAL_ERRORS: int = 1
EXIT_FATAL_ERROR: int = 3
