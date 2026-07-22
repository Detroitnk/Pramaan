"""Typed exception hierarchy for the update subsystem.

Every error raised inside the updater is one of these types -- the subsystem
never raises a bare :class:`Exception`. This lets callers (Phase 6 UI and
later) catch :class:`UpdateError` as a single boundary, or discriminate on the
specific subclass to tailor the message (offline vs. rate-limited vs. malformed
release).

Hierarchy::

    UpdateError                     (base -- catch-all boundary)
     ├── NetworkError               (no internet, DNS failure, timeout, reset)
     ├── GitHubApiError             (non-2xx HTTP response; carries status_code)
     │    └── RateLimitError        (HTTP 403 -- GitHub rate limit exceeded)
     ├── InvalidReleaseError        (missing/malformed fields in the JSON payload)
     ├── VersionParseError          (a version string is not valid semver)
     ├── DownloadError              (download failed or was interrupted)
     │    └── DownloadCancelledError (user cancelled the download)
     ├── VerificationError          (checksums missing/unreadable)
     │    └── HashMismatchError     (SHA-256 mismatch; carries expected/actual)
     └── InstallerLaunchError       (installer could not be started)
"""

from __future__ import annotations


class UpdateError(Exception):
    """Base class for every error raised by the update subsystem."""


class NetworkError(UpdateError):
    """A transport-level failure prevented the request from completing.

    Covers no connectivity, DNS resolution failure, connection reset, and
    request timeout -- anything that stops a valid HTTP response from arriving.
    """


class GitHubApiError(UpdateError):
    """GitHub returned a non-success HTTP status.

    Attributes:
        status_code: The HTTP status code returned by GitHub, when known.
    """

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class RateLimitError(GitHubApiError):
    """GitHub's rate limit was exceeded (HTTP 403).

    Unauthenticated API access is limited to 60 requests/hour per IP; this is
    surfaced distinctly so the UI can advise the user to try again later rather
    than reporting a generic API failure.
    """


class InvalidReleaseError(UpdateError):
    """The release payload was missing required fields or was malformed."""


class VersionParseError(UpdateError):
    """A version string could not be parsed as a semantic version."""


class DownloadError(UpdateError):
    """A release-asset download failed or was interrupted."""


class DownloadCancelledError(DownloadError):
    """The download was cancelled by the user before completion."""


class VerificationError(UpdateError):
    """Integrity verification could not be performed.

    Covers a missing/unreadable ``SHA256SUMS.txt`` or an entry that is absent
    for the file being verified.
    """


class HashMismatchError(VerificationError):
    """The downloaded file's SHA-256 does not match the published checksum.

    Attributes:
        expected: The hex digest published in ``SHA256SUMS.txt``.
        actual: The hex digest computed from the downloaded file.
    """

    def __init__(self, message: str, expected: str, actual: str) -> None:
        super().__init__(message)
        self.expected = expected
        self.actual = actual


class InstallerLaunchError(UpdateError):
    """The verified installer could not be launched."""
