"""Centralized configuration for the update subsystem (Single Source of Truth).

Every piece of updater configuration -- the release repository identity, the
GitHub API endpoint, the network timeout, and the User-Agent -- lives here and
nowhere else. No other module in the codebase hardcodes an update URL.

The configuration is a frozen dataclass so it is immutable and hashable, and is
constructed via :data:`DEFAULT_CONFIG` for normal use. Because every consumer
(:class:`~app.services.update.github_client.GitHubClient`,
:class:`~app.services.update.update_service.UpdateService`) accepts an
``UpdateConfig`` by dependency injection, tests and future phases can point the
updater at an alternate repository or a mock endpoint without touching code.

Endpoint (authoritative):
    ``https://api.github.com/repos/Detroitnk/Pramaan-Releases/releases/latest``
"""

from __future__ import annotations

from dataclasses import dataclass

from app.constants import DESKTOP_VERSION

#: Public GitHub REST API base. The updater talks ONLY to GitHub's public API.
_GITHUB_API_BASE: str = "https://api.github.com"

#: Release repository -- the Single Source of Truth for published updates.
#: This is deliberately the PUBLIC releases repo, never the private source repo.
_DEFAULT_OWNER: str = "Detroitnk"
_DEFAULT_REPO: str = "Pramaan-Releases"

#: Default network timeout (seconds) for a single request. Kept modest so a
#: manual "Check for Updates" never appears to hang; injectable for tuning.
_DEFAULT_TIMEOUT_SECONDS: float = 10.0

#: Default per-read timeout (seconds) while streaming a large asset download.
#: Separate from the API timeout: a download stalls only if no bytes arrive for
#: this long, not if the whole transfer takes longer.
_DEFAULT_DOWNLOAD_TIMEOUT_SECONDS: float = 30.0

#: Name of the checksum manifest asset published with every release. Mirrors
#: ``build/release.py`` (SHA256SUMS_NAME); the two MUST stay in sync.
SHA256SUMS_ASSET_NAME: str = "SHA256SUMS.txt"


def installer_asset_name(version: str) -> str:
    """Canonical installer asset name for *version*.

    Mirrors ``build/release.py::setup_exe_name`` and the NSIS ``OutFile``
    convention (``Pramaan-<version>-Setup.exe``); all three MUST stay in sync.
    """
    return f"Pramaan-{version}-Setup.exe"


@dataclass(frozen=True)
class UpdateConfig:
    """Immutable updater configuration.

    Attributes:
        owner: GitHub account/organisation that owns the releases repository.
        repo: Name of the public releases repository.
        api_base: Base URL of the GitHub REST API.
        timeout_seconds: Per-request network timeout.
        download_timeout_seconds: Per-read stall timeout while streaming a
            large asset download.
        app_version: Application version, embedded in the User-Agent. Defaults
            to the desktop version so the agent string is always accurate.
    """

    owner: str = _DEFAULT_OWNER
    repo: str = _DEFAULT_REPO
    api_base: str = _GITHUB_API_BASE
    timeout_seconds: float = _DEFAULT_TIMEOUT_SECONDS
    download_timeout_seconds: float = _DEFAULT_DOWNLOAD_TIMEOUT_SECONDS
    app_version: str = DESKTOP_VERSION

    @property
    def latest_release_url(self) -> str:
        """Return the ``/releases/latest`` endpoint for the configured repo.

        Example:
            ``https://api.github.com/repos/Detroitnk/Pramaan-Releases/releases/latest``
        """
        return f"{self.api_base}/repos/{self.owner}/{self.repo}/releases/latest"

    @property
    def user_agent(self) -> str:
        """Descriptive User-Agent header value.

        GitHub requires a User-Agent on all API requests; a descriptive value
        also aids server-side diagnostics. Example: ``PRAMAAN-Updater/1.1.0``.
        """
        return f"PRAMAAN-Updater/{self.app_version}"


#: Shared default configuration instance. Inject a custom :class:`UpdateConfig`
#: to target an alternate repository or endpoint.
DEFAULT_CONFIG: UpdateConfig = UpdateConfig()
