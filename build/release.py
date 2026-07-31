"""Release-artifact generation and validation for Pramaan Desktop.

This module owns everything about the *shipping artifacts* of a release --
their canonical filenames, the ``SHA256SUMS.txt`` checksum manifest, and the
final pre-publish validation gate. It is deliberately kept separate from the
build orchestration in :mod:`build` (which owns PyInstaller, version-file
generation, and installer invocation), satisfying the Phase 4 requirement to
"separate release generation logic from build logic".

Design notes:
    * **Naming SSOT.** :func:`setup_exe_name` / :func:`portable_zip_name` are the
      single source of truth for artifact names. The NSIS script
      (``installer/folderhash.nsi``) mirrors the same
      ``Pramaan-<version>-Setup.exe`` convention -- the two MUST stay in sync.
    * **No build/UI coupling.** This module depends only on the standard library
      (``hashlib`` + ``pathlib``). It never imports PyInstaller, Qt, or the
      ``app`` package, so later phases -- Phase 8 (SHA256 verification) and
      Phase 11 (GitHub Actions CI) -- can import and reuse :func:`release_artifacts`
      and :func:`sha256_file` without pulling in build tooling.
    * **Checksum format.** ``SHA256SUMS.txt`` uses the coreutils text format
      (``"<hex>  <filename>"``, two spaces) so it verifies directly with
      ``sha256sum -c`` and is trivially parsed by the in-app updater
      (see ``docs/release/UPDATE_ARCHITECTURE.md`` Section 5).

See ``.ai-docs/BUILD_SYSTEM.md`` and ``docs/release/BUILD_ARCHITECTURE.md``.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

#: Project root, resolved from this file's location (``build/release.py``).
PROJECT_ROOT = Path(__file__).resolve().parent.parent

#: Default output directory for shipping artifacts.
DIST_DIR = PROJECT_ROOT / "dist"

#: Canonical checksum manifest filename published alongside the artifacts.
SHA256SUMS_NAME = "SHA256SUMS.txt"

#: Streaming read size for hashing (1 MiB) -- bounded memory for large installers.
_CHUNK_SIZE = 1024 * 1024


def versioned_setup_exe_name(version: str) -> str:
    """Return the versioned installer filename."""
    return f"Pramaan-{version}-Setup.exe"

def unversioned_setup_exe_name(version: str) -> str:
    """Return the unversioned installer filename."""
    return "Pramaan-Setup.exe"


def portable_zip_name(version: str) -> str:
    """Return the canonical portable-archive filename for *version*."""
    return f"Pramaan-{version}-portable.zip"


@dataclass(frozen=True)
class ReleaseArtifact:
    """A single shipping artifact and whether the release gate requires it.

    Attributes:
        filename: Expected on-disk name within the ``dist/`` directory.
        required: When ``True``, its absence fails :func:`validate_release`. The
            installer is registered as optional by default because NSIS is not
            available on every build host (e.g. non-Windows / no ``makensis``);
            CI (Phase 11) can promote it to required via ``require_installer``.
    """

    filename: str
    required: bool


def release_artifacts(
    version: str, *, require_installer: bool = False
) -> list[ReleaseArtifact]:
    """Return the ordered artifact specification for *version*.

    This is the extension point later phases build on: Phase 8 verification and
    Phase 11 CI enumerate this list rather than re-deriving artifact names,
    keeping naming in one place.
    """
    return [
        ReleaseArtifact(versioned_setup_exe_name(version), required=require_installer),
        ReleaseArtifact(unversioned_setup_exe_name(version), required=require_installer),
        ReleaseArtifact(portable_zip_name(version), required=True),
    ]


def sha256_file(path: Path, chunk_size: int = _CHUNK_SIZE) -> str:
    """Return the SHA-256 hex digest of *path*, read in fixed-size chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def validate_release(
    version: str,
    dist_dir: Path = DIST_DIR,
    *,
    require_installer: bool = False,
) -> list[Path]:
    """Validate that every required release artifact exists with its canonical name.

    This is the Phase 4 "validate output names before the build finishes / fail
    the build if required artifacts are missing" gate.

    Args:
        version: The SSOT version the artifacts are expected to be named after.
        dist_dir: Directory the artifacts should live in.
        require_installer: Treat the ``Setup.exe`` installer as mandatory.

    Returns:
        Resolved paths of every artifact that is present (required or optional),
        in canonical order, for downstream checksum generation.

    Raises:
        SystemExit: If *dist_dir* is missing, or any *required* artifact is
            absent or misnamed.
    """
    if not dist_dir.is_dir():
        raise SystemExit(f"[release] Dist directory not found: {dist_dir}")

    present: list[Path] = []
    errors: list[str] = []
    for artifact in release_artifacts(version, require_installer=require_installer):
        path = dist_dir / artifact.filename
        if path.is_file():
            present.append(path)
        elif artifact.required:
            errors.append(f"Missing required artifact: {artifact.filename}")
        else:
            logger.info("Optional artifact not present: %s", artifact.filename)
            print(f"[release] Optional artifact not present (skipping): {artifact.filename}")

    if errors:
        print("[release] RELEASE VALIDATION FAILED:")
        for err in errors:
            print(f"  [X] {err}")
        raise SystemExit(1)

    return present


def write_sha256sums(artifacts: list[Path], dist_dir: Path = DIST_DIR) -> Path:
    """Write ``dist/SHA256SUMS.txt`` covering *artifacts* and return its path.

    Only base filenames are recorded (no directory components) so the manifest
    is location-independent once uploaded to GitHub Releases. Uses the coreutils
    two-space text format so ``sha256sum -c SHA256SUMS.txt`` verifies it directly.
    """
    print("Generating SHA256SUMS...")
    try:
        lines = [f"{sha256_file(path)}  {path.name}" for path in artifacts]
        target = dist_dir / SHA256SUMS_NAME
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("✔ SHA256SUMS.txt generated\n")
        return target
    except Exception as e:
        raise RuntimeError(f"checksum generation failed: {e}") from e


def generate_release(
    version: str,
    dist_dir: Path = DIST_DIR,
    *,
    require_installer: bool = False,
) -> Path:
    """Validate shipping artifacts, then write ``SHA256SUMS.txt``.

    This is the Phase 4 release entry point invoked by the build orchestrator
    once the installer and portable archive have been produced.

    Returns:
        Path to the generated ``SHA256SUMS.txt``.

    Raises:
        SystemExit: Propagated from :func:`validate_release` when a required
            artifact is missing.
    """
    present = validate_release(version, dist_dir, require_installer=require_installer)
    return write_sha256sums(present, dist_dir)
