# PRAMAAN - Installer Implementation Blueprint (Phase 1)

This document provides a code-level blueprint for implementing Installer Upgrade Support. It maps the internal execution flows, file dependencies, and exact insertion points required to upgrade the current PRAMAAN installer.

---

## 1. Explicit Installer Policies

To ensure there is absolutely no ambiguity during implementation, the installer must enforce these definitions:

- **Install**: A fresh installation on a system where no prior version is detected.
- **Upgrade**: Replace application binaries with a newer version while strictly preserving user data, histories, and settings.
- **Repair**: Reinstall application files, recreate shortcuts, and rewrite registry entries (used when the same version is detected), but never modify user data.
- **Uninstall**: Remove *only* the specific files and directories managed by the installer. Must preserve user-created files, evidence, and portable data (`data/`) unless the user explicitly chooses a full cleanup via a future UI option.

---

## 2. Build Pipeline Dependency Analysis

Currently, version numbers are hardcoded. The required data flow to establish `pyproject.toml` as the Single Source of Truth (SSOT) is:

```mermaid
graph TD
    A[pyproject.toml (SSOT)] -->|Read by| B(build.py)
    B -->|Generates via regex/replace| C[build/version_info.txt]
    B -->|Generates| C2[app/_version.py]
    C -->|Read by| D[folderhash-desktop.spec]
    D -->|Bundled into| E[Pramaan.exe (Resource)]
    B -->|Passes /DAPP_VERSION=| F[makensis]
    F -->|Compiles| G[installer/folderhash.nsi]
    G -->|Outputs| H[Pramaan-x.x.x-Setup.exe]
```

**Required Change:** `build.py` must be modified to read `pyproject.toml`, inject the version into `version_info.txt.in` (which will become `version_info.txt`), and generate a `_version.py` for runtime consistency.

---

## 3. Installer Flow Analysis (NSIS)

The current NSIS installer follows this execution flow:

```text
Installer Launched
      │
      ▼
.onInit (Initialization)
      │  - Reads HKLM\...\InstallDir
      │  - Detects Version
      │  - Defines Mode (Install/Upgrade/Repair)
      ▼
MUI_PAGE_LICENSE (UI)
      │
      ▼
MUI_PAGE_DIRECTORY (UI)
      │
      ▼
MUI_PAGE_INSTFILES (UI)
      │
      ▼
Section "Install" (Execution)
      │  - Starts Logging to %ProgramData%\Pramaan\Logs\
      │  - Checks if Pramaan.exe is running (tasklist)
      │  - If Upgrade/Repair: Deterministically delete old binaries
      │  - Copies ..\dist\Pramaan\*.* to $INSTDIR
      │  - Runs Migration Hook (if applicable)
      │  - Creates Shortcuts
      │  - Writes Uninstaller & HKLM Registry Keys
      │  - Finalizes Log
      ▼
MUI_PAGE_FINISH (UI)
```

**Where to inject Upgrade logic:**
- **`.onInit`**: Must read the installed version, compare it with `${APP_VERSION}`, and determine the installation mode (Install / Upgrade / Repair / Downgrade).
- **`Section "Install"`**: Must execute a deterministic "Clean Old Binaries" step *before* copying `..\dist\Pramaan\*.*` if the mode is Upgrade or Repair.

---

## 4. Registry Flow

### Consistency Policy
Because the installer requires Admin privileges (`RequestExecutionLevel admin`), **all registry operations must strictly target `HKLM` (Per-Machine)**. Avoid `HKCU` to prevent upgrade detection failures across different user accounts.

### Required Modifications
1. **Read `DisplayVersion`**: In `.onInit`, read `DisplayVersion` from the HKLM Uninstall key to determine the currently installed version.
2. **Version Comparison**: Compare `DisplayVersion` against `${APP_VERSION}` (using NSIS macros like `VersionCompare`).
3. **Dynamic Writes**: Ensure `DisplayVersion` is written using the dynamic `${APP_VERSION}` passed from `build.py`, not a hardcoded string.

---

## 5. File Inventory & Deletion Strategy

The critical flaw in the current uninstaller is `RMDir /r "$INSTDIR"`. 

**Required Deletion Strategy (Deterministic Cleanup):**
Do *not* scan `dist/Pramaan` to generate deletion lists dynamically, as this couples cleanup to potentially unintended build artifacts. Instead, explicitly define the application-managed files/directories. 

In NSIS, implement explicit `Delete` and `RMDir` commands for exactly the directories PyInstaller is configured to bundle:
```nsis
; Upgrade / Uninstall Cleanup
Delete "$INSTDIR\Pramaan.exe"
Delete "$INSTDIR\Uninstall.exe"
Delete "$INSTDIR\LICENSE"
RMDir /r "$INSTDIR\_internal"
RMDir /r "$INSTDIR\assets"
RMDir /r "$INSTDIR\folderhash"
RMDir /r "$INSTDIR\docs"
```
This guarantees that no user data (like `$INSTDIR\data` or `$INSTDIR\portable.marker`) is touched, while completely refreshing the application binaries and avoiding orphaned DLLs.

