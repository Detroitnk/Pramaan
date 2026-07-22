"""Update subsystem for PRAMAAN Desktop.

A self-contained, UI-free backend that checks the public releases repository
(``Detroitnk/Pramaan-Releases``) for newer versions via the GitHub Releases API.

Public API -- import from this package, not its internal modules::

    from app.services.update import UpdateService, UpdateCheckResult

    result = UpdateService().check_for_updates()
    if result.update_available:
        print("New version:", result.latest_version)

Layering (strict, no cycles)::

    config -> github_client -> update_service
    version / models / exceptions are independent leaves.

Scope is the Phase 5 backend only: no downloading, installer launch, SHA
verification, threading, or UI. Later phases compose around :class:`UpdateService`
via its injected client/config without modifying this package.
"""

from __future__ import annotations

from app.services.update.config import DEFAULT_CONFIG, UpdateConfig
from app.services.update.download_manager import DownloadManager, default_download_dir
from app.services.update.exceptions import (
    DownloadCancelledError,
    DownloadError,
    GitHubApiError,
    HashMismatchError,
    InstallerLaunchError,
    InvalidReleaseError,
    NetworkError,
    RateLimitError,
    UpdateError,
    VerificationError,
    VersionParseError,
)
from app.services.update.github_client import GitHubClient
from app.services.update.hash_verifier import HashVerifier, parse_sha256sums
from app.services.update.installer_launcher import InstallerLauncher
from app.services.update.models import (
    AssetInfo,
    DownloadProgress,
    ReleaseInfo,
    UpdateCheckResult,
)
from app.services.update.update_service import UpdateService
from app.services.update.version import (
    SemanticVersion,
    compare_versions,
    is_newer,
    parse_version,
)

__all__ = [
    # Configuration
    "UpdateConfig",
    "DEFAULT_CONFIG",
    # Service + client + managers
    "UpdateService",
    "GitHubClient",
    "DownloadManager",
    "HashVerifier",
    "InstallerLauncher",
    "default_download_dir",
    "parse_sha256sums",
    # Models
    "AssetInfo",
    "ReleaseInfo",
    "UpdateCheckResult",
    "DownloadProgress",
    # Version helpers
    "SemanticVersion",
    "parse_version",
    "compare_versions",
    "is_newer",
    # Exceptions
    "UpdateError",
    "NetworkError",
    "GitHubApiError",
    "RateLimitError",
    "InvalidReleaseError",
    "VersionParseError",
    "DownloadError",
    "DownloadCancelledError",
    "VerificationError",
    "HashMismatchError",
    "InstallerLaunchError",
]
