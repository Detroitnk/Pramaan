# PRAMAAN Repository Structure

This document outlines the high-level architecture of the PRAMAAN codebase. As the project grows, this map will help you remember where everything lives and what each component is responsible for.

```text
PRAMAAN
│
├── app/
│   ├── UI/          (PySide6 widgets, dialogs, and views)
│   ├── Services/    (Business logic, background workers, state management)
│   ├── Themes/      (Light/Dark mode styling and palette definitions)
│   └── Resources/   (Icons, images, and other embedded assets)
│
├── folderhash/
│   └── Core Engine  (The pure Python hashing and verification engine. No UI logic here.)
│
├── build/
│   └── Build System (build.py, PyInstaller specs, version generation)
│
├── installer/
│   └── NSIS         (Windows installer scripts to compile Setup.exe)
│
├── tests/
│   ├── Unit         (Isolated function tests)
│   ├── Integration  (End-to-end component tests)
│   └── UI           (Automated GUI tests)
│
├── docs/
│   ├── getting-started/ (Basics, repository map)
│   ├── release/         (SOPs, Playbooks, Architectures)
│   └── development/     (File references, UI guides, Testing standards)
│
└── pyproject.toml   (The single source of truth for version, config, and dependencies)
```

## Architectural Boundaries

1. **`folderhash/` vs `app/`**
   - `folderhash/` is the engine. It handles all file reading, hashing, verification logic, and algorithmic work. It should NEVER import PySide6 or know that a UI exists.
   - `app/` is the Desktop application. It handles user interaction, state, and themes, and delegates the heavy lifting to the `folderhash` engine via background workers.

2. **`build/` vs `installer/`**
   - `build/` is responsible for freezing the Python code into a standalone `.exe` or `.zip` (via PyInstaller).
   - `installer/` is responsible for taking that frozen `.exe` and wrapping it into a professional Windows Setup wizard (via NSIS).
