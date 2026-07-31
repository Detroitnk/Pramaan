# PROJECT SPECIFICATION

**Single Source of Truth (SSOT)**
**Applies to:** PRAMAAN Desktop v1.10.0

This document consolidates all verified project information into a single authoritative reference. Every statement is tagged based on its verification status:
- **[Repository Verified]**: Proven via code, commit history, configuration, or structural analysis.
- **[Repository Inferred]**: Supported by strong contextual evidence but lacking absolute confirmation.
- **[User Confirmation Required]**: Missing or ambiguous data requiring maintainer input.

---

## 1. Project Identity and Branding

- **Current Name:** PRAMAAN Desktop **[Repository Verified]** (Source: `app/constants.py`)
- **Legacy Name:** FolderHash Desktop **[Repository Verified]**
- **Tagline:** "Digital Integrity Suite" **[Repository Verified]**
- **Description:** "Pramaan is a professional Digital Integrity Suite for generating, verifying, and preserving cryptographic evidence with long-term reproducibility." **[Repository Verified]**
- **Current Version:** v1.10.0 **[Repository Verified]** (Source: `pyproject.toml`)

## 2. Complete Version History

- **v1.10.0**: Current active version. **[Repository Verified]**
- **v1.9.0**: Minor bug fixes ("partially fixed" via commit `5c4b15a`). **[Repository Verified]**
- **v1.8.0**: Introduction of Support & Diagnostic modes. **[Repository Verified]**
- **v1.1.0**: Core features (Scan, Verify, Export, Duplicates, Settings). **[Repository Verified]** (Source: `CHANGELOG.md`)
- **v1.2.0 - v1.7.0 timeline and exact release dates**: **[User Confirmation Required]**

## 3. Branding Migration (FolderHash → PRAMAAN)

- **Migration Process**: Executed under "Phase 5.1 PRAMAAN branding & version isolation" (commit `0b17557`). **[Repository Verified]**
- **Asset Updates**: Updated logos (`source_logo.png` found), UI headers, and AppID to "Pramaan". **[Repository Verified]**

## 4. UI Evolution

- **Design System**: Built on a reactive Dark/Light theme manager compiled to Qt stylesheets. **[Repository Verified]**
- **Phase 3 & 4 Redesign**: Complete premium UI redesign and design system consolidation executed across multiple commits (`31fc1e5`, `dba5af4`). **[Repository Verified]**
- **Views**: Dashboard, Scan, Verify, Report, Export, Duplicates, Settings. **[Repository Verified]** (Source: `app/constants.py`)

## 5. Feature Evolution

- **Dashboard**: Features recent history, pinned folders, and system metrics. **[Repository Verified]**
- **Scanning**: Directory traversal, hidden file exclusions, symlink protection (inode loops). **[Repository Verified]**
- **Completion Hub**: Post-scan routing to Export and Verify workflows. **[Repository Verified]**
- **Multi-threaded Hashing & Memory Pagination (Milestone 7)**: **[Repository Inferred]** (Mentioned as planned in `.ai-docs/FEATURE_MATRIX.md`; assumed implemented by v1.10.0, but functionality details require confirmation).
- **Exact list of newly added features since v1.1.0**: **[User Confirmation Required]**

## 6. Settings

- **Configuration Engine**: JSON-backed (`config.json`), dynamic configuration via `DesktopConfig` and `ConfigService` with real-time UI updates via `EventBus`. **[Repository Verified]**
- **Exact list of new configurable settings in v1.10.0**: **[User Confirmation Required]**

## 7. Supported Hash Algorithms

- **Total Count**: 14 algorithms supported. **[Repository Verified]**
- **Primary Algorithms**: SHA-2 (224/256/384/512), SHA-3 (224/256/384/512), BLAKE2 (b/s), CRC32, Adler32, MD5, SHA1. **[Repository Verified]** (Source: `CHANGELOG.md`)

## 8. Export System

- **Formats**: CSV, HTML, JSON, Manifest. **[Repository Verified]**
- **New Formats (DOCX, PDF)**: **[Repository Inferred]** Repository evidence indicates support may exist; maintainer confirmation is pending.