> [!IMPORTANT]
> **Project Rule:** Whenever the build system is modified to bundle a new top-level directory or file (e.g., `plugins/`, `models/`), the explicit deletion rules in `folderhash.nsi` MUST be updated to include it.

---

## 6. Internal NSIS Blueprint (folderhash.nsi)

### `Function .onInit`
- **Required Modifications**:
  1. Read `DisplayVersion` from the HKLM Uninstall registry key.
  2. Include `WordFunc.nsh` and use `${VersionCompare}`.
  3. **Install**: If no version, proceed normally.
  4. **Upgrade**: If older version, set `$UpgradeMode` = "Upgrade". Change UI text.
  5. **Repair**: If same version, set `$UpgradeMode` = "Repair". 
  6. **Downgrade**: If newer version, prompt the user with a `MessageBox` ("A newer version is installed. Continue anyway?"). Do not hard block; allow them to choose.

### `Section "Install"`
- **Required Modifications**:
  1. **Logging**: Open a log file at `$PROGRAMDATA\Pramaan\Logs\install.log` (create dir if missing) and write "Installation started. Mode: $UpgradeMode".
  2. **Process Check**: Ensure Pramaan is closed.
  3. **Pre-Clean (Upgrade/Repair)**: Deterministically remove old binaries (see Section 5). Log "Old binaries removed."
  4. **Install**: `File /r "..\dist\Pramaan\*.*"`. Log "New binaries copied."
  5. **Registry/Shortcuts**: Always recreate shortcuts and rewrite HKLM registry keys (vital for true Repair functionality). Log success.

### `Section "Uninstall"`
- **Required Modifications**:
  1. Delete shortcuts.
  2. **[REPLACE]**: Remove `RMDir /r "$INSTDIR"`.
  3. **[NEW INJECTION]**: Execute deterministic deletion (see Section 5).
  4. Delete HKLM registry keys.
  5. Attempt non-recursive `RMDir "$INSTDIR"`. This will safely remove the directory *only* if it is empty.

---

## 7. Application Runtime Consistency

To ensure the About Dialog, Logs, and UI display the exact same version as the installer and EXE properties:
- `app/constants.py` must no longer hardcode `DESKTOP_VERSION = "1.0.0"`.
- `build.py` should generate `app/_version.py` containing `__version__ = "X.Y.Z"`.
- `app/constants.py` should read from `app._version` with a fallback for local development.

---

## 8. Step-by-Step Implementation Order

**Step 1: Version Centralization (`build.py`, `version_info.txt`, `app/_version.py`)**
- Make `pyproject.toml` the SSOT.
- Modify `build.py` to extract the version, generate `version_info.txt`, and generate `app/_version.py`.
- Update `app/constants.py` to import `__version__`.
- *Verify*: Compile and run the app; About dialog should match `pyproject.toml`.

**Step 2: Safe Uninstall (`folderhash.nsi`)**
- Modify `Section "Uninstall"`. Remove `RMDir /r`. Add deterministic cleanup logic.
- *Verify*: Compile installer. Install. Add a dummy `evidence.txt` to `$INSTDIR`. Run Uninstall. Verify binaries are gone but `evidence.txt` remains.

**Step 3: Upgrade Flow & Logging (`folderhash.nsi`)**
- Update `.onInit` to read `DisplayVersion`, implement Version Compare, and handle Downgrade prompts.
- Implement installation logging to `$PROGRAMDATA\Pramaan\Logs`.
- Add deterministic pre-cleanup logic to `Section "Install"`.
- *Verify*: Test Downgrade (should prompt). Test Repair (should recreate registry/shortcuts). Test Upgrade (should cleanly swap files and generate `install.log`).

**Step 4: Future Migration Framework**
- Introduce a hook in `Section "Install"` that executes immediately after the new binaries are extracted.
- Even if empty for v1.0.0, this allows future versions to cleanly run a python script (e.g., `nsExec::ExecToLog '$INSTDIR\Pramaan.exe --migrate'`) to update databases or settings schemas without redesigning the installer.

---

## 9. Installer Regression Test Matrix

To ensure these rules remain enforced over the lifecycle of the application, every release must pass this core installer matrix:

| Test Scenario | Expected Result |
| :--- | :--- |
| **Fresh Install** | Success. App launches cleanly, registry keys created. |
| **Upgrade 1.0 → 1.1** | Settings in `%APPDATA%` are preserved. Old DLLs in `_internal` are removed. |
| **Repair (Same Version)** | Missing or corrupted application files are restored. Shortcuts recreated. |
| **Uninstall** | `Pramaan.exe` and bundles are removed. User evidence files in `$INSTDIR` are kept. |
| **Portable Mode** | Upgrades preserve `data/` and `portable.marker` flawlessly. |
| **Downgrade** | Prompt displayed ("Newer version installed. Continue?"). |
| **Running App** | Installer blocks execution until user closes the application. |
| **Custom Install Path** | Installs correctly to `D:\CustomPath` and uninstalls cleanly from it. |
| **Missing DLL** | Running the Repair flow restores the missing library and fixes the app. |
| **Corrupted Registry** | Running the installer gracefully recovers and rewrites `HKLM` keys. |
