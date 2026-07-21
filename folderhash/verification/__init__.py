"""Hash verification and integrity checking for FolderHash CLI.

Provides :class:`~folderhash.verification.verifier.ManifestVerifier` for
comparing current file hashes against a previously generated manifest.
"""

from folderhash.verification.verifier import (
    FileVerifyResult,
    FileVerifyStatus,
    ManifestVerifier,
    VerificationReport,
)

__all__ = [
    "FileVerifyResult",
    "FileVerifyStatus",
    "ManifestVerifier",
    "VerificationReport",
]