## 9. Verification System

- **Capabilities**: Strict verification, ignore timestamps, valid/error mismatch detection. **[Repository Verified]**

## 10. Duplicate Detection

- **Detection Model**: Exact Match Detection using cryptographic hashes (not fuzzy hashing). **[Repository Verified]**
- **Heuristic Pruning**: **[Repository Inferred]** (Planned as a 3-phase Size -> 4K -> Full optimization; assumed present).

## 11. Diagnostics

- **Diagnostic Mode**: Fully implemented and integrated into the application (Added in V1.8.0). **[Repository Verified]** (Source: Git commit `6ccfe10` & `app/diagnostics/`).
- **Support Workflows**: **[User Confirmation Required]** (Need details on how the user actually interacts with the support/diagnostic bundle).

## 12. Auto-updater

- **Service Status**: Update service implemented (commit `5546928`). **[Repository Verified]**
- **Event Hook**: Emits `update.available` payload when a newer version exists. **[Repository Verified]** (Source: `app/constants.py`)

## 13. Architecture

- **Platform Layer**: OS integration, data paths, native dialogs. **[Repository Verified]**
- **UI Layer**: PySide6 framework. **[Repository Verified]**
- **Services Layer**: Background execution, `EventBus`, `ConfigService`. **[Repository Verified]**
- **Engine Layer**: Vendored `folderhash` CLI package. **[Repository Verified]**
- **Threading Model**: `QThreadPool` via `QRunnable` marshaling data back to MainThread via signals. **[Repository Verified]**

## 14. Libraries and Dependencies

- **Core**: Python >= 3.10. **[Repository Verified]**
- **UI & System**: PySide6 >= 6.7, psutil >= 5.9. **[Repository Verified]**
- **Reporting**: reportlab >= 4.0, python-docx >= 1.1, pikepdf >= 8.0, rl-accel == 0.9.1. **[Repository Verified]** (Source: `requirements.txt`)

## 15. Performance Improvements

- **Optimization Status**: The system was designed to handle 1M+ file scans. **[Repository Verified]**
- **Current v1.10.0 Benchmarks**: **[User Confirmation Required]** (Requires explicit runtime and memory usage metrics).

## 16. Known Limitations

- **Legacy Limitations**: Locked files by Windows OS, Network/SMB latency. **[Repository Verified]**
- **New v1.10.0 Limitations**: **[User Confirmation Required]**

## 17. Repository Structure

- `app/`: Main application source (core, ui, services, diagnostics, models, etc.). **[Repository Verified]**
- `folderhash/`: Bundled CLI engine. **[Repository Verified]**
- `docs/` / `.ai-docs/`: Project documentation. **[Repository Verified]**
- `tests/`: Comprehensive pytest suite. **[Repository Verified]**
- `installer/`: NSIS and WiX installer scripts. **[Repository Verified]**
- `build/`: Build and PyInstaller scripts. **[Repository Verified]**

## 18. Release Process

- **Packaging**: Single-directory bundle compiled via PyInstaller. **[Repository Verified]**
- **Installers**: NSIS installer (shortcuts, Add/Remove programs) and WiX MSI manifest. **[Repository Verified]**
- **Distribution**: GitHub Releases. **[Repository Verified]**

## 19. Future Roadmap

- **Vision Timeline**: **[User Confirmation Required]** (Historical documents reference external hashing binaries and session cache recovery, but their current status in v1.10.0 vs the future roadmap must be explicitly confirmed by the maintainer).

## 20. Architecture Decision Records (ADRs)

- **UI Framework Selection**: PySide6 chosen over Tkinter/CustomTkinter due to `QTableView` virtualization capabilities for massive datasets. **[Repository Verified]**
- **Engine Decoupling**: UI acts solely as a presentation layer over the CLI engine to ensure strict forensic processing integrity and headless capability. **[Repository Verified]**
- **Data Serialization**: JSON chosen for configurations and manifests. **[Repository Verified]**
- **Offline Assurance**: Zero telemetry/cloud sync designed directly into the architectural constraints. **[Repository Verified]**
