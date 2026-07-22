# PRAMAAN Release History

This document tracks the detailed release history of the PRAMAAN application. Over time, this history can be used to automatically generate release notes or provide users with a complete changelog.

---

## 1.0.1 (Example Template)

**Release Date**: YYYY-MM-DD
**Commit**: `abcdef1`
**Tag**: `v1.0.1`
**Installer**: `Pramaan-1.0.1-Setup.exe`

### Major Changes
- Added "Check for Updates" feature tied to GitHub Releases
- Redesigned the Export Center UI architecture

### Bug Fixes
- Fixed PDF Export rendering bugs on Windows 11
- Resolved Export Center preview height constraints causing UI crush
- Fixed Verify functionality edge cases with deeply nested folders

### Known Issues
- Antivirus software may falsely flag the installer on first download (Standard PyInstaller behavior)

---

## 1.1.0

**Release Date**: 2026-07-21
**Commit**: `a1b2c3d`
**Tag**: `v1.1.0`
**Installer**: `Pramaan-1.1.0-Setup.exe`

### Major Changes
- Initial stable release of PRAMAAN Desktop
- Integrated high-performance folder hashing engine
- Added PDF, CSV, DOCX, and JSON export support
- Introduced full theme support (Light/Dark/System)
