"""Forensic-safe digest wrapping utilities for the Export Engine v2.

Long digests (SHA3-512 / BLAKE2b are 128 hex characters) overflow report
line widths. The forensic-safe strategy is to break the digest into
fixed-width segments that are rendered on separate lines.

CRITICAL INVARIANTS:
  * No characters are ever inserted into or removed from the digest.
    (Zero-width space injection was evaluated and rejected.)
  * Concatenating the returned segments reproduces the digest exactly.
  * Verification always operates on the embedded manifest, which is
    never affected by visual wrapping.
"""

#: Fixed segment width. 64 hex characters per line means a SHA-256 digest
#: occupies exactly one line and SHA3-512 / BLAKE2b-512 exactly two.
DIGEST_LINE_WIDTH = 64


def chunk_digest(digest: str, width: int = DIGEST_LINE_WIDTH) -> list[str]:
    """Split *digest* into fixed-width segments for line-by-line rendering.

    Args:
        digest: The hex digest string. May be empty.
        width: Maximum characters per segment (default 64).

    Returns:
        A non-empty list of segments whose concatenation equals *digest*.
    """
    if width <= 0:
        raise ValueError("width must be positive")
    if not digest:
        return [""]
    return [digest[i:i + width] for i in range(0, len(digest), width)]
