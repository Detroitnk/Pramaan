"""Public business layer for the update subsystem.

:class:`UpdateService` is the single orchestrator and the only class Phase 6 UI
(and later phases) should depend on. It ties the layers together:

    1. Ask :class:`~app.services.update.github_client.GitHubClient` for RAW JSON.
    2. Convert that JSON into a :class:`~app.services.update.models.ReleaseInfo`.
    3. Compare the latest version against the running version numerically.
    4. Return a :class:`~app.services.update.models.UpdateCheckResult`.

The client and configuration are injected (with sensible defaults) so the
service is independently testable and future phases can substitute alternate
transports or repositories without editing this class.

Scope boundary (Phase 5): this layer performs NO downloading, installer launch,
SHA verification, threading, or caching. Those belong to Phases 7-10 and can be
composed around this service without modifying it.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from app.constants import DESKTOP_VERSION
from app.services.update.config import (
    DEFAULT_CONFIG,
    SHA256SUMS_ASSET_NAME,
    UpdateConfig,
    installer_asset_name,
)
from app.services.update.download_manager import DownloadManager, ProgressCallback
from app.services.update.exceptions import (
    GitHubApiError,
    InvalidReleaseError,
    NetworkError,
    RateLimitError,
    UpdateError,
    VerificationError,
    VersionParseError,
)
from app.services.update.github_client import GitHubClient
from app.services.update.hash_verifier import HashVerifier
from app.services.update.installer_launcher import InstallerLauncher, RequestClose
from app.services.update.models import AssetInfo, ReleaseInfo, UpdateCheckResult
from app.services.update.version import compare_versions, is_newer

logger = logging.getLogger(__name__)

#: Safety cap when reading SHA256SUMS.txt into memory (it is a few hundred
#: bytes in practice; anything near this size is not a checksum manifest).
_MAX_SUMS_BYTES = 1024 * 1024


def _classify_error(exc: UpdateError) -> str:
    """Map a typed subsystem error to a stable ``error_kind`` category.

    Kept here (not in the UI) so presentation layers never inspect exception
    types or parse error strings.

    Order matters: :class:`RateLimitError` is a subclass of
    :class:`GitHubApiError`, so it must be tested first.

    Network errors are further sub-classified via
    :func:`~app.diagnostics.network.classify_url_reason` into:
    ``"dns_failure"``, ``"cert_failure"``, ``"tls_failure"``, ``"timeout"``,
    ``"connection_refused"``, ``"proxy_error"``, or ``"offline"``.
    """
    if isinstance(exc, RateLimitError):
        return "rate_limit"
    if isinstance(exc, GitHubApiError):
        return "github"
    if isinstance(exc, (InvalidReleaseError, VersionParseError)):
        return "invalid"
    if isinstance(exc, NetworkError):
        cause = exc.__cause__
        if cause is not None:
            reason = getattr(cause, "reason", cause)
            from app.diagnostics.network import classify_url_reason  # lazy

            kind = classify_url_reason(reason)
            # Proxy heuristic: if a proxy is configured and connection failed,
            # the proxy itself is likely the culprit.
            import urllib.request

            if urllib.request.getproxies() and kind in ("offline", "connection_refused"):
                return "proxy_error"
            return kind
        return "offline"
    return "unknown"


class UpdateService:
    """Orchestrates update checks against the configured releases repository."""

    def __init__(
        self,
        client: GitHubClient | None = None,
        config: UpdateConfig = DEFAULT_CONFIG,
        current_version: str = DESKTOP_VERSION,
        download_manager: DownloadManager | None = None,
        hash_verifier: HashVerifier | None = None,
        installer_launcher: InstallerLauncher | None = None,
    ) -> None:
        """Create the service.

        Args:
            client: HTTP client to use. Defaults to a :class:`GitHubClient`
                bound to *config*.
            config: Updater configuration. Used to build the default client and
                available for callers that need the endpoint/User-Agent.
            current_version: The running application version to compare against.
                Defaults to :data:`app.constants.DESKTOP_VERSION`.
            download_manager: Asset downloader (Phase 7). Defaults to a
                :class:`DownloadManager` sharing this service's client.
            hash_verifier: Checksum verifier (Phase 8). Defaults to a
                :class:`HashVerifier`.
            installer_launcher: Installer launcher (Phase 9). Defaults to an
                :class:`InstallerLauncher`.
        """
        self._config = config
        self._client = client if client is not None else GitHubClient(config)
        self._current_version = current_version
        self._download_manager = (
            download_manager
            if download_manager is not None
            else DownloadManager(client=self._client, config=config)
        )
        self._hash_verifier = hash_verifier if hash_verifier is not None else HashVerifier()
        self._installer_launcher = (
            installer_launcher if installer_launcher is not None else InstallerLauncher()
        )

    def get_current_version(self) -> str:
        """Return the running application version."""
        return self._current_version

    @property
    def repository(self) -> str:
        """The ``owner/repo`` identifier of the configured releases repository.

        Exposed so presentation layers can display the update source without
        reaching past the service into configuration internals.
        """
        return f"{self._config.owner}/{self._config.repo}"

    def get_latest_release(self) -> ReleaseInfo:
        """Fetch the latest release and return it as a :class:`ReleaseInfo`.

        Raises:
            UpdateError: Any subsystem error (network, API, rate limit, invalid
                release). Callers that prefer a non-raising API should use
                :meth:`check_for_updates`.
        """
        raw = self._client.fetch_latest_release()
        return ReleaseInfo.from_api(raw)

    def is_update_available(self, release: ReleaseInfo) -> bool:
        """Return ``True`` if *release* is strictly newer than the current version.

        Raises:
            VersionParseError: If either version cannot be parsed.
        """
        return is_newer(release.version, self._current_version)

    def check_for_updates(self) -> UpdateCheckResult:
        """Perform a full update check and return a structured result.

        This is the primary entry point for callers. It never raises for
        expected failure modes: any :class:`UpdateError` (offline, rate limited,
        malformed release, unparseable version) is captured into the result's
        ``error`` field so the UI can render it gracefully.

        Returns:
            An :class:`UpdateCheckResult` describing availability, or carrying an
            ``error`` message when the check could not be completed.
        """
        try:
            release = self.get_latest_release()
            available = self.is_update_available(release)
            logger.info(
                "Update check complete: current=%s latest=%s available=%s",
                self._current_version,
                release.version,
                available,
            )
            return UpdateCheckResult(
                update_available=available,
                current_version=self._current_version,
                latest_version=release.version,
                release=release,
            )
        except UpdateError as exc:
            logger.warning("Update check failed: %s", exc)
            return UpdateCheckResult(
                update_available=False,
                current_version=self._current_version,
                error=str(exc),
                error_kind=_classify_error(exc),
            )

    # -- Download & verify workflow (Phases 7-8) -------------------------------
    def find_installer_asset(self, release: ReleaseInfo) -> AssetInfo:
        """Return the ``Setup.exe`` asset for *release*.

        The asset is located by its canonical name
        (``Pramaan-<version>-Setup.exe``); naming knowledge stays in the
        subsystem's config module, never in callers.

        Raises:
            InvalidReleaseError: If the release has no installer asset.
        """
        name = installer_asset_name(release.version)
        asset = release.asset_by_name(name)
        if asset is None:
            raise InvalidReleaseError(
                f"The release does not contain the installer asset {name!r}."
            )
        return asset

    def download_installer(
        self,
        release: ReleaseInfo,
        progress_callback: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> Path:
        """Download the installer for *release* (no verification).

        Raises:
            InvalidReleaseError: If the release has no installer asset.
            DownloadCancelledError / DownloadError / NetworkError /
            GitHubApiError: Propagated from the download layer.
        """
        asset = self.find_installer_asset(release)
        return self._download_manager.download(
            asset, progress_callback=progress_callback, cancel_event=cancel_event
        )

    def fetch_sha256sums(self, release: ReleaseInfo) -> str:
        """Fetch the release's ``SHA256SUMS.txt`` content into memory.

        The manifest travels through the same HTTP client as every other
        request; nothing here talks to the network directly.

        Raises:
            VerificationError: If the release has no checksum asset or it could
                not be read.
            NetworkError / GitHubApiError: Propagated from the HTTP client.
        """
        asset = release.asset_by_name(SHA256SUMS_ASSET_NAME)
        if asset is None:
            raise VerificationError(
                f"The release does not publish {SHA256SUMS_ASSET_NAME!r}; "
                "the download cannot be verified."
            )
        with self._client.open_download(asset.download_url) as response:
            raw = response.read(_MAX_SUMS_BYTES)
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise VerificationError("SHA256SUMS.txt is not valid UTF-8 text.") from exc

    def download_and_verify(
        self,
        release: ReleaseInfo,
        progress_callback: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> Path:
        """Download the installer for *release* and verify its SHA-256.

        The full pre-install pipeline: locate asset -> download atomically ->
        fetch the published checksums -> verify. On a checksum mismatch the
        corrupt file is deleted by the verifier and the error propagates --
        execution NEVER continues past a failed verification.

        Returns:
            Path to the downloaded, checksum-verified installer.
        """
        installer = self.download_installer(
            release, progress_callback=progress_callback, cancel_event=cancel_event
        )
        sums_text = self.fetch_sha256sums(release)
        self._hash_verifier.verify_file(installer, sums_text)
        return installer

    # -- Install workflow (Phase 9) -------------------------------------------
    def launch_installer(self, installer_path: Path, request_close: RequestClose) -> bool:
        """Arm the verified installer and request a graceful application close.

        Delegates to :class:`InstallerLauncher`; see it for the exact sequence.
        Only pass paths returned by :meth:`download_and_verify`.

        Returns:
            ``True`` if the application accepted the close (installer will run
            after exit); ``False`` if the user declined.

        Raises:
            InstallerLaunchError: If the installer could not be armed.
        """
        return self._installer_launcher.launch_after_exit(installer_path, request_close)

    # -- Skip-version support (Phase 10) ---------------------------------------
    def is_version_skipped(self, latest_version: str, skipped_version: str) -> bool:
        """Return ``True`` if *latest_version* matches the user's skipped version.

        Comparison is semantic (via the version module), never string equality,
        so ``"1.2.0"`` and ``"v1.2.0"`` are treated as the same version. An
        unset or unparseable *skipped_version* never suppresses a notification.
        """
        if not skipped_version:
            return False
        try:
            return compare_versions(latest_version, skipped_version) == 0
        except VersionParseError:
            logger.warning("Ignoring invalid skipped version: %r", skipped_version)
            return False
