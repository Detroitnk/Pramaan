# PRAMAAN Release Checklist

This document tracks the steps required to successfully publish a new version of PRAMAAN Desktop.

## Pre-Release Preparation
- [ ] Update version in `pyproject.toml`
- [ ] Update `CHANGELOG.md` with the latest changes
- [ ] Write Release Notes for the upcoming version
- [ ] Update screenshots (if UI changed)
- [ ] Verify documentation (`docs/`)
- [ ] Verify README links and branding
- [ ] Verify Issue Templates (`.github/ISSUE_TEMPLATE/`)

## Build & Validation
- [ ] Run automated tests
- [ ] Run diagnostics
- [ ] Build application via `python build/build.py --target all`
- [ ] Verify output assets in `dist/` (`Pramaan-<version>-Setup.exe`, `Pramaan-Setup.exe`, `Pramaan-<version>-portable.zip`)
- [ ] Generate and verify `SHA256SUMS.txt`

## GitHub Release & Publishing
- [ ] Create Git tag for the version (e.g., `v1.10.0`)
- [ ] Publish GitHub Release Draft
- [ ] Upload Installer (`.exe`)
- [ ] Upload Portable ZIP
- [ ] Upload Checksums (`SHA256SUMS.txt`)
- [ ] Publish Release to public

## Post-Release Verification
- [ ] Verify GitHub download links are functional
- [ ] Verify auto-update mechanisms in the live application
- [ ] Announce release
