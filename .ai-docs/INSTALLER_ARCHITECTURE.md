# PRAMAAN Installer Architecture

This document serves as the authoritative reference for the PRAMAAN installer's behavior, state machine, and data preservation guarantees. It details the NSIS-based `folderhash.nsi` script architecture.

## 1. Installer State Machine

The installer operates as a version-aware state machine rather than a simple extraction script. Upon execution, it reads existing registry keys and determines exactly what operation is being performed.

```mermaid
stateDiagram-v2
    [*] --> ReadRegistry : Installer Starts (.onInit)
    
    ReadRegistry --> CheckInstalled : Read HKLM InstallDir & DisplayVersion
    
    CheckInstalled --> FreshInstall : Not installed
    CheckInstalled --> CompareVersion : Installed
    
    CompareVersion --> Upgrade : Installed < Installer
    CompareVersion --> Repair : Installed == Installer
    CompareVersion --> DowngradePrompt : Installed > Installer
    CompareVersion --> Upgrade : Version missing (Fallback)
    
    DowngradePrompt --> Abort : User selects 'No'
    DowngradePrompt --> InstallExecute : User selects 'Yes'
    
    Upgrade --> InstallExecute : Alert User
    Repair --> InstallExecute : Alert User
    FreshInstall --> InstallExecute : (Silent)
    
    state InstallExecute {
        [*] --> CheckProcess
        CheckProcess --> PreCleanup : If Upgrade/Repair/Downgrade
        CheckProcess --> CopyFiles : If Fresh Install
        PreCleanup --> CopyFiles : Deterministic Delete
        CopyFiles --> Shortcuts : Re-extract binaries
        Shortcuts --> Registry : HKLM Keys
        Registry --> [*]
    }
```

## 2. Registry Usage

The installer heavily relies on the Windows Registry (`HKLM`) to manage its state across installations.

* **Tracking Location:** `HKLM "Software\Pramaan" "InstallDir"` ensures upgrades target the correct existing location.
* **Version Identification:** `HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" "DisplayVersion"` is used to determine the currently installed version.
* **Add/Remove Programs (ARP):** The `Uninstall\Pramaan` key is fully populated to register the uninstaller in the Windows Control Panel.

## 3. Operational Flows

### Upgrade Flow
Triggered when the installed version is older than the installer version, or if the version registry key is missing (fallback).
* The user is alerted with a dedicated dialog showing the Old vs New version.
* The directory selection page is **intentionally skipped** to lock the installation path and prevent old orphaned files from remaining in the original directory.
* Deterministic pre-cleanup runs before file extraction.

### Repair Flow
Triggered when the installed version equals the installer version.
* The user is notified that the files will be repaired.
* The directory selection page is **skipped** for the exact same reason as upgrades.
* Deterministic pre-cleanup runs to eliminate corrupt binaries, followed by a fresh extraction.

### Downgrade Policy
Triggered when the installed version is newer than the installer version.
* Downgrading is inherently dangerous for forensic software (e.g. older versions may not parse newer SQLite schema).
* The user is presented with a `MB_YESNO` prompt explicitly stating the versions and asking for confirmation.
* If the user selects 'No', the installer aborts cleanly.
* If the user selects 'Yes', the downgrade proceeds exactly like an Upgrade.

## 4. Recovery Policy & Cleanup Timing

**Recovery Policy:** PRAMAAN intentionally performs destructive pre-cleanup before extraction to guarantee removal of orphaned binaries. In the event of interruption (power loss, disk full, crash), rerunning the installer is the supported recovery mechanism.

**Details:** 
Before extracting the new payload, the installer deletes:
* `$INSTDIR\Pramaan.exe`
* `$INSTDIR\Uninstall.exe`
* `$INSTDIR\_internal`

If a fatal interruption occurs *after* this pre-cleanup but *before* the registry is rewritten, the installation is temporarily broken. When the user reruns the installer, it detects the old registry keys, triggers the Repair/Upgrade flow, executes the pre-cleanup idempotently, and cleanly completes the installation.

## 5. Known Limitations

* **Running Process Detection:** The current running-process detection uses the process name via `tasklist` (i.e., `Pramaan.exe`) and cannot distinguish between multiple concurrent PRAMAAN installations (e.g. a portable version on `D:\` versus an installed version on `C:\`). This may falsely block the installer. This is acceptable for Phase 1 and will be revisited if multi-install support is introduced.

## 6. Data Preservation Guarantees

User data safety and forensic evidence preservation are paramount.
* The installer **never** uses `RMDir /r "$INSTDIR"`.
* The uninstaller removes *only* the specific executable and `_internal` library directory managed by the installer.
* Forensic exports, `.sqlite` databases, user reports, and the `portable.marker` file are structurally immune to the installer's lifecycle.
