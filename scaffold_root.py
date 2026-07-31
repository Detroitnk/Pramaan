import os

BASE_DIR = r"C:\Users\gurja\Desktop\ZIP\folderhash-desktop"

def write_file(path, content):
    with open(os.path.join(BASE_DIR, path), "w", encoding="utf-8") as f:
        f.write(content)

root_readme = """<div align="center">
  <img src="docs/images/logos/pramaan-logo.png" alt="PRAMAAN Logo" width="200"/>
  <h1>PRAMAAN</h1>
  <p><strong>Professional Digital Forensics & File Integrity Verification Platform</strong></p>

  <p>
    <a href="https://github.com/nishant-kumar/folderhash-desktop/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/nishant-kumar/folderhash-desktop?style=for-the-badge"></a>
    <img alt="Platform" src="https://img.shields.io/badge/Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white">
    <img alt="Python" src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white">
    <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge"></a>
    <img alt="Downloads" src="https://img.shields.io/github/downloads/nishant-kumar/folderhash-desktop/total?style=for-the-badge">
  </p>
</div>

## Project Introduction

PRAMAAN (FolderHash Desktop) is a professional, production-ready Windows desktop application built for digital forensics, file integrity verification, and duplicate detection. It acts as a highly optimized presentation layer over the zero-dependency FolderHash CLI engine, ensuring that crucial evidence preservation processes like hashing, scanning, exporting, and verification are handled with strict reliability and zero compromise.

Designed specifically for Investigating Officers (IO), Police, Government officials, and Corporate investigators, PRAMAAN provides a strict, tamper-evident workflow from initial evidence ingestion to final verification reporting.

## Key Features

* **Multi-Algorithm Hashing**: Supports MD5, SHA1, SHA256, SHA512, and BLAKE2 for comprehensive forensic coverage.
* **Forensic Verification**: Strict manifest-based verification to guarantee chain of custody.
* **Duplicate Detection**: High-performance, exact-match duplicate detection using cryptographic digests.
* **Extensive Exports**: Export reports to CSV, JSON, HTML, TXT, and cryptographic Manifests.
* **Zero Telemetry**: Fully offline operation with no cloud upload or user tracking, ensuring absolute privacy.
* **High-Performance Scanning**: Optimized memory and threading model capable of scanning millions of files efficiently.

## Interface

![Dashboard](docs/images/dashboard/dashboard-overview.png)
> *Screenshot will be updated in the next stable release.*

## Quick Links

- [Documentation Portal](docs/README.md)
- [Issue Tracker](https://github.com/nishant-kumar/folderhash-desktop/issues)
- [Releases](https://github.com/nishant-kumar/folderhash-desktop/releases)

## Quick Installation

### Minimum Requirements
- **OS:** Windows 10 (64-bit) or later
- **RAM:** 4 GB (8 GB recommended for large forensic scans)
- **CPU:** 2.0 GHz dual-core or faster
- **Storage:** 200 MB free space

### Install Steps
1. Download the latest installer from the [Releases page](https://github.com/nishant-kumar/folderhash-desktop/releases).
2. Run `Pramaan-Setup-v1.x.exe`.
3. Follow the on-screen prompts to complete the installation.

*Note: A Portable version is also available for running directly from USB drives without installation.*

## Quick Start (3-Minute Guide)

1. **Launch PRAMAAN** and click on **New Scan**.
2. **Select Folder**: Choose the target directory containing your evidence.
3. **Configure Hash**: Select your desired algorithms (e.g., SHA256) in the Scan Configuration.
4. **Start Scan**: Click **Start**. The engine will recursively hash all files.
5. **Export Results**: Once completed, navigate to the Completion Hub and click **Export Manifest** to save a cryptographically secure record of the folder state.
6. **Verify**: Later, use the **Verify** feature against this Manifest to ensure no files were altered, added, or deleted.

## Documentation Index

For comprehensive details, please visit our [Documentation Portal](docs/README.md).

| Category | Description |
|---|---|
| **[Getting Started](docs/README.md#getting-started)** | Installation, requirements, and quick-start tutorials. |
| **[User Guide](docs/README.md#user-guide)** | Detailed step-by-step instructions on how to use every feature. |
| **[Features](docs/README.md#features)** | Deep dive into *what* the features are and *why* they exist. |
| **[Technical Docs](docs/README.md#technical-documentation)** | Architecture, threading, event systems, and security design. |
| **[Developer Docs](docs/README.md#developer-documentation)** | Setup, testing, and contribution guidelines. |
| **[Reference](docs/README.md#reference)** | Best practices, FAQs, Glossary, Changelogs, and Roadmap. |
"""

contributing_md = """# Contributing to PRAMAAN

First off, thank you for considering contributing to PRAMAAN! We value community input and are excited to see how you can help improve the platform.

## How Can I Contribute?

### Reporting Bugs
This section guides you through submitting a bug report. Following these guidelines helps maintainers and the community understand your report, reproduce the behavior, and find related reports.
- Ensure the bug was not already reported by searching on GitHub under [Issues](https://github.com/nishant-kumar/folderhash-desktop/issues).
- If you're unable to find an open issue addressing the problem, open a new one. Be sure to include a title and clear description, as much relevant information as possible, and a code sample or an executable test case demonstrating the expected behavior that is not occurring.

### Suggesting Enhancements
- Open a new issue and detail your feature request.
- Explain *why* this enhancement would be useful to most users, especially focusing on digital forensics and integrity verification workflows.

### Pull Requests
1. Fork the repo and create your branch from `main`.
2. If you've added code that should be tested, add tests.
3. If you've changed APIs, update the documentation.
4. Ensure the test suite passes.
5. Make sure your code lints.
6. Issue that pull request!

## Code Style

We follow PEP 8 standard for Python code. Please ensure you run linters (e.g., `flake8` or `black`) before submitting your pull request. Refer to the [Developer Setup](docs/developer/setup.md) for more details.
"""

