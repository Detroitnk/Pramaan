"""Build automation for FolderHash Desktop.

Orchestrates the PyInstaller build, portable archive creation, release directory
layout, and post-build validation. Kept intentionally focused for Version 0.1.0;
installer steps delegate to the NSIS/WiX scripts in ``installer/``.

Usage:
    python build/build.py                 # build the exe bundle
    python build/build.py --target all    # exe + portable + installer guidance
    python build/build.py --target release # exe + release directory layout

See ``.ai-docs/BUILD_SYSTEM.md``.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# Release-artifact naming, checksums, and the final validation gate live in a
# dedicated module so release generation stays separated from build logic
# (Phase 4). ``build/`` is not a package, so import by adding it to sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import release  # noqa: E402  (path-dependent import; see comment above)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPEC = PROJECT_ROOT / "build" / "folderhash-desktop.spec"
DIST_DIR = PROJECT_ROOT / "dist"
BUNDLE_DIR = DIST_DIR / "Pramaan"
RELEASE_DIR = DIST_DIR / "release"

#: Accepted version format: strict MAJOR.MINOR.PATCH (semver core, no pre-release
#: suffix) so the Windows VERSIONINFO 4-tuple and installer version compare are
#: always well-formed.
_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def get_version() -> str:
    """Extract and validate the single-source version from pyproject.toml.

    Raises:
        RuntimeError: If the version key is absent or is not strict
            ``MAJOR.MINOR.PATCH`` (which would produce an invalid Windows
            version resource or break the installer's ``VersionCompare``).
    """
    pyproject_path = PROJECT_ROOT / "pyproject.toml"
    with open(pyproject_path, "rb") as f:
        import tomllib
        version = tomllib.load(f)["project"]["version"]

    if not _VERSION_RE.match(version):
        raise RuntimeError(
            f"Version '{version}' in pyproject.toml is not strict "
            "MAJOR.MINOR.PATCH (e.g. '1.1.0'). Release builds require a "
            "3-part numeric version so the Windows version resource and "
            "installer upgrade logic stay valid."
        )
    return version


def _sha256_file(path: Path) -> str:
    """Return the SHA-256 hex digest of *path*.

    Thin delegate to :func:`release.sha256_file` -- hashing lives in one place
    (the release module) so build and release logic never diverge.
    """
    return release.sha256_file(path)


def _build_timestamp() -> str:
    """UTC build timestamp (ISO 8601).

    Honours ``SOURCE_DATE_EPOCH`` when set so reproducible-build pipelines can
    pin a deterministic timestamp; otherwise uses the current UTC time.
    """
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch and epoch.isdigit():
        return datetime.fromtimestamp(int(epoch), tz=timezone.utc).isoformat()
    return datetime.now(timezone.utc).isoformat()


def generate_version_files(version: str) -> None:
    """Generate version_info.txt and _version.py based on the SSOT version."""
    print(f"[build] Centralizing version {version}...")
    
    # 1. Generate version_info.txt
    template_path = PROJECT_ROOT / "build" / "version_info.txt.in"
    target_path = PROJECT_ROOT / "build" / "version_info.txt"
    if not template_path.exists():
         raise RuntimeError(f"Missing {template_path}")
    
    version_tuple = ", ".join(version.split(".")) + ", 0"
    version_str = f"{version}.0"
    
    content = template_path.read_text(encoding="utf-8")
    content = content.replace("{VERSION_TUPLE}", version_tuple)
    content = content.replace("{VERSION_STR}", version_str)
    target_path.write_text(content, encoding="utf-8")
    
    # 2. Generate app/_version.py
    version_py_path = PROJECT_ROOT / "app" / "_version.py"
    version_py_path.write_text(f'__version__ = "{version}"\n', encoding="utf-8")


def build_exe(clean: bool = True) -> None:
    """Run PyInstaller against the spec file."""
    if clean:
        print("[build] Running pre-build clean (cleaning __pycache__ and dist/)...")
        subprocess.run([sys.executable, "clean.py"], check=True, cwd=str(PROJECT_ROOT))

    cmd = [
    sys.executable,
    "-m",
    "PyInstaller",
    str(SPEC),
    "--noconfirm",
    ]
    
    if clean:
        cmd.append("--clean")
    print(f"[build] {' '.join(cmd)}")
    subprocess.run(cmd, check=True, cwd=str(PROJECT_ROOT))
    print("[build] Executable bundle written to dist/Pramaan/")
    _post_build_validate()
    _write_build_info(get_version())


def _write_build_info(version: str) -> None:
    """Write ``BUILD_INFO.json`` into the bundle recording build provenance.

    Captures the version, UTC build time, tool versions, and host platform so a
    shipped bundle is self-describing. Read at runtime is optional; this is
    provenance metadata, not a trust anchor.
    """
    try:
        import PyInstaller  # type: ignore

        pyinstaller_version = getattr(PyInstaller, "__version__", "unknown")
    except Exception:  # noqa: BLE001 - provenance only, never fail the build
        pyinstaller_version = "unknown"

    info = {
        "product": "Pramaan",
        "version": version,
        "build_timestamp_utc": _build_timestamp(),
        "python_version": platform.python_version(),
        "pyinstaller_version": pyinstaller_version,
        "build_platform": platform.platform(),
        "build_machine": platform.machine(),
    }
    target = BUNDLE_DIR / "BUILD_INFO.json"
    target.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print(f"[build] Wrote build provenance: {target}")


def _post_build_validate() -> None:
    """Validate that the PyInstaller bundle contains required files."""
    print("[build] Running post-build validation...")
    errors: list[str] = []

    exe = BUNDLE_DIR / "Pramaan.exe"
    if not exe.exists():
        errors.append(f"Missing executable: {exe}")

    def resolve_dir(name: str) -> Path:
        candidates = (
            BUNDLE_DIR / name,
            BUNDLE_DIR / "_internal" / name,
        )

        for candidate in candidates:
            if candidate.is_dir():
                return candidate

        return candidates[-1]

    assets_dir = resolve_dir("assets")
    if not assets_dir.is_dir():
        errors.append(f"Missing assets directory: {assets_dir}")
    else:
        icon = assets_dir / "icons" / "icon.ico"
        if not icon.exists():
            errors.append(f"Missing application icon: {icon}")

    engine_dir = resolve_dir("folderhash")
    if not engine_dir.is_dir():
        errors.append(f"Missing bundled engine: {engine_dir}")

    if errors:
        print("[build] POST-BUILD VALIDATION FAILED:")
        for err in errors:
            print(f"  ✗ {err}")
        raise SystemExit(1)
    else:
        print("[build] Post-build validation PASSED.")
        print(f"  [OK] Executable:  {exe}")
        print(f"  [OK] Assets:      {assets_dir}")
        print(f"  [OK] Engine:      {engine_dir}")


def build_release() -> None:
    """Create a release directory layout with docs and license."""
    if not BUNDLE_DIR.is_dir():
        raise SystemExit("[build] Run the exe build first (dist/Pramaan/ missing).")

    print("[build] Creating release layout...")
    release = RELEASE_DIR
    if release.exists():
        shutil.rmtree(release)

    # Copy the entire bundle.
    shutil.copytree(BUNDLE_DIR, release / "Pramaan")

    # Copy documentation.
    docs_src = PROJECT_ROOT / "docs"
    docs_dst = release / "Pramaan" / "docs"
    if docs_src.is_dir():
        shutil.copytree(docs_src, docs_dst, dirs_exist_ok=True)

    # Copy LICENSE and README.
    for name in ("LICENSE", "README.md"):
        src = PROJECT_ROOT / name
        if src.exists():
            shutil.copy2(src, release / "Pramaan" / name)

    _write_release_manifest(release / "Pramaan", get_version())

    print(f"[build] Release layout written to {release}/Pramaan/")


def _write_release_manifest(root: Path, version: str) -> None:
    """Write per-file SHA256 sidecars plus a signed-in-spirit RELEASE_MANIFEST.json.

    Hashes every shipped file under *root* (excluding the manifest itself and
    any prior ``.sha256`` sidecars) so a downloader can verify artifact
    integrity. This is an *integrity* aid (detects corruption/accidental
    change), NOT a trust anchor: the manifest is plain JSON and is not
    cryptographically signed, so it does not by itself prove authorship.
    """
    manifest_path = root / "RELEASE_MANIFEST.json"

    entries: list[dict[str, object]] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        if path.name == manifest_path.name or path.suffix == ".sha256":
            continue
        rel = path.relative_to(root).as_posix()
        sha = _sha256_file(path)
        entries.append({"path": rel, "size": path.stat().st_size, "sha256": sha})
        # Per-file sidecar for standard external verification tools.
        (path.parent / (path.name + ".sha256")).write_text(
            f"{sha} *{path.name}\n", encoding="utf-8"
        )

    manifest = {
        "product": "Pramaan",
        "version": version,
        "generated_at_utc": _build_timestamp(),
        "hash_algorithm": "SHA256",
        "file_count": len(entries),
        "files": entries,
        "note": (
            "Per-file SHA256 for integrity verification. Plain JSON, not "
            "cryptographically signed; use it to detect corruption, not to "
            "prove authorship."
        ),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[build] Wrote release manifest ({len(entries)} files): {manifest_path}")


def build_portable() -> None:
    """Zip the PyInstaller output into a versioned portable archive with a marker."""
    if not BUNDLE_DIR.is_dir():
        raise SystemExit("[build] Run the exe build first (dist/Pramaan/ missing).")
    print("Creating portable ZIP...")
    marker = BUNDLE_DIR / "portable.marker"
    marker.write_text("", encoding="utf-8")
    zip_name = release.portable_zip_name(get_version())
    archive = DIST_DIR / zip_name[: -len(".zip")]
    try:
        shutil.make_archive(str(archive), "zip", root_dir=str(BUNDLE_DIR))
        print("✔ Portable ZIP created\n")
    except Exception as e:
        raise RuntimeError(f"portable ZIP failed: {e}") from e
    finally:
        marker.unlink()


def build_installers(version: str) -> None:
    """Build NSIS/WiX installers (Windows + tooling required)."""
    if sys.platform != "win32":
        print("[build] Installers can only be built on Windows -- skipping.")
        return

    nsis_exe = shutil.which("makensis")
    nsi_script = PROJECT_ROOT / "installer" / "folderhash.nsi"

    if nsis_exe and nsi_script.exists():
        print("Building installer...")
        try:
            subprocess.run(
                [nsis_exe, f"/DAPP_VERSION={version}", str(nsi_script)],
                check=True,
                cwd=str(PROJECT_ROOT / "installer"),
            )
            print("✔ Installer created\n")
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"installer generation failed: {e}") from e
            
        print("Creating stable installer...")
        versioned = PROJECT_ROOT / "dist" / f"Pramaan-{version}-Setup.exe"
        unversioned = PROJECT_ROOT / "dist" / "Pramaan-Setup.exe"
        
        if not versioned.exists():
            raise RuntimeError(f"installer generation failed: {versioned} not found.")
            
        try:
            shutil.copy2(versioned, unversioned)
            print("✔ Pramaan-Setup.exe created\n")
        except Exception as e:
            raise RuntimeError(f"installer copy failed: {e}") from e
    else:
        raise RuntimeError("installer generation failed: makensis not found on PATH or nsi script missing.")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Build Pramaan Desktop")
    parser.add_argument(
        "--target",
        choices=["exe", "portable", "installer", "release", "all"],
        default="exe",
    )
    parser.add_argument("--no-clean", action="store_true")
    parser.add_argument(
        "--require-installer",
        action="store_true",
        help=(
            "Fail the release gate if the NSIS Setup.exe is absent. Off by "
            "default so dev hosts without NSIS can still build; CI enables it."
        ),
    )
    args = parser.parse_args()

    version = get_version()
    generate_version_files(version)

    if args.target in ("exe", "release", "all"):
        build_exe(clean=not args.no_clean)
    if args.target in ("release", "all"):
        build_release()
    if args.target in ("portable", "all"):
        build_portable()
    if args.target in ("installer", "all"):
        build_installers(version)

    if args.target == "all":
        release.generate_release(version, require_installer=args.require_installer)
        print("Build completed successfully.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
