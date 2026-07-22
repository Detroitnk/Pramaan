"""GitHub HTTP client for the update subsystem.

This module is responsible for **HTTP communication and nothing else**. It
builds the request from the injected :class:`~app.services.update.config.UpdateConfig`,
sends it, and returns the RAW parsed JSON as a ``dict``. It does not create
models, compare versions, touch the filesystem, or know anything about the UI.
It performs no retries -- a single attempt per call -- leaving retry policy to a
future phase if ever needed.

Every failure mode is translated into a typed exception from
:mod:`app.services.update.exceptions`:

    * No connectivity / DNS failure / connection reset -> :class:`NetworkError`
    * Request timeout                                  -> :class:`NetworkError`
    * HTTP 403 (rate limit)                            -> :class:`RateLimitError`
    * Any other non-2xx HTTP status                    -> :class:`GitHubApiError`
    * Body that is not valid JSON / not an object      -> :class:`InvalidReleaseError`

Only the Python standard library is used (``urllib``); the updater adds no new
runtime dependency to the application.
"""

from __future__ import annotations

import json
import logging
import socket
import urllib.error
import urllib.request
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from http.client import HTTPResponse

from app.services.update.config import DEFAULT_CONFIG, UpdateConfig
from app.services.update.exceptions import (
    GitHubApiError,
    InvalidReleaseError,
    NetworkError,
    RateLimitError,
)

logger = logging.getLogger(__name__)

#: GitHub recommends pinning the REST API version via this header.
_GITHUB_API_VERSION = "2022-11-28"


class GitHubClient:
    """Thin HTTP client that fetches raw release JSON from GitHub.

    The client is stateless apart from its configuration and is safe to reuse.
    Configuration is injected so tests and future phases can retarget the
    endpoint without code changes.
    """

    def __init__(self, config: UpdateConfig = DEFAULT_CONFIG) -> None:
        """Create a client.

        Args:
            config: Updater configuration (endpoint, timeout, User-Agent).
        """
        self._config = config

    @property
    def config(self) -> UpdateConfig:
        """The configuration this client was constructed with."""
        return self._config

    def fetch_latest_release(self) -> dict[str, Any]:
        """Fetch and return the raw ``/releases/latest`` JSON object.

        Returns:
            The parsed JSON payload exactly as GitHub returned it. No mapping or
            interpretation is performed.

        Raises:
            NetworkError: On no connectivity, DNS failure, timeout, or reset.
            RateLimitError: On HTTP 403 (GitHub rate limit exceeded).
            GitHubApiError: On any other non-success HTTP status.
            InvalidReleaseError: If the response body is not a JSON object.
        """
        url = self._config.latest_release_url
        request = urllib.request.Request(
            url,
            method="GET",
            headers={
                "User-Agent": self._config.user_agent,
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": _GITHUB_API_VERSION,
            },
        )

        logger.info("Checking for updates: GET %s", url)
        raw_body = self._send(request)
        return self._parse_json(raw_body)

    def open_download(self, url: str) -> "HTTPResponse":
        """Open a streaming HTTP response for downloading a release asset.

        This keeps ALL HTTP concerns (headers, timeout, error translation) in
        this client; the download manager only consumes the returned stream.
        The socket timeout acts as a per-read stall timeout: a read raises if
        no bytes arrive for ``config.download_timeout_seconds``.

        Args:
            url: The asset's ``browser_download_url``.

        Returns:
            An open, context-managed HTTP response positioned at byte 0. The
            caller is responsible for closing it (use ``with``).

        Raises:
            NetworkError: On no connectivity, DNS failure, timeout, or reset.
            RateLimitError: On HTTP 403.
            GitHubApiError: On any other non-success HTTP status.
        """
        request = urllib.request.Request(
            url,
            method="GET",
            headers={
                "User-Agent": self._config.user_agent,
                "Accept": "application/octet-stream",
            },
        )
        logger.info("Opening asset download: GET %s", url)
        try:
            return urllib.request.urlopen(
                request, timeout=self._config.download_timeout_seconds
            )
        except urllib.error.HTTPError as exc:
            raise self._http_error(exc) from exc
        except urllib.error.URLError as exc:
            raise NetworkError(f"Could not reach the download server: {exc.reason}") from exc
        except (TimeoutError, socket.timeout) as exc:  # defensive: bare timeouts
            raise NetworkError("The download connection timed out.") from exc

    # -- internals ------------------------------------------------------------
    def _send(self, request: urllib.request.Request) -> bytes:
        """Perform the request, translating transport/HTTP errors to typed ones."""
        try:
            with urllib.request.urlopen(request, timeout=self._config.timeout_seconds) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            # A response arrived, but with a non-2xx status.
            raise self._http_error(exc) from exc
        except urllib.error.URLError as exc:
            # No usable response: offline, DNS failure, refused, or timeout
            # (socket.timeout is delivered wrapped in URLError.reason).
            raise NetworkError(f"Could not reach GitHub: {exc.reason}") from exc
        except (TimeoutError, socket.timeout) as exc:  # defensive: bare timeouts
            raise NetworkError("The update check timed out.") from exc

    @staticmethod
    def _http_error(exc: urllib.error.HTTPError) -> GitHubApiError:
        """Map an :class:`~urllib.error.HTTPError` to a typed API error.

        HTTP 403 from the GitHub API is treated as a rate-limit condition (the
        common cause for unauthenticated clients).
        """
        status = exc.code
        if status == 403:
            return RateLimitError(
                "GitHub API rate limit exceeded. Please try again later.",
                status_code=status,
            )
        return GitHubApiError(
            f"GitHub API returned HTTP {status}: {exc.reason}",
            status_code=status,
        )

    @staticmethod
    def _parse_json(raw_body: bytes) -> dict[str, Any]:
        """Decode *raw_body* as a JSON object, or raise :class:`InvalidReleaseError`."""
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise InvalidReleaseError("GitHub returned a response that was not valid JSON.") from exc
        if not isinstance(data, dict):
            raise InvalidReleaseError("GitHub returned JSON that was not an object.")
        return data