security_md = """# Security Policy

## Supported Versions

Currently, the following versions of PRAMAAN are supported with security updates:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

Security and data integrity are the core pillars of PRAMAAN, especially given its use in digital forensics.

If you discover a security vulnerability within PRAMAAN, please send an e-mail to the maintainers instead of opening a public issue. We will securely review the vulnerability and release an advisory along with a patch.

Please allow us up to 5 business days to respond. In your report, please include:
- A description of the vulnerability.
- Steps to reproduce the issue.
- Potential impact (e.g., data tampering, bypass of verification).
"""

code_of_conduct_md = """# Contributor Covenant Code of Conduct

## Our Pledge

We as members, contributors, and leaders pledge to make participation in our community a harassment-free experience for everyone, regardless of age, body size, visible or invisible disability, ethnicity, sex characteristics, gender identity and expression, level of experience, education, socio-economic status, nationality, personal appearance, race, religion, or sexual identity and orientation.

## Our Standards

Examples of behavior that contributes to a positive environment for our community include:
* Demonstrating empathy and kindness toward other people
* Being respectful of differing opinions, viewpoints, and experiences
* Giving and gracefully accepting constructive feedback
* Accepting responsibility and apologizing to those affected by our mistakes

Examples of unacceptable behavior include:
* The use of sexualized language or imagery, and sexual attention or advances of any kind
* Trolling, insulting or derogatory comments, and personal or political attacks
* Public or private harassment
* Publishing others' private information, such as a physical or email address, without their explicit permission

## Enforcement Responsibilities

Community leaders are responsible for clarifying and enforcing our standards of acceptable behavior and will take appropriate and fair corrective action in response to any behavior that they deem inappropriate, threatening, offensive, or harmful.

## Scope

This Code of Conduct applies within all community spaces, and also applies when an individual is officially representing the community in public spaces.
"""

docs_readme_md = """# PRAMAAN Documentation Portal

Welcome to the official documentation for **PRAMAAN Desktop**. This portal is organized by role and requirement to help you find exactly what you need.

## Navigation

### [Getting Started](getting-started/README.md)
Essential information for new users.
- [System Requirements](getting-started/requirements.md)
- [Installation Guide](getting-started/installation.md)
- [Quick Start](getting-started/quick-start.md)

### [User Guide](user-guide/README.md)
Step-by-step instructions on *how* to use the application.
- [Dashboard](user-guide/dashboard.md)
- [Scanning](user-guide/scanning.md)
- [Verification](user-guide/verification.md)
- [Duplicate Detection](user-guide/duplicates.md)
- [Settings](user-guide/settings.md)
- [Troubleshooting](user-guide/troubleshooting.md)
- [FAQ](user-guide/faq.md)

### [Features](features/README.md)
Deep dive into *what* PRAMAAN does and *why*.
- [Scanning Architecture](features/scanning.md)
- [Verification Mechanics](features/verification.md)
- [Duplicate Detection](features/duplicate-detection.md)
- [Exports System](features/exports.md)
- [Supported Hashes](features/supported-hashes.md)

### [Technical Documentation](technical/README.md)
Behind-the-scenes for system administrators and advanced users.
- [Architecture Overview](technical/architecture.md)
- [Threading & Execution](technical/threading.md)
- [Configuration Schema](technical/configuration.md)
- [Event System](technical/event-system.md)
- [Libraries & Dependencies](technical/libraries.md)
- [Performance & Optimization](technical/performance.md)
- [Security & Privacy](technical/security.md)
- [Export Formats Spec](technical/export-format-specification.md)

### [Developer Documentation](developer/README.md)
Guides for contributing to the PRAMAAN source code.
- [Developer Setup](developer/setup.md)
- [Release Process](developer/release-process.md)
- [Documentation Style Guide](developer/documentation-style.md)

### [Reference](reference/README.md)
Important contextual information and policies.
- [Forensic Best Practices](reference/forensic-best-practices.md)
- [Glossary](reference/glossary.md)
- [Project Structure](reference/project-structure.md)
- [Roadmap](reference/roadmap.md)
- [Release Notes](reference/release-notes.md)
- [Versioning Policy](reference/versioning.md)
- [Known Limitations](reference/known-limitations.md)

### [Architecture Decisions (ADR)](architecture-decisions/README.md)
Historical design choices.
- [Why PySide6?](architecture-decisions/001-why-pyside6.md)
- [Why a CLI Engine with a Desktop Frontend?](architecture-decisions/002-cli-engine-desktop-frontend.md)
- [Why Session Cache?](architecture-decisions/003-session-cache.md)

### [Examples](examples/README.md)
Sample files demonstrating output formats.
"""

files_to_write = {
    "README.md": root_readme,
    "CONTRIBUTING.md": contributing_md,
    "SECURITY.md": security_md,
    "CODE_OF_CONDUCT.md": code_of_conduct_md,
    "docs/README.md": docs_readme_md
}

for path, content in files_to_write.items():
    write_file(path, content)

print("Root docs generated successfully.")
