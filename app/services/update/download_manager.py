"""Download manager for release assets (Phase 7).

Downloads the installer asset for an available update into the dedicated
temporary directory ``%TEMP%/PRAMAAN/Updates/``. Pure service layer: no Qt, no
UI, no SHA verification, no installer launching.

Key properties:
    * **HTTP stays in the client.** The manager consumes a stream opened by
      :meth:`~app.services.update.github_client.GitHubClient.open_download`;
      it never talks to the network itself.
    * **Atomic on disk.** Data is streamed to ``<name>.part`` and renamed to the
      final filename only after every byte arrived. A crash, failure, or cancel
      can therefore never leave a plausible-looking-but-truncated installer.
    * **Cancellable.** A ``threading.Event`` is checked between chunks; setting
      it aborts promptly and raises
      :class:`~app.services.update.exceptions.DownloadCancelledError`.
    * **Observable.** An optional callback receives
      :class:`~app.services.update.models.DownloadProgress` snapshots (percent,
      MB done/total/remaining, smoothed speed, ETA), throttled so callers are
      not flooded. The callback runs on the download thread; UI layers must
      marshal to their own thread (Qt signals do this automatically).
"""

from __future__ import annotations

import logging
import tempfile
import threading
import time
from pathlib import Path
from typing import Callable

from app.services.update.config import DEFAULT_CONFIG, UpdateConfig
from app.services.update.exceptions import (
    DownloadCancelledError,
    DownloadError,
    UpdateError,
)
from app.services.update.github_client import GitHubClient
from app.services.update.models import AssetInfo, DownloadProgress

logger = logging.getLogger(__name__)

#: Signature of the optional progress observer.
ProgressCallback = Callable[[DownloadProgress], None]

#: Streaming chunk size (256 KiB) -- frequent-enough cancel checks and progress
#: without measurable throughput cost.
_CHUNK_SIZE = 256 * 1024

#: Minimum seconds between progress callbacks (throttle).
_PROGRESS_INTERVAL = 0.2

#: EMA smoothing factor for the transfer-speed estimate.
_SPEED_ALPHA = 0.3


def default_download_dir() -> Path:
    """Return the dedicated updates directory: ``%TEMP%/PRAMAAN/Updates``."""
    return Path(tempfile.gettempdir()) / "PRAMAAN" / "Updates"


class DownloadManager:
    """Streams release assets to disk atomically, with progress and cancel."""

    def __init__(
        self,
        client: GitHubClient | None = None,
        config: UpdateConfig = DEFAULT_CONFIG,
        download_dir: Path | None = None,
    ) -> None:
        """Create the manager.

        Args:
            client: HTTP client used to open the stream. Defaults to a
                :class:`GitHubClient` bound to *config*.
            config: Updater configuration (download stall timeout, User-Agent).
            download_dir: Target directory override; defaults to
                ``%TEMP%/PRAMAAN/Updates``. Injectable for testing.
        """
        self._client = client if client is not None else GitHubClient(config)
        self._download_dir = download_dir if download_dir is not None else default_download_dir()

    @property
    def download_dir(self) -> Path:
        """Directory downloads are written to."""
        return self._download_dir

    def download(
        self,
        asset: AssetInfo,
        progress_callback: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> Path:
        """Download *asset* and return the path of the completed file.

        Streams to ``<name>.part`` and atomically renames on success. On any
        failure or cancellation the partial file is removed.

        Args:
            asset: The release asset to download (name + download URL + size).
            progress_callback: Optional observer for progress snapshots; called
                on the download thread, throttled.
            cancel_event: Optional cancellation flag checked between chunks.

        Raises:
            DownloadCancelledError: If *cancel_event* was set mid-transfer.
            DownloadError: On stream/disk errors or a size mismatch against the
                asset's advertised size.
            NetworkError / GitHubApiError / RateLimitError: Propagated from the
                HTTP client when the connection itself fails.
        """
        self._download_dir.mkdir(parents=True, exist_ok=True)
        final_path = self._download_dir / asset.name
        part_path = self._download_dir / (asset.name + ".part")

        logger.info("Downloading %s -> %s", asset.name, final_path)
        try:
            self._stream_to_part(asset, part_path, progress_callback, cancel_event)
            # Atomic publish: the final name exists only for fully-received files.
            part_path.replace(final_path)
        except UpdateError:
            self._cleanup(part_path)
            raise
        except OSError as exc:
            self._cleanup(part_path)
            raise DownloadError(f"Could not write the download to disk: {exc}") from exc

        logger.info("Download complete: %s", final_path)
        return final_path

    # -- internals ------------------------------------------------------------
    def _stream_to_part(
        self,
        asset: AssetInfo,
        part_path: Path,
        progress_callback: ProgressCallback | None,
        cancel_event: threading.Event | None,
    ) -> None:
        """Stream the asset body into *part_path*, reporting progress."""
        downloaded = 0
        speed = 0.0
        started = time.monotonic()
        last_emit = 0.0
        last_bytes = 0
        last_time = started

        with self._client.open_download(asset.download_url) as response:
            total = self._total_size(response, asset)
            with part_path.open("wb") as sink:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise DownloadCancelledError("Download cancelled.")
                    try:
                        chunk = response.read(_CHUNK_SIZE)
                    except OSError as exc:  # stalled/reset mid-body
                        raise DownloadError(
                            f"The download was interrupted: {exc}"
                        ) from exc
                    if not chunk:
                        break
                    sink.write(chunk)
                    downloaded += len(chunk)

                    now = time.monotonic()
                    if progress_callback is not None and (
                        now - last_emit >= _PROGRESS_INTERVAL
                    ):
                        speed = self._smoothed_speed(
                            speed, downloaded - last_bytes, now - last_time
                        )
                        last_bytes, last_time, last_emit = downloaded, now, now
                        progress_callback(
                            self._snapshot(downloaded, total, speed)
                        )

        if total > 0 and downloaded != total:
            raise DownloadError(
                f"Incomplete download: received {downloaded} of {total} bytes."
            )
        if progress_callback is not None:
            progress_callback(self._snapshot(downloaded, total, speed))

    @staticmethod
    def _total_size(response: object, asset: AssetInfo) -> int:
        """Total bytes from the Content-Length header, else the asset metadata."""
        try:
            header = response.headers.get("Content-Length")  # type: ignore[attr-defined]
            if header:
                return int(header)
        except (AttributeError, ValueError):
            pass
        return asset.size

    @staticmethod
    def _smoothed_speed(previous: float, delta_bytes: int, delta_time: float) -> float:
        """Exponentially smoothed bytes/second estimate."""
        if delta_time <= 0:
            return previous
        instant = delta_bytes / delta_time
        if previous <= 0:
            return instant
        return (_SPEED_ALPHA * instant) + ((1 - _SPEED_ALPHA) * previous)

    @staticmethod
    def _snapshot(downloaded: int, total: int, speed: float) -> DownloadProgress:
        """Build a progress snapshot with a derived ETA."""
        eta = -1.0
        if speed > 0 and total > 0 and downloaded <= total:
            eta = (total - downloaded) / speed
        return DownloadProgress(
            downloaded_bytes=downloaded,
            total_bytes=total,
            speed_bytes_per_sec=speed,
            eta_seconds=eta,
        )

    @staticmethod
    def _cleanup(part_path: Path) -> None:
        """Best-effort removal of a partial download; never masks the real error."""
        try:
            part_path.unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove partial download: %s", part_path)
