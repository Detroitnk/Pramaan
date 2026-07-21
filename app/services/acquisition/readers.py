"""Standard evidence acquisition reader.

Purpose:
    Implements :class:`StandardReader`, the default :class:`ReaderInterface`
    that acquires files through the ordinary buffered file API
    (``open(path, "rb")``).

Responsibilities:
    - Open a discovered file, stream its bytes in fixed-size chunks, and feed
      them to the cryptographic hash layer.
    - Trap I/O failures at the handle-acquisition boundary and map each onto an
      explicit forensic :class:`FileStatus`.
    - Return an immutable :class:`AcquisitionResult` for every attempt.

Usage notes:
    Crypto is delegated to ``folderhash.algorithms`` -- the same
    :class:`~folderhash.algorithms.HashAlgorithm` units the CLI ``HashEngine``
    uses -- so this reader never implements hashing and the hash layer never
    opens files (see EVIDENCE_ACQUISITION_ARCHITECTURE.md, section 3).

    Phase 1A note: nothing wires this reader into the running scan pipeline yet.

Extension guidelines:
    Detect permissions only at the moment of acquisition (never ``os.access``);
    this avoids TOCTOU races and matches PERMISSION_HANDLING_ARCHITECTURE.md.
"""

from __future__ import annotations

import errno

from folderhash.algorithms import HashAlgorithm
from folderhash.config import DEFAULT_CHUNK_SIZE
from folderhash.models import FileRecord
from app.models.acquisition import AcquisitionResult
from app.models.status import FileStatus
from app.services.acquisition.interfaces import ReaderInterface

#: Windows sharing-violation error code (ERROR_SHARING_VIOLATION). Surfaced by
#: ``OSError.winerror`` when a file is exclusively locked by another process.
_WINERROR_SHARING_VIOLATION = 32
#: Windows lock-violation error code (ERROR_LOCK_VIOLATION).
_WINERROR_LOCK_VIOLATION = 33


class StandardReader(ReaderInterface):
    """Acquire files via the standard buffered file API.

    One reader instance is configured once with the algorithms to compute and
    then applied to every discovered file, mirroring how ``HashEngine`` is
    constructed per scan.
    """

    def __init__(
        self,
        algorithms: list[HashAlgorithm],
        chunk_size: int = DEFAULT_CHUNK_SIZE,
    ) -> None:
        """Initialize the reader.

        Args:
            algorithms: Algorithms to compute for every acquired file.
            chunk_size: Bytes read per iteration; must be positive.

        Raises:
            ValueError: If no algorithms are given or chunk size is invalid.
        """
        if not algorithms:
            raise ValueError("At least one hash algorithm is required")
        if chunk_size <= 0:
            raise ValueError("Chunk size must be positive")
        self._algorithms = list(algorithms)
        self._chunk_size = chunk_size

    @property
    def method_name(self) -> str:
        """Stable identifier recorded on every result."""
        return "StandardReader"

    @property
    def algorithm_names(self) -> list[str]:
        """Display names of the configured algorithms, in selection order."""
        return [algo.name for algo in self._algorithms]

    def acquire(self, record: FileRecord) -> AcquisitionResult:
        """Open, stream, and hash one file, trapping I/O failures.

        Args:
            record: The discovered file to acquire.

        Returns:
            An immutable :class:`AcquisitionResult`. On success the status is
            ``ACQUIRED`` and ``hash_value`` carries the primary digest; on
            failure the status is the matching forensic state and
            ``hash_value`` is ``None``.
        """
        path = str(record.path)
        hashers = [(algo.name, algo.create()) for algo in self._algorithms]
        bytes_read = 0

        try:
            # Trap at the I/O boundary: detect permissions exactly when the
            # handle is acquired, never via a prior os.access() check (TOCTOU).
            with record.path.open("rb") as stream:
                while chunk := stream.read(self._chunk_size):
                    bytes_read += len(chunk)
                    for _, hasher in hashers:
                        hasher.update(chunk)
        except PermissionError as exc:
            # On Windows a sharing/lock violation is raised as PermissionError
            # (winerror 32/33) even though the ACL grants access -- that is a
            # LOCKED file, not ACCESS_DENIED. Disambiguate on winerror.
            if getattr(exc, "winerror", None) in (
                _WINERROR_SHARING_VIOLATION,
                _WINERROR_LOCK_VIOLATION,
            ):
                status = FileStatus.LOCKED
            else:
                status = FileStatus.ACCESS_DENIED
            return self._failure(
                path, status, exc,
                bytes_read=bytes_read, retry_recommended=True,
            )
        except FileNotFoundError as exc:
            return self._failure(
                path, FileStatus.NOT_FOUND, exc,
                bytes_read=bytes_read, retry_recommended=False,
            )
        except IsADirectoryError as exc:
            return self._failure(
                path, FileStatus.UNSUPPORTED, exc,
                bytes_read=bytes_read, retry_recommended=False,
            )
        except OSError as exc:
            # A sharing/lock violation means the file is exclusively held by
            # another process -> LOCKED; anything else is a generic read error.
            if getattr(exc, "winerror", None) in (
                _WINERROR_SHARING_VIOLATION,
                _WINERROR_LOCK_VIOLATION,
            ) or exc.errno in (errno.EACCES, errno.EAGAIN):
                status = FileStatus.LOCKED
                retry = True
            else:
                status = FileStatus.HASH_FAILED
                retry = False
            return self._failure(
                path, status, exc, bytes_read=bytes_read, retry_recommended=retry,
            )

        # Preserve every configured algorithm's digest, in configuration order
        # (so the first entry is the primary algorithm). Downstream consumers
        # depend on the full per-algorithm map, not just one digest.
        digests = {name: hasher.hexdigest() for name, hasher in hashers}
        return AcquisitionResult(
            path=path,
            status=FileStatus.ACQUIRED,
            digests=digests,
            bytes_read=bytes_read,
            acquisition_method=self.method_name,
            error_code=None,
            error_message=None,
            retry_recommended=False,
        )

    def _failure(
        self,
        path: str,
        status: FileStatus,
        exc: OSError,
        *,
        bytes_read: int,
        retry_recommended: bool,
    ) -> AcquisitionResult:
        """Build an :class:`AcquisitionResult` for a trapped I/O failure."""
        return AcquisitionResult(
            path=path,
            status=status,
            digests={},
            bytes_read=bytes_read,
            acquisition_method=self.method_name,
            error_code=getattr(exc, "winerror", None) or exc.errno,
            error_message=exc.strerror or str(exc),
            retry_recommended=retry_recommended,
        )
