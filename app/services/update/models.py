"""Typed data models for the update subsystem.

These dataclasses are the structured, validated representation of a GitHub
release. All knowledge of GitHub's JSON shape lives in the ``from_api()``
factory methods, so the raw payload from
:class:`~app.services.update.github_client.GitHubClient` is converted to models
in exactly one place. Malformed payloads raise
:class:`~app.services.update.exceptions.InvalidReleaseError`.

The models are intentionally forward-looking:
    * :attr:`AssetInfo.sha256_digest` is reserved for Phase 8 (SHA256
      verification) and defaults to ``None`` today -- populated later without a
      signature change.
    * :attr:`ReleaseInfo.assets` gives the download manager (Phase 7) everything
      it needs (name, URL, size) to select and fetch an installer.

This module depends only on :mod:`app.services.update.exceptions`; it performs
no HTTP, version comparison, or filesystem access. The leading ``v`` on a tag
name is stripped inline here so that :class:`ReleaseInfo.version` is always a
bare ``MAJOR.MINOR.PATCH`` string, keeping models independent of the version
module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.services.update.exceptions import InvalidReleaseError


def _require(payload: dict[str, Any], key: str) -> Any:
    """Return ``payload[key]`` or raise :class:`InvalidReleaseError`."""
    if key not in payload:
        raise InvalidReleaseError(f"Release payload is missing required field: {key!r}")
    return payload[key]


@dataclass(frozen=True)
class AssetInfo:
    """A single downloadable asset attached to a release.

    Attributes:
        name: Asset filename (e.g. ``Pramaan-1.2.0-Setup.exe``).
        download_url: Direct browser download URL for the asset.
        size: Asset size in bytes.
        content_type: MIME content type reported by GitHub.
        sha256_digest: Reserved for Phase 8 verification; ``None`` until then.
        download_count: Number of times the asset has been downloaded.
    """

    name: str
    download_url: str
    size: int
    content_type: str
    sha256_digest: str | None = None
    download_count: int = 0

    @classmethod
    def from_api(cls, payload: dict[str, Any]) -> AssetInfo:
        """Build an :class:`AssetInfo` from a GitHub asset object.

        Raises:
            InvalidReleaseError: If a required field is absent.
        """
        return cls(
            name=_require(payload, "name"),
            download_url=_require(payload, "browser_download_url"),
            size=int(payload.get("size", 0)),
            content_type=payload.get("content_type", "application/octet-stream"),
            # GitHub does not currently return a digest here; Phase 8 will source
            # it from the SHA256SUMS.txt asset rather than this field.
            sha256_digest=payload.get("digest"),
            download_count=int(payload.get("download_count", 0)),
        )


@dataclass(frozen=True)
class ReleaseInfo:
    """Structured representation of a GitHub release.

    Attributes:
        version: Bare semantic version (tag with any leading ``v`` stripped).
        tag: The raw git tag name as published (e.g. ``v1.2.0``).
        title: Human-readable release title (GitHub ``name`` field).
        published_at: ISO-8601 publish timestamp string.
        release_notes: Markdown release notes (GitHub ``body`` field).
        html_url: URL of the release page on GitHub.
        assets: Downloadable assets attached to the release.
    """

    version: str
    tag: str
    title: str
    published_at: str
    release_notes: str
    html_url: str
    assets: tuple[AssetInfo, ...] = field(default_factory=tuple)

    @classmethod
    def from_api(cls, payload: dict[str, Any]) -> ReleaseInfo:
        """Build a :class:`ReleaseInfo` from a GitHub ``releases/latest`` object.

        Raises:
            InvalidReleaseError: If required fields are absent or ``assets`` is
                not a list.
        """
        tag = str(_require(payload, "tag_name")).strip()
        raw_assets = payload.get("assets", [])
        if not isinstance(raw_assets, list):
            raise InvalidReleaseError("Release payload field 'assets' must be a list")
        assets = tuple(AssetInfo.from_api(asset) for asset in raw_assets)

        return cls(
            version=tag[1:] if tag[:1].lower() == "v" else tag,
            tag=tag,
            title=payload.get("name") or tag,
            published_at=payload.get("published_at", ""),
            release_notes=payload.get("body") or "",
            html_url=payload.get("html_url", ""),
            assets=assets,
        )

    def asset_by_name(self, name: str) -> AssetInfo | None:
        """Return the asset whose ``name`` matches *name*, or ``None``.

        Convenience for later phases (e.g. locating the ``Setup.exe`` or the
        ``SHA256SUMS.txt`` asset) without duplicating iteration logic.
        """
        for asset in self.assets:
            if asset.name == name:
                return asset
        return None


@dataclass(frozen=True)
class UpdateCheckResult:
    """Outcome of an update check.

    Exactly one of two shapes: a successful check (``error is None``) whose
    ``update_available`` flag and ``release`` describe the result, or a failed
    check (``error`` set) where the other fields carry whatever was known.

    Attributes:
        update_available: ``True`` if ``latest_version`` is newer than
            ``current_version``.
        current_version: The running application version.
        latest_version: The latest published version, if the check succeeded.
        release: The full :class:`ReleaseInfo`, if the check succeeded.
        error: Human-readable error summary if the check failed; otherwise
            ``None``.
        error_kind: Stable machine-readable category of the failure, letting the
            UI select a friendly message without parsing ``error`` text or
            catching exceptions itself. One of ``"offline"``, ``"rate_limit"``,
            ``"github"``, ``"invalid"``, ``"unknown"``; ``None`` on success.
    """

    update_available: bool
    current_version: str
    latest_version: str | None = None
    release: ReleaseInfo | None = None
    error: str | None = None
    error_kind: str | None = None


@dataclass(frozen=True)
class DownloadProgress:
    """A point-in-time snapshot of an in-flight asset download.

    Emitted by the download manager's progress callback. All derived values are
    precomputed here so presentation layers only format, never calculate.

    Attributes:
        downloaded_bytes: Bytes received so far.
        total_bytes: Total size in bytes, or ``0`` when unknown.
        speed_bytes_per_sec: Smoothed transfer rate; ``0.0`` until measurable.
        eta_seconds: Estimated seconds remaining; ``-1.0`` when unknown.
    """

    downloaded_bytes: int
    total_bytes: int
    speed_bytes_per_sec: float = 0.0
    eta_seconds: float = -1.0

    @property
    def percent(self) -> float:
        """Completion percentage (``0.0``-``100.0``), ``0.0`` if size unknown."""
        if self.total_bytes <= 0:
            return 0.0
        return min(100.0, (self.downloaded_bytes / self.total_bytes) * 100.0)

    @property
    def downloaded_mb(self) -> float:
        """Bytes received so far, in megabytes."""
        return self.downloaded_bytes / (1024 * 1024)

    @property
    def total_mb(self) -> float:
        """Total size in megabytes (``0.0`` when unknown)."""
        return self.total_bytes / (1024 * 1024)

    @property
    def remaining_mb(self) -> float:
        """Megabytes still to download (``0.0`` when total is unknown)."""
        return max(0.0, self.total_mb - self.downloaded_mb)
