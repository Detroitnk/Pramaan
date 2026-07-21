"""Hash algorithm registry for FolderHash CLI.

Every supported algorithm is described by a :class:`HashAlgorithm` and stored
in a :class:`HashRegistry`. New algorithms — including future non-stdlib ones
such as BLAKE3 — are added by registering a new entry; no other module needs
to change.

Checksum functions (CRC32, Adler32) do not share ``hashlib``'s interface, so
a small adapter gives every algorithm the same ``update()`` / ``hexdigest()``
surface. The hash engine therefore treats all algorithms uniformly.
"""

from __future__ import annotations

import hashlib
import zlib
from dataclasses import dataclass
from typing import Callable, Protocol

from folderhash.exceptions import AlgorithmNotFoundError


class Hasher(Protocol):
    """Minimal streaming-hash interface used by the hash engine."""

    def update(self, data: bytes) -> None:
        """Feed a chunk of bytes into the hash state."""
        ...

    def hexdigest(self) -> str:
        """Return the final digest as a hexadecimal string."""
        ...


class _ZlibChecksum:
    """Adapter exposing zlib checksums (CRC32, Adler32) as a ``Hasher``."""

    def __init__(self, func: Callable[[bytes, int], int], seed: int) -> None:
        self._func = func
        self._value = seed

    def update(self, data: bytes) -> None:
        self._value = self._func(data, self._value)

    def hexdigest(self) -> str:
        return f"{self._value & 0xFFFFFFFF:08x}"


@dataclass(frozen=True)
class HashAlgorithm:
    """A registered hash algorithm.

    Attributes:
        name: Canonical display name (e.g. ``"SHA3-256"``).
        factory: Zero-argument callable producing a fresh ``Hasher``.
    """

    name: str
    factory: Callable[[], Hasher]

    def create(self) -> Hasher:
        """Return a fresh hasher instance for one file."""
        return self.factory()


class HashRegistry:
    """Ordered registry of available hash algorithms.

    Lookup is case-insensitive by name. Registration order defines menu
    order in the interactive selector.
    """

    def __init__(self) -> None:
        self._algorithms: dict[str, HashAlgorithm] = {}

    def register(self, algorithm: HashAlgorithm) -> None:
        """Add an algorithm to the registry.

        Args:
            algorithm: The algorithm to register.

        Raises:
            ValueError: If an algorithm with the same name already exists.
        """
        key = algorithm.name.lower()
        if key in self._algorithms:
            raise ValueError(f"Algorithm already registered: {algorithm.name}")
        self._algorithms[key] = algorithm

    def get(self, name: str) -> HashAlgorithm:
        """Return the algorithm registered under ``name``.

        Raises:
            AlgorithmNotFoundError: If no such algorithm exists.
        """
        try:
            return self._algorithms[name.lower()]
        except KeyError:
            raise AlgorithmNotFoundError(name) from None

    def all(self) -> list[HashAlgorithm]:
        """Return all algorithms in registration order."""
        return list(self._algorithms.values())

    def __len__(self) -> int:
        return len(self._algorithms)


def _hashlib_factory(name: str) -> Callable[[], Hasher]:
    """Build a factory for a named ``hashlib`` constructor."""
    return lambda: hashlib.new(name)


def build_default_registry() -> HashRegistry:
    """Create the registry containing all Phase 1 algorithms.

    Order here defines the numbering of the interactive selection menu.
    """
    registry = HashRegistry()
    hashlib_backed = [
        ("MD5", "md5"),
        ("SHA1", "sha1"),
        ("SHA224", "sha224"),
        ("SHA256", "sha256"),
        ("SHA384", "sha384"),
        ("SHA512", "sha512"),
        ("SHA3-224", "sha3_224"),
        ("SHA3-256", "sha3_256"),
        ("SHA3-384", "sha3_384"),
        ("SHA3-512", "sha3_512"),
        ("BLAKE2b", "blake2b"),
        ("BLAKE2s", "blake2s"),
    ]
    for display_name, hashlib_name in hashlib_backed:
        registry.register(
            HashAlgorithm(name=display_name, factory=_hashlib_factory(hashlib_name))
        )
    registry.register(
        HashAlgorithm(name="CRC32", factory=lambda: _ZlibChecksum(zlib.crc32, 0))
    )
    registry.register(
        HashAlgorithm(name="Adler32", factory=lambda: _ZlibChecksum(zlib.adler32, 1))
    )
    return registry
