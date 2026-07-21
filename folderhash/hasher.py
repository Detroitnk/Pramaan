"""Chunked hashing engine for FolderHash CLI.

The :class:`HashEngine` reads each file once, in fixed-size chunks, feeding
every selected algorithm in a single pass. Files are never loaded into
memory in full, so arbitrarily large inputs (disk images, memory dumps) are
handled safely.
"""

from __future__ import annotations

from pathlib import Path

from folderhash.algorithms import HashAlgorithm
from folderhash.config import DEFAULT_CHUNK_SIZE
from folderhash.models import FileRecord, FileStatus, HashResult


class HashEngine:
    """Computes digests for files using a fixed set of algorithms.

    One engine instance is configured once per scan with the algorithms the
    user selected, then applied to every discovered file.
    """

    def __init__(
        self,
        algorithms: list[HashAlgorithm],
        chunk_size: int = DEFAULT_CHUNK_SIZE,
    ) -> None:
        """Initialize the engine.

        Args:
            algorithms: Algorithms to compute for every file.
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
    def algorithm_names(self) -> list[str]:
        """Display names of the configured algorithms, in order."""
        return [algorithm.name for algorithm in self._algorithms]

    def hash_file(self, record: FileRecord) -> HashResult:
        """Hash one file with every configured algorithm in a single read.

        Errors (permission denied, vanished file, I/O failure) never
        propagate; they are captured in the returned result so a scan can
        always continue.

        Args:
            record: The file to hash.

        Returns:
            A :class:`HashResult` with status ``HASHED`` on success or
            ``ERROR`` with a reason on failure.
        """
        hashers = [(algo.name, algo.create()) for algo in self._algorithms]
        try:
            with record.path.open("rb") as stream:
                while chunk := stream.read(self._chunk_size):
                    for _, hasher in hashers:
                        hasher.update(chunk)
        except PermissionError:
            return self._error_result(record, "Permission denied")
        except FileNotFoundError:
            return self._error_result(record, "File not found (removed during scan)")
        except OSError as exc:
            return self._error_result(record, exc.strerror or str(exc))

        digests = {name: hasher.hexdigest() for name, hasher in hashers}
        return HashResult(record=record, status=FileStatus.HASHED, digests=digests)

    @staticmethod
    def _error_result(record: FileRecord, reason: str) -> HashResult:
        """Build an ``ERROR`` result for a file that could not be read."""
        return HashResult(record=record, status=FileStatus.ERROR, error=reason)


def hash_path(
    path: Path,
    algorithms: list[HashAlgorithm],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> dict[str, str]:
    """Convenience helper: hash a single path and return its digests.

    Primarily useful for tests and future verification features.

    Raises:
        OSError: If the file cannot be read.
    """
    hashers = [(algo.name, algo.create()) for algo in algorithms]
    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size):
            for _, hasher in hashers:
                hasher.update(chunk)
    return {name: hasher.hexdigest() for name, hasher in hashers}
